from __future__ import annotations

from datetime import date, datetime, timedelta
from enum import Enum

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager


class Role(Enum):
    SUPER_ADMIN = "super_admin"
    RESTAURANT_ADMIN = "restaurant_admin"
    STAFF = "staff"


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False)
    restaurant_id = db.Column(db.Integer, db.ForeignKey("restaurants.id"), nullable=True)
    is_active_user = db.Column(db.Boolean, default=True, nullable=False)

    restaurant = db.relationship("Restaurant", back_populates="users")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def is_active(self) -> bool:  # Flask-Login
        return self.is_active_user


class Restaurant(db.Model):
    __tablename__ = "restaurants"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    license_end_date = db.Column(db.Date, nullable=False)
    is_enabled = db.Column(db.Boolean, nullable=False, default=True)
    seating_capacity = db.Column(db.Integer, nullable=False, default=50)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    users = db.relationship("User", back_populates="restaurant", lazy="dynamic")
    orders = db.relationship("Order", back_populates="restaurant", lazy="dynamic")

    @property
    def license_expired(self) -> bool:
        return self.license_end_date < date.today()


class OrderStatus(Enum):
    NEW = "new"
    IN_KITCHEN = "in_kitchen"
    READY = "ready"
    SERVED = "served"
    CLOSED = "closed"


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey("restaurants.id"), nullable=False)
    table_number = db.Column(db.String(20), nullable=False)
    customer_name = db.Column(db.String(120), nullable=False)
    item_name = db.Column(db.String(255), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(20), nullable=False, default=OrderStatus.NEW.value)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    restaurant = db.relationship("Restaurant", back_populates="orders")


@login_manager.user_loader
def load_user(user_id: str):
    return User.query.get(int(user_id))


def seed_super_admin(email: str = "owner@platform.local", password: str = "admin123") -> User:
    existing = User.query.filter_by(email=email).first()
    if existing:
        return existing

    user = User(name="Platform Owner", email=email, role=Role.SUPER_ADMIN.value)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def create_demo_restaurants(total: int = 120) -> None:
    if Restaurant.query.count() > 0:
        return

    for i in range(1, total + 1):
        restaurant = Restaurant(
            name=f"Restaurant {i:03d}",
            seating_capacity=80 + (i % 40),
            license_end_date=date.today() + timedelta(days=(i % 45) - 10),
            is_enabled=True,
        )
        db.session.add(restaurant)
    db.session.commit()


def enforce_license_rules() -> int:
    """Disable restaurants automatically when license is expired.

    Returns number of updated rows.
    """
    updated = 0
    for restaurant in Restaurant.query.all():
        should_enable = not restaurant.license_expired
        if restaurant.is_enabled != should_enable:
            restaurant.is_enabled = should_enable
            updated += 1
    if updated:
        db.session.commit()
    return updated


def seed_restaurant_admin(email: str = "admin1@restaurant.local", password: str = "rest123") -> User:
    existing = User.query.filter_by(email=email).first()
    if existing:
        return existing

    restaurant = Restaurant.query.first()
    if not restaurant:
        raise RuntimeError("No restaurants available to bind restaurant admin")

    user = User(
        name="Restaurant Admin",
        email=email,
        role=Role.RESTAURANT_ADMIN.value,
        restaurant_id=restaurant.id,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user
