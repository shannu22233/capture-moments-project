"""Authentication, password hashing, and role-based authorization helpers."""

from functools import wraps
from typing import Any, Callable, Dict, Optional

from flask import current_app, jsonify, redirect, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from database.repositories import ClientRepository, PhotographerRepository


def hash_password(raw_password: str) -> str:
    return generate_password_hash(raw_password)


def verify_password(password_hash: str, raw_password: str) -> bool:
    return check_password_hash(password_hash, raw_password)


def set_user_session(user_id: int, role: str, full_name: str) -> None:
    session.clear()
    session["user_id"] = int(user_id)
    session["role"] = role
    session["full_name"] = full_name


def clear_user_session() -> None:
    session.clear()


def get_current_user() -> Optional[Dict[str, Any]]:
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role not in {"client", "photographer"}:
        return None

    db_path = current_app.config["DATABASE_PATH"]
    if role == "client":
        user = ClientRepository(db_path).get_by_id(int(user_id))
    else:
        user = PhotographerRepository(db_path).get_by_id(int(user_id))

    if not user:
        session.clear()
        return None

    user["role"] = role
    return user


def role_required(required_role: str, is_api: bool = True) -> Callable:
    """Enforce authentication and strict role checks on routes and APIs."""

    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if user is None:
                if is_api or request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required."}), 401
                return redirect(f"/auth?role={required_role}")

            if user["role"] != required_role:
                if is_api or request.path.startswith("/api/"):
                    return jsonify({"error": f"Access denied. {required_role.title()} role required."}), 403
                target = "/client/dashboard" if user["role"] == "client" else "/photographer/dashboard"
                return redirect(target)

            return fn(*args, **kwargs)

        return wrapper

    return decorator
