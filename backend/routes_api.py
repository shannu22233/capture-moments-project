"""REST API Routes for CaptureMoments."""

import os
import sqlite3
import uuid
from flask import Blueprint, current_app, jsonify, request
from werkzeug.utils import secure_filename

from backend.auth import (
    clear_user_session,
    get_current_user,
    hash_password,
    role_required,
    set_user_session,
    verify_password,
)
from backend.notifications import NotificationService
from backend.services import BookingService, build_photographer_metrics_and_chart
from backend.validators import (
    require_non_empty,
    validate_client_registration,
    validate_email,
    validate_float,
    validate_int,
    validate_iso_date,
    validate_phone,
    validate_photographer_registration,
)
from database.repositories import (
    AvailabilityRepository,
    BookingRepository,
    ClientRepository,
    PhotographerRepository,
    ReviewRepository,
)

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _get_json() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("Request body must be valid JSON.")
    return data


def _booking_service() -> BookingService:
    db_path = current_app.config["DATABASE_PATH"]
    region_name = current_app.config.get("AWS_REGION", "ap-southeast-2")
    notifier = NotificationService(region_name=region_name)
    return BookingService(db_path, notifier, region_name=region_name)


# ---------------------------------------------------------------------------
# Authentication Endpoints
# ---------------------------------------------------------------------------

@api_bp.route("/auth/me", methods=["GET"])
def auth_me():
    user = get_current_user()
    return jsonify({"user": user}), 200


@api_bp.route("/auth/client/register", methods=["POST"])
def client_register():
    try:
        data = _get_json()
        full_name, email, phone, password = validate_client_registration(data)
        db_path = current_app.config["DATABASE_PATH"]
        repo = ClientRepository(db_path)

        if repo.get_by_email(email):
            return jsonify({"error": "A client account with this email already exists."}), 409

        client = repo.create(full_name, email, phone, hash_password(password))
        set_user_session(client["id"], "client", client["full_name"])
        return jsonify(
            {
                "message": "Client registered successfully.",
                "user": {
                    "id": client["id"],
                    "full_name": client["full_name"],
                    "email": client["email"],
                    "role": "client",
                },
                "redirect_url": "/client/dashboard",
            }
        ), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.route("/auth/photographer/register", methods=["POST"])
def photographer_register():
    try:
        data = _get_json()
        parsed = validate_photographer_registration(data)
        db_path = current_app.config["DATABASE_PATH"]
        repo = PhotographerRepository(db_path)

        if repo.get_by_email(parsed["email"]):
            return jsonify({"error": "A photographer account with this email already exists."}), 409

        photographer = repo.create(
            full_name=parsed["full_name"],
            email=parsed["email"],
            phone=parsed["phone"],
            location=parsed["location"],
            experience_years=parsed["experience_years"],
            specialization=parsed["specialization"],
            password_hash=hash_password(parsed["password"]),
        )
        set_user_session(photographer["id"], "photographer", photographer["full_name"])
        return jsonify(
            {
                "message": "Photographer registered successfully.",
                "user": {
                    "id": photographer["id"],
                    "full_name": photographer["full_name"],
                    "email": photographer["email"],
                    "role": "photographer",
                },
                "redirect_url": "/photographer/dashboard",
            }
        ), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.route("/auth/login", methods=["POST"])
def login():
    try:
        data = _get_json()
        email = validate_email(data.get("email"))
        password = str(data.get("password") or "")
        role = str(data.get("role") or "").strip().lower()

        if role not in {"client", "photographer"}:
            return jsonify({"error": "Please choose Client or Photographer role."}), 400
        if not password:
            return jsonify({"error": "Password is required."}), 400

        db_path = current_app.config["DATABASE_PATH"]
        if role == "client":
            user = ClientRepository(db_path).get_by_email(email)
            redirect_url = "/client/dashboard"
        else:
            user = PhotographerRepository(db_path).get_by_email(email)
            redirect_url = "/photographer/dashboard"

        if not user or not verify_password(user["password_hash"], password):
            return jsonify({"error": "Invalid email or password."}), 401

        set_user_session(user["id"], role, user["full_name"])
        return jsonify(
            {
                "message": "Login successful.",
                "user": {
                    "id": user["id"],
                    "full_name": user["full_name"],
                    "email": user["email"],
                    "role": role,
                },
                "redirect_url": redirect_url,
            }
        ), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.route("/auth/logout", methods=["POST"])
def logout():
    clear_user_session()
    return jsonify({"message": "Logged out successfully."}), 200


