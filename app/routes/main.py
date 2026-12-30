# основні сторінки та дії
import sqlite3
from typing import TYPE_CHECKING
from flask import (
    Blueprint,
    current_app,
    flash,
    make_response,
    redirect,
    render_template,
    request,
    url_for,
)
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.forms import ContactForm
from app.models import FeedbackMessage, ProductModel, ModelVariant


if TYPE_CHECKING:
    from app.routes.legacy_images import FDataBase, get_db

main_bp = Blueprint("main", __name__)

DEFAULT_MENU = [
    {"name": "Жіночий", "url": "women"},
    {"name": "Чоловічий", "url": "men"},
    {"name": "Про нас", "url": "about"},
    {"name": "Зворотній зв'язок", "url": "contact"},
]


def _get_menu() -> list[dict[str, str]]:
    return current_app.config.get("MENU", DEFAULT_MENU)


class SupabaseDB:

    def get_products_attr(self):
        # stmt = """SELECT brand, model_code FROM models WHERE id = 15"""
        with current_app.app_context():
            try:
                # res = db.session.execute(text(stmt))
                res = db.session.execute(select(ProductModel.brand, ProductModel.model_code).where(
                    ProductModel.product_type_id == 2))
                return res
            except SQLAlchemyError as e:
                print(e)


@main_bp.route("/test_sb")
def test_sb():
    print(url_for("main.test_sb"))
    dbase = SupabaseDB()
    res = dbase.get_products_attr()
    if res:
        print("res=", list(res)[0][0])
    return render_template("base.html")


@main_bp.route("/")
def index():
    menu = _get_menu()
    gender_param = request.args.get("gender", "WOMEN").upper()
    selected_gender = gender_param if gender_param in {
        "WOMEN", "MEN"} else "WOMEN"

    products = []
    try:
        stmt = (
            select(ProductModel)
            .options(
                selectinload(ProductModel.variants).selectinload(
                    ModelVariant.base_color)
            )
            .where(
                ProductModel.is_active.is_(True),
                ProductModel.gender == selected_gender,
            )
            .order_by(ProductModel.is_new.desc(), ProductModel.id.desc())
        )
        products = db.session.scalars(stmt).all()
    except SQLAlchemyError as exc:
        current_app.logger.error(
            "Помилка завантаження вітрини з Supabase: %s", exc)
        flash("Не вдалося завантажити товари. Спробуйте пізніше.", "error")

    return render_template(
        "index.html",
        menu=menu,
        products=products,
        selected_gender=selected_gender,
    )


@main_bp.route("/about")
def about():
    menu = _get_menu()
    print(url_for("main.about"))
    print(current_app.config.get("SECRET_KEY"))
    return render_template("about.html", menu=menu)


@main_bp.route("/profile/<username>")
def profile(username: str):
    print(url_for("main.profile", username=username))
    return f"User: {username}"


@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    menu = _get_menu()
    form = ContactForm()
    if form.validate_on_submit():
        new_message = FeedbackMessage(
            username=form.data["username"],
            email=form.data["email"],
            message=form.data["message"],
        )
        try:
            db.session.add(new_message)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash("Не вдалося зберегти повідомлення. Спробуйте ще раз.", "error")
            return render_template("contact.html", menu=menu, form=form)

        flash("Повідомлення надіслано!")
        return redirect(url_for("main.contact"))

    return render_template("contact.html", menu=menu, form=form)


@main_bp.route("/login")
def login():
    log = request.cookies.get("logged", "")
    res = make_response(f"<h1>Форма авторизації</h1><p>logged: {log}</p>")
    res.set_cookie("logged", "yes")
    return res


@main_bp.route("/logout")
def logout():
    res = make_response("<h4>Ви більше не авторизований</h4>")
    res.set_cookie("logged", "", max_age=0)
    return res


@main_bp.route("/feedback")
def get_feedback():
    menu = _get_menu()
    message_list = []
    try:
        message_list = db.session.scalars(select(FeedbackMessage)).all()
    except SQLAlchemyError:
        flash("Не вдалося отримати дані. Спробуйте ще раз.", "error")
    return render_template("feedback.html", menu=menu, list=message_list)


@main_bp.route("/admin_lite", methods=["GET", "POST"])
def admin_legacy():
    menu = _get_menu()
    if request.method == "POST":
        name = request.form.get("name")
        model = request.form.get("model")
        color = request.form.get("color")
        price = request.form.get("price")
        arrival_date = request.form.get("arrival_date")
        file = request.files.get("image")

        if not (name and model and file):
            flash("Будь ласка, заповніть необхідні поля форми!")
            return render_template("admin.html", menu=menu)

        if file.filename:
            filename = file.filename.lower()
            if not filename.endswith((".jpg", ".jpeg", ".png")):
                flash("Недопустимий формат файлу! Дозволено лише .jpg, .jpeg, .png")
                return render_template("admin.html", menu=menu)

        try:
            image_bytes = file.read()
            from app.routes.legacy_images import get_db, FDataBase  # pylint: disable=import-outside-toplevel

            db_lite = get_db()
            dbase = FDataBase(db_lite)

            if dbase.add_product(name, model, color, price, arrival_date, image_bytes):
                flash("Товар успішно додано до бази даних!")
                return redirect(url_for("legacy_images.index"))

            flash("Помилка при збереженні в базу даних.")
        except OSError as e:
            flash(f"Помилка зчитування файлу картинки: {e}")
        except sqlite3.Error as e:
            flash(f"Помилка бази даних при додаванні товару: {e}")

    return render_template("admin.html", menu=menu)
