import os
import sqlite3
from functools import wraps

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
app.config["DATABASE"] = os.environ.get("SHOP_DB", os.path.join(BASE_DIR, "shop.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    is_admin INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    price INTEGER NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    total INTEGER NOT NULL,
    address TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    name TEXT NOT NULL,
    price INTEGER NOT NULL,
    quantity INTEGER NOT NULL
);
"""

SAMPLE_PRODUCTS = [
    ("무선 이어폰", "노이즈 캔슬링 지원 블루투스 이어폰", 89000, 30),
    ("기계식 키보드", "갈축 스위치, RGB 백라이트", 129000, 15),
    ("게이밍 마우스", "16000 DPI 경량 마우스", 49000, 50),
    ("USB-C 충전기", "65W 고속 충전 GaN 충전기", 35000, 100),
    ("노트북 거치대", "알루미늄 각도 조절 거치대", 27000, 40),
    ("텀블러", "500ml 스테인리스 보온 텀블러", 19000, 0),
]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    if db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO products (name, description, price, stock) VALUES (?, ?, ?, ?)",
            SAMPLE_PRODUCTS,
        )
    if db.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'").fetchone()[0] == 0:
        db.execute(
            "INSERT INTO users (username, password_hash, is_admin) VALUES (?, ?, 1)",
            ("admin", generate_password_hash(os.environ.get("ADMIN_PASSWORD", "admin1234"))),
        )
    db.commit()


@app.template_filter("won")
def won(value):
    return f"{int(value):,}원"


@app.before_request
def load_user():
    uid = session.get("user_id")
    g.user = get_db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone() if uid else None


@app.context_processor
def inject_cart_count():
    return {"cart_count": sum(session.get("cart", {}).values())}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("로그인이 필요합니다.")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not g.user["is_admin"]:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def cart_items():
    """Return (items, total) for the session cart, dropping products that no longer exist."""
    cart = session.get("cart", {})
    if not cart:
        return [], 0
    ids = [int(pid) for pid in cart]
    rows = get_db().execute(
        f"SELECT * FROM products WHERE id IN ({','.join('?' * len(ids))})", ids
    ).fetchall()
    items = [
        {"product": row, "quantity": cart[str(row["id"])], "subtotal": row["price"] * cart[str(row["id"])]}
        for row in rows
    ]
    return items, sum(i["subtotal"] for i in items)


# ---------- 상품 ----------

@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    db = get_db()
    if q:
        products = db.execute(
            "SELECT * FROM products WHERE name LIKE ? OR description LIKE ? ORDER BY id DESC",
            (f"%{q}%", f"%{q}%"),
        ).fetchall()
    else:
        products = db.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    return render_template("index.html", products=products, q=q)


@app.route("/product/<int:pid>")
def product_detail(pid):
    product = get_db().execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    if product is None:
        abort(404)
    return render_template("product.html", product=product)


# ---------- 장바구니 ----------

@app.route("/cart")
def cart():
    items, total = cart_items()
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/add/<int:pid>", methods=["POST"])
def cart_add(pid):
    product = get_db().execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    if product is None:
        abort(404)
    qty = max(1, request.form.get("quantity", 1, type=int) or 1)
    cart = session.get("cart", {})
    new_qty = cart.get(str(pid), 0) + qty
    if new_qty > product["stock"]:
        flash(f"재고가 부족합니다. (남은 재고: {product['stock']}개)")
        return redirect(url_for("product_detail", pid=pid))
    cart[str(pid)] = new_qty
    session["cart"] = cart
    flash(f"'{product['name']}'을(를) 장바구니에 담았습니다.")
    return redirect(url_for("cart"))


@app.route("/cart/update/<int:pid>", methods=["POST"])
def cart_update(pid):
    cart = session.get("cart", {})
    qty = request.form.get("quantity", 0, type=int) or 0
    if qty <= 0:
        cart.pop(str(pid), None)
    else:
        product = get_db().execute("SELECT stock FROM products WHERE id = ?", (pid,)).fetchone()
        if product is None:
            cart.pop(str(pid), None)
        elif qty > product["stock"]:
            flash(f"재고가 부족합니다. (남은 재고: {product['stock']}개)")
        else:
            cart[str(pid)] = qty
    session["cart"] = cart
    return redirect(url_for("cart"))


# ---------- 주문 ----------

@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    items, total = cart_items()
    if not items:
        flash("장바구니가 비어 있습니다.")
        return redirect(url_for("index"))
    if request.method == "POST":
        address = request.form.get("address", "").strip()
        if not address:
            flash("배송지를 입력해주세요.")
            return render_template("checkout.html", items=items, total=total)
        db = get_db()
        try:
            for item in items:
                p = item["product"]
                cur = db.execute(
                    "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
                    (item["quantity"], p["id"], item["quantity"]),
                )
                if cur.rowcount == 0:
                    raise ValueError(p["name"])
            order_id = db.execute(
                "INSERT INTO orders (user_id, total, address) VALUES (?, ?, ?)",
                (g.user["id"], total, address),
            ).lastrowid
            db.executemany(
                "INSERT INTO order_items (order_id, product_id, name, price, quantity) VALUES (?, ?, ?, ?, ?)",
                [(order_id, i["product"]["id"], i["product"]["name"], i["product"]["price"], i["quantity"]) for i in items],
            )
            db.commit()
        except ValueError as e:
            db.rollback()
            flash(f"'{e}' 상품의 재고가 부족합니다.")
            return redirect(url_for("cart"))
        session["cart"] = {}
        flash("주문이 완료되었습니다!")
        return redirect(url_for("order_detail", oid=order_id))
    return render_template("checkout.html", items=items, total=total)


@app.route("/orders")
@login_required
def orders():
    rows = get_db().execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (g.user["id"],)
    ).fetchall()
    return render_template("orders.html", orders=rows)


@app.route("/orders/<int:oid>")
@login_required
def order_detail(oid):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (oid,)).fetchone()
    if order is None or (order["user_id"] != g.user["id"] and not g.user["is_admin"]):
        abort(404)
    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (oid,)).fetchall()
    return render_template("order_detail.html", order=order, items=items)


# ---------- 회원 ----------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 4:
            flash("아이디는 3자 이상, 비밀번호는 4자 이상이어야 합니다.")
        else:
            try:
                db = get_db()
                db.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, generate_password_hash(password)),
                )
                db.commit()
                flash("회원가입이 완료되었습니다. 로그인해주세요.")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("이미 사용 중인 아이디입니다.")
    return render_template("auth.html", title="회원가입")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (request.form.get("username", "").strip(),)
        ).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            cart = session.get("cart", {})
            session.clear()
            session["user_id"] = user["id"]
            session["cart"] = cart
            flash(f"{user['username']}님 환영합니다!")
            next_url = request.args.get("next", "")
            return redirect(next_url if next_url.startswith("/") and not next_url.startswith("//") else url_for("index"))
        flash("아이디 또는 비밀번호가 올바르지 않습니다.")
    return render_template("auth.html", title="로그인")


@app.route("/logout")
def logout():
    session.clear()
    flash("로그아웃되었습니다.")
    return redirect(url_for("index"))


# ---------- 관리자 ----------

@app.route("/admin")
@admin_required
def admin():
    db = get_db()
    products = db.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    all_orders = db.execute(
        "SELECT o.*, u.username FROM orders o JOIN users u ON u.id = o.user_id ORDER BY o.id DESC"
    ).fetchall()
    return render_template("admin.html", products=products, orders=all_orders)


@app.route("/admin/product", methods=["POST"])
@app.route("/admin/product/<int:pid>", methods=["POST"])
@admin_required
def admin_save_product(pid=None):
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    price = request.form.get("price", type=int)
    stock = request.form.get("stock", type=int)
    if not name or price is None or price < 0 or stock is None or stock < 0:
        flash("상품명, 가격(0 이상), 재고(0 이상)를 올바르게 입력하세요.")
        return redirect(url_for("admin"))
    db = get_db()
    if pid is None:
        db.execute(
            "INSERT INTO products (name, description, price, stock) VALUES (?, ?, ?, ?)",
            (name, description, price, stock),
        )
        flash("상품이 등록되었습니다.")
    else:
        db.execute(
            "UPDATE products SET name = ?, description = ?, price = ?, stock = ? WHERE id = ?",
            (name, description, price, stock, pid),
        )
        flash("상품이 수정되었습니다.")
    db.commit()
    return redirect(url_for("admin"))


@app.route("/admin/product/<int:pid>/delete", methods=["POST"])
@admin_required
def admin_delete_product(pid):
    db = get_db()
    if db.execute("SELECT 1 FROM order_items WHERE product_id = ?", (pid,)).fetchone():
        flash("주문 이력이 있는 상품은 삭제할 수 없습니다. 재고를 0으로 설정하세요.")
    else:
        db.execute("DELETE FROM products WHERE id = ?", (pid,))
        db.commit()
        flash("상품이 삭제되었습니다.")
    return redirect(url_for("admin"))


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True)
