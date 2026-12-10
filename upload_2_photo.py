from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import select

from run import app, db
from source.image_service import upload_model_images
from source.model_product import ProductModel
from source.image_service import delete_model_images

load_dotenv()


def test_upload_from_laptop(sku_base: str, local_file_path: str) -> None:
    path = Path(local_file_path)
    if not path.is_file():
        print(f"Файл не знайдено: {local_file_path}")
        return

    with app.app_context():
        model = db.session.execute(
            select(ProductModel).where(ProductModel.sku_base == sku_base)
        ).scalar_one_or_none()

        if not model:
            print(f"Модель {sku_base} не знайдена в БД.")
            return

        # Відкриваємо файл з ноутбука і передаємо в наш сервіс
        try:
            with open(path, "rb") as f:
                saved_path = upload_model_images(f, model.sku_base)

            model.image_path = saved_path
            db.session.commit()

            print(f"Збережено в БД: {model.image_path}")
            print(f"Картка товару (1200px): {model.image_url}")
            print(f"Каталог (450px):       {model.thumb_url}")
        except ValueError as e:
            print(f"Помилка валідації файлу: {e}")


if __name__ == "__main__":

    test_upload_from_laptop(
        sku_base="JKT-DARD-ZK1",
        local_file_path="/Users/admin/Documents/telegram-animoji.tgs",
    )
    # delete_model_images("models/JKT-DARD-ZK1.jpg")
