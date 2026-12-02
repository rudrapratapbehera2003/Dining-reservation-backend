import hashlib
import os

from flask import session

from auth.db_handler import AuthDbHandler


class AuthHandler:
    @staticmethod
    def hash_password(password):
        salt = os.environ.get("SECRET_KEY")
        if not salt:
            raise ValueError("SECRET_KEY is not set in the environment variables.")
        return hashlib.sha256((password + salt).encode("utf-8")).hexdigest()

    @staticmethod
    def validate_payload(data, is_login=False):
        errors = {}
        email = data.get("email")
        password = data.get("password")

        if not isinstance(email, str) or "@" not in email:
            errors["email"] = "Valid email is required."
        if not isinstance(password, str) or len(password) < 6:
            errors["password"] = "Password must be at least 6 characters long."

        if not is_login:
            if not isinstance(data.get("name"), str) or not data["name"].strip():
                errors["name"] = "Name is required."
            if not isinstance(data.get("phone"), str) or not data["phone"].strip():
                errors["phone"] = "Phone number is required."

        return errors

    @classmethod
    def register_user(cls, data):
        errors = cls.validate_payload(data, is_login=False)
        if errors:
            return {"success": False, "errors": errors}, 400

        email = data["email"].strip().lower()
        db_handler = AuthDbHandler()
        existing_user = db_handler.get_user_by_email(email)
        if existing_user:
            return {"success": False, "message": "Email is already registered."}, 409

        hashed_password = cls.hash_password(data["password"])
        user_doc = {
            "name": data["name"].strip(),
            "email": email,
            "password": hashed_password,
            "phone": data["phone"].strip(),
            "role": "customer",
        }

        user_id = db_handler.create_user(user_doc)
        return {
            "success": True,
            "message": "User registered successfully.",
            "user_id": user_id,
        }, 201

    @classmethod
    def login_user(cls, data):
        errors = cls.validate_payload(data, is_login=True)
        if errors:
            return {"success": False, "errors": errors}, 400

        email = data["email"].strip().lower()
        db_handler = AuthDbHandler()
        user = db_handler.get_user_by_email(email)
        if not user or user["password"] != cls.hash_password(data["password"]):
            return {"success": False, "message": "Invalid email or password."}, 401

        session["user_id"] = str(user["_id"])
        session["role"] = user.get("role", "customer")
        session["user_email"] = user.get("email")
        session["user_name"] = user.get("name")
        session["phone"] = user.get("phone")

        return {
            "success": True,
            "message": "Login successful.",
            "user": {
                "id": str(user["_id"]),
                "name": user["name"],
                "email": user["email"],
                "role": user.get("role", "customer"),
            },
        }, 200

    @staticmethod
    def logout_user():
        session.clear()
        return {"success": True, "message": "Logged out successfully."}, 200
