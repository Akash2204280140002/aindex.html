from datetime import date, datetime

from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from .config import Config
from .extensions import db, login_manager, migrate
from .models import (
    Order,
    OrderStatus,
    Restaurant,
    Role,
    User,
    create_demo_restaurants,
    enforce_license_rules,
    seed_super_admin,
    seed_restaurant_admin,
)


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    register_routes(app)

    with app.app_context():
        db.create_all()
        seed_super_admin()
        create_demo_restaurants()
        seed_restaurant_admin()
        enforce_license_rules()

    return app


def _can_access_restaurant(restaurant_id: int) -> bool:
    if current_user.role == Role.SUPER_ADMIN.value:
        return True
    return current_user.restaurant_id == restaurant_id


def register_routes(app: Flask) -> None:
    @app.route("/")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form["email"]
            password = request.form["password"]
            user = User.query.filter_by(email=email).first()
            if user and user.check_password(password):
                login_user(user)
                return redirect(url_for("dashboard"))
            flash("Invalid credentials.", "danger")
        return render_template("login.html")

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        enforce_license_rules()
        if current_user.role == Role.SUPER_ADMIN.value:
            restaurants = Restaurant.query.order_by(Restaurant.id.asc()).all()
            return render_template("super_dashboard.html", restaurants=restaurants, today=date.today())

        restaurant = Restaurant.query.get_or_404(current_user.restaurant_id)
        orders = (
            Order.query.filter_by(restaurant_id=restaurant.id)
            .order_by(Order.created_at.desc())
            .limit(50)
            .all()
        )
        return render_template(
            "restaurant_dashboard.html", restaurant=restaurant, orders=orders, OrderStatus=OrderStatus
        )

    @app.post("/super/license/<int:restaurant_id>/toggle")
    @login_required
    def toggle_license(restaurant_id: int):
        if current_user.role != Role.SUPER_ADMIN.value:
            return jsonify({"error": "Unauthorized"}), 403

        restaurant = Restaurant.query.get_or_404(restaurant_id)
        restaurant.is_enabled = not restaurant.is_enabled
        db.session.commit()
        return redirect(url_for("dashboard"))

    @app.post("/super/license/<int:restaurant_id>/extend")
    @login_required
    def extend_license(restaurant_id: int):
        if current_user.role != Role.SUPER_ADMIN.value:
            return jsonify({"error": "Unauthorized"}), 403

        days = int(request.form.get("days", 30))
        restaurant = Restaurant.query.get_or_404(restaurant_id)
        base_date = max(restaurant.license_end_date, date.today())
        restaurant.license_end_date = base_date.fromordinal(base_date.toordinal() + days)
        restaurant.is_enabled = True
        db.session.commit()
        return redirect(url_for("dashboard"))

    @app.post("/restaurant/<int:restaurant_id>/orders")
    @login_required
    def create_order(restaurant_id: int):
        if not _can_access_restaurant(restaurant_id):
            return jsonify({"error": "Unauthorized"}), 403

        restaurant = Restaurant.query.get_or_404(restaurant_id)
        if not restaurant.is_enabled:
            return jsonify({"error": "License inactive"}), 403

        data = request.form
        order = Order(
            restaurant_id=restaurant_id,
            table_number=data["table_number"],
            customer_name=data["customer_name"],
            item_name=data["item_name"],
            quantity=int(data.get("quantity", 1)),
        )
        db.session.add(order)
        db.session.commit()
        return redirect(url_for("dashboard"))

    @app.post("/restaurant/<int:restaurant_id>/orders/<int:order_id>/status")
    @login_required
    def update_order_status(restaurant_id: int, order_id: int):
        if not _can_access_restaurant(restaurant_id):
            return jsonify({"error": "Unauthorized"}), 403

        order = Order.query.filter_by(id=order_id, restaurant_id=restaurant_id).first_or_404()
        status = request.form.get("status", OrderStatus.NEW.value)
        allowed = {s.value for s in OrderStatus}
        if status not in allowed:
            return jsonify({"error": "Invalid status"}), 400

        order.status = status
        db.session.commit()
        return redirect(url_for("dashboard"))

    @app.get("/api/kot/<int:restaurant_id>")
    @login_required
    def kot_queue(restaurant_id: int):
        if not _can_access_restaurant(restaurant_id):
            return jsonify({"error": "Unauthorized"}), 403

        kot_items = (
            Order.query.filter(
                Order.restaurant_id == restaurant_id,
                Order.status.in_([OrderStatus.NEW.value, OrderStatus.IN_KITCHEN.value]),
            )
            .order_by(Order.created_at.asc())
            .all()
        )
        return jsonify(
            [
                {
                    "id": row.id,
                    "table": row.table_number,
                    "customer": row.customer_name,
                    "item": row.item_name,
                    "qty": row.quantity,
                    "status": row.status,
                    "created_at": row.created_at.isoformat(),
                }
                for row in kot_items
            ]
        )

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "time": datetime.utcnow().isoformat()})
