import re


def is_valid_order_number(order_number: str) -> bool:
    if not isinstance(order_number, str):
        return False

    return bool(re.fullmatch(r"[0-9]+", order_number))
