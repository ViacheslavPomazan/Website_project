# from flask_admin.contrib.sqla import ModelView
from app.admin.auth_admin import ProtectedModelView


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

class ProductTypeAdminView(ProtectedModelView):
    column_list = ["id", "name", "code", "slug", "product_category"]
    column_labels = {
        "name": "Тип виробу",
        "code": "Код типу (JKT, COAT...)",
        "product_category": "Категорія",
    }
    form_columns = ["product_category", "name", "code"]


# Окрема вкладка
class VariantSizeAdminView(ProtectedModelView):
    """Окрема вкладка для швидкого обліку залишків на складі (stock_qty)."""

    can_create = False  # Розміри створюються через картку моделі
    can_delete = False  # Захист від випадкового видалення SKU зі складу
    page_size = 50

    column_list = [
        "sku",
        "variant.model.model_code",
        "variant.model.brand",
        "variant.display_color",
        "size_label",
        "stock_qty",
        "in_stock",
    ]
    column_labels = {
        "sku": "Артикул (SKU)",
        "variant.model.model_code": "Код моделі",
        "variant.model.brand": "Бренд",
        "variant.display_color": "Колір",
        "size_label": "Розмір",
        "stock_qty": "Залишок (шт.)",
        "in_stock": "В наявності",
    }

    # Дозволяє редагувати кількість прямо у списку таблиці
    column_editable_list = ["stock_qty"]

    # Пошук за артикулом, кодом моделі або розміром
    column_searchable_list = ["sku", "size_label", "variant.model.model_code"]

    # Фільтри праворуч (по наявності та розміру)
    column_filters = ["stock_qty", "size_label"]

    # Забороняємо змінювати технічні поля при відкритті форми редагування
    form_columns = ["stock_qty"]
    column_default_sort = ("sku", False)
