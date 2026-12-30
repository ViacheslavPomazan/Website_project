from pathlib import Path
from sqlalchemy import select

from app import create_app
from app.extensions import db
from app.models import ProductModel
from app.services.image_service import delete_model_images, upload_model_images


def test_upload_from_laptop(sku_base: str, local_file_path: str) -> None:
    path = Path(local_file_path)
    if not path.is_file():
        print(f"Файл не знайдено: {local_file_path}")
        return

    model = db.session.execute(
        select(ProductModel).where(ProductModel.sku_base == sku_base)
    ).scalar_one_or_none()

    if not model:
        print(f"Модель {sku_base} не знайдена в БД.")
        return

    try:
        with open(path, "rb") as f:
            saved_path = upload_model_images(f, model.sku_base)

        model.image_path = saved_path
        db.session.commit()

        print(f"Збережено в БД: {model.image_path}")
        # за допомогою @property в ProductModel формуються автоматично повні шляхи
        print(f"Картка товару  (1200px): {model.image_url}")
        print(f"Каталог (450px):       {model.thumb_url}")
    except ValueError as e:
        db.session.rollback()
        print(f"Помилка валідації файлу: {e}")


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        test_upload_from_laptop(
            sku_base="JKT-DARD-ZK1",
            local_file_path="/Users/admin/Documents/Darda-1.jpg",
        )
        # delete_model_images("models/JKT-DARD-ZK3.webp")
