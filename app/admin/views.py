#
from flask import flash
# from sqlalchemy import func, inspect, select
# from flask_admin import AdminIndexView, expose
# from flask_admin.contrib.sqla import ModelView
from flask_admin.model.form import InlineFormAdmin
# from flask_admin.form import FileUploadField
from wtforms import FileField, StringField
from wtforms.validators import Optional
from markupsafe import Markup
from sqlalchemy import select
# from sqlalchemy.orm import Session

from app.extensions import db
from app.admin.auth_admin import ProtectedModelView

from app.models import (
    GENDER_LABELS,
    SEASON_LABELS,
    ProductModel, ModelVariant, VariantSize, BaseColor,
)
# from app.models.models_type_color import BaseColor, ProductType
from app.models.models_variant_size import StockNotEmptyError

from app.services.image_service import delete_model_images, upload_model_images


# --- 2. Вкладені форми для Варіантів та Розмірів ---


class VariantSizeInlineForm(InlineFormAdmin):
    """Форма для додавання розмірів всередині варіанта кольору."""

    form_columns = ["id", "size_label"]
    form_label = "Розмір"
    column_labels = {"size_label": "Розмір (S, M, 46...)"}


class ModelVariantInlineForm(InlineFormAdmin):
    """Форма для додавання кольорів, цін та списку розмірів."""

    form_columns = [
        "id",
        "base_color",
        "color_name",
        "price",
        "cost_price",
        "sizes_input",
    ]
    form_label = "Варіант кольору"
    column_labels = {
        "base_color": "Базовий колір",
        "color_name": "Відтінок (необов'язково)",
        "price": "Ціна продажу",
        "cost_price": "Собівартість",
    }

    # Віртуальне поле для швидкого введення розмірів через кому
    form_extra_fields = {
        "sizes_input": StringField(
            "Розміри (через кому, напр.: S, M, L)",
            validators=[Optional()],
        )
    }

    form_args = {
        "base_color": {
            "query_factory": lambda: db.session.scalars(
                select(BaseColor).order_by(BaseColor.sort_order)
            ).all()
        }
    }


# Окрема Форма для додавання кольорів та цін "Варіанти (Кольори)" з вкладкою для додавання розміру
class ModelVariantStandaloneView(ProtectedModelView):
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

    def handle_view_exception(self, exc):
        if isinstance(exc, StockNotEmptyError):
            flash(str(exc), "error")
            return True
        return super().handle_view_exception(exc)


# --- 3. Головна форма створення/редагування Моделі Одягу ---


