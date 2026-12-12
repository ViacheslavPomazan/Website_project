# Фабрика додатку create_app()
from flask import Flask, g

from app.extensions import db  # admin, db, migrate
from app.settings import Config


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 1. Ініціалізація розширень
    db.init_app(app)
    # migrate.init_app(app, db)
    # admin.init_app(app)

    # 2. Імпорт моделей для реєстрації метаданих у SQLAlchemy / Alembic
    from app import models  # noqa: F401  pylint: disable=import-outside-toplevel,unused-import

    # 3. Реєстрація адмін-панелі (Flask-Admin)
    # from app.admin import register_admin_views  # pylint: disable=import-outside-toplevel
    # register_admin_views(admin, db)

    # 4. Реєстрація маршрутів (Blueprints)
    # from app.routes.main import main_bp  # pylint: disable=import-outside-toplevel
    # app.register_blueprint(main_bp)
    from app.routes import register_blueprints  # pylint: disable=import-outside-toplevel
    register_blueprints(app)

    # 5. Закриття з'єднання зі старою SQLite після кожного HTTP-запиту
    @app.teardown_appcontext
    def close_sqlite_db(_exception=None):
        link_db = g.pop("link_db", None)
        if link_db is not None:
            link_db.close()

    # 6. Обробник 404
    @app.errorhandler(404)
    def page_not_found(_error):
        return "Сторінка не знайдена", 404

    return app
