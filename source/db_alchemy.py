
from os import getenv
# from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
# from flsite import db
from source.models_type_color import BaseColor, ProductType
from source.models_variant_size import ModelVariant, VariantSize
from source.model_product import ProductModel, CategoryEnum, GenderEnum, SeasonEnum

load_dotenv()

# Fetch variables
USER = getenv("user")
PASSWORD = getenv("password")
HOST = getenv("host")
PORT = getenv("port")
DBNAME = getenv("dbname")


# Construct the SQLAlchemy connection string
DATABASE_URL = f"postgresql+psycopg2://{USER}:{PASSWORD}@{HOST}:{PORT}/{DBNAME}?sslmode=require"

# SUPABASE_URL = getenv("SUPABASE_URL", "").rstrip("/")
# SUPABASE_KEY = getenv("SUPABASE_PUBLISHABLE_KEY")
# SUPABASE_BUCKET = getenv("SUPABASE_BUCKET", "product_photos")

# Визначаємо шлях до сертифіката відносно поточного .py файлу
# BASE_DIR = Path(__file__).resolve().parent
# CERT_PATH = BASE_DIR / "prod-ca-2021.crt"

# Перевіряємо, чи існує змінна, щоб уникнути передачі None
# db_url = getenv('DATABASE_URL')
# if not db_url:
#     raise ValueError("Змінну DATABASE_URL не знайдено у файлі .env")

engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,
    # connect_args={
    #     "sslmode": "verify-full",
    #     "sslrootcert": str(CERT_PATH)
    # },
    echo=True
)

session_factory = sessionmaker(engine)

# with engine.connect() as conn:
#     res = conn.execute(text("SELECT VERSION()")).scalar()
#     print(f" {res}")


# def create_table():
#     Base.metadata.create_all(engine)
#     print("Таблицю 'feedback_messages' успішно створено!")


def create_table():
    from flsite import app, db
    with app.app_context():
        db.drop_all()
        db.create_all()
        print("Таблицю  успішно створено!")


def add_base_colors():
    from flsite import app, db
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

    with app.app_context():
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
                    # Якщо колір уже був у базі, просто дописуємо йому код
                    existing_color.code = item["code"]
                    updated_count += 1

            db.session.commit()
            print(
                f"Додано кольорів: {added_count}, оновлено кодів: {updated_count}.")
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Помилка при збереженні в базу даних: {e}")


def add_product_type():
    from flsite import app, db
    product_type = ProductType(name="Куртка", code="JKT")
    with app.app_context():
        try:
            db.session.add(product_type)
            db.session.commit()
            print("Тип продукту додано успішно!")
        except IntegrityError as e:
            db.session.rollback()
            print(
                f"Не вдалося завантажити дані. Спробуйте ще раз. Помилка: {e.orig}")
        except SQLAlchemyError:
            db.session.rollback()
            print("Спробуйте ще раз.", "error")


def add_base_colors_ai():
    from flsite import app, db
    with app.app_context():
        exists = db.session.query(BaseColor).filter_by(name='Чорний').first()
        if not exists:
            db.session.add(
                BaseColor(name='Чорний', hex_code='#000000', sort_order=1))
            db.session.commit()
            print("Базовий колір додано!")
        else:
            print("Такий колір вже є в базі.")


def add_model_variant():
    from flsite import app, db
    model_variant = ModelVariant(
        model_id=3, base_color_id=1, color_name='Чорно-фіолетовий', price=4100)
    with app.app_context():
        try:
            db.session.add(model_variant)
            db.session.commit()
            print("Варіант моделі додано успішно!")
        except SQLAlchemyError as e:
            db.session.rollback()
            print(e)


def add_model():
    from flsite import app, db
    model = ProductModel(
        model_code='Зк 1', brand='Darda', category=CategoryEnum.OUTERWEAR, product_type_id=1,
        gender=GenderEnum.WOMEN, season=SeasonEnum.WINTER, shell_material='Поліестер 100%', filling_material='Поліестер 100%')
    with app.app_context():
        try:
            print(model.gender_label)
            db.session.add(model)
            db.session.commit()
            print("Модель додано успішно!")
        except SQLAlchemyError as e:
            db.session.rollback()
            print(e)


def add_variant_size():
    from flsite import app, db
    variant_size = VariantSize(
        variant_id=2, size_label='42', size_order=10, stock_qty=1)
    with app.app_context():
        try:
            db.session.add(variant_size)
            db.session.commit()
            print("Розмір варіанту моделі додано успішно!")
        except SQLAlchemyError as e:
            db.session.rollback()
            print(e)


def get_model(sku_base):
    from flsite import app, db
    with app.app_context():
        # 2. Знаходимо потрібну модель у базі даних за sku_base
        model = db.session.execute(
            select(ProductModel).where(ProductModel.sku_base == sku_base)
        ).scalar_one_or_none()
    return model


if __name__ == '__main__':
    # add_base_colors()
    # add_product_type()
    add_model()
    # add_model_variant()
    # add_variant_size()
    # print(get_model('JKT-TERR-DK160'))
