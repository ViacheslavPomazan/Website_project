from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app import create_app
from app.extensions import db
from app.models import (
    BaseColor,
    # CategoryEnum,
    GenderEnum,
    ModelVariant,
    ProductModel,
    ProductCategory,
    ProductType,
    SeasonEnum,
    VariantSize,
)
from app.models.models_variant_size import get_size_sort_order


def recreate_tables() -> None:
    """Перестворює таблиці за метаданими SQLAlchemy (для локальних тестів; у проді використовуйте Flask-Migrate)."""
    db.drop_all()
    db.create_all()
    print("Таблиці успішно перестворено.")


def add_base_colors() -> None:
    colors_data = [
        {"name": "Чорний", "code": "BLK", "hex_code": "#262626", "sort_order": 1},
        {"name": "Синій", "code": "BLU", "hex_code": "#366497", "sort_order": 2},
        {"name": "Червоний", "code": "RED", "hex_code": "#9A4452", "sort_order": 3},
        {"name": "Зелений", "code": "GRN", "hex_code": "#365F43", "sort_order": 4},
        {"name": "Коричневий", "code": "BRN",
            "hex_code": "#643F2B", "sort_order": 5},
        {"name": "Сірий", "code": "GRY", "hex_code": "#737373", "sort_order": 6},
        {"name": "Білий", "code": "WHT", "hex_code": "#E6E7E2", "sort_order": 7},
        {"name": "Фіолетовий", "code": "PRP",
            "hex_code": "#B19CD9", "sort_order": 8},
        {"name": "Рожевий", "code": "PNK", "hex_code": "#E26D5C", "sort_order": 9},
        {"name": "Помаранчевий", "code": "ORG",
            "hex_code": "#CD9564", "sort_order": 10},
        {"name": "Жовтий", "code": "YLW", "hex_code": "#D9B25F", "sort_order": 11},
        {"name": "Мультиколор", "code": "MLT",
            "hex_code": "#9A4452", "sort_order": 12},
    ]

    try:
        added_count = 0
        updated_count = 0

        for item in colors_data:
            existing_color = db.session.execute(
                select(BaseColor).where(BaseColor.name == item["name"])
            ).scalar_one_or_none()

            if not existing_color:
                new_color = BaseColor(
                    name=item["name"],
                    code=item["code"],
                    hex_code=item["hex_code"],
                    sort_order=item["sort_order"],
                )
                db.session.add(new_color)
                added_count += 1
            elif not getattr(existing_color, "code", None):
                existing_color.code = item["code"]
                updated_count += 1

        db.session.commit()
        print(
            f"Додано кольорів: {added_count}, оновлено кодів: {updated_count}.")
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Помилка при збереженні базових кольорів: {e}")


def add_product_category(name: str = "Верхній одяг") -> None:
    product_category = ProductCategory(name=name)
    try:
        db.session.add(product_category)
        db.session.commit()
        print(f"Категорія продукту '{name}' додано успішно.")
    except IntegrityError as e:
        db.session.rollback()
        print(
            f"Не вдалося додати категорію продукту (можливо, вже існує): {e.orig}")
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Помилка БД при додаванні категорії продукту: {e}")


def add_all_product_types() -> None:
    colors_data = [
        {"name": "Куртка", "code": "JKT",  "product_category_id": 1},
        {"name": "Пуховик", "code": "DWN",  "product_category_id": 1},
        {"name": "Пальто", "code": "COT",  "product_category_id": 1},
        {"name": "Тренч", "code": "TRN",  "product_category_id": 1},
        {"name": "Парка", "code": "PRK",  "product_category_id": 1},
        {"name": "Вітровка", "code": "WND",  "product_category_id": 1},
        {"name": "Жилет", "code": "VST",  "product_category_id": 1},
        {"name": "Дублянка", "code": "SHP",  "product_category_id": 1},
        {"name": "Шуба", "code": "FUR",  "product_category_id": 1}
    ]

    try:
        added_count = 0
        updated_count = 0

        for item in colors_data:
            existing_type = db.session.execute(
                select(ProductType).where(ProductType.name == item["name"])
            ).scalar_one_or_none()

            if not existing_type:
                new_type = ProductType(
                    name=item["name"],
                    code=item["code"],
                    product_category_id=item["product_category_id"]
                )
                db.session.add(new_type)
                added_count += 1
            elif not getattr(existing_type, "code", None):
                existing_type.code = item["code"]
                updated_count += 1

        db.session.commit()
        print(
            f"Додано типів: {added_count}, оновлено кодів: {updated_count}.")
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Помилка при збереженні типів одягу: {e}")


