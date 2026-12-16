"""Business logic services separated from HTTP routes and SQL queries."""

from datetime import date, datetime
from typing import Any, Dict, List

from database.repositories import (
    AvailabilityRepository,
    BookingRepository,
    PhotographerRepository,
    ReviewRepository,
)
from backend.notifications import NotificationService


class BookingService:
    def __init__(self, db_path: str, notifier: NotificationService):
        self.bookings = BookingRepository(db_path)
        self.photographers = PhotographerRepository(db_path)
        self.availability = AvailabilityRepository(db_path)
        self.reviews = ReviewRepository(db_path)
        self.notifier = notifier

    def create_booking(
        self,
        client: Dict[str, Any],
        photographer_id: int,
        availability_id: int,
        event_type: str,
        event_location: str,
        notes: str,
    ) -> Dict[str, Any]:
        photographer = self.photographers.get_by_id(photographer_id)
        if not photographer:
            raise KeyError("Photographer not found.")

        booking = self.bookings.create_atomic_booking(
            client_id=client["id"],
            photographer_id=photographer_id,
            availability_id=availability_id,
            event_type=event_type,
            event_location=event_location,
            notes=notes,
        )
        self.notifier.notify_booking_event(
            "BOOKING_CREATED",
            photographer["email"],
            f"New {event_type} booking request from {client['full_name']} on {booking['booking_date']} ({booking['time_slot']}).",
        )
        return booking

    def cancel_by_client(self, client_id: int, booking_id: int) -> Dict[str, Any]:
        booking = self.bookings.get_by_id(booking_id)
        if not booking:
            raise KeyError("Booking not found.")
        if booking["client_id"] != client_id:
            raise PermissionError("You can only cancel your own bookings.")
        if booking["status"] not in {"pending", "confirmed"}:
            raise ValueError(f"Cannot cancel a booking with status '{booking['status']}'.")

        return self.bookings.update_status(booking_id, "cancelled", release_slot=True)

    def transition_by_photographer(self, photographer_id: int, booking_id: int, action: str) -> Dict[str, Any]:
        booking = self.bookings.get_by_id(booking_id)
        if not booking:
            raise KeyError("Booking not found.")
        if booking["photographer_id"] != photographer_id:
            raise PermissionError("You can only manage your own bookings.")

        if action == "accept":
            if booking["status"] != "pending":
                raise ValueError("Only pending bookings can be accepted.")
            return self.bookings.update_status(booking_id, "confirmed", release_slot=False)
        if action == "reject":
            if booking["status"] != "pending":
                raise ValueError("Only pending bookings can be rejected.")
            return self.bookings.update_status(booking_id, "rejected", release_slot=True)
        if action == "complete":
            if booking["status"] != "confirmed":
                raise ValueError("Only confirmed bookings can be marked as completed.")
            return self.bookings.update_status(booking_id, "completed", release_slot=False)

        raise ValueError("Unsupported booking action.")

    def submit_review(self, client_id: int, booking_id: int, rating: int, comment: str) -> Dict[str, Any]:
        booking = self.bookings.get_by_id(booking_id)
        if not booking:
            raise KeyError("Booking not found.")
        if booking["client_id"] != client_id:
            raise PermissionError("You can only review your own bookings.")
        if booking["status"] != "completed":
            raise ValueError("Reviews can only be submitted for completed bookings.")

        review = self.reviews.create(
            booking_id=booking_id,
            client_id=client_id,
            photographer_id=booking["photographer_id"],
            rating=rating,
            comment=comment,
        )
        self.photographers.recalculate_rating(booking["photographer_id"])
        return review


def build_photographer_metrics_and_chart(bookings: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute monthly KPI metrics and a 6-month earnings chart series."""
    today = date.today()
    current_ym = today.strftime("%Y-%m")

    month_earnings = 0.0
    month_bookings = 0
    upcoming_count = 0
    completed_count = 0

    revenue_by_ym: Dict[str, float] = {}
    revenue_statuses = {"confirmed", "completed"}

    for b in bookings:
        status = b["status"]
        b_date = str(b["booking_date"] or "")
        b_ym = b_date[:7]

        if b_ym == current_ym and status in {"pending", "confirmed", "completed"}:
            month_bookings += 1

        if status in {"pending", "confirmed"}:
            upcoming_count += 1
        elif status == "completed":
            completed_count += 1

        if status in revenue_statuses:
            price = float(b["price"] or 0.0)
            revenue_by_ym[b_ym] = revenue_by_ym.get(b_ym, 0.0) + price
            if b_ym == current_ym:
                month_earnings += price

    # Build ordered last-6-months series ending at current month
    series = []
    year, month = today.year, today.month
    months_list = []
    for _ in range(6):
        months_list.append((year, month))
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    months_list.reverse()

    for yr, mo in months_list:
        ym = f"{yr:04d}-{mo:02d}"
        label = datetime(yr, mo, 1).strftime("%b %y")
        series.append({"ym": ym, "label": label, "earnings": round(revenue_by_ym.get(ym, 0.0), 2)})

    return {
        "metrics": {
            "month_earnings": round(month_earnings, 2),
            "month_bookings": month_bookings,
            "upcoming_count": upcoming_count,
            "completed_count": completed_count,
        },
        "earnings_series": series,
    }
