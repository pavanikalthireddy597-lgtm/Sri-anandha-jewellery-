import os, uuid, secrets
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from boto3.dynamodb.conditions import Attr
from database import db

load_dotenv()
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("FLASK_SECRET_KEY", "development-only-change-me"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
)

def current_user():
    email = session.get("email")
    return db.get("Users", "email", email) if email else None

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = current_user()
        if not user or user.get("role") != "admin":
            abort(403)
        return fn(*args, **kwargs)
    return wrapped

def user_list(table):
    return db.get(table, "email", session["email"]) or {"email": session["email"], "items": []}

@app.context_processor
def inject_user():
    return {"logged_user": current_user()}

@app.route("/")
def home():
    products = [p for p in db.scan("Products") if p.get("active", True)]
    return render_template("index.html", products=products[:6])

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or "@" not in email or len(password) < 8:
            flash("Enter your name, a valid email and a password of at least 8 characters.", "danger")
        elif db.get("Users", "email", email):
            flash("An account with that email already exists.", "danger")
        else:
            admin_email = os.getenv("ADMIN_EMAIL", "").lower()
            user = {"email": email, "name": name,
                    "password_hash": generate_password_hash(password),
                    "role": "admin" if email == admin_email else "customer",
                    "created_at": datetime.now(timezone.utc).isoformat()}
            db.put("Users", user)
            session.clear()
            session["email"] = email
            flash("Welcome! Your account has been created.", "success")
            return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = db.get("Users", "email", email)
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session["email"] = email
            return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.", "info")
    return redirect(url_for("home"))

@app.route("/products")
def products():
    items = [p for p in db.scan("Products") if p.get("active", True)]
    category = request.args.get("category")
    if category:
        items = [p for p in items if p.get("category") == category]
    return render_template("products.html", products=items)

@app.route("/product/<product_id>")
def product_detail(product_id):
    product = db.get("Products", "product_id", product_id)
    if not product or not product.get("active", True):
        abort(404)
    return render_template("product_detail.html", product=product)

@app.route("/wishlist")
@login_required
def wishlist():
    saved = user_list("Wishlists").get("items", [])
    products = [db.get("Products", "product_id", pid) for pid in saved]
    return render_template("wishlist.html", products=[p for p in products if p])

@app.route("/wishlist/add/<product_id>", methods=["POST"])
@login_required
def wishlist_add(product_id):
    if not db.get("Products", "product_id", product_id):
        abort(404)
    data = user_list("Wishlists")
    data["items"] = list(set(data.get("items", []) + [product_id]))
    db.put("Wishlists", data)
    flash("Added to wishlist.", "success")
    return redirect(request.referrer or url_for("products"))

@app.route("/wishlist/remove/<product_id>", methods=["POST"])
@login_required
def wishlist_remove(product_id):
    data = user_list("Wishlists")
    data["items"] = [x for x in data.get("items", []) if x != product_id]
    db.put("Wishlists", data)
    return redirect(url_for("wishlist"))

@app.route("/cart")
@login_required
def cart():
    data = user_list("Carts")
    lines, total = [], 0
    for pid, qty in data.get("items", {}).items():
        p = db.get("Products", "product_id", pid)
        if p:
            qty = max(1, min(int(qty), 20))
            lines.append({"product": p, "qty": qty, "line_total": p["price"] * qty})
            total += p["price"] * qty
    return render_template("cart.html", lines=lines, total=total)

@app.route("/cart/add/<product_id>", methods=["POST"])
@login_required
def cart_add(product_id):
    if not db.get("Products", "product_id", product_id):
        abort(404)
    data = user_list("Carts")
    items = data.get("items", {})
    items[product_id] = min(20, int(items.get(product_id, 0)) + 1)
    data["items"] = items
    db.put("Carts", data)
    flash("Added to cart.", "success")
    return redirect(request.referrer or url_for("products"))

@app.route("/cart/remove/<product_id>", methods=["POST"])
@login_required
def cart_remove(product_id):
    data = user_list("Carts")
    data["items"] = {k:v for k,v in data.get("items", {}).items() if k != product_id}
    db.put("Carts", data)
    return redirect(url_for("cart"))

