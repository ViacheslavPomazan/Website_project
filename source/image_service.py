import io
import os
from typing import BinaryIO

from PIL import Image, ImageOps, UnidentifiedImageError
from supabase import create_client
from storage3.types import FileOptions


SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY", "")
SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "product_photos")

supabase = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)

ALLOWED_FORMATS = {"JPEG", "JPG", "PNG", "WEBP"}


def _process_to_webp(
    img: Image.Image, max_width: int, quality: int = 85
) -> bytes:
    """Зменшує зображення зі збереженням пропорцій та конвертує у байти WebP."""
    img_copy = img.copy()

    # Зменшуємо лише якщо фото ширше за max_width (не розтягуємо маленькі фото)
    if img_copy.width > max_width:
        ratio = max_width / float(img_copy.width)
        new_height = int(float(img_copy.height) * ratio)
        img_copy = img_copy.resize(
            (max_width, new_height), Image.Resampling.LANCZOS)

    buffer = io.BytesIO()
    img_copy.save(buffer, format="WEBP", quality=quality, method=6)
    return buffer.getvalue()


def upload_model_images(file_stream: BinaryIO, sku_base: str) -> str:
    """
    Приймає потік зображення, генерує WebP (основне + _thumb)
    і завантажує в Supabase Storage. Повертає шлях для збереження в БД.
    """
    # 1. Відкриваємо зображення та виправляємо орієнтацію (важливо для фото зі смартфонів)
    try:
        with Image.open(file_stream) as raw_img:
            # Перевіряємо реальний формат файлу за вмістом, а не лише за назвою
            if raw_img.format not in ALLOWED_FORMATS:
                raise ValueError(
                    f"Непідтримуваний формат: {raw_img.format}. Дозволено JPEG, JPG, PNG, WEBP."
                )

            img = ImageOps.exif_transpose(raw_img)

    # with Image.open(file_stream) as raw_img:
    #     img = ImageOps.exif_transpose(raw_img)

            # Конвертуємо в RGB (якщо завантажили PNG з прозорим фоном — робимо фон білим)
            if img.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", img.size, (255, 255, 255))
                if img.mode == "P":
                    img = img.convert("RGBA")
                background.paste(img, mask=img.split()[-1])
                img = background
            elif img.mode != "RGB":
                img = img.convert("RGB")

            # 2. Генеруємо два розміри у форматі WebP
            main_bytes = _process_to_webp(img, max_width=1200, quality=85)
            thumb_bytes = _process_to_webp(img, max_width=450, quality=80)

    except UnidentifiedImageError as exc:
        raise ValueError(
            "Завантажений файл не є коректним зображенням.") from exc

    # 3. Формуємо шляхи у бакеті
    main_path = f"models/{sku_base}.webp"
    thumb_path = f"models/{sku_base}_thumb.webp"

    file_options: FileOptions = {
        "content-type": "image/webp", "upsert": "true"}

    # 4. Завантажуємо обидва файли у Supabase Storage
    supabase.storage.from_(SUPABASE_BUCKET).upload(
        path=main_path, file=main_bytes, file_options=file_options
    )
    supabase.storage.from_(SUPABASE_BUCKET).upload(
        path=thumb_path, file=thumb_bytes, file_options=file_options
    )

    return main_path

    # except UnidentifiedImageError as exc:
    #     raise ValueError(
    #         "Завантажений файл не є коректним зображенням.") from exc


def delete_model_images(image_path: str | None) -> None:
    """Видаляє основне фото та мініатюру зі сховища при видаленні товару."""
    if not image_path:
        return
    base, ext = os.path.splitext(image_path)
    thumb_path = f"{base}_thumb{ext}"
    supabase.storage.from_(SUPABASE_BUCKET).remove([image_path, thumb_path])
