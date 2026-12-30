from sqlalchemy import select, func
from flask_admin import AdminIndexView, expose
from app.extensions import db

from app.admin.auth_admin import BasicAuthAdminMixin
from app.models import ProductModel

# Створюємо власний клас для головної сторінки адмінки


class MyAdminIndexView(BasicAuthAdminMixin, AdminIndexView):

    @expose('/')
    def index(self):
        # Тут можна зробити запити до БД і передати їх у шаблон
        # total_types = ProductType.query.count()
        # total_models = db.session.execute(
        #     select(db.func.count(ProductModel.id))).scalar()
        total_models = db.session.execute(
            select(func.count()).select_from(ProductModel)).scalar_one()
        print(f"Total products: {total_models}")
        return self.render('admin/index.html', total_models=total_models)
