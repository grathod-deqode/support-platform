from datetime import datetime, timedelta

SLA_RULES = {
    "safety": {
        "priority": "critical",
        "response_time": timedelta(hours=1),
    },
    "delivery": {
        "priority": "medium",
        "response_time": timedelta(hours=24),
    },
    "payment": {
        "priority": "high",
        "response_time": timedelta(hours=4),
    },
    "refund": {
        "priority": "medium",
        "response_time": timedelta(hours=24),
    },
}


def calculate_sla(category: str, created_at: datetime) -> dict:
    category = category.lower()

    rule = SLA_RULES.get(category)

    if rule is None:
        return {
            "priority": "normal",
            "response_deadline": created_at + timedelta(hours=48),
            "reason": "Default SLA applied because category has no specific rule",
        }

    response_deadline = created_at + rule["response_time"]

    return {
        "priority": rule["priority"],
        "response_deadline": response_deadline,
        "reason": f"{category} category SLA applied",
    }
