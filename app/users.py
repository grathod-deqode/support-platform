from app.auth import get_password_hash


USERS = {
    "C101": {
        "user_id": "C101",
        "password_hash": get_password_hash("Customer@123"),
        "role": "customer",
    },
    "AGENT101": {
        "user_id": "AGENT101",
        "password_hash": get_password_hash("Agent@123"),
        "role": "agent",
    },
    "APPROVER101": {
        "user_id": "APPROVER101",
        "password_hash": get_password_hash("Approver@123"),
        "role": "approver",
    },
    "ADMIN101": {
        "user_id": "ADMIN101",
        "password_hash": get_password_hash("Admin@123"),
        "role": "admin",
    },
}


def get_user(user_id: str) -> dict | None:
    return USERS.get(user_id)


def verify_user_credentials(user_id: str, password: str) -> dict | None:
    from app.auth import verify_password

    user = get_user(user_id)

    if user is None:
        return None

    if not verify_password(password, user["password_hash"]):
        return None

    return user