QUIZ = [
    {"q":"Which motif is commonly associated with traditional temple jewelry?",
     "choices":["Deity-inspired motifs","Snowflakes","Geometric road signs"],"answer":0},
    {"q":"What is a haram in South Indian jewelry?",
     "choices":["A long necklace","A ring","An anklet"],"answer":0},
    {"q":"What is a vaddanam traditionally worn around?",
     "choices":["Waist","Wrist","Neck"],"answer":0},
    {"q":"Jhumkas are traditionally a type of what?",
     "choices":["Earrings","Bangles","Waist belt"],"answer":0},
    {"q":"Manga designs are inspired by which shape?",
     "choices":["Mango","Star","Leaf only"],"answer":0},
]
@app.route("/quiz", methods=["GET", "POST"])
@login_required
def quiz():
    if request.method == "POST":
        score = sum(1 for i, q in enumerate(QUIZ) if request.form.get(f"q{i}") == str(q["answer"]))
        if score >= 4:
            coupon_id = "SAJ-" + secrets.token_hex(4).upper()
            coupon = {"coupon_id": coupon_id, "email": session["email"], "discount": 10,
                      "used": False, "created_at": datetime.now(timezone.utc).isoformat()}
            db.put("Coupons", coupon)
            flash(f"Congratulations! You scored {score}/5. Your 10% coupon is {coupon_id}.", "success")
        else:
            flash(f"You scored {score}/5. You need 4 correct answers to earn the coupon. Try again!", "warning")
        return redirect(url_for("dashboard"))
    return render_template("quiz.html", questions=QUIZ)

@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    coupons = db.scan("Coupons", Attr("email").eq(session["email"]))
    orders = db.scan("Orders", Attr("email").eq(session["email"]))
    return render_template("dashboard.html", user=user, coupons=coupons, orders=orders)

@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    data = user_list("Carts")
    lines, subtotal = [], 0
    for pid, qty in data.get("items", {}).items():
        p = db.get("Products", "product_id", pid)
        if p:
            qty = max(1, min(int(qty), 20))
            lines.append({"product":p, "qty":qty})
            subtotal += p["price"] * qty
    if not lines:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("cart"))
    if request.method == "POST":
        coupon_code = request.form.get("coupon", "").strip().upper()
        discount = 0
        if coupon_code:
            coupon = db.get("Coupons", "coupon_id", coupon_code)
            if not coupon or coupon.get("email") != session["email"] or coupon.get("used"):
                flash("That coupon is invalid or already used.", "danger")
                return redirect(url_for("checkout"))
            discount = int(subtotal * coupon["discount"] / 100)
            coupon["used"] = True
            coupon["used_at"] = datetime.now(timezone.utc).isoformat()
            db.put("Coupons", coupon)
        order = {"order_id": str(uuid.uuid4()), "email": session["email"],
                 "items": [{"product_id":x["product"]["product_id"], "name":x["product"]["name"],
                            "price":x["product"]["price"], "qty":x["qty"]} for x in lines],
                 "subtotal": subtotal, "discount": discount, "total": subtotal-discount,
                 "status": "Placed", "created_at": datetime.now(timezone.utc).isoformat()}
        db.put("Orders", order)
        db.put("Carts", {"email":session["email"], "items":{}})
        flash("Your order has been placed. This demo does not process payments.", "success")
        return redirect(url_for("dashboard"))
    return render_template("checkout.html", lines=lines, subtotal=subtotal)

@app.route("/admin")
@login_required
@admin_required
def admin():
    products = db.scan("Products")
    orders = db.scan("Orders")
    users = db.scan("Users")
    return render_template("admin.html", products=products, orders=orders, users=users)

@app.route("/admin/product/add", methods=["POST"])
@login_required
@admin_required
def admin_add_product():
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    description = request.form.get("description", "").strip()
    try:
        price = int(request.form.get("price", "0"))
    except ValueError:
        price = 0
    image_url = request.form.get("image_url", "").strip()
    if not name or not category or price <= 0:
        flash("Enter valid product details and a positive price.", "danger")
    else:
        db.put("Products", {"product_id":str(uuid.uuid4()), "name":name, "category":category,
                            "description":description, "price":price, "image_url":image_url, "active":True})
        flash("Product added.", "success")
    return redirect(url_for("admin"))

@app.errorhandler(403)
def forbidden(e):
    return render_template("message.html", title="Access denied", message="You do not have permission to view this page."), 403

@app.errorhandler(404)
def not_found(e):
    return render_template("message.html", title="Not found", message="The requested page or product was not found."), 404

if __name__ == "__main__":
    app.run(debug=True)