def add_product_type(name: str = "Пальто", code: str = "COT", product_category_id=1) -> None:
    product_type = ProductType(
        name=name, code=code, product_category_id=product_category_id)
    try:
        db.session.add(product_type)
        db.session.commit()
        print(f"Тип продукту '{name}' ({code}) додано успішно.")
    except IntegrityError as e:
        db.session.rollback()
        print(f"Не вдалося додати тип продукту (можливо, вже існує): {e.orig}")
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Помилка БД при додаванні типу продукту: {e}")


def add_model() -> None:
    model = ProductModel(
        model_code="Дк 149",
        brand="Terry",
        # product_category_id=1,
        # category=CategoryEnum.OUTERWEAR,
        product_type_id=1,
        gender=GenderEnum.WOMEN,
        season=SeasonEnum.DEMI,
        shell_material="Поліестер 100%",
        filling_material="Поліестер 100%",
        short_description="Коротка утеплена куртка з капюшоном"
    )
    try:
        print(model.gender_label)
        db.session.add(model)
        db.session.commit()
        print("Модель додано успішно.")
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Помилка при додаванні моделі: {e}")


def add_model_variant(
    model_id: int = 1,
    base_color_id: int = 6,
    # color_name: str = "",
    price: int = 4100,
) -> None:
    model_variant = ModelVariant(
        model_id=model_id,
        base_color_id=base_color_id,
        # color_name=color_name,
        price=price,
    )
    try:
        db.session.add(model_variant)
        db.session.commit()
        print("Варіант моделі додано успішно.")
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Помилка при додаванні варіанту моделі: {e}")


def add_variant_size(
    variant_id: int = 1,
    size_label: str = "XL",
    # size_order: int = 20,
    stock_qty: int = 1,
) -> None:
    variant_size = VariantSize(
        variant_id=variant_id,
        size_label=size_label,
        # size_order=size_order,
        stock_qty=stock_qty,
    )
    try:
        db.session.add(variant_size)
        db.session.commit()
        print("Розмір варіанту моделі додано успішно.")
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Помилка при додаванні розміру варіанту: {e}")


def get_model(sku_base: str) -> ProductModel | None:
    return db.session.execute(
        select(ProductModel).where(ProductModel.sku_base == sku_base)
    ).scalar_one_or_none()


def get_type():
    return db.session.execute(
        select(ProductType).where(ProductType.id == 1)
    ).scalar_one_or_none()


def get_last_model_gender():
    stmt = select(VariantSize).order_by(VariantSize.id.desc())
    last_size = db.session.scalars(stmt).first()
    print(get_size_sort_order(last_size.size_label) if last_size else None)
    return last_size.variant.model.gender == 'women' if last_size else None


def test_sql():
    res = db.session.execute(
        text("SELECT * FROM product_types WHERE id = 1")
    )
    stmt = """UPDATE variant_sizes
                SET stock_qty = stock_qty + 1
                WHERE variant_id = 5 AND size_label = 'L'
            """
    db.session.execute(text(stmt))
    db.session.commit()
    return res


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        # Розкоментуйте потрібні функції перед запуском:
        # recreate_tables()
        # add_base_colors()
        # add_product_category()
        # add_all_product_types()
        add_model()
        add_model_variant()
        # add_variant_size()
        # print(get_type())
        # print(get_model("JKT-TERR-ZK168"))
        # print(get_last_model_gender())
        # print(list(test_sql()))
