# Моделі для Supabase
from datetime import datetime
from typing import TYPE_CHECKING
# from decimal import Decimal
from sqlalchemy import String, Text, CheckConstraint, DateTime, ForeignKey, text, event, inspect
from sqlalchemy.orm import Mapped, mapped_column, relationship
from slugify import slugify
from app.extensions import Base
if TYPE_CHECKING:
    from app.models.model_product import ProductModel
    from app.models.models_variant_size import ModelVariant


# class Base(DeclarativeBase):
#     pass


class FeedbackMessage(Base):
    __tablename__ = "feedback_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),
                                                 server_default=text("CURRENT_TIMESTAMP"))

    __table_args__ = (
        CheckConstraint(
            "char_length(trim(username)) >= 2",
            name="check_username_min_length"
        ),
        CheckConstraint(
            "char_length(trim(email)) >= 5",
            name="check_email_min_length"
        ),
        CheckConstraint(
            "char_length(trim(message)) BETWEEN 10 AND 2000",
            name="check_message_length"
        ),
    )

    def __repr__(self) -> str:
        return f"<message: {self.id}, {self.username}, {self.message}>"


class ProductType(Base):
    __tablename__ = "product_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    product_category_id: Mapped[int] = mapped_column(
        ForeignKey("product_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # Розкоментуйте, коли додасте модель Models з полем product_type_id:
    models: Mapped[list["ProductModel"]] = relationship(
        back_populates="product_type")
    product_category: Mapped["ProductCategory"] = relationship(
        back_populates="product_types")

    def __repr__(self) -> str:
        return f"<ProductType(id={self.id}, name={self.name!r}, code={self.code!r}, slug={self.slug!r})>"


class BaseColor(Base):
    __tablename__ = "base_colors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    hex_code: Mapped[str] = mapped_column(String(7), nullable=False)
    sort_order: Mapped[int] = mapped_column(nullable=False, default=0)

    variants: Mapped[list["ModelVariant"]] = relationship(
        back_populates="base_color")

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"

    def __repr__(self) -> str:
        return f"<BaseColor(id={self.id}, name={self.name!r}, hex_code={self.hex_code!r})>"


class ProductCategory(Base):
    __tablename__ = "product_categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)

    # Розкоментуйте, коли додасте модель Models з полем product_type_id:
    product_types: Mapped[list["ProductType"]] = relationship(
        back_populates="product_category")

    def __repr__(self) -> str:
        return f"<ProductCategory(id={self.id}, name={self.name!r}, slug={self.slug!r})>"

# Генерація slug


def generate_slug(_mapper, _connection, target):
    state = inspect(target)
    if not target.slug or state.attrs.name.history.has_changes():
        if target.name:
            target.slug = slugify(target.name)


event.listen(ProductType, "before_insert", generate_slug)
event.listen(ProductType, "before_update", generate_slug)
event.listen(BaseColor, "before_insert", generate_slug)
event.listen(BaseColor, "before_update", generate_slug)
event.listen(ProductCategory, "before_insert", generate_slug)
event.listen(ProductCategory, "before_update", generate_slug)

# class ModelVariant(Base):
#     __tablename__ = "model_variants"

#     id: Mapped[int] = mapped_column(primary_key=True)
#     base_color_id: Mapped[int] = mapped_column(
#         ForeignKey("base_colors.id", ondelete="RESTRICT"),
#         nullable=False,
#         index=True,
#     )
#     color_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
#     price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
#     cost_price: Mapped[Decimal | None] = mapped_column(
#         Numeric(10, 2), nullable=True)

#     base_color: Mapped["BaseColor"] = relationship(back_populates="variants")

#     @property
#     def display_color(self) -> str:
#         if self.color_name:
#             return self.color_name
#         return self.base_color.name if self.base_color else ""

#     def __repr__(self) -> str:
#         return (
#             f"<ModelVariant(id={self.id}, display_color={self.display_color!r}, "
#             f"price={self.price})>"
#         )
