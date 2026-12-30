import os
import re
import enum
from datetime import datetime
from typing import TYPE_CHECKING
from slugify import slugify

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text, CheckConstraint, func, event, select
from sqlalchemy.orm import Mapped, mapped_column, relationship

# from source.settings import Base, SUPABASE_BUCKET, SUPABASE_URL
from app.extensions import Base
from app.settings import Config
if TYPE_CHECKING:
    from app.models.models_type_color import ProductType
    from app.models.models_variant_size import ModelVariant


def format_brand_code(brand: str | None) -> str:
    if not brand:
        return "NOBR"
    cleaned = slugify(brand, separator="").upper()
    return cleaned[:4] if cleaned else "NOBR"


def format_model_code(raw_code: str | None) -> str:
    if not raw_code:
        return "MODEL"
    cleaned = slugify(raw_code, separator="").upper()
    return cleaned or "MODEL"


def build_sku_base(type_code: str | None, brand: str | None, model_code: str | None) -> str:
    t_code = re.sub(r"[^A-Z0-9]", "", (type_code or "").upper()) or "ITEM"
    b_code = format_brand_code(brand)
    m_code = format_model_code(model_code)
    return f"{t_code}-{b_code}-{m_code}"


def build_product_slug(
    type_name: str | None,
    gender_label: str | None,
    season_label: str | None,
    shell_material: str | None,
    filling_material: str | None,
    brand: str | None,
    model_code: str | None,
    max_length: int = 255,
) -> str:
    # Обов'язкові частини URL, які ніколи не обрізаємо
    if filling_material and season_label == "Зима":
        prefix_parts = [type_name, gender_label,
                        season_label, 'утеплювач']
    else:
        prefix_parts = [type_name, gender_label,
                        season_label, 'матеріал верху', shell_material]

    suffix_parts = [brand, model_code]

    prefix_slug = slugify(" ".join(p.strip()
                          for p in prefix_parts if p and p.strip()))
    suffix_slug = slugify(" ".join(p.strip()
                          for p in suffix_parts if p and p.strip()))
    filling_slug = (
        slugify(filling_material.strip())
        if filling_material and filling_material.strip()
        else ""
    )

    fixed_parts = [p for p in (prefix_slug, suffix_slug) if p]
    fixed_len = len("-".join(fixed_parts))

    if filling_material and season_label == "Зима":
        if filling_slug:
            # Вираховуємо вільне місце для утеплювача з урахуванням розділового дефіса
            available_len = max_length - fixed_len - (1 if fixed_parts else 0)
            if available_len > 5:
                if len(filling_slug) > available_len:
                    # Обрізаємо по дефісу, щоб не залишати обірваних слів
                    filling_slug = filling_slug[:available_len].rsplit(
                        "-", 1)[0]
                all_parts = [p for p in (
                    prefix_slug, filling_slug, suffix_slug) if p]
                return "-".join(all_parts)

    return "-".join(fixed_parts)[:max_length].rstrip("-") or "product"


# class CategoryEnum(str, enum.Enum):
#     OUTERWEAR = "outerwear"


class GenderEnum(enum.StrEnum):
    MEN = "MEN"
    WOMEN = "WOMEN"
    KIDS = "KIDS"
    UNISEX = "UNISEX"


class SeasonEnum(enum.StrEnum):
    WINTER = "WINTER"
    DEMI = "DEMI"
    EURO_WINTER = "EURO_WINTER"
    SUMMER = "SUMMER"


# CATEGORY_LABELS: dict[CategoryEnum, str] = {
#     CategoryEnum.OUTERWEAR: "Верхній одяг",
# }

GENDER_LABELS: dict[GenderEnum, str] = {
    GenderEnum.MEN: "Чоловічий",
    GenderEnum.WOMEN: "Жіночий",
    GenderEnum.KIDS: "Дитячий",
    GenderEnum.UNISEX: "Унісекс",
}

SEASON_LABELS: dict[SeasonEnum, str] = {
    SeasonEnum.WINTER: "Зима",
    SeasonEnum.DEMI: "Демісезон",
    SeasonEnum.EURO_WINTER: "Єврозима",
    SeasonEnum.SUMMER: "Літо"
}


