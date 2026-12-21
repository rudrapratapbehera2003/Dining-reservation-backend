import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

from flask import current_app, session

from auth.db_handler import AuthDbHandler
from notifications.email_helper import NotificationEngine


VERIFICATION_COLLECTION = "email_verification_codes"
VERIFICATION_TTL_MINUTES = 10


class AuthHandler:
    @staticmethod
    def hash_password(password):
        salt = current_app.config.get("SECRET_KEY") or os.environ.get("SECRET_KEY")
        if not salt:
            raise ValueError("SECRET_KEY is not configured.")
        return hashlib.sha256((password + salt).encode("utf-8")).hexdigest()

    @staticmethod
    def _verification_collection():
        db_handler = AuthDbHandler()
        return db_handler.db.get_database(db_handler._get_db_name())[VERIFICATION_COLLECTION]

    @staticmethod
    def validate_payload(data, is_login=False):
        errors = {}
        email = data.get("email")
        password = data.get("password")

        if not isinstance(email, str) or "@" not in email:
            errors["email"] = "Valid email is required."
        if not is_login and password is not None and (
            not isinstance(password, str) or len(password) < 8
        ):
            errors["password"] = "Password must be at least 8 characters long."
        if is_login and (not isinstance(password, str) or len(password) < 6):
            errors["password"] = "Password must be at least 6 characters long."
        if not is_login:
            if not isinstance(data.get("name"), str) or not data["name"].strip():
                errors["name"] = "Name is required."
            if not isinstance(data.get("phone"), str) or not data["phone"].strip():
                errors["phone"] = "Phone number is required."
        return errors

    @classmethod
    def send_email_verification_code(cls, data):
        email = str(data.get("email", "")).strip().lower()
        if not email or "@" not in email:
            return {"success": False, "message": "Enter a valid email address."}, 400

        db_handler = AuthDbHandler()
        if db_handler.get_user_by_email(email):
            return {"success": False, "message": "An account with this email already exists."}, 409

        collection = cls._verification_collection()
        now = datetime.now(timezone.utc)
        existing = collection.find_one({"email": email})
        if existing and existing.get("last_sent_at"):
            last_sent = existing["last_sent_at"]
            if last_sent.tzinfo is None:
                last_sent = last_sent.replace(tzinfo=timezone.utc)
            if (now - last_sent).total_seconds() < 60:
                return {"success": False, "message": "Please wait one minute before requesting another code."}, 429

        code = f"{secrets.randbelow(1_000_000):06d}"
        secret = current_app.config.get("SECRET_KEY", "")
        code_hash = hmac.new(secret.encode(), f"{email}:{code}".encode(), hashlib.sha256).hexdigest()
        expires_at = now + timedelta(minutes=VERIFICATION_TTL_MINUTES)
        collection.update_one(
            {"email": email},
            {"$set": {
                "email": email,
                "code_hash": code_hash,
                "expires_at": expires_at,
                "last_sent_at": now,
                "verified_at": None,
                "attempts": 0,
            }},
            upsert=True,
        )

        delivered = NotificationEngine.send_verification_code(
            recipient_email=email,
            user_name=(data.get("name") or "there").strip(),
            verification_code=code,
            expires_minutes=VERIFICATION_TTL_MINUTES,
        )
        if not delivered:
            collection.delete_one({"email": email})
            return {
                "success": False,
                "message": "We could not send the verification email. Please check the mail server configuration and try again.",
            }, 503

        return {
            "success": True,
            "message": "A verification code has been sent to your email address.",
            "expires_in_minutes": VERIFICATION_TTL_MINUTES,
        }, 200

    @classmethod
    def verify_email_code(cls, data):
        email = str(data.get("email", "")).strip().lower()
        code = str(data.get("code", "")).strip()
        if not email or len(code) != 6 or not code.isdigit():
            return {"success": False, "message": "Enter the six-digit code sent to your email."}, 400

        collection = cls._verification_collection()
        record = collection.find_one({"email": email})
        now = datetime.now(timezone.utc)
        if not record:
            return {"success": False, "message": "Request a verification code first."}, 404

        expires_at = record.get("expires_at")
        if expires_at and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if not expires_at or expires_at <= now:
            collection.delete_one({"email": email})
            return {"success": False, "message": "The verification code has expired. Request a new one."}, 410

        if int(record.get("attempts", 0)) >= 5:
            collection.delete_one({"email": email})
            return {"success": False, "message": "Too many incorrect attempts. Request a new code."}, 429

        secret = current_app.config.get("SECRET_KEY", "")
        expected = hmac.new(secret.encode(), f"{email}:{code}".encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, record.get("code_hash", "")):
            collection.update_one({"email": email}, {"$inc": {"attempts": 1}})
            return {"success": False, "message": "The verification code is incorrect."}, 400

        collection.update_one(
            {"email": email},
            {"$set": {"verified_at": now}},
        )
        return {"success": True, "message": "Email verified successfully. You can now complete your registration."}, 200

    @classmethod
    def register_user(cls, data):
        errors = cls.validate_payload(data, is_login=False)
        if errors:
            return {"success": False, "errors": errors}, 400

        email = data["email"].strip().lower()
        db_handler = AuthDbHandler()
        if db_handler.get_user_by_email(email):
            return {"success": False, "message": "Email is already registered."}, 409

        collection = cls._verification_collection()
        verification = collection.find_one({"email": email})
        now = datetime.now(timezone.utc)
        verified_at = (verification or {}).get("verified_at")
        if verified_at and verified_at.tzinfo is None:
            verified_at = verified_at.replace(tzinfo=timezone.utc)
        if not verified_at or now - verified_at > timedelta(minutes=VERIFICATION_TTL_MINUTES):
            return {"success": False, "message": "Verify your email address before creating an account."}, 403

        user_doc = {
            "name": data["name"].strip(),
            "email": email,
            "password": cls.hash_password(data["password"]),
            "phone": data["phone"].strip(),
            "role": "customer",
            "email_verified": True,
            "email_verified_at": verified_at,
        }
        user_id = db_handler.create_user(user_doc)
        collection.delete_one({"email": email})
        return {
            "success": True,
            "message": "Your email is verified and your account has been created successfully.",
            "user_id": user_id,
        }, 201

    @classmethod
    def login_user(cls, data):
        errors = cls.validate_payload(data, is_login=True)
        if errors:
            return {"success": False, "errors": errors}, 400

        email = data["email"].strip().lower()
        user = AuthDbHandler().get_user_by_email(email)
        if not user or user.get("password") != cls.hash_password(data["password"]):
            return {"success": False, "message": "Invalid email or password."}, 401

        role = str(user.get("role", "customer")).strip().lower()
        db_name = session.get("DB_NAME")
        session.clear()
        if db_name:
            session["DB_NAME"] = db_name
        session["user_id"] = str(user["_id"])
        session["role"] = role
        session["user_email"] = user.get("email")
        session["user_name"] = user.get("name")
        session["phone"] = user.get("phone")

        return {
            "success": True,
            "message": "Login successful.",
            "user": {
                "id": str(user["_id"]),
                "name": user.get("name", ""),
                "email": user.get("email", ""),
                "phone": user.get("phone", ""),
                "role": role,
            },
        }, 200

    @staticmethod
    def logout_user():
        session.clear()
        return {"success": True, "message": "Logged out successfully."}, 200
