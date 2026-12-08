import mimetypes
# import os
from pathlib import Path

# from dotenv import load_dotenv
from sqlalchemy import select
from supabase import create_client

# Імпортуйте ваш app, db та ProductModel
from flsite import app, db
from source.settings import SUPABASE_BUCKET, SUPABASE_KEY, SUPABASE_URL
from source.model_product import ProductModel

# load_dotenv()

# SUPABASE_URL = os.getenv("SUPABASE_URL")
# SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_KEY")
supabase_url = SUPABASE_URL
supabase_key = SUPABASE_KEY
BUCKET_NAME = SUPABASE_BUCKET  # Назва бакету у Supabase Storage

print(f"Supabase URL: {supabase_url}")
print(f"Supabase Key: {supabase_key}")
supabase = create_client(supabase_url, supabase_key)


def upload_model_photo(sku_base: str, local_file_path: str) -> None:
    file_path = Path(local_file_path)

    # 1. Перевіряємо наявність файлу та допустимий формат
    if not file_path.is_file():
        print(f"Помилка: файл не знайдено за шляхом {local_file_path}")
        return

    ext = file_path.suffix.lower()
    if ext not in {".jpg", ".jpeg", ".png"}:
        print(
            f"Помилка: непідтримуваний формат {ext}. Дозволено лише jpg, jpeg, png.")
        return

    mime_type, _ = mimetypes.guess_type(file_path)
    mime_type = mime_type or "image/jpeg"

    with app.app_context():
        # 2. Знаходимо потрібну модель у базі даних за sku_base
        model = db.session.execute(
            select(ProductModel).where(ProductModel.sku_base == sku_base)
        ).scalar_one_or_none()

        if not model:
            print(f"Помилка: модель з артикулом {sku_base} не знайдена в БД.")
            return

        # Формуємо чистий шлях у бакеті, наприклад: "models/JKT-BRNA-654.jpg"
        storage_path = f"models/{model.sku_base}{ext}"

        # 3. Відправляємо файл у Supabase Storage (upsert="true" перезапише фото, якщо воно вже було)
        with open(file_path, "rb") as f:
            supabase.storage.from_(BUCKET_NAME).upload(
                path=storage_path,
                file=f,
                file_options={"content-type": mime_type, "upsert": "true"},
            )

        # 4. Записуємо відносний шлях у базу даних PostgreSQL
        model.image_path = storage_path
        db.session.commit()

        print(f"Успішно завантажено! Шлях у БД: {model.image_path}")
        print(f"Публічне посилання: {model.image_url}")


if __name__ == "__main__":
    # Приклад запуску для конкретної моделі та файлу на ноутбуці
    upload_model_photo(
        sku_base="JKT-DARD-ZK1",  # Артикул моделі, для якої завантажуємо фото
        local_file_path="/Users/admin/Documents/Darda-1.jpg",
    )
