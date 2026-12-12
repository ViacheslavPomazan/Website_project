import re
from decimal import Decimal
from typing import TYPE_CHECKING
from slugify import slugify
from sqlalchemy import ForeignKey, Numeric, String, UniqueConstraint, CheckConstraint, event, func, select
from sqlalchemy.orm import Mapped, mapped_column, relationship
# from slugify import slugify
from app.extensions import Base

from app.models.model_product import ProductModel
if TYPE_CHECKING:
    from app.models.models_type_color import BaseColor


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


event.listen(ModelVariant, "before_insert", generate_variant_sku)
event.listen(VariantSize, "before_insert", generate_size_sku)
