import hashlib
import os
from auth.db_handler import AuthDbHandler
from flask import  session

class AuthHandler:
    @staticmethod
    def hash_password(password):
        salt = os.environ.get("SECRET_KEY")
        if not salt:
            raise ValueError("SECRET_KEY is not set in the environment variables.")
        return hashlib.sha256((password + salt).encode('utf-8')).hexdigest()

    @staticmethod
    def validate_payload(data, is_login=False):
        errors = {}
        if not data.get("email") or "@" not in data.get("email", ""):
            errors["email"] = "Valid email is required."
        if not data.get("password") or len(data.get("password", "")) < 6:
            errors["password"] = "Password must be at least 6 characters long."
        if not is_login and (not data.get("name") or not isinstance(data.get("name"), str)):
            errors["name"] = "Name is required."
        return errors

    @classmethod
    def register_user(cls, data):
        errors = cls.validate_payload(data, is_login=False)
        if errors:
            return {"success": False, "errors": errors}, 400

        db_handler = AuthDbHandler()
        existing_user = db_handler.get_user_by_email(data["email"])
        if existing_user:
            return {"success": False, "message": "Email is already registered."}, 409

        hashed_password = cls.hash_password(data["password"])
        user_doc = {
            "name": data["name"],
            "email": data["email"],
            "password": hashed_password,
            "phone": data["phone"],
            "role": "customer"
        }

        user_id = db_handler.create_user(user_doc)
        return {"success": True, "message": "User registered successfully.", "user_id": user_id}, 201

    @classmethod
    def login_user(cls, data):
        errors = cls.validate_payload(data, is_login=True)
        if errors:
            return {"success": False, "errors": errors}, 400

        db_handler = AuthDbHandler()
        user = db_handler.get_user_by_email(data["email"])
        if not user or user["password"] != cls.hash_password(data["password"]):
            return {"success": False, "message": "Invalid email or password."}, 401

            # -------------------------------------------------------------
            # Store user info in Flask session upon successful login
            # -------------------------------------------------------------
        session["user_id"] = str(user["_id"])
        session["role"] = user.get("role", "customer")  # defaults to customer if role isn't set
        session["user_email"] = user.get("email")
        session["phone"] = user.get("phone")

        return {
            "success": True,
            "message": "Login successful.",
            "user": {
                "id": str(user["_id"]),
                "name": user["name"],
                "email": user["email"],
                "role": user.get("role", "customer")
            }
        }, 200

    @staticmethod
    def logout_user():
        # Clear the session on logout
        session.clear()
        return {"success": True, "message": "Logged out successfully."}, 200