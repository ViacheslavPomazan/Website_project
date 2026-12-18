from flask_admin.contrib.sqla import ModelView


class CustomModelView(ModelView):
    can_create = True
    can_edit = True
    can_delete = True
    can_export = True
    page_size = 20  # Кількість записів на сторінку
    column_display_pk = True  # Відображати первинний ключ у списку
    column_labels = {
        "product_type": "Тип продукту",
    }

    column_list = ["product_type.product_category.name", "sku_base", "model_code", "product_type_id", "product_type.name",
                   "brand", "gender_label", "season_label", "shell_material"]

    # Приховати поле product_type_id у списку
    column_exclude_list = ["sku_base", "slug"]

    # Приховуємо автогенеровані поля з форм створення (Create) та редагування (Edit)
    form_excluded_columns = ["sku_base", "slug", "created_at", "updated_at"]

    form_choices = {
        "gender": [
            ("MEN", "Чоловічий"),
            ("WOMEN", "Жіночий"),
            ("KIDS", "Дитячий"),
            ("UNISEX", "Унісекс"),
        ],
        "season": [
            ("WINTER", "Зима"),
            ("DEMI", "Демісезон"),
            ("EURO_WINTER", "Єврозима"),
            ("SUMMER", "Літо"),
        ],
    }

    # Дозволити сортування за цими полями
    column_sortable_list = ["model_code"]
