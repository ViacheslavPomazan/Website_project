import re
from decimal import Decimal
from typing import TYPE_CHECKING
from slugify import slugify
from sqlalchemy import ForeignKey, Numeric, String, UniqueConstraint, CheckConstraint, event, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship
# from slugify import slugify
from app.extensions import Base

if TYPE_CHECKING:
    from app.models.models_type_color import BaseColor
    from app.models.model_product import ProductModel


def format_custom_color(color_str: str | None) -> str:
    if not color_str:
        return ""
    cleaned = slugify(color_str, separator="").upper()
    return cleaned[:4]


def format_size_code(size_str: str | None) -> str:
    if not size_str:
        return "OS"
    cleaned = slugify(size_str, separator="").upper()
    return cleaned or "OS"


def get_size_sort_order(size_value: str | int) -> int:
    """Повертає число для sort_order за назвою розміру (UA або International)."""
    if size_value is None:
        return 9999

    # Нормалізуємо вхідний рядок: переводимо у верхній регістр, прибираємо пробіли,
    # замінюємо дефіси/слеші на стандартний дефіс для здвоєних розмірів
    clean_size = str(size_value).strip().upper()
    clean_size = re.sub(r"[\s/\\]+", "-", clean_size)
    clean_size = re.sub(r"-+", "-", clean_size)

    # Словник усіх можливих розмірів із кроком 10 (від 38/3XS до 68/8XL)
    size_map = {
        # 3XS (38)
        "38": 10,
        "3XS": 10,
        "XXXS": 10,
        "38-40": 15,
        "3XS-2XS": 15,
        "3XS-XXS": 15,
        # 2XS (40)
        "40": 20,
        "2XS": 20,
        "XXS": 20,
        "40-42": 25,
        "2XS-XS": 25,
        "XXS-XS": 25,
        # XS (42)
        "42": 30,
        "XS": 30,
        "42-44": 35,
        "XS-S": 35,
        # S (44)
        "44": 40,
        "S": 40,
        "44-46": 45,
        "S-M": 45,
        # M (46)
        "46": 50,
        "M": 50,
        "46-48": 55,
        "M-L": 55,
        # L (48)
        "48": 60,
        "L": 60,
        "48-50": 65,
        "L-XL": 65,
        # XL (50)
        "50": 70,
        "XL": 70,
        "50-52": 75,
        "XL-2XL": 75,
        "XL-XXL": 75,
        # 2XL (52)
        "52": 80,
        "2XL": 80,
        "XXL": 80,
        "52-54": 85,
        "2XL-3XL": 85,
        "XXL-XXXL": 85,
        # 3XL (54)
        "54": 90,
        "3XL": 90,
        "XXXL": 90,
        "54-56": 95,
        "3XL-4XL": 95,
        # 4XL (56)
        "56": 100,
        "4XL": 100,
        "XXXXL": 100,
        "56-58": 105,
        "4XL-5XL": 105,
        # 5XL (58)
        "58": 110,
        "5XL": 110,
        "58-60": 115,
        "5XL-6XL": 115,
        # 6XL (60)
        "60": 120,
        "6XL": 120,
        "60-62": 125,
        "6XL-7XL": 125,
        # 7XL (62-64)
        "62": 130,
        "7XL": 130,
        "62-64": 135,
        "64": 140,
        # 8XL (66-68) — максимальний запас для чоловічих баталій
        "66": 150,
        "8XL": 150,
        "66-68": 155,
        "68": 160,
        # Універсальний розмір (зазвичай ставлять в кінці або на початку)
        "OS": 500,
        "ONE-SIZE": 500,
        "ONESIZE": 500,
        "УНІВЕРСАЛЬНИЙ": 500,
    }

    # 1. Прямий пошук у словнику
    if clean_size in size_map:
        return size_map[clean_size]

    # 2. Якщо передано нестандартний здвоєний розмір (наприклад, "44/46" або "S - M"),
    # беремо перше значення і додаємо 5, щоб він став одразу після одинарного
    if "-" in clean_size:
        first_part = clean_size.split("-")[0]
        if first_part in size_map:
            return size_map[first_part] + 5

    # 3. Якщо розмір невідомий (наприклад, індивідуальний пошив), відправляємо в кінець списку
    return 9999


