import os
import sqlite3
import random
import string
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, send_from_directory
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "harmony.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
PRODUCT_IMG_FOLDER = os.path.join(BASE_DIR, "uploads", "products")
GALLERY_FOLDER = os.path.join(BASE_DIR, "uploads", "gallery")

ADMIN_PASSWORD = "harmony2024"
CARD_NUMBER = "6037-9975-1234-5678"
CARD_HOLDER = "کافه هارمونی"
BANK_NAME = "بانک ملت"

REWARD_THRESHOLD = 5
POINT_UNIT = 300000
ALLOWED_EXT = {"png", "jpg", "jpeg", "gif", "webp"}

app = Flask(__name__)
app.secret_key = "change-this-secret-key-harmony-cafe"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["PRODUCT_IMG_FOLDER"] = PRODUCT_IMG_FOLDER
app.config["GALLERY_FOLDER"] = GALLERY_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 14 * 1024 * 1024
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PRODUCT_IMG_FOLDER, exist_ok=True)
os.makedirs(GALLERY_FOLDER, exist_ok=True)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_settings():
    conn = get_db()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}


def set_setting(key, value):
    conn = get_db()
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, value),
    )
    conn.commit()
    conn.close()


def init_db():
    conn = get_db()
    c = conn.cursor()
    c.executescript(
        "CREATE TABLE IF NOT EXISTS users ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "  name TEXT NOT NULL,"
        "  phone TEXT UNIQUE NOT NULL,"
        "  password_hash TEXT NOT NULL,"
        "  points INTEGER DEFAULT 0,"
        "  created_at TEXT DEFAULT CURRENT_TIMESTAMP"
        ");"
        "CREATE TABLE IF NOT EXISTS products ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "  name TEXT NOT NULL,"
        "  category TEXT,"
        "  price INTEGER NOT NULL,"
        "  emoji TEXT DEFAULT 'espresso',"
        "  active INTEGER DEFAULT 1,"
        "  stock INTEGER DEFAULT 10,"
        "  ingredients TEXT DEFAULT '',"
        "  description TEXT DEFAULT '',"
        "  image TEXT DEFAULT ''"
        ");"
        "CREATE TABLE IF NOT EXISTS orders ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "  code TEXT UNIQUE,"
        "  user_id INTEGER NOT NULL,"
        "  items TEXT NOT NULL,"
        "  total INTEGER NOT NULL,"
        "  receipt TEXT,"
        "  status TEXT DEFAULT 'pending',"
        "  coupon_code TEXT,"
        "  created_at TEXT DEFAULT CURRENT_TIMESTAMP,"
        "  FOREIGN KEY(user_id) REFERENCES users(id)"
        ");"
        "CREATE TABLE IF NOT EXISTS coupons ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "  code TEXT UNIQUE NOT NULL,"
        "  user_id INTEGER NOT NULL,"
        "  order_id INTEGER,"
        "  status TEXT DEFAULT 'active',"
        "  created_at TEXT DEFAULT CURRENT_TIMESTAMP,"
        "  FOREIGN KEY(user_id) REFERENCES users(id)"
        ");"
        "CREATE TABLE IF NOT EXISTS settings ("
        "  key TEXT PRIMARY KEY,"
        "  value TEXT"
        ");"
    )

    cols = [r[1] for r in c.execute("PRAGMA table_info(users)").fetchall()]
    if "points" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN points INTEGER DEFAULT 0")

    defaults = {
        "cafe_name": "کافه هارمونی",
        "cafe_phone": "۰۹۲۰۱۰۷۱۶۱۷",
        "cafe_address": "تهران، خیابان جمهوری، خیابان شیخ هادی، پلاک ۲۱۴",
        "cafe_instagram": "harmony.cafe",
        "cafe_whatsapp": "09201071617",
        "cafe_hours": "هر روز ۸:۳۰ صبح تا ۹ شب",
        "cafe_open_hour": "8",
        "cafe_close_hour": "21",
        "cafe_map_url": "https://neshan.org/maps/places/e16b93c78b37528578bbc25884bc32ed#c35.693-51.412-15z-0p",
        "cafe_about": "اینجا همون جاییه که آقا محمد با یه لبخند و یه فنجون قهوهٔ خوب، ازت پذیرایی می‌کنه. برای آقا محمد مهم‌ترین چیز اینه که وقتی از کافه می‌ری، با یه حال خوب و یه طعم به‌یادموندنی برگردی.",
        "manager_title": "با مدیریت آقا محمد",
        "manager_badge_1": "قهوهٔ همیشه تازه",
        "manager_badge_2": "برخورد گرم و صمیمی",
        "manager_badge_3": "سفارش دقیق و به‌موقع",
        "card_number": "6037-9975-1234-5678",
        "card_holder": "کافه هارمونی",
        "bank_name": "بانک ملت",
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))

    c.execute(
        "UPDATE settings SET value=? WHERE key='cafe_address'",
        ("تهران، خیابان جمهوری، خیابان شیخ هادی، پلاک ۲۱۴",),
    )

    if c.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        seed = [
            ("اسپرسو تک", "اسپرسو", 90000, "espresso", "یک شات قهوه", "قهوهٔ خالص با کرمای غلیظ", 15),
            ("اسپرسو دبل", "اسپرسو", 110000, "espresso", "دو شات قهوه", "دو شات اسپرسو با کافئین بیشتر", 15),
            ("اسپرسو (۲ شات)", "اسپرسو", 125000, "espresso", "۲ شات اسپرسو", "دو شات اسپرسو با کرمای غنی", 15),
            ("اسپرسو عسل", "اسپرسو", 140000, "espresso", "اسپرسو + عسل طبیعی", "ترکیب قهوه با عسل طبیعی", 12),
            ("اسپرسو کره", "اسپرسو", 140000, "espresso", "اسپرسو + کره", "اسپرسو با کره تازه", 12),
            ("اسپرسو دارچین (مشک)", "اسپرسو", 140000, "espresso", "اسپرسو + دارچین", "قهوه با دارچین معطر", 12),
            ("اسپرسو زنجبیل (معده)", "اسپرسو", 140000, "espresso", "اسپرسو + زنجبیل", "اسپرسو با زنجبیل", 12),
            ("اسپرسو هل (تمرکز)", "اسپرسو", 135000, "espresso", "اسپرسو + هل سبز", "قهوه با هل سبز", 12),
            ("اسپرسو هایپ (انرژی خاص)", "اسپرسو", 150000, "spark", "اسپرسو + انرژی‌زا", "نسخهٔ ویژهٔ اسپرسو", 10),
            ("لیموناد اسپرسو (آیس)", "اسپرسو", 150000, "cold", "اسپرسو + لیموناد + یخ", "ترکیب خنک لیموناد و اسپرسو", 12),
            ("ویتامین C اسپرسو (آیس)", "اسپرسو", 150000, "cold", "اسپرسو + ویتامین C + یخ", "اسپرسوی سرد مقوی", 12),
            ("اورنج اسپرسو", "اسپرسو", 140000, "espresso", "اسپرسو + آب پرتقال", "ترکیب اسپرسو با پرتقال تازه", 12),
            ("چای سبز", "چای و دمنوش", 70000, "tea", "برگ چای سبز", "چای سبز سنتی", 25),
            ("چای کوهی", "چای و دمنوش", 80000, "tea", "گیاه چای کوهی", "گیاه کوهی معطر", 25),
            ("چای ایرانی", "چای و دمنوش", 70000, "tea", "چای سیاه ایرانی", "چای سیاه اصیل", 25),
            ("چای خارجی", "چای و دمنوش", 80000, "tea", "چای سیاه خارجی", "چای سیاه درجه یک", 25),
            ("گل گاوزبان", "چای و دمنوش", 90000, "tea", "گل گاوزبان", "دمنوش آرام‌بخش", 20),
            ("گرین مینت", "چای و دمنوش", 80000, "tea", "نعناع سبز", "دمنوش نعناع تازه", 20),
            ("اپل سینامون", "چای و دمنوش", 90000, "tea", "سیب + دارچین", "دمنوش سیب و دارچین", 20),
            ("به لیمو با چای ترش", "چای و دمنوش", 80000, "tea", "به‌لیمو + چای ترش", "ترکیبی خوش‌طعم", 20),
            ("ماسالا", "چای و دمنوش", 90000, "tea", "ادویه‌های هندی", "چای ماسالا معطر", 20),
            ("دمنوش میکس", "چای و دمنوش", 85000, "tea", "ترکیب گیاهان", "میکس دمنوش‌های کافه", 20),
            ("دمنوش سرماخوردگی", "چای و دمنوش", 90000, "tea", "آویشن + بابونه", "دمنوش گرم برای سرماخوردگی", 20),
            ("دمنوش آرامش", "چای و دمنوش", 85000, "tea", "بابونه + اسطوخودوس", "دمنوش آرام‌بخش", 20),
            ("چای ماچا", "چای و دمنوش", 100000, "tea", "پودر ماچا", "چای ماچای ژاپنی", 15),
            ("لاته", "بار گرم", 150000, "espresso", "اسپرسو + شیر", "لاته کلاسیک", 15),
            ("لاته عسل", "بار گرم", 165000, "espresso", "اسپرسو + شیر + عسل", "لاته با عسل طبیعی", 15),
            ("لاته فندق", "بار گرم", 150000, "espresso", "اسپرسو + شیر + فندق", "لاته با طعم فندق", 15),
            ("لاته نارگیل", "بار گرم", 160000, "espresso", "اسپرسو + شیر + نارگیل", "لاته با طعم نارگیل", 15),
            ("کاپوچینو", "بار گرم", 140000, "espresso", "اسپرسو + شیر + فوم", "کاپوچینوی کلاسیک", 15),
            ("آمریکانو", "بار گرم", 120000, "espresso", "اسپرسو + آب گرم", "آمریکانوی ساده", 15),
            ("سوپر آمریکانو", "بار گرم", 140000, "espresso", "آمریکانو + شات اضافه", "آمریکانوی قوی‌تر", 15),
            ("لاتک بلک", "بار گرم", 130000, "espresso", "اسپرسو + شیر کم", "ترکیب ملایم قهوه و شیر", 15),
            ("موکا", "بار گرم", 150000, "chocolate", "اسپرسو + شیر + شکلات", "موکای خوش‌طعم", 15),
            ("کارامل ماکیاتو", "بار گرم", 160000, "espresso", "اسپرسو + شیر + کارامل", "ماکیاتو کارامل", 15),
            ("کاراسائو ماکیاتو", "بار گرم", 150000, "espresso", "اسپرسو + شیر + کاراسائو", "ماکیاتو با کاراسائو", 15),
            ("چاکلاتا (اسپرسو+هات چاکلت)", "بار گرم", 150000, "chocolate", "اسپرسو + هات چاکلت", "قهوه و شکلات گرم", 15),
            ("واکالاتا (ویت چاکلت+اسپرسو)", "بار گرم", 150000, "chocolate", "اسپرسو + وایت چاکلت", "اسپرسو با شکلات سفید", 15),
            ("کاراموک (کارامل+کاکائو)", "بار گرم", 155000, "chocolate", "کارامل + کاکائو", "کارامل و کاکائو گرم", 15),
            ("هات چاکلت", "بار گرم", 135000, "chocolate", "شکلات + شیر", "هات چاکلت غلیظ", 15),
            ("هات وایت مینکس", "بار گرم", 120000, "chocolate", "شکلات سفید + شیر", "نوشیدنی شکلات سفید", 15),
            ("وایت چاکلت", "بار گرم", 135000, "chocolate", "شکلات سفید", "وایت چاکلت خامه‌ای", 15),
            ("قهوه ترک", "بار گرم", 100000, "espresso", "قهوه ترک", "قهوه ترک سنتی", 15),
            ("ماچا لاته", "بار گرم", 165000, "tea", "ماچا + شیر", "لاته ماچا", 15),
            ("آیس لاته", "بار سرد", 160000, "cold", "اسپرسو + شیر + یخ", "لاته سرد", 15),
            ("آیس لاته فندق", "بار سرد", 170000, "cold", "اسپرسو + شیر + فندق + یخ", "آیس لاته فندق", 15),
            ("آیس لاته نارگیل", "بار سرد", 170000, "cold", "اسپرسو + شیر + نارگیل + یخ", "آیس لاته نارگیل", 15),
            ("آیس کارامل ماکیاتو", "بار سرد", 190000, "cold", "اسپرسو + شیر + کارامل + یخ", "کارامل ماکیاتو سرد", 15),
            ("آیس موکا", "بار سرد", 190000, "cold", "اسپرسو + شیر + شکلات + یخ", "موکای سرد", 15),
            ("آیس آمریکانو", "بار سرد", 120000, "cold", "اسپرسو + آب + یخ", "آمریکانوی سرد", 15),
            ("آیس سوپر آمریکانو", "بار سرد", 130000, "cold", "اسپرسو + آب + یخ + شات", "آمریکانوی سرد قوی", 15),
            ("آیس لانگ بلک", "بار سرد", 120000, "cold", "اسپرسو + آب + یخ", "لانگ بلک سرد", 15),
            ("آیس کاراسائو ماکیاتو", "بار سرد", 190000, "cold", "اسپرسو + شیر + کاراسائو + یخ", "کاراسائو ماکیاتو سرد", 15),
            ("آیس چاکلاتا", "بار سرد", 160000, "cold", "اسپرسو + هات چاکلت + یخ", "قهوه و شکلات سرد", 15),
            ("آیس واکالاتا", "بار سرد", 160000, "cold", "اسپرسو + وایت چاکلت + یخ", "اسپرسو و شکلات سفید سرد", 15),
            ("آیس کاراموک", "بار سرد", 165000, "cold", "کارامل + کاکائو + یخ", "کارامل کاکائوی سرد", 15),
            ("بلو آیس لاته", "بار سرد", 150000, "cold", "اسپرسو + شیر + یخ", "آیس لاتهٔ آبی", 15),
            ("Red Wave (آناناس)", "نوشیدنی", 150000, "mint", "آناناس + یخ", "نوشیدنی خنک آناناس", 15),
            ("Red Gold (انبه)", "نوشیدنی", 150000, "mint", "انبه + یخ", "نوشیدنی خنک انبه", 15),
            ("Red Ruby (انار)", "نوشیدنی", 150000, "mint", "انار + یخ", "نوشیدنی خنک انار", 15),
            ("Red Orange (پرتقال)", "نوشیدنی", 150000, "mint", "پرتقال + یخ", "نوشیدنی خنک پرتقال", 15),
            ("Blue Wave (آناناس)", "نوشیدنی", 150000, "mint", "آناناس + یخ", "نوشیدنی آبی آناناس", 15),
            ("Blue Gold (انبه)", "نوشیدنی", 150000, "mint", "انبه + یخ", "نوشیدنی آبی انبه", 15),
            ("Blue Ruby (انار)", "نوشیدنی", 150000, "mint", "انار + یخ", "نوشیدنی آبی انار", 15),
            ("Blue Orange (پرتقال)", "نوشیدنی", 150000, "mint", "پرتقال + یخ", "نوشیدنی آبی پرتقال", 15),
            ("رد موهیتو (نعناع و لیمو)", "نوشیدنی", 160000, "mint", "نعناع + لیمو + یخ", "موهیتوی قرمز", 15),
            ("آبی موهیتو (نعناع و لیمو)", "نوشیدنی", 160000, "mint", "نعناع + لیمو + یخ", "موهیتوی آبی", 15),
        ]
        c.executemany(
            "INSERT INTO products (name, category, price, emoji, ingredients, description, stock) "
            "VALUES (?,?,?,?,?,?,?)",
            seed,
        )
    conn.commit()
    conn.close()


