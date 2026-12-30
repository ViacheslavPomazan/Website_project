# from flask_admin import AdminIndexView, expose
from flask_admin.contrib.sqla import ModelView
# from sqlalchemy import select
from app.extensions import admin

# from app.admin.view_test import CustomModelView
from app.admin.view_index import MyAdminIndexView
from app.admin.views import (
    ProductModelAdminView,
    ModelVariantStandaloneView,
)
from app.admin.view_type_and_sizes import ProductTypeAdminView, VariantSizeAdminView
from app.admin.view_feedback import FeedbackAdminView

from app.models import (
    FeedbackMessage,
    ProductCategory,
    ProductType, ModelVariant, ProductModel, VariantSize
)


# class ModelVariantStandaloneView(ModelView):
#     """Додаткове вікно для швидкого редагування варіантів/розмірів окремо."""

#     column_list = ["sku_variant", "model", "base_color", "color_name", "price"]
#     form_columns = ["model", "base_color", "color_name", "price", "cost_price"]

#     inline_models = (VariantSizeInlineForm(VariantSize),)


def register_admin(app, db) -> None:
    # Ініціалізуємо admin разом із кастомною головною сторінкою
    admin.init_app(app, index_view=MyAdminIndexView())

    # Реєструємо в'юшки (параметр name задає назву вкладки в меню)
    # admin.add_view(ModelView(ProductType, db.session, name="Типи товарів"))
    # admin.add_view(ModelView(ProductCategory, db.session))
    # admin.add_view(ModelView(FeedbackMessage, db.session))

    # admin.add_view(CustomModelView(ProductModel, db.session))

    admin.add_view(
        ProductTypeAdminView(ProductType, db.session, name="Типи товарів")
    )
    admin.add_view(
        ProductModelAdminView(ProductModel, db.session, name="Моделі одягу")
    )
    admin.add_view(
        ModelVariantStandaloneView(
            ModelVariant, db.session, name="Варіанти моделі(Кольори)")
    )
    admin.add_view(
        VariantSizeAdminView(VariantSize, db.session,
                             name="Склад(Залишки розмірів)")
    )
    admin.add_view(
        FeedbackAdminView(FeedbackMessage, db.session,
                          name="Повідомлення клієнтів")
    )
