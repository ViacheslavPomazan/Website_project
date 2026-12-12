from flask import Flask


def register_blueprints(app: Flask) -> None:
    """Реєструє всі Blueprint-модулі додатка."""
    from app.routes.legacy_images import legacy_images_bp  # pylint: disable=import-outside-toplevel
    from app.routes.main import main_bp  # pylint: disable=import-outside-toplevel

    app.register_blueprint(main_bp)
    app.register_blueprint(legacy_images_bp)