class ProductModel(Base):
    __tablename__ = "models"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku_base: Mapped[str] = mapped_column(
        String(60), nullable=False, unique=True)
    model_code: Mapped[str] = mapped_column(String(50), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)

    # category: Mapped[CategoryEnum] = mapped_column(
    #     Enum(CategoryEnum, name="category_enum"),
    #     nullable=False,
    #     index=True,
    # )
    # product_category_id: Mapped[int] = mapped_column(
    #     ForeignKey("product_categories.id", ondelete="RESTRICT"),
    #     nullable=False,
    #     index=True,
    # )
    product_type_id: Mapped[int] = mapped_column(
        ForeignKey("product_types.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    brand: Mapped[str | None] = mapped_column(String(100), nullable=True)

    gender: Mapped[GenderEnum] = mapped_column(
        Enum(GenderEnum, name="gender_enum"),
        nullable=False,
        index=True,
    )
    season: Mapped[SeasonEnum] = mapped_column(
        Enum(SeasonEnum, name="season_enum"),
        nullable=False,
        index=True,
    )

    shell_material: Mapped[str] = mapped_column(String(200), nullable=False)
    filling_material: Mapped[str | None] = mapped_column(
        String(200), nullable=True)
    lining_material: Mapped[str | None] = mapped_column(
        String(200), nullable=True)

    image_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    short_description: Mapped[str | None] = mapped_column(
        String(65), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, index=True)
    is_new: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, index=True)

    shop_id: Mapped[int] = mapped_column(nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    product_type: Mapped["ProductType"] = relationship(back_populates="models")
    # product_category: Mapped["ProductCategory"] = relationship(
    #     back_populates="models")
    variants: Mapped[list["ModelVariant"]] = relationship(
        back_populates="model",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint(
            "char_length(trim(short_description)) < 60",
            name="check_short_description_max_length"
        ),
    )

    @property
    def gender_label(self) -> str:
        return GENDER_LABELS[self.gender]

    @property
    def season_label(self) -> str:
        return SEASON_LABELS[self.season]

    @property
    def image_url(self) -> str | None:
        if not self.image_path:
            return None
        if self.image_path.startswith(("http://", "https://")):
            return self.image_path
        return f"{Config.SUPABASE_URL}/storage/v1/object/public/{Config.SUPABASE_BUCKET}/{self.image_path}"

    @property
    def thumb_url(self) -> str | None:
        """Посилання на зменшене фото для каталогу (підставляє _thumb перед розширенням)."""
        if not self.image_path:
            return None
        base, ext = os.path.splitext(self.image_path)
        thumb_path = f"{base}_thumb{ext}"
        return f"{Config.SUPABASE_URL}/storage/v1/object/public/{Config.SUPABASE_BUCKET}/{thumb_path}"

    @property
    def colors_display(self) -> str:
        """Усі унікальні кольори варіантів моделі через кому."""
        if not self.variants:
            return "уточнюється"
        # dict.fromkeys зберігає порядок і прибирає дублікати
        unique_colors = dict.fromkeys(
            v.display_color for v in self.variants if v.display_color
        )
        return ", ".join(unique_colors) if unique_colors else "уточнюється"

    @property
    def price_display(self) -> str:
        """Ціна або діапазон 'min - max грн' за всіма варіантами."""
        if not self.variants:
            return "за запитом"
        prices = [v.price for v in self.variants if v.price is not None]
        if not prices:
            return "за запитом"
        min_p, max_p = min(prices), max(prices)
        if min_p == max_p:
            return f"{min_p:.0f} грн"
        return f"{min_p:.0f} - {max_p:.0f} грн"

    def __repr__(self) -> str:
        return f"<ProductModel(id={self.id}, sku_base={self.sku_base!r}, {self.brand}, model_code={self.model_code!r}, gender={self.gender_label})>"


# def generate_sku_base(_mapper, connection, target: ProductModel) -> None:
#     if target.sku_base:
#         return

#     type_code = target.product_type.code if target.product_type else None
#     if not type_code and target.product_type_id:
#         # Локальний імпорт розриває циклічну залежність при запуску
#         from app.models.models_type_color import ProductType
#         type_code = connection.execute(
#             select(ProductType.code).where(
#                 ProductType.id == target.product_type_id)
#         ).scalar()

#     target.sku_base = build_sku_base(
#         type_code, target.brand, target.model_code)


def populate_product_identifiers(_mapper, connection, target: ProductModel) -> None:
    # 1. Отримуємо дані про тип виробу одним запитом (якщо ще не підвантажено)
    type_code = target.product_type.code if target.product_type else None
    type_name = target.product_type.name if target.product_type else None

    if (not type_code or not type_name) and target.product_type_id:
        from app.models.models_type_color import ProductType  # pylint: disable=import-outside-toplevel
        row = connection.execute(
            select(ProductType.code, ProductType.name).where(
                ProductType.id == target.product_type_id
            )
        ).first()
        if row:
            type_code, type_name = row.code, row.name

    # 2. Генеруємо sku_base, якщо не задано
    if not target.sku_base:
        target.sku_base = build_sku_base(
            type_code, target.brand, target.model_code)

    # 3. Генеруємо slug, якщо не задано
    if not target.slug:
        # Переводимо Enum у зрозумілі українські слова з ваших словників
        gender_text = GENDER_LABELS.get(
            target.gender) if target.gender else None
        season_text = SEASON_LABELS.get(
            target.season) if target.season else None

        target.slug = build_product_slug(
            type_name=type_name,
            gender_label=gender_text,
            season_label=season_text,
            shell_material=target.shell_material,
            filling_material=target.filling_material,
            brand=target.brand,
            model_code=target.model_code,
        )


# event.listen(ProductModel, "before_insert", generate_sku_base)
event.listen(ProductModel, "before_insert", populate_product_identifiers)
