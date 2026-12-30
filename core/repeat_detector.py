import hashlib
import re
from datetime import datetime, timedelta


def clean_message(message: str) -> str:
    message = message.lower()
    message = re.sub(r"[^a-z0-9\s]", "", message)
    message = re.sub(r"\s+", " ", message)
    return message.strip()


def generate_message_hash(message: str) -> str:
    cleaned_message = clean_message(message)
    return hashlib.sha256(cleaned_message.encode()).hexdigest()


def is_similar_message(message1: str, message2: str) -> bool:
    cleaned1 = clean_message(message1)
    cleaned2 = clean_message(message2)

    if not cleaned1 or not cleaned2:
        return False

    words1 = set(cleaned1.split())
    words2 = set(cleaned2.split())

    similarity = len(words1 & words2) / len(words1 | words2)

    return similarity >= 0.7


def detect_repeat_ticket(
    customer_id: str,
    order_number: str,
    message: str,
    existing_tickets: list,
    current_time: datetime,
) -> dict:
    message_hash = generate_message_hash(message)
    cutoff_time = current_time - timedelta(hours=48)

    for ticket in existing_tickets:
        if ticket.customer_id != customer_id:
            continue

        if ticket.order_number != order_number:
            continue

        if not cutoff_time <= ticket.created_at <= current_time:
            continue

        existing_hash = generate_message_hash(ticket.message)

        if message_hash == existing_hash:
            return {
                "is_repeat": True,
                "reason": "Exact duplicate message found for same customer and order within 48 hours",
            }

        if is_similar_message(message, ticket.message):
            return {
                "is_repeat": True,
                "reason": "Similar message found for same customer and order within 48 hours",
            }

    return {
        "is_repeat": False,
        "reason": "No repeat ticket found for same customer and order within 48 hours",
    }
