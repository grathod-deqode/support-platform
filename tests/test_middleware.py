import logging
from uuid import UUID

from fastapi.testclient import TestClient

from app.main import app
from app.middleware import RequestIdFilter, request_id_var


client = TestClient(app)


def test_health_response_contains_valid_request_id():
    response = client.get("/health")

    assert response.status_code == 200

    request_id = response.headers.get("X-Request-ID")

    assert request_id is not None
    UUID(request_id)


def test_each_request_gets_unique_request_id():
    first_response = client.get("/health")
    second_response = client.get("/health")

    first_request_id = first_response.headers.get("X-Request-ID")
    second_request_id = second_response.headers.get("X-Request-ID")

    assert first_request_id is not None
    assert second_request_id is not None
    assert first_request_id != second_request_id


def test_request_id_filter_adds_request_id_to_log_record():
    request_id = "test-request-123"
    token = request_id_var.set(request_id)

    try:
        log_record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="Test log message",
            args=(),
            exc_info=None,
        )

        request_filter = RequestIdFilter()
        result = request_filter.filter(log_record)

        assert result is True
        assert log_record.request_id == request_id

    finally:
        request_id_var.reset(token)