class ProductModelAdminView(ProtectedModelView):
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
        "short_description",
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
        "short_description": "Короткий опис",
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
        "short_description",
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
    inline_models = (ModelVariantInlineForm(ModelVariant),)

    # NEW
    def handle_view_exception(self, exc):
        if isinstance(exc, StockNotEmptyError):
            flash(str(exc), "error")
            return True
        return super().handle_view_exception(exc)

    def on_form_prefill(self, form, id):  # pylint: disable=redefined-builtin
        """Підтягуємо збережені розміри у текстове поле при відкритті форми редагування."""
        super().on_form_prefill(form, id)

        variants_field = getattr(form, "variants", None)
        if not variants_field:
            return

        for subform_entry in variants_field.entries:
            subform = subform_entry.form
            variant_obj: ModelVariant | None = getattr(
                subform_entry, "object_data", None
            )
            sizes_field = getattr(subform, "sizes_input", None)

            if variant_obj and variant_obj.sizes and sizes_field:
                # Колекція variant_obj.sizes вже відсортована за size_order у моделі
                sizes_field.data = ", ".join(
                    s.size_label for s in variant_obj.sizes)

    def _sync_variant_sizes(self, variant: ModelVariant, raw_sizes: str) -> None:
        """Синхронізує розміри варіанта: додає нові, захищає розміри із залишком > 0 від видалення."""
        desired_labels: list[str] = []
        seen: set[str] = set()
        for part in (raw_sizes or "").split(","):
            clean = part.strip().upper()
            if clean and clean not in seen:
                seen.add(clean)
                desired_labels.append(clean)

        existing_map = {s.size_label.upper(): s for s in variant.sizes}
        protected_labels: list[str] = []

        # 1. Видаляємо лише ті прибрані розміри, у яких залишок дорівнює 0
        for label_key, size_obj in list(existing_map.items()):
            if label_key not in seen:
                if size_obj.stock_qty > 0:
                    protected_labels.append(
                        f"{size_obj.size_label} (залишок: {size_obj.stock_qty} шт.)"
                    )
                else:
                    variant.sizes.remove(size_obj)

        if protected_labels:
            color_info = variant.display_color or variant.sku_variant
            flash(
                f"Захист від видалення ({color_info}): розміри"
                f" {', '.join(protected_labels)} не видалено, оскільки вони є на"
                " складі. Спочатку обнуліть залишок.",
                "warning",
            )

        # 2. Додаємо нові розміри
        for label in desired_labels:
            if label not in existing_map:
                variant.sizes.append(VariantSize(size_label=label))

    # Для завантаження фото і синхронізації розмірів
    # def on_model_change(self, form, model: ProductModel, is_created: bool):
    #     """Перехоплюємо збереження, щоб згенерувати sku_base і завантажити фото в Supabase."""
    #     # Скидаємо в сесію, щоб спрацював before_insert і заповнився model.sku_base
    #     db.session.flush()

    #     upload_field = getattr(form, "image_upload", None)
    #     file_data = upload_field.data if upload_field else None
    #     # Перевіряємо, чи вибрано новий файл (FileStorage має непорожній filename)
    #     if file_data and getattr(file_data, "filename", ""):
    #         try:
    #             # Якщо це заміна старого фото при редагуванні — видаляємо старе
    #             if not is_created and model.image_path:
    #                 delete_model_images(model.image_path)

    #             # Завантажуємо нове фото та отримуємо шлях models/{sku_base}.webp
    #             new_path = upload_model_images(
    #                 file_data.stream, model.sku_base)
    #             model.image_path = new_path
    #         except ValueError as exc:
    #             flash(f"Помилка обробки фото: {exc}", "error")
    #             raise

        # # 2. Синхронізація розмірів для кожного варіанта кольору
        # variants_field = getattr(form, "variants", None)
        # if variants_field:
        #     for subform_entry in variants_field.entries:
        #         subform = subform_entry.form
        #         # Ігноруємо підформи, які адміністратор позначив на видалення (через хрестик/чекбокс)
        #         if getattr(subform, "_destroy", None) and subform._destroy.data:
        #             continue

        #         variant_obj: ModelVariant | None = getattr(
        #             subform_entry, "object_data", None
        #         )
        #         sizes_field = getattr(subform, "sizes_input", None)

        #         if variant_obj is not None and sizes_field is not None:
        #             self._sync_variant_sizes(
        #                 variant_obj, sizes_field.data or "")

        # ---------------------------Варіант 2------------------------
         # 2. Синхронізація розмірів (працює і при Create, і при Edit)
        # variants_field = getattr(form, "variants", None)
        # if variants_field:
        #     active_entries = [
        #         entry
        #         for entry in variants_field.entries
        #         if not (
        #             getattr(entry.form, "_destroy", None)
        #             and entry.form._destroy.data
        #         )
        #     ]

        #     for idx, subform_entry in enumerate(active_entries):
        #         subform = subform_entry.form
        #         sizes_field = getattr(subform, "sizes_input", None)
        #         if sizes_field is None:
        #             continue

        #         # При Edit є object_data; при Create беремо відповідний об'єкт із model.variants
        #         variant_obj: ModelVariant | None = getattr(
        #             subform_entry, "object_data", None
        #         )
        #         if variant_obj is None and idx < len(model.variants):
        #             variant_obj = model.variants[idx]

        #         if variant_obj is not None:
        #             self._sync_variant_sizes(
        #                 variant_obj, sizes_field.data or "")

    # -----------------------Варіант 3-----------------------------

    def on_model_change(self, form, model: ProductModel, is_created: bool):
        """Захищаємо варіанти із залишками, синхронізуємо розміри та зберігаємо фото."""
        # # 1. Перевіряємо через історію SQLAlchemy, які варіанти щойно прибрали з model.variants
        # if not is_created:
        #     state = inspect(model)
        #     deleted_variants = list(state.attrs.variants.history.deleted or ())
        #     for deleted_variant in deleted_variants:
        #         non_empty_sizes = [
        #             f"{s.size_label} ({s.stock_qty} шт.)"
        #             for s in deleted_variant.sizes
        #             if s.stock_qty > 0
        #         ]
        #         if non_empty_sizes:
        #             if deleted_variant not in model.variants:
        #                 model.variants.append(deleted_variant)
        #             # Скасовуємо заплановане видалення об'єкта із сесії SQLAlchemy
        #             if deleted_variant in db.session.deleted:
        #                 db.session.add(deleted_variant)
        #             color_info = (
        #                 deleted_variant.display_color
        #                 or deleted_variant.sku_variant
        #             )
        #             flash(
        #                 f"Варіант «{color_info}» не видалено: на складі є залишки"
        #                 f" ({', '.join(non_empty_sizes)}). Спочатку обнуліть їх.",
        #                 "warning",
        #             )

        # 2. Синхронізація розмірів для активних підформ
        variants_field = getattr(form, "variants", None)
        if variants_field:
            matched_variant_ids: set[int] = set()

            for subform_entry in variants_field.entries:
                subform = subform_entry.form
                destroy_field = getattr(subform, "_destroy", None)
                if destroy_field and destroy_field.data:
                    continue

                sizes_field = getattr(subform, "sizes_input", None)
                if sizes_field is None:
                    continue

                variant_obj: ModelVariant | None = getattr(
                    subform_entry, "object_data", None
                )
                if variant_obj is not None and variant_obj not in model.variants:
                    continue

                if variant_obj is None:
                    base_color_field = getattr(subform, "base_color", None)
                    color_name_field = getattr(subform, "color_name", None)
                    form_color = (
                        base_color_field.data if base_color_field else None
                    )
                    form_color_id = getattr(form_color, "id", None)
                    form_shade = (
                        color_name_field.data.strip()
                        if color_name_field and color_name_field.data
                        else None
                    )

                    for candidate in model.variants:
                        if id(candidate) in matched_variant_ids:
                            continue
                        cand_color_id = (
                            candidate.base_color.id
                            if candidate.base_color is not None
                            else candidate.base_color_id
                        )
                        cand_shade = (
                            candidate.color_name.strip()
                            if candidate.color_name
                            else None
                        )
                        if (
                            cand_color_id == form_color_id
                            and cand_shade == form_shade
                        ):
                            variant_obj = candidate
                            break

                if variant_obj is not None:
                    matched_variant_ids.add(id(variant_obj))
                    self._sync_variant_sizes(
                        variant_obj, sizes_field.data or ""
                    )

        # 3. Скидаємо в сесію, щоб згенерувалися sku_base та sku_variant
        db.session.flush()

        # 4. Обробка завантаження фото
        upload_field = getattr(form, "image_upload", None)
        file_data = upload_field.data if upload_field else None

        if file_data and getattr(file_data, "filename", ""):
            try:
                if not is_created and model.image_path:
                    delete_model_images(model.image_path)

                new_path = upload_model_images(
                    file_data.stream, model.sku_base
                )
                model.image_path = new_path
            except ValueError as exc:
                flash(f"Помилка обробки фото: {exc}", "error")
                raise

# -----------------------------------------------------------------------------

    def on_model_delete(self, model: ProductModel):
        """Видаляємо фото з Supabase Storage при видаленні моделі з БД."""
        print("Start photo deleting")
        if model.image_path:
            try:
                delete_model_images(model.image_path)
            except Exception as exc:  # pylint: disable=broad-except
                flash(
                    f"Модель видалено, але не вдалося видалити фото: {exc}", "warning")
