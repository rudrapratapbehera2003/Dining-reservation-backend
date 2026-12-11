from bson.errors import InvalidId
from flask import session

from auth.db_handler import AuthDbHandler


def is_admin_session():
    """Authorize using the current MongoDB user document, never a client role."""
    user_id = session.get("user_id")
    if not user_id:
        return False

    try:
        user = AuthDbHandler().get_user_by_id(user_id)
    except (InvalidId, TypeError, ValueError):
        return False

    if isinstance(user, list):
        user = user[0] if user else None
    if not isinstance(user, dict):
        return False

    role = str(user.get("role", "")).strip().lower()
    # Refresh the session role from the database on every admin check.
    session["role"] = role
    return role == "admin"