init_db()


def fa_num(n):
    if n is None:
        return ""
    return str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


app.jinja_env.filters["fa"] = fa_num


def money_fa(n):
    try:
        n = int(n)
    except Exception:
        return str(n)
    return fa_num(f"{n:,}").replace(",", "٬") + " تومان"


app.jinja_env.filters["money"] = money_fa


def to_latin(s):
    if s is None:
        return ""
    return str(s).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))


def gen_code(prefix="HRM"):
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return f"{prefix}-{''.join(random.choices(chars, k=6))}"


def gen_order_code():
    return "ORD-" + "".join(random.choices(string.digits, k=5))


def current_user():
    if "user_id" not in session:
        return None
    conn = get_db()
    u = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    conn.close()
    return u


def login_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if "user_id" not in session:
            flash("برای ادامه وارد شوید.", "error")
            return redirect(url_for("login", next=request.path))
        return f(*a, **kw)
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login"))
        return f(*a, **kw)
    return wrapper


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT


def get_cart():
    return session.get("cart", {})


def cart_count():
    return sum(session.get("cart", {}).values())


def calc_points(total):
    return int(total // POINT_UNIT)


def is_cafe_open():
    s = get_settings()
    try:
        open_h = int(s.get("cafe_open_hour", "8"))
        close_h = int(s.get("cafe_close_hour", "21"))
    except ValueError:
        open_h, close_h = 8, 21
    hour = datetime.now().hour
    return open_h <= hour < close_h


def list_gallery():
    files = []
    for f in sorted(os.listdir(GALLERY_FOLDER)):
        if f.lower().rsplit(".", 1)[-1] in ALLOWED_EXT:
            files.append(f)
    return files


@app.context_processor
def inject_globals():
    s = get_settings()
    return {
        "current_user": current_user(),
        "is_admin": session.get("is_admin", False),
        "CARD_NUMBER": s.get("card_number", CARD_NUMBER),
        "CARD_HOLDER": s.get("card_holder", CARD_HOLDER),
        "BANK_NAME": s.get("bank_name", BANK_NAME),
        "REWARD_THRESHOLD": REWARD_THRESHOLD,
        "POINT_UNIT": POINT_UNIT,
        "cart_count": cart_count(),
        "CAFE_NAME": s.get("cafe_name", "کافه هارمونی"),
        "CAFE_PHONE": s.get("cafe_phone", ""),
        "CAFE_ADDRESS": s.get("cafe_address", ""),
        "CAFE_INSTAGRAM": s.get("cafe_instagram", ""),
        "CAFE_WHATSAPP": s.get("cafe_whatsapp", ""),
        "CAFE_HOURS": s.get("cafe_hours", ""),
        "CAFE_ABOUT": s.get("cafe_about", ""),
        "CAFE_MAP_URL": s.get("cafe_map_url", ""),
        "MANAGER_TITLE": s.get("manager_title", "با مدیریت آقا محمد"),
        "MANAGER_BADGE_1": s.get("manager_badge_1", ""),
        "MANAGER_BADGE_2": s.get("manager_badge_2", ""),
        "MANAGER_BADGE_3": s.get("manager_badge_3", ""),
        "IS_OPEN": is_cafe_open(),
        "GALLERY": list_gallery(),
    }


@app.route("/")
def index():
    conn = get_db()
    products = conn.execute("SELECT * FROM products WHERE active=1 ORDER BY id LIMIT 8").fetchall()
    top = conn.execute(
        "SELECT p.name, COUNT(*) AS cnt FROM orders o "
        "JOIN products p ON o.items LIKE '%' || p.name || '%' "
        "WHERE o.status IN ('issued','used') GROUP BY p.name ORDER BY cnt DESC LIMIT 5"
    ).fetchall()
    conn.close()
    return render_template("index.html", products=products, top=top)


@app.route("/menu")
def menu():
    conn = get_db()
    products = conn.execute("SELECT * FROM products WHERE active=1 ORDER BY category, id").fetchall()
    cats = conn.execute("SELECT DISTINCT category FROM products WHERE active=1").fetchall()
    conn.close()
    return render_template("menu.html", products=products, cats=cats)


@app.route("/cart/add/<int:pid>", methods=["POST"])
def cart_add(pid):
    conn = get_db()
    p = conn.execute("SELECT * FROM products WHERE id=? AND active=1", (pid,)).fetchone()
    conn.close()
    if not p:
        flash("محصول پیدا نشد.", "error")
        return redirect(url_for("menu"))
    cart = get_cart()
    key = str(pid)
    cart[key] = cart.get(key, 0) + 1
    session["cart"] = cart
    session.modified = True
    flash(f"«{p['name']}» به سبد اضافه شد.", "success")
    nxt = request.form.get("next") or request.referrer or url_for("menu")
    return redirect(nxt)


@app.route("/cart")
def cart_view():
    cart = get_cart()
    conn = get_db()
    items = []
    total = 0
    for pid_str, qty in cart.items():
        p = conn.execute("SELECT * FROM products WHERE id=?", (int(pid_str),)).fetchone()
        if p and p["active"]:
            subtotal = p["price"] * qty
            total += subtotal
            items.append({"product": p, "qty": qty, "subtotal": subtotal})
    conn.close()
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/update/<int:pid>", methods=["POST"])
def cart_update(pid):
    cart = get_cart()
    key = str(pid)
    action = request.form.get("action", "")
    if action == "inc":
        cart[key] = cart.get(key, 0) + 1
    elif action == "dec":
        new = cart.get(key, 0) - 1
        if new <= 0:
            cart.pop(key, None)
        else:
            cart[key] = new
    elif action == "remove":
        cart.pop(key, None)
    session["cart"] = cart
    session.modified = True
    return redirect(url_for("cart_view"))


@app.route("/cart/clear", methods=["POST"])
def cart_clear():
    session["cart"] = {}
    session.modified = True
    flash("سبد خرید خالی شد.", "success")
    return redirect(url_for("cart_view"))


@app.route("/cart/checkout", methods=["POST"])
@login_required
def cart_checkout():
    cart = get_cart()
    if not cart:
        flash("سبد خرید خالی است.", "error")
        return redirect(url_for("menu"))
    conn = get_db()
    selected = []
    total = 0
    for pid_str, qty in cart.items():
        p = conn.execute("SELECT * FROM products WHERE id=? AND active=1", (int(pid_str),)).fetchone()
        if p and qty > 0:
            selected.append(f"{fa_num(qty)} × {p['name']}")
            total += qty * p["price"]
    if not selected:
        conn.close()
        flash("سبد خرید خالی است.", "error")
        return redirect(url_for("menu"))
    code = gen_order_code()
    conn.execute(
        "INSERT INTO orders (code, user_id, items, total, status) VALUES (?,?,?,?,?)",
        (code, session["user_id"], "، ".join(selected), total, "pending"),
    )
    conn.commit()
    conn.close()
    session["cart"] = {}
    session.modified = True
    flash(f"سفارش {code} ثبت شد. مبلغ را کارت‌به‌کارت کنید.", "success")
    return redirect(url_for("order_pay", code=code))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone_raw = request.form.get("phone", "").strip()
        phone = "".join(ch for ch in to_latin(phone_raw) if ch.isdigit())
        password = request.form.get("password", "")
        if not name or not phone or not password:
            flash("همهٔ فیلدها را پر کنید.", "error")
        elif len(password) < 4:
            flash("رمز عبور حداقل ۴ کاراکتر باشد.", "error")
        elif len(phone) < 10:
            flash("شماره موبایل معتبر وارد کنید (حداقل ۱۰ رقم).", "error")
        else:
            conn = get_db()
            try:
                conn.execute(
                    "INSERT INTO users (name, phone, password_hash) VALUES (?,?,?)",
                    (name, phone, generate_password_hash(password)),
                )
                conn.commit()
                conn.close()
                flash("ثبت‌نام انجام شد. وارد شوید.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                conn.close()
                flash("این شماره قبلاً ثبت شده است.", "error")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone_raw = request.form.get("phone", "").strip()
        phone = "".join(ch for ch in to_latin(phone_raw) if ch.isdigit())
        password = request.form.get("password", "")
        conn = get_db()
        u = conn.execute("SELECT * FROM users WHERE phone=?", (phone,)).fetchone()
        conn.close()
        if u and check_password_hash(u["password_hash"], password):
            session["user_id"] = u["id"]
            flash(f"خوش آمدی {u['name']} ☕", "success")
            nxt = request.args.get("next")
            return redirect(nxt or url_for("dashboard"))
        flash("شماره یا رمز اشتباه است.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("خارج شدید.", "success")
    return redirect(url_for("index"))


@app.route("/order/pay/<code>")
@login_required
def order_pay(code):
    conn = get_db()
    o = conn.execute(
        "SELECT * FROM orders WHERE code=? AND user_id=?",
        (code, session["user_id"]),
    ).fetchone()
    conn.close()
    if not o:
        flash("سفارش پیدا نشد.", "error")
        return redirect(url_for("dashboard"))
    return render_template("order_pay.html", order=o)


@app.route("/order/upload/<code>", methods=["POST"])
@login_required
def order_upload(code):
    conn = get_db()
    o = conn.execute(
        "SELECT * FROM orders WHERE code=? AND user_id=?",
        (code, session["user_id"]),
    ).fetchone()
    if not o:
        conn.close()
        flash("سفارش پیدا نشد.", "error")
        return redirect(url_for("dashboard"))
    f = request.files.get("receipt")
    if not f or not f.filename:
        conn.close()
        flash("فایل رسید را انتخاب کنید.", "error")
        return redirect(url_for("order_pay", code=code))
    if not allowed_file(f.filename):
        conn.close()
        flash("فرمت مجاز نیست (png/jpg/webp).", "error")
        return redirect(url_for("order_pay", code=code))
    safe = secure_filename(f.filename)
    receipt_name = f"{code}_{int(datetime.now().timestamp())}_{safe}"
    f.save(os.path.join(app.config["UPLOAD_FOLDER"], receipt_name))
    conn.execute("UPDATE orders SET receipt=? WHERE id=?", (receipt_name, o["id"]))
    conn.commit()
    conn.close()
    flash("رسید ارسال شد. منتظر تأیید مدیریت باشید.", "success")
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    u = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    orders = conn.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (u["id"],)).fetchall()
    coupons = conn.execute("SELECT * FROM coupons WHERE user_id=? ORDER BY id DESC", (u["id"],)).fetchall()
    total_spent = conn.execute(
        "SELECT COALESCE(SUM(total),0) FROM orders WHERE user_id=? AND status IN ('issued','used')",
        (u["id"],),
    ).fetchone()[0]
    points = u["points"] or 0
    progress = points % REWARD_THRESHOLD
    reward_ready = points >= REWARD_THRESHOLD
    remaining = max(0, REWARD_THRESHOLD - progress) if not reward_ready else 0
    conn.close()
    return render_template(
        "dashboard.html",
        user=u, orders=orders, coupons=coupons,
        points=points, progress=progress, remaining=remaining,
        reward_ready=reward_ready, total_spent=total_spent,
    )


@app.route("/profile/update", methods=["POST"])
@login_required
def profile_update():
    name = request.form.get("name", "").strip()
    password = request.form.get("password", "").strip()
    conn = get_db()
    u = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    if name:
        conn.execute("UPDATE users SET name=? WHERE id=?", (name, u["id"]))
    if password:
        if len(password) < 4:
            conn.close()
            flash("رمز عبور حداقل ۴ کاراکتر باشد.", "error")
            return redirect(url_for("dashboard"))
        conn.execute(
            "UPDATE users SET password_hash=? WHERE id=?",
            (generate_password_hash(password), u["id"]),
        )
    conn.commit()
    conn.close()
    flash("پروفایل به‌روزرسانی شد ✅", "success")
    return redirect(url_for("dashboard"))


@app.route("/faq")
def faq_page():
    return render_template("faq.html")


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("password", "") == ADMIN_PASSWORD:
            session["is_admin"] = True
            flash("به پنل مدیریت خوش آمدید.", "success")
            return redirect(url_for("admin"))
        flash("رمز اشتباه است.", "error")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    flash("از پنل مدیریت خارج شدید.", "success")
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin():
    conn = get_db()
    pending = conn.execute(
        "SELECT o.*, u.name AS user_name, u.phone AS user_phone "
        "FROM orders o JOIN users u ON u.id=o.user_id "
        "WHERE o.status='pending' ORDER BY o.id DESC"
    ).fetchall()
    products = conn.execute("SELECT * FROM products ORDER BY category, id").fetchall()
    stats = {
        "pending": conn.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0],
        "total_orders": conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
        "active_coupons": conn.execute("SELECT COUNT(*) FROM coupons WHERE status='active'").fetchone()[0],
        "used_coupons": conn.execute("SELECT COUNT(*) FROM coupons WHERE status='used'").fetchone()[0],
        "revenue": conn.execute(
            "SELECT COALESCE(SUM(total),0) FROM orders WHERE status IN ('issued','used')"
        ).fetchone()[0],
        "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
    }
    lookup_code = request.args.get("code", "").strip().upper()
    lookup_coupon = None
    lookup_order = None
    lookup_customer = None
    if lookup_code:
        lookup_coupon = conn.execute("SELECT * FROM coupons WHERE code=?", (lookup_code,)).fetchone()
        if lookup_coupon:
            lookup_order = conn.execute("SELECT * FROM orders WHERE id=?", (lookup_coupon["order_id"],)).fetchone()
            lookup_customer = conn.execute("SELECT * FROM users WHERE id=?", (lookup_coupon["user_id"],)).fetchone()
    conn.close()
    return render_template(
        "admin.html", pending=pending, products=products, stats=stats,
        settings=get_settings(), gallery=list_gallery(),
        lookup_code=lookup_code, lookup_coupon=lookup_coupon,
        lookup_order=lookup_order, lookup_customer=lookup_customer,
    )


@app.route("/admin/settings", methods=["POST"])
@admin_required
def admin_settings():
    keys = [
        "cafe_name", "cafe_phone", "cafe_address", "cafe_instagram",
        "cafe_whatsapp", "cafe_hours", "cafe_open_hour", "cafe_close_hour",
        "cafe_map_url", "cafe_about", "manager_title",
        "manager_badge_1", "manager_badge_2", "manager_badge_3",
        "card_number", "card_holder", "bank_name",
    ]
    for k in keys:
        v = request.form.get(k, "").strip()
        set_setting(k, v)
    flash("تنظیمات کافه ذخیره شد ✅", "success")
    return redirect(url_for("admin"))


@app.route("/admin/gallery/add", methods=["POST"])
@admin_required
def admin_gallery_add():
    f = request.files.get("image")
    if not f or not f.filename:
        flash("عکس را انتخاب کنید.", "error")
        return redirect(url_for("admin"))
    if not allowed_file(f.filename):
        flash("فرمت مجاز نیست.", "error")
        return redirect(url_for("admin"))
    safe = secure_filename(f.filename)
    name = f"g_{int(datetime.now().timestamp())}_{safe}"
    f.save(os.path.join(app.config["GALLERY_FOLDER"], name))
    flash("عکس به گالری اضافه شد.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/gallery/<filename>/delete", methods=["POST"])
@admin_required
def admin_gallery_delete(filename):
    path = os.path.join(app.config["GALLERY_FOLDER"], secure_filename(filename))
    if os.path.exists(path):
        os.remove(path)
        flash("عکس از گالری حذف شد.", "success")
    return redirect(url_for("admin"))


@app.route("/gallery-image/<path:filename>")
def gallery_image(filename):
    return send_from_directory(app.config["GALLERY_FOLDER"], filename)


@app.route("/admin/coupon/<int:coupon_id>/use", methods=["POST"])
@admin_required
def admin_use_coupon(coupon_id):
    conn = get_db()
    cp = conn.execute("SELECT * FROM coupons WHERE id=?", (coupon_id,)).fetchone()
    if not cp or cp["status"] != "active":
        conn.close()
        flash("کوپن معتبر نیست.", "error")
        return redirect(url_for("admin") + "#tab-coupons")
    conn.execute("UPDATE coupons SET status='used' WHERE id=?", (coupon_id,))
    if cp["order_id"]:
        conn.execute("UPDATE orders SET status='used' WHERE id=?", (cp["order_id"],))
    conn.commit()
    conn.close()
    flash(f"کوپن {cp['code']} استفاده شد.", "success")
    return redirect(url_for("admin") + f"?code={cp['code']}#tab-coupons")


@app.route("/admin/coupon/<int:coupon_id>/void", methods=["POST"])
@admin_required
def admin_void_coupon(coupon_id):
    conn = get_db()
    cp = conn.execute("SELECT * FROM coupons WHERE id=?", (coupon_id,)).fetchone()
    if cp and cp["status"] == "active":
        conn.execute("UPDATE coupons SET status='void' WHERE id=?", (coupon_id,))
        conn.commit()
        flash("کوپن باطل شد.", "success")
    conn.close()
    return redirect(url_for("admin") + f"?code={cp['code'] if cp else ''}#tab-coupons")


@app.route("/admin/order/<int:order_id>/approve", methods=["POST"])
@admin_required
def admin_approve(order_id):
    conn = get_db()
    o = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    if not o or o["status"] != "pending":
        conn.close()
        flash("سفارش قابل تأیید نیست.", "error")
        return redirect(url_for("admin"))
    code = gen_code("HRM")
    while conn.execute("SELECT 1 FROM coupons WHERE code=?", (code,)).fetchone():
        code = gen_code("HRM")
    conn.execute(
        "INSERT INTO coupons (code, user_id, order_id, status) VALUES (?,?,?,?)",
        (code, o["user_id"], o["id"], "active"),
    )
    conn.execute(
        "UPDATE orders SET status='issued', coupon_code=? WHERE id=?",
        (code, o["id"]),
    )
    earned = calc_points(o["total"])
    conn.execute(
        "UPDATE users SET points = COALESCE(points,0) + ? WHERE id=?",
        (earned, o["user_id"]),
    )
    conn.commit()
    u = conn.execute("SELECT * FROM users WHERE id=?", (o["user_id"],)).fetchone()
    conn.close()
    if earned > 0 and u and (u["points"] or 0) >= REWARD_THRESHOLD:
        flash(
            f"پرداخت تأیید شد، کوپن {code} صادر شد 🍪 {earned} امتیاز اضافه شد و {u['name']} به کوکی رایگان رسید!",
            "success",
        )
    elif earned > 0:
        flash(f"پرداخت تأیید شد، کوپن {code} صادر شد و {earned} امتیاز اضافه شد.", "success")
    else:
        flash(f"پرداخت تأیید شد و کوپن {code} صادر شد.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/order/<int:order_id>/reject", methods=["POST"])
@admin_required
def admin_reject(order_id):
    conn = get_db()
    o = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    if o and o["status"] == "pending":
        conn.execute("UPDATE orders SET status='rejected' WHERE id=?", (order_id,))
        conn.commit()
        flash("سفارش رد شد.", "success")
    conn.close()
    return redirect(url_for("admin"))


@app.route("/admin/product/add", methods=["POST"])
@admin_required
def admin_product_add():
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip() or "عمومی"
    price_raw = to_latin(request.form.get("price", "0")).replace(",", "").replace("٬", "").strip()
    emoji = request.form.get("emoji", "espresso").strip() or "espresso"
    stock_raw = to_latin(request.form.get("stock", "10")).strip()
    ingredients = request.form.get("ingredients", "").strip()
    description = request.form.get("description", "").strip()
    try:
        price = int(price_raw)
        stock = max(0, int(stock_raw))
    except ValueError:
        flash("قیمت یا موجودی نامعتبر.", "error")
        return redirect(url_for("admin"))
    if not name or price <= 0:
        flash("نام و قیمت معتبر وارد کنید.", "error")
        return redirect(url_for("admin"))

    image_name = ""
    f = request.files.get("image")
    if f and f.filename and allowed_file(f.filename):
        safe = secure_filename(f.filename)
        image_name = f"p_{int(datetime.now().timestamp())}_{safe}"
        f.save(os.path.join(app.config["PRODUCT_IMG_FOLDER"], image_name))

    conn = get_db()
    conn.execute(
        "INSERT INTO products (name, category, price, emoji, stock, ingredients, description, image) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (name, category, price, emoji, stock, ingredients, description, image_name),
    )
    conn.commit()
    conn.close()
    flash("محصول اضافه شد.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/product/<int:pid>/update", methods=["POST"])
@admin_required
def admin_product_update(pid):
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    price_raw = to_latin(request.form.get("price", "")).replace(",", "").replace("٬", "").strip()
    emoji = request.form.get("emoji", "").strip() or "espresso"
    stock_raw = to_latin(request.form.get("stock", "0")).strip()
    ingredients = request.form.get("ingredients", "").strip()
    description = request.form.get("description", "").strip()
    active = 1 if request.form.get("active") else 0
    try:
        price = int(price_raw)
        stock = max(0, int(stock_raw))
    except ValueError:
        flash("قیمت یا موجودی نامعتبر.", "error")
        return redirect(url_for("admin"))

    conn = get_db()
    old = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    if not old:
        conn.close()
        flash("محصول پیدا نشد.", "error")
        return redirect(url_for("admin"))

    image_name = old["image"] or ""
    f = request.files.get("image")
    if f and f.filename and allowed_file(f.filename):
        safe = secure_filename(f.filename)
        image_name = f"p_{int(datetime.now().timestamp())}_{safe}"
        f.save(os.path.join(app.config["PRODUCT_IMG_FOLDER"], image_name))

    conn.execute(
        "UPDATE products SET name=?, category=?, price=?, emoji=?, active=?, stock=?, "
        "ingredients=?, description=?, image=? WHERE id=?",
        (name, category, price, emoji, active, stock, ingredients, description, image_name, pid),
    )
    conn.commit()
    conn.close()
    flash(f"محصول «{name}» به‌روزرسانی شد ✅", "success")
    return redirect(url_for("admin"))


@app.route("/admin/product/<int:pid>/stock/<action>", methods=["POST"])
@admin_required
def admin_product_stock(pid, action):
    conn = get_db()
    p = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    if not p:
        conn.close()
        flash("محصول پیدا نشد.", "error")
        return redirect(url_for("admin"))
    new_stock = p["stock"]
    if action == "inc":
        new_stock += 1
    elif action == "dec":
        new_stock = max(0, new_stock - 1)
    conn.execute("UPDATE products SET stock=? WHERE id=?", (new_stock, pid))
    conn.commit()
    conn.close()
    flash(f"موجودی «{p['name']}» = {new_stock}", "success")
    return redirect(url_for("admin"))


@app.route("/admin/product/<int:pid>/delete", methods=["POST"])
@admin_required
def admin_product_delete(pid):
    conn = get_db()
    conn.execute("DELETE FROM products WHERE id=?", (pid,))
    conn.commit()
    conn.close()
    flash("محصول حذف شد.", "success")
    return redirect(url_for("admin"))


@app.route("/uploads/<path:filename>")
@admin_required
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/product-image/<path:filename>")
def product_image(filename):
    return send_from_directory(app.config["PRODUCT_IMG_FOLDER"], filename)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(debug=False, host="0.0.0.0", port=port)