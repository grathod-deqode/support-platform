from decimal import Decimal

from database.connection import SessionLocal
from database.models import OrderModel


def seed_orders() -> None:
    db = SessionLocal()

    try:
        existing_order = db.get(OrderModel, "4512")

        if existing_order is not None:
            print("Sample order 4512 already exists")
            return

        order = OrderModel(
            order_number="4512",
            customer_id="C101",
            product_name="Wireless Headphones",
            quantity=1,
            total_amount=Decimal("1200.00"),
            order_status="delivered",
        )

        db.add(order)
        db.commit()

        print("Sample order 4512 inserted successfully")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_orders()
