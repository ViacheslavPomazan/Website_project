#
import io
import sqlite3
from flask import Blueprint, abort, current_app, g, render_template, send_file

legacy_images_bp = Blueprint("legacy_images", __name__)

DEFAULT_MENU = [
    {"name": "Жіночий", "url": "women"},
    {"name": "Чоловічий", "url": "men"},
    {"name": "Про нас", "url": "about"},
    {"name": "Зворотній зв'язок", "url": "contact"},
]


def connect_db() -> sqlite3.Connection:
    conn = sqlite3.connect(current_app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    print("conn:", conn)
    return conn


def get_db() -> sqlite3.Connection:
    if not hasattr(g, "link_db"):
        g.link_db = connect_db()
    return g.link_db


class FDataBase:
    def __init__(self, db_conn: sqlite3.Connection):
        self._db = db_conn
        self._cur = db_conn.cursor()

    def get_product_atributes(self):
        try:
            self._cur.execute(
                "SELECT image_id, name, model, color, price FROM product_images ORDER BY image_id DESC"
            )
            prod_attrs = self._cur.fetchall()
            if prod_attrs:
                return prod_attrs
        except sqlite3.Error as e:
            print(f"Помилка читання з БД: {e}")
        return []

    def get_image_by_id(self, image_id: int):
        try:
            self._cur.execute(
                "SELECT image FROM product_images WHERE image_id = ?",
                (image_id,),
            )
            row = self._cur.fetchone()
            if row:
                return row["image"]
        except sqlite3.Error as e:
            print(f"Помилка читання зображення з БД: {e}")
        return None

    def add_product(self, name, model, color, price, arrival_date, image_bytes) -> bool:
        try:
            sql = """INSERT INTO product_images
                        (name, model, color, price, arrival_date, image)
                        VALUES (?, ?, ?, ?, ?, ?)"""
            self._cur.execute(
                sql, (name, model, color, price, arrival_date, image_bytes)
            )
            self._db.commit()
            return True
        except sqlite3.Error as e:
            print(f"Помилка додавання товару в БД: {e}")
            return False


@legacy_images_bp.route("/lite_index")
def lite_index():
    menu = current_app.config.get("MENU", DEFAULT_MENU)
    db_lite = get_db()
    dbase = FDataBase(db_lite)
    products = dbase.get_product_atributes()
    return render_template("lite_index.html", menu=menu, products=products)


@legacy_images_bp.route("/image/<int:image_id>")
def get_image(image_id: int):
    db_lite = get_db()
    dbase = FDataBase(db_lite)
    image_bytes = dbase.get_image_by_id(image_id)

    if image_bytes is None:
        abort(404)

    return send_file(io.BytesIO(image_bytes), mimetype="image/jpeg")
