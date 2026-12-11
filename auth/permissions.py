from flask import session

from auth.db_handler import AuthDbHandler


def is_admin_session():
    """Validate the signed-in user against MongoDB and normalize role casing."""
    user_id = session.get("user_id")
    if not user_id:
        return False

    user = AuthDbHandler().get_user_by_id(user_id)
    if isinstance(user, list):
        user = user[0] if user else None
    if not isinstance(user, dict):
        return False

    is_admin = str(user.get("role", "")).strip().lower() == "admin"
    if is_admin:
        # Keep legacy sessions created before role normalization working.
        session["role"] = "admin"
    return is_admin
