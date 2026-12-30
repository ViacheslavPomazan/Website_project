#
import secrets
from flask import Response, current_app, request
from flask_admin.contrib.sqla import ModelView


class BasicAuthAdminMixin:
    """Спільна перевірка HTTP Basic Auth для головної сторінки та всіх моделей адмінки."""

    def is_accessible(self) -> bool:
        expected_user = current_app.config.get("ADMIN_USERNAME") or ""
        expected_pass = current_app.config.get("ADMIN_PASSWORD") or ""
        if not expected_user or not expected_pass:
            return False

        auth = request.authorization
        if not auth or auth.type != "basic":
            return False

        user_ok = secrets.compare_digest(auth.username or "", expected_user)
        pass_ok = secrets.compare_digest(auth.password or "", expected_pass)
        return user_ok and pass_ok

    def inaccessible_callback(self, name, **kwargs):
        return Response(
            "Потрібна авторизація",
            401,
            {"WWW-Authenticate": 'Basic realm="POLARIS Admin"'},
        )


class ProtectedModelView(BasicAuthAdminMixin, ModelView):
    pass