# ---------------------------------------------------------------------------
# Photographer Discovery & Public Profile Endpoints
# ---------------------------------------------------------------------------

@api_bp.route("/photographers", methods=["GET"])
def list_photographers():
    search = request.args.get("search", "").strip()
    location = request.args.get("location", "").strip()
    category = request.args.get("category", "").strip()
    min_rating_raw = request.args.get("min_rating", "").strip()
    max_price_raw = request.args.get("max_price", "").strip()

    try:
        min_rating = float(min_rating_raw) if min_rating_raw else None
        max_price = float(max_price_raw) if max_price_raw else None
    except ValueError:
        return jsonify({"error": "Invalid numeric filter value."}), 400

    db_path = current_app.config["DATABASE_PATH"]
    photographers = PhotographerRepository(db_path).list_filtered(
        search=search,
        location=location,
        category=category,
        min_rating=min_rating,
        max_price=max_price,
    )
    return jsonify({"photographers": photographers}), 200


@api_bp.route("/photographers/<int:photographer_id>", methods=["GET"])
def get_photographer(photographer_id: int):
    db_path = current_app.config["DATABASE_PATH"]
    photographer = PhotographerRepository(db_path).get_by_id(photographer_id)
    if not photographer:
        return jsonify({"error": "Photographer not found."}), 404

    availability = AvailabilityRepository(db_path).list_for_photographer(photographer_id)
    reviews = ReviewRepository(db_path).list_for_photographer(photographer_id)
    return jsonify(
        {
            "photographer": photographer,
            "availability": availability,
            "reviews": reviews,
        }
    ), 200


@api_bp.route("/photographers/<int:photographer_id>/availability", methods=["GET"])
def get_photographer_availability(photographer_id: int):
    db_path = current_app.config["DATABASE_PATH"]
    if not PhotographerRepository(db_path).get_by_id(photographer_id):
        return jsonify({"error": "Photographer not found."}), 404
    slots = AvailabilityRepository(db_path).list_for_photographer(photographer_id)
    return jsonify({"availability": slots}), 200


# ---------------------------------------------------------------------------
# Client Booking & Review Endpoints
# ---------------------------------------------------------------------------

@api_bp.route("/bookings", methods=["POST"])
@role_required("client")
def create_booking():
    try:
        data = _get_json()
        photographer_id = validate_int(data.get("photographer_id"), "Photographer ID", 1, 10**9)
        availability_id = validate_int(data.get("availability_id"), "Availability slot", 1, 10**9)
        event_type = require_non_empty(data, "event_type", "Event type", 100)
        event_location = require_non_empty(data, "event_location", "Event location", 200)
        notes = str(data.get("notes") or "").strip()[:1000]

        client = get_current_user()
        booking = _booking_service().create_booking(
            client=client,
            photographer_id=photographer_id,
            availability_id=availability_id,
            event_type=event_type,
            event_location=event_location,
            notes=notes,
        )
        return jsonify({"message": "Booking created successfully.", "booking": booking}), 201
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except (ValueError, sqlite3.IntegrityError) as exc:
        msg = str(exc)
        status_code = 409 if "already booked" in msg.lower() or "reserved" in msg.lower() or "unique" in msg.lower() else 400
        return jsonify({"error": msg if status_code == 400 or "already" in msg.lower() or "reserved" in msg.lower() else "This time slot is already booked."}), status_code


@api_bp.route("/client/bookings", methods=["GET"])
@role_required("client")
def list_client_bookings():
    client = get_current_user()
    db_path = current_app.config["DATABASE_PATH"]
    bookings = BookingRepository(db_path).list_for_client(client["id"])
    return jsonify({"bookings": bookings}), 200


@api_bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@role_required("client")
def cancel_client_booking(booking_id: int):
    client = get_current_user()
    try:
        updated = _booking_service().cancel_by_client(client["id"], booking_id)
        return jsonify({"message": "Booking cancelled.", "booking": updated}), 200
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.route("/reviews", methods=["POST"])
@role_required("client")
def submit_review():
    client = get_current_user()
    try:
        data = _get_json()
        booking_id = validate_int(data.get("booking_id"), "Booking ID", 1, 10**9)
        rating = validate_int(data.get("rating"), "Rating", 1, 5)
        comment = require_non_empty(data, "comment", "Review comment", 1000)

        review = _booking_service().submit_review(client["id"], booking_id, rating, comment)
        return jsonify({"message": "Review submitted.", "review": review}), 201
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403
    except sqlite3.IntegrityError:
        return jsonify({"error": "You have already submitted a review for this booking."}), 409
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


