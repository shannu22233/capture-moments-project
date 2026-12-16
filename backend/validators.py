"""Strict backend input validation helpers."""

import re
from datetime import datetime
from typing import Any, Dict, Tuple

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[+\d\s().-]{7,22}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def require_non_empty(data: Dict[str, Any], field: str, label: str, max_len: int = 200) -> str:
    val = str(data.get(field, "") or "").strip()
    if not val:
        raise ValueError(f"{label} is required.")
    if len(val) > max_len:
        raise ValueError(f"{label} must be {max_len} characters or fewer.")
    return val


def validate_email(email: Any) -> str:
    cleaned = str(email or "").strip().lower()
    if not EMAIL_RE.match(cleaned):
        raise ValueError("Please provide a valid email address.")
    return cleaned


def validate_phone(phone: Any) -> str:
    cleaned = str(phone or "").strip()
    if not PHONE_RE.match(cleaned):
        raise ValueError("Please provide a valid phone number.")
    return cleaned


def validate_password(password: Any) -> str:
    raw = str(password or "")
    if len(raw) < 6:
        raise ValueError("Password must be at least 6 characters long.")
    if len(raw) > 128:
        raise ValueError("Password is too long.")
    return raw


def validate_int(value: Any, label: str, min_val: int = 0, max_val: int = 100) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a valid whole number.")
    if parsed < min_val or parsed > max_val:
        raise ValueError(f"{label} must be between {min_val} and {max_val}.")
    return parsed


def validate_float(value: Any, label: str, min_val: float = 0.0, max_val: float = 100000.0) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a valid number.")
    if parsed < min_val or parsed > max_val:
        raise ValueError(f"{label} must be between {min_val} and {max_val}.")
    return round(parsed, 2)


def validate_iso_date(value: Any) -> str:
    cleaned = str(value or "").strip()
    if not DATE_RE.match(cleaned):
        raise ValueError("Date must be in YYYY-MM-DD format.")
    try:
        datetime.strptime(cleaned, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Invalid calendar date.")
    return cleaned


def validate_client_registration(data: Dict[str, Any]) -> Tuple[str, str, str, str]:
    full_name = require_non_empty(data, "full_name", "Full name", 100)
    email = validate_email(data.get("email"))
    phone = validate_phone(data.get("phone"))
    password = validate_password(data.get("password"))
    return full_name, email, phone, password


def validate_photographer_registration(data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "full_name": require_non_empty(data, "full_name", "Full name", 100),
        "email": validate_email(data.get("email")),
        "phone": validate_phone(data.get("phone")),
        "location": require_non_empty(data, "location", "Location", 120),
        "experience_years": validate_int(data.get("experience_years"), "Experience", 0, 70),
        "specialization": require_non_empty(data, "specialization", "Specialization", 80),
        "password": validate_password(data.get("password")),
    }
