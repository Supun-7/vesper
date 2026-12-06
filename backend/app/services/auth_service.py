"""Authentication persistence and JWT helpers.

The two demo accounts below are intentionally hard-coded for local development.
They must be replaced with a real provisioning flow before any deployment.
"""
import os
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from sqlalchemy import text

from app.db.database import engine


JWT_ALGORITHM = "HS256"
JWT_SECRET = os.getenv("JWT_SECRET", "vesper-development-only-secret-change-before-deployment")
JWT_ACCESS_TOKEN_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "30"))
password_hasher = PasswordHash.recommended()

DEMO_USERS = (
    {
        "email": "admin@vesper.local",
        "display_name": "Vesper Admin",
        "password": "Admin@12345",
        "role": "admin",
    },
    {
        "email": "analyst@vesper.local",
        "display_name": "Demo Analyst",
        "password": "User@12345",
        "role": "user",
    },
)


def public_user(row):
    """Return only fields that are safe to send back to a browser."""
    return {
        "id": row["id"],
        "email": row["email"],
        "display_name": row["display_name"],
        "role": row["role"],
    }


def ensure_demo_users():
    """Insert local demonstration accounts once, without replacing existing users."""
    with engine.begin() as conn:
        for user in DEMO_USERS:
            conn.execute(
                text("""
                    INSERT INTO app_users (email, display_name, password_hash, role)
                    VALUES (:email, :display_name, :password_hash, :role)
                    ON CONFLICT (email) DO NOTHING
                """),
                {
                    "email": user["email"],
                    "display_name": user["display_name"],
                    "password_hash": password_hasher.hash(user["password"]),
                    "role": user["role"],
                },
            )


def get_user_by_email(email: str):
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT * FROM app_users WHERE email = :email"), {"email": email.lower()}
        ).mappings().first()
    return dict(row) if row else None


def get_user_by_id(user_id: int):
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT * FROM app_users WHERE id = :id"), {"id": user_id}
        ).mappings().first()
    return dict(row) if row else None


def authenticate(email: str, password: str):
    user = get_user_by_email(email)
    if not user or not password_hasher.verify(password, user["password_hash"]):
        return None
    return public_user(user)


def create_access_token(user):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user["id"]),
        "role": user["role"],
        "iat": now,
        "exp": now + timedelta(minutes=JWT_ACCESS_TOKEN_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str):
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
