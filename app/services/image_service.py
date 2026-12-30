# обробка зображень у WebP (основне фото до 1200 px і мініатюра _thumb до 450 px) для Supabase Storage.
import io
import os
from typing import BinaryIO

from flask import current_app, has_app_context
from PIL import Image, ImageOps, UnidentifiedImageError
from storage3.types import FileOptions
from supabase import Client, create_client

from app.settings import Config

ALLOWED_FORMATS = {"JPEG", "JPG", "PNG", "WEBP"}


# Такий підхід поєднує два режими роботи, які зустрічаються у вашому проєкті:
# усередині активного Flask-додатку (під час запитів або в межах with app.app_context():)
# і поза контекстом додатка
def _get_storage_config() -> tuple[str, str, str]:
    """Повертає (supabase_url, supabase_key, bucket_name) з поточного конфігу або Config."""
    if has_app_context():
        cfg = current_app.config
        url = (cfg.get("SUPABASE_URL") or "").rstrip("/")
        key = cfg.get("SUPABASE_KEY") or ""
        bucket = cfg.get("SUPABASE_BUCKET") or "product_photos"
    else:
        url = (Config.SUPABASE_URL or "").rstrip("/")
        key = Config.SUPABASE_KEY or ""
        bucket = Config.SUPABASE_BUCKET or "product_photos"

    if not url or not key:
        raise RuntimeError(
            "Не задано SUPABASE_URL або SUPABASE_KEY/SUPABASE_SECRET_KEY у конфігурації."
        )

    return url, key, bucket


# Перевага підходу з supabase, bucket_name = _get_supabase_client() полягає в керованому життєвому циклі
#  конфігурації та клієнта під час роботи Flask-додатку, тоді як створення supabase = create_client(...)
# і зчитування SUPABASE_BUCKET на рівні модуля спрацьовують лише один раз під час першого import.
def _get_supabase_client() -> tuple[Client, str]:
    """Створює клієнт Supabase та повертає його разом із назвою бакета."""
    url, key, bucket = _get_storage_config()
    client = create_client(url, key)
    return client, bucket


def _process_to_webp(
    img: Image.Image, max_width: int, quality: int = 85
) -> bytes:
    """Зменшує зображення зі збереженням пропорцій та конвертує у байти WebP."""
    img_copy = img.copy()

    # Зменшуємо лише якщо фото ширше за max_width (не розтягуємо дрібні фото)
    if img_copy.width > max_width:
        ratio = max_width / float(img_copy.width)
        new_height = int(float(img_copy.height) * ratio)
        img_copy = img_copy.resize(
            (max_width, new_height), Image.Resampling.LANCZOS
        )

    buffer = io.BytesIO()
    img_copy.save(buffer, format="WEBP", quality=quality, method=6)
    return buffer.getvalue()


def upload_model_images(file_stream: BinaryIO, sku_base: str) -> str:
    """
    Приймає потік зображення, генерує два WebP-варіанти (основне та _thumb)
    і завантажує їх у Supabase Storage. Повертає відносний шлях у бакеті для БД.
    """
    try:
        with Image.open(file_stream) as raw_img:
            # Перевіряємо реальний формат за вмістом файлу, а не лише за розширенням
            if raw_img.format not in ALLOWED_FORMATS:
                raise ValueError(
                    f"Непідтримуваний формат: {raw_img.format}. "
                    "Дозволено JPEG, JPG, PNG, WEBP."
                )

            img = ImageOps.exif_transpose(raw_img)

            # Якщо зображення має альфа-канал або палітру — кладемо на білий фон перед конвертацією в WebP
            if img.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", img.size, (255, 255, 255))
                if img.mode == "P":
                    img = img.convert("RGBA")
                background.paste(img, mask=img.split()[-1])
                img = background
            elif img.mode != "RGB":
                img = img.convert("RGB")

            main_bytes = _process_to_webp(img, max_width=1200, quality=85)
            thumb_bytes = _process_to_webp(img, max_width=450, quality=80)

    except UnidentifiedImageError as exc:
        raise ValueError(
            "Завантажений файл не є коректним зображенням."
        ) from exc

    main_path = f"models/{sku_base}.webp"
    thumb_path = f"models/{sku_base}_thumb.webp"

    file_options: FileOptions = {
        "content-type": "image/webp",
        "upsert": "true",
    }

    supabase, bucket_name = _get_supabase_client()
    supabase.storage.from_(bucket_name).upload(
        path=main_path, file=main_bytes, file_options=file_options
    )
    supabase.storage.from_(bucket_name).upload(
        path=thumb_path, file=thumb_bytes, file_options=file_options
    )

    return main_path


def delete_model_images(image_path: str | None) -> None:
    """Видаляє основне фото та мініатюру зі сховища за шляхом у бакеті."""
    if not image_path:
        return

    base, ext = os.path.splitext(image_path)
    thumb_path = f"{base}_thumb{ext}"

    supabase, bucket_name = _get_supabase_client()
    supabase.storage.from_(bucket_name).remove([image_path, thumb_path])
