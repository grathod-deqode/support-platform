import pytest

from core.validators import is_valid_order_number


@pytest.mark.parametrize(
    "order_number",
    ["4512", "10001", "0004512", "999999"],
)
def test_valid_order_numbers(order_number):
    assert is_valid_order_number(order_number) is True


@pytest.mark.parametrize(
    "order_number",
    [
        "ORD-4512",
        "45A12",
        "45-12",
        "",
        " ",
        "4512 ",
        " 4512",
    ],
)
def test_invalid_order_numbers(order_number):
    assert is_valid_order_number(order_number) is False


@pytest.mark.parametrize(
    "order_number",
    [None, 4512, 45.12],
)
def test_non_string_order_numbers(order_number):
    assert is_valid_order_number(order_number) is False
