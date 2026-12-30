#
from app.admin.auth_admin import ProtectedModelView


class FeedbackAdminView(ProtectedModelView):
    can_create = True
    can_edit = True
    can_delete = True
    can_export = True
    page_size = 20  # Кількість записів на сторінку
    column_display_pk = True  # Відображати первинний ключ у списку
