#
from flask import flash
# from flask_admin import AdminIndexView, expose
from flask_admin.contrib.sqla import ModelView
from flask_admin.model.form import InlineFormAdmin
# from flask_admin.form import FileUploadField
from wtforms import FileField
from wtforms.validators import Optional
from markupsafe import Markup
from sqlalchemy import func, select

from app.extensions import db
from app.models import (
    GENDER_LABELS,
    SEASON_LABELS,
    ProductModel, ModelVariant, VariantSize, BaseColor
)
# from app.models.models_type_color import BaseColor, ProductType
# from app.models.models_variant_size import ModelVariant, VariantSize
from app.services.image_service import delete_model_images, upload_model_images


# --- 1. Довідники (Кольори та Типи товарів) ---


# class BaseColorAdminView(ModelView):
#     column_list = ["id", "name", "code", "slug", "hex_code"]
#     column_labels = {
#         "name": "Назва кольору",
#         "code": "Код (BLK, WHT...)",
#         "hex_code": "HEX-код",
#     }
#     # Залишаємо у формі лише потрібні поля (slug генерується автоматично)
#     form_columns = ["name", "code", "hex_code"]


class ProductTypeAdminView(ModelView):
    column_list = ["id", "name", "code", "slug", "product_category"]
    column_labels = {
        "name": "Тип виробу",
        "code": "Код типу (JKT, COAT...)",
        "product_category": "Категорія",
    }
    form_columns = ["product_category", "name", "code"]


# --- 2. Вкладені форми для Варіантів та Розмірів ---


class VariantSizeInlineForm(InlineFormAdmin):
    """Форма для додавання розмірів всередині варіанта кольору."""

    form_columns = ["id", "size_label"]
    form_label = "Розмір"
    column_labels = {"size_label": "Розмір (S, M, 46...)"}


# class ModelVariantInlineForm(InlineFormAdmin):
#     """Форма для додавання кольорів та цін всередині моделі одягу."""

#     form_columns = ["id", "base_color", "color_name", "price", "cost_price"]
#     form_label = "Варіант кольору"
#     column_labels = {
#         "base_color": "Базовий колір",
#         "color_name": "Відтінок (необов'язково)",
#         "price": "Ціна продажу",
#         "cost_price": "Собівартість",
#     }

#     # Сортуємо випадаючий список кольорів за полем sort_order
#     form_args = {
#         "base_color": {
#             "query_factory": lambda: db.session.scalars(
#                 select(BaseColor).order_by(BaseColor.sort_order)
#             ).all()
#         }
#     }
    # Вкладення 2-го рівня: розміри всередині кожного кольору
    # inline_models = (VariantSizeInlineForm(VariantSize),)

# Форма для додавання кольорів та цін "Варіанти (Кольори)" з вкладкою для додавання розміру
class ModelVariantStandaloneView(ModelView):
    column_list = ["sku_variant", "model", "base_color", "color_name", "price"]
    form_columns = ["model", "base_color", "color_name", "price", "cost_price"]

    form_arg = {
        "base_color": {
            "query_factory": lambda: db.session.scalars(
                select(BaseColor).order_by(BaseColor.sort_order)
            ).all()
        }
    }
    # Вкладення 1-го рівня: розміри всередині кожного кольору
    inline_models = (VariantSizeInlineForm(VariantSize),)


# --- 3. Головна форма створення/редагування Моделі Одягу ---


class ProductModelAdminView(ModelView):
    page_size = 20
    column_display_pk = True

    # Відображення у таблиці списку товарів
    column_list = [
        "id",
        "thumb_preview",
        "sku_base",
        "model_code",
        "product_type.name",
        "brand",
        "gender_label",
        "season_label",
        "is_active",
        "is_new",
    ]
    column_labels = {
        "thumb_preview": "Фото",
        "sku_base": "Артикул (SKU)",
        "model_code": "Код моделі",
        "product_type.name": "Тип виробу",
        "product_type": "Тип виробу",
        "brand": "Бренд",
        "gender_label": "Стать",
        "season_label": "Сезон",
        "shell_material": "Матеріал верху",
        "filling_material": "Утеплювач",
        "lining_material": "Підкладка",
        "is_active": "Активний",
        "is_new": "Новинка",
        "image_upload": "Фото моделі (WebP у Supabase)",
    }

    # Форматуємо мініатюру фото у списку
    def _thumb_formatter(self, _context, model: ProductModel, _name):
        if not model.thumb_url:
            return "—"
        return Markup(
            f'<img src="{model.thumb_url}"'
            ' style="height:55px;border-radius:4px;object-fit:cover;">'
        )

    column_formatters = {"thumb_preview": _thumb_formatter}

    # Поля, які заповнює адміністратор у формі
    form_columns = [
        "product_type",
        "model_code",
        "brand",
        "gender",
        "season",
        "shell_material",
        "filling_material",
        "lining_material",
        "is_active",
        "is_new",
        "image_upload",
    ]

    # Українські підписи у випадаючих списках Enum
    form_choices = {
        "gender": [(e.value, label) for e, label in GENDER_LABELS.items()],
        "season": [(e.value, label) for e, label in SEASON_LABELS.items()],
    }

    # Додаткове поле форми для завантаження файлу (не зберігається напряму в БД)
    form_extra_fields = {
        "image_upload": FileField(
            "Фото моделі",
            validators=[Optional()],
        )
    }

    # Підключаємо вкладені форми варіантів кольору та розмірів
    # inline_models = (ModelVariantInlineForm(ModelVariant),)

    def on_model_change(self, form, model: ProductModel, is_created: bool):
        """Перехоплюємо збереження, щоб згенерувати sku_base і завантажити фото в Supabase."""
        # Скидаємо в сесію, щоб спрацював before_insert і заповнився model.sku_base
        db.session.flush()

        upload_field = getattr(form, "image_upload", None)
        file_data = upload_field.data if upload_field else None
        # Перевіряємо, чи вибрано новий файл (FileStorage має непорожній filename)
        if file_data and getattr(file_data, "filename", ""):
            try:
                # Якщо це заміна старого фото при редагуванні — видаляємо старе
                if not is_created and model.image_path:
                    delete_model_images(model.image_path)

                # Завантажуємо нове фото та отримуємо шлях models/{sku_base}.webp
                new_path = upload_model_images(
                    file_data.stream, model.sku_base)
                model.image_path = new_path
            except ValueError as exc:
                flash(f"Помилка обробки фото: {exc}", "error")
                raise

    def on_model_delete(self, model: ProductModel):
        """Видаляємо фото з Supabase Storage при видаленні моделі з БД."""
        if model.image_path:
            try:
                delete_model_images(model.image_path)
            except Exception as exc:  # pylint: disable=broad-except
                flash(
                    f"Модель видалено, але не вдалося видалити фото: {exc}", "warning")