class ModelVariant(Base):
    __tablename__ = "model_variants"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Розкоментуйте після створення таблиці models:
    model_id: Mapped[int] = mapped_column(
        ForeignKey("models.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    base_color_id: Mapped[int] = mapped_column(
        ForeignKey("base_colors.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    color_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    sku_variant: Mapped[str] = mapped_column(
        String(140), unique=True, nullable=False, index=True)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    cost_price: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True)

    base_color: Mapped["BaseColor"] = relationship(back_populates="variants")
    sizes: Mapped[list["VariantSize"]] = relationship(
        back_populates="variant", cascade="all, delete-orphan", order_by="VariantSize.size_order")
    # Розкоментуйте після створення таблиці models:
    model: Mapped["ProductModel"] = relationship(back_populates="variants")

    # Розкоментуйте після створення таблиці models:
    __table_args__ = (
        UniqueConstraint("model_id", "base_color_id",
                         "color_name", name="uq_variant_model_color_label"),
    )

    @property
    def display_color(self) -> str:
        if self.color_name:
            return self.color_name
        return self.base_color.name if self.base_color else ""

    def __repr__(self) -> str:
        return (
            f"<ModelVariant(id={self.id}, display_color={self.display_color!r}, "
            f"price={self.price})>"
        )


class VariantSize(Base):
    __tablename__ = "variant_sizes"

    id: Mapped[int] = mapped_column(primary_key=True)
    variant_id: Mapped[int] = mapped_column(
        ForeignKey("model_variants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    size_label: Mapped[str] = mapped_column(String(20), nullable=False)
    sku: Mapped[str] = mapped_column(
        String(160), unique=True, nullable=False, index=True)
    size_order: Mapped[int] = mapped_column(nullable=False, default=0)
    stock_qty: Mapped[int] = mapped_column(nullable=False, default=0)

    variant: Mapped["ModelVariant"] = relationship(back_populates="sizes")

    __table_args__ = (
        UniqueConstraint("variant_id", "size_label",
                         name="uq_variant_size_label"),
        CheckConstraint("stock_qty >= 0", name="check_stock_qty_non_negative"),
    )

    @property
    def in_stock(self) -> bool:
        return self.stock_qty > 0

    def __repr__(self) -> str:
        return (
            f"<VariantSize(id={self.id}, variant_id={self.variant_id}, "
            f"size_label={self.size_label!r}, qty={self.stock_qty})>"
        )


def generate_variant_sku(_mapper, connection, target: ModelVariant) -> None:
    if target.sku_variant:
        return

    # 1. Отримуємо sku_base моделі
    sku_base = target.model.sku_base if target.model else None
    if not sku_base and target.model_id:
        from app.models.model_product import ProductModel  # pylint: disable=import-outside-toplevel
        sku_base = connection.execute(
            select(ProductModel.sku_base).where(
                ProductModel.id == target.model_id)
        ).scalar()

    # 2. Отримуємо код базового кольору (BLK, BLU, GRY...)
    base_code = target.base_color.code if target.base_color else None
    if not base_code and target.base_color_id:
        from app.models.models_type_color import BaseColor  # pylint: disable=import-outside-toplevel
        base_code = connection.execute(
            select(BaseColor.code).where(BaseColor.id == target.base_color_id)
        ).scalar()

    base_code = re.sub(r"[^A-Z0-9]", "", (base_code or "").upper()) or "CLR"
    color_part = base_code

    # 3. Перевіряємо, чи вже є у цієї моделі варіант з таким самим базовим кольором
    if target.model_id and target.base_color_id:
        same_base_color_exists = connection.execute(
            select(func.count())
            .select_from(ModelVariant)
            .where(
                ModelVariant.model_id == target.model_id,
                ModelVariant.base_color_id == target.base_color_id,
            )
        ).scalar()

        # Додаємо суфікс відтінку ТІЛЬКИ якщо цей базовий колір уже зайнятий у моделі
        if same_base_color_exists:
            custom_suffix = format_custom_color(target.color_name)
            if custom_suffix and custom_suffix != base_code:
                color_part = f"{base_code}-{custom_suffix}"
            else:
                color_part = f"{base_code}-{same_base_color_exists + 1}"

    target.sku_variant = f"{sku_base or 'ITEM'}-{color_part}"


def generate_size_sku(_mapper, connection, target: VariantSize) -> None:
    if target.sku:
        return

    sku_variant = target.variant.sku_variant if target.variant else None
    if not sku_variant and target.variant_id:
        sku_variant = connection.execute(
            select(ModelVariant.sku_variant).where(
                ModelVariant.id == target.variant_id)
        ).scalar()

    size_code = format_size_code(target.size_label)
    target.sku = f"{sku_variant or 'ITEM-CLR'}-{size_code}"


def generate_size_sku_and_order(_mapper, connection, target: VariantSize) -> None:
    if not target.sku:

        sku_variant = target.variant.sku_variant if target.variant else None
        if not sku_variant and target.variant_id:
            sku_variant = connection.execute(
                select(ModelVariant.sku_variant).where(
                    ModelVariant.id == target.variant_id)
            ).scalar()

        size_code = format_size_code(target.size_label)
        target.sku = f"{sku_variant or 'ITEM-CLR'}-{size_code}"

    if not target.size_order:
        target.size_order = get_size_sort_order(target.size_label)

    # Тест запиту
    # stmt = """SELECT * FROM variant_sizes WHERE variant_id = 6"""
    # res = connection.execute(text(stmt))
    # print(list(res))


class StockNotEmptyError(ValueError):
    """Викидається при спробі видалити варіант або розмір із залишком > 0."""


def prevent_delete_with_stock(session: Session, _flush_context, _instances) -> None:
    for obj in list(session.deleted):
        if isinstance(obj, ModelVariant):
            non_empty = [
                f"{s.size_label} ({s.stock_qty} шт.)"
                for s in obj.sizes
                if s.stock_qty > 0
            ]
            if non_empty:
                color_info = obj.display_color or obj.sku_variant
                raise StockNotEmptyError(
                    f"Варіант «{color_info}» не можна видалити: на складі є залишки "
                    f"({', '.join(non_empty)}). Спочатку обнуліть їх."
                )

        elif isinstance(obj, VariantSize) and obj.stock_qty > 0:
            raise StockNotEmptyError(
                f"Розмір «{obj.size_label}» ({obj.sku}) не можна видалити: "
                f"на складі є {obj.stock_qty} шт. Спочатку обнуліть залишок."
            )


event.listen(Session, "before_flush", prevent_delete_with_stock)


event.listen(ModelVariant, "before_insert", generate_variant_sku)
event.listen(VariantSize, "before_insert", generate_size_sku_and_order)