# ---------------------------------------------------------------------------
# Photographer Dashboard, Bookings, Availability & Profile Endpoints
# ---------------------------------------------------------------------------

@api_bp.route("/photographer/dashboard", methods=["GET"])
@role_required("photographer")
def photographer_dashboard_data():
    photographer = get_current_user()
    db_path = current_app.config["DATABASE_PATH"]

    bookings = BookingRepository(db_path).list_for_photographer(photographer["id"])
    availability = AvailabilityRepository(db_path).list_for_photographer(photographer["id"])
    summary = build_photographer_metrics_and_chart(bookings)

    return jsonify(
        {
            "profile": photographer,
            "bookings": bookings,
            "availability": availability,
            "metrics": summary["metrics"],
            "earnings_series": summary["earnings_series"],
        }
    ), 200


@api_bp.route("/photographer/bookings/<int:booking_id>/<string:action>", methods=["POST"])
@role_required("photographer")
def photographer_booking_action(booking_id: int, action: str):
    photographer = get_current_user()
    if action not in {"accept", "reject", "complete"}:
        return jsonify({"error": "Invalid booking action."}), 400
    try:
        updated = _booking_service().transition_by_photographer(photographer["id"], booking_id, action)
        return jsonify({"message": f"Booking {action}ed.", "booking": updated}), 200
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.route("/photographer/profile", methods=["PUT"])
@role_required("photographer")
def update_photographer_profile():
    photographer = get_current_user()
    try:
        data = _get_json()
        updates = {
            "full_name": require_non_empty(data, "full_name", "Full name", 100),
            "phone": validate_phone(data.get("phone")),
            "location": require_non_empty(data, "location", "Location", 120),
            "experience_years": validate_int(data.get("experience_years"), "Experience", 0, 70),
            "specialization": require_non_empty(data, "specialization", "Specialization", 80),
            "starting_price": validate_float(data.get("starting_price"), "Starting price", 500.0, 500000.0),
            "pricing_details": str(data.get("pricing_details") or "").strip()[:400],
            "about": str(data.get("about") or "").strip()[:1500],
        }
        db_path = current_app.config["DATABASE_PATH"]
        updated = PhotographerRepository(db_path).update_profile(photographer["id"], updates)
        set_user_session(updated["id"], "photographer", updated["full_name"])
        return jsonify({"message": "Profile updated.", "profile": updated}), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.route("/photographer/profile/photo", methods=["POST"])
@role_required("photographer")
def upload_photographer_photo():
    photographer = get_current_user()
    if "photo" not in request.files:
        return jsonify({"error": "No image file provided."}), 400

    file = request.files["photo"]
    if not file or not file.filename:
        return jsonify({"error": "Please select an image file."}), 400

    filename = secure_filename(file.filename)
    if "." not in filename:
        return jsonify({"error": "Invalid image filename."}), 400

    ext = filename.rsplit(".", 1)[1].lower()
    if ext not in current_app.config["ALLOWED_EXTENSIONS"]:
        return jsonify({"error": "Unsupported file type. Use PNG, JPG, WEBP, or SVG."}), 400

    os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
    unique_name = f"photographer_{photographer['id']}_{uuid.uuid4().hex[:10]}.{ext}"
    save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_name)
    file.save(save_path)

    photo_url = f"/static/uploads/{unique_name}"
    db_path = current_app.config["DATABASE_PATH"]
    PhotographerRepository(db_path).update_profile(photographer["id"], {"profile_photo": photo_url})
    return jsonify({"message": "Profile photo uploaded.", "profile_photo": photo_url}), 200


@api_bp.route("/photographer/availability", methods=["POST"])
@role_required("photographer")
def add_photographer_availability():
    photographer = get_current_user()
    try:
        data = _get_json()
        available_date = validate_iso_date(data.get("available_date"))
        time_slot = require_non_empty(data, "time_slot", "Time slot", 60)

        db_path = current_app.config["DATABASE_PATH"]
        slot = AvailabilityRepository(db_path).add_slot(photographer["id"], available_date, time_slot)
        return jsonify({"message": "Availability slot added.", "slot": slot}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "This date and time slot already exists in your calendar."}), 409
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.route("/photographer/availability/<int:slot_id>", methods=["DELETE"])
@role_required("photographer")
def delete_photographer_availability(slot_id: int):
    photographer = get_current_user()
    db_path = current_app.config["DATABASE_PATH"]
    try:
        AvailabilityRepository(db_path).remove_unbooked_slot(photographer["id"], slot_id)
        return jsonify({"message": "Availability slot removed."}), 200
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 409
