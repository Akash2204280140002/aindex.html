"""Simple concurrent simulation script for 100+ customers placing orders."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import random

from restaurant_app import create_app
from restaurant_app.extensions import db
from restaurant_app.models import Order, Restaurant


def place_order(app, restaurant_id: int, idx: int):
    with app.app_context():
        order = Order(
            restaurant_id=restaurant_id,
            table_number=str(random.randint(1, 30)),
            customer_name=f"LoadCustomer{idx}",
            item_name=random.choice(["Burger", "Pizza", "Pasta", "Salad"]),
            quantity=random.randint(1, 4),
        )
        db.session.add(order)
        db.session.commit()


def main(total_customers: int = 120):
    app = create_app()
    with app.app_context():
        restaurant = Restaurant.query.filter_by(is_enabled=True).first()
        if not restaurant:
            raise RuntimeError("No enabled restaurant available")

    futures = []
    with ThreadPoolExecutor(max_workers=20) as executor:
        for i in range(total_customers):
            futures.append(executor.submit(place_order, app, restaurant.id, i + 1))

        for future in as_completed(futures):
            future.result()

    print(f"Completed simulation for {total_customers} customers.")


if __name__ == "__main__":
    main()
