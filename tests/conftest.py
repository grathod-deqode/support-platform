import os
from decimal import Decimal

import pytest
from dotenv import load_dotenv
from sqlalchemy import delete, create_engine
from sqlalchemy.orm import Session

from app.main import app
from database.connection import get_db
from database.models import (
    AuditLogModel,
    IdCounterModel,
    IdempotencyRecordModel,
    OrderModel,
    RefundProposalModel,
)


load_dotenv()

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL environment variable is not set")

test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
)


@pytest.fixture(autouse=True)
def db_session():
    connection = test_engine.connect()

    connection.execute(
        delete(IdempotencyRecordModel).where(
            IdempotencyRecordModel.operation == "create_refund_proposal"
        )
    )
    connection.execute(
        delete(AuditLogModel).where(AuditLogModel.resource == "refund_proposal")
    )
    connection.execute(delete(RefundProposalModel))
    connection.execute(delete(OrderModel).where(OrderModel.order_number == "4512"))
    connection.commit()

    transaction = connection.begin()
    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    db.add(
        OrderModel(
            order_number="4512",
            customer_id="C101",
            product_name="Wireless Headphones",
            quantity=1,
            total_amount=Decimal("1200.00"),
            order_status="delivered",
        )
    )

    counter = db.get(IdCounterModel, "refund_proposal")
    counter.value = 0
    db.flush()

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        yield db
    finally:
        app.dependency_overrides.pop(get_db, None)
        db.close()

        if transaction.is_active:
            transaction.rollback()

        connection.close()
