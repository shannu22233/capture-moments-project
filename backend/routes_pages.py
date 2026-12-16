"""HTML Page Routes for CaptureMoments."""

from flask import Blueprint, abort, redirect, render_template

from backend.auth import get_current_user, role_required
from database.repositories import AvailabilityRepository, PhotographerRepository, ReviewRepository

pages_bp = Blueprint("pages", __name__)


@pages_bp.context_processor
def inject_user():
    return {"current_user": get_current_user()}


@pages_bp.route("/")
def index():
    from flask import current_app

    db_path = current_app.config["DATABASE_PATH"]
    featured = PhotographerRepository(db_path).list_filtered(limit=4)
    return render_template("index.html", featured_photographers=featured)


@pages_bp.route("/auth")
def auth_page():
    user = get_current_user()
    if user:
        return redirect("/client/dashboard" if user["role"] == "client" else "/photographer/dashboard")
    return render_template("auth.html")


@pages_bp.route("/discover")
def discover_photographers():
    return render_template("client_dashboard.html")


@pages_bp.route("/client/dashboard")
@role_required("client", is_api=False)
def client_dashboard():
    return render_template("client_dashboard.html")


@pages_bp.route("/client/bookings")
@role_required("client", is_api=False)
def client_bookings():
    return render_template("client_bookings.html")


@pages_bp.route("/photographer/<int:photographer_id>")
def photographer_profile(photographer_id: int):
    from flask import current_app

    db_path = current_app.config["DATABASE_PATH"]
    photographer = PhotographerRepository(db_path).get_by_id(photographer_id)
    if not photographer:
        abort(404)
    availability = AvailabilityRepository(db_path).list_for_photographer(photographer_id)
    reviews = ReviewRepository(db_path).list_for_photographer(photographer_id)
    return render_template(
        "photographer_profile.html",
        photographer=photographer,
        availability=availability,
        reviews=reviews,
    )


@pages_bp.route("/photographer/dashboard")
@role_required("photographer", is_api=False)
def photographer_dashboard():
    return render_template("photographer_dashboard.html")
