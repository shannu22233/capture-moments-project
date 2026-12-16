"""
Modular Repository Layer for CaptureMoments.

All database operations are isolated here behind entity-specific repository classes
so SQLite can be swapped for Amazon DynamoDB in future phases without modifying
route handlers or business logic.
"""

import json
import sqlite3
from typing import Any, Dict, List, Optional

from database.connection import db_session, get_connection


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    return dict(row) if row is not None else None


def _deserialize_photographer(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    data = dict(row)
    raw_portfolio = data.get("portfolio_images") or "[]"
    try:
        data["portfolio_images"] = json.loads(raw_portfolio)
    except (ValueError, TypeError):
        data["portfolio_images"] = []
    return data


class ClientRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def create(self, full_name: str, email: str, phone: str, password_hash: str) -> Dict[str, Any]:
        with db_session(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO clients (full_name, email, phone, password_hash)
                VALUES (?, ?, ?, ?)
                """,
                (full_name, email.lower(), phone, password_hash),
            )
            row = conn.execute("SELECT * FROM clients WHERE id = ?", (cursor.lastrowid,)).fetchone()
            return _row_to_dict(row)

    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT * FROM clients WHERE email = ?", (email.lower(),)).fetchone()
            return _row_to_dict(row)
        finally:
            conn.close()

    def get_by_id(self, client_id: int) -> Optional[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT id, full_name, email, phone, created_at FROM clients WHERE id = ?",
                (client_id,),
            ).fetchone()
            return _row_to_dict(row)
        finally:
            conn.close()


class PhotographerRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def create(
        self,
        full_name: str,
        email: str,
        phone: str,
        location: str,
        experience_years: int,
        specialization: str,
        password_hash: str,
        about: str = "",
        starting_price: float = 12000.0,
        pricing_details: str = "Includes 4-hour coverage and 150 edited high-resolution photos.",
        profile_photo: str = "https://plus.unsplash.com/premium_photo-1682089787056-9ac0c78a2ac2?auto=format&fit=crop&w=900&q=80",
        portfolio_images: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        portfolio_json = json.dumps(
            portfolio_images
            if portfolio_images is not None
            else [
                "https://plus.unsplash.com/premium_photo-1682092632793-c7d75b23718e?auto=format&fit=crop&w=1200&q=80",
                "https://images.unsplash.com/photo-1742891603141-95b87334ce00?auto=format&fit=crop&w=1200&q=80",
            ]
        )
        with db_session(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO photographers (
                    full_name, email, phone, location, experience_years,
                    specialization, about, starting_price, pricing_details,
                    profile_photo, portfolio_images, rating, review_count, password_hash
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 5.0, 0, ?)
                """,
                (
                    full_name,
                    email.lower(),
                    phone,
                    location,
                    experience_years,
                    specialization,
                    about or f"{full_name} is a {specialization.lower()} photographer based in {location}.",
                    starting_price,
                    pricing_details,
                    profile_photo,
                    portfolio_json,
                    password_hash,
                ),
            )
            row = conn.execute("SELECT * FROM photographers WHERE id = ?", (cursor.lastrowid,)).fetchone()
            return _deserialize_photographer(row)

    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT * FROM photographers WHERE email = ?", (email.lower(),)).fetchone()
            return _deserialize_photographer(row)
        finally:
            conn.close()

    def get_by_id(self, photographer_id: int, include_auth: bool = False) -> Optional[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            cols = "*" if include_auth else (
                "id, full_name, email, phone, location, experience_years, specialization, "
                "about, starting_price, pricing_details, profile_photo, portfolio_images, "
                "rating, review_count, created_at"
            )
            row = conn.execute(f"SELECT {cols} FROM photographers WHERE id = ?", (photographer_id,)).fetchone()
            return _deserialize_photographer(row)
        finally:
            conn.close()

    def list_filtered(
        self,
        search: str = "",
        location: str = "",
        category: str = "",
        min_rating: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["1=1"]
        params: List[Any] = []

        if search:
            like = f"%{search.strip()}%"
            clauses.append("(full_name LIKE ? OR specialization LIKE ? OR about LIKE ? OR location LIKE ?)")
            params.extend([like, like, like, like])
        if location:
            clauses.append("location LIKE ?")
            params.append(f"%{location.strip()}%")
        if category:
            clauses.append("LOWER(specialization) = LOWER(?)")
            params.append(category.strip())
        if min_rating is not None:
            clauses.append("rating >= ?")
            params.append(min_rating)
        if max_price is not None:
            clauses.append("starting_price <= ?")
            params.append(max_price)

        sql = (
            "SELECT id, full_name, email, phone, location, experience_years, specialization, "
            "about, starting_price, pricing_details, profile_photo, portfolio_images, "
            "rating, review_count, created_at "
            f"FROM photographers WHERE {' AND '.join(clauses)} "
            "ORDER BY rating DESC, review_count DESC, id ASC"
        )
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)

        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [_deserialize_photographer(r) for r in rows]
        finally:
            conn.close()

    def update_profile(self, photographer_id: int, fields: Dict[str, Any]) -> Dict[str, Any]:
        allowed = {
            "full_name",
            "phone",
            "location",
            "experience_years",
            "specialization",
            "about",
            "starting_price",
            "pricing_details",
            "profile_photo",
        }
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return self.get_by_id(photographer_id)

        set_clause = ", ".join(f"{col} = ?" for col in updates.keys())
        values = list(updates.values()) + [photographer_id]
        with db_session(self.db_path) as conn:
            conn.execute(f"UPDATE photographers SET {set_clause} WHERE id = ?", tuple(values))
            row = conn.execute("SELECT * FROM photographers WHERE id = ?", (photographer_id,)).fetchone()
            data = _deserialize_photographer(row)
            if data:
                data.pop("password_hash", None)
            return data

    def recalculate_rating(self, photographer_id: int) -> None:
        with db_session(self.db_path) as conn:
            stats = conn.execute(
                "SELECT COUNT(*) AS cnt, AVG(rating) AS avg_rating FROM reviews WHERE photographer_id = ?",
                (photographer_id,),
            ).fetchone()
            cnt = int(stats["cnt"] or 0)
            avg = round(float(stats["avg_rating"]), 2) if cnt > 0 else 5.0
            conn.execute(
                "UPDATE photographers SET rating = ?, review_count = ? WHERE id = ?",
                (avg, cnt, photographer_id),
            )


class AvailabilityRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def list_for_photographer(self, photographer_id: int) -> List[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """
                SELECT id, photographer_id, available_date, time_slot, is_booked
                FROM availability
                WHERE photographer_id = ?
                ORDER BY available_date ASC, time_slot ASC
                """,
                (photographer_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def add_slot(self, photographer_id: int, available_date: str, time_slot: str) -> Dict[str, Any]:
        with db_session(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO availability (photographer_id, available_date, time_slot, is_booked)
                VALUES (?, ?, ?, 0)
                """,
                (photographer_id, available_date, time_slot),
            )
            row = conn.execute(
                "SELECT id, photographer_id, available_date, time_slot, is_booked FROM availability WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
            return dict(row)

    def remove_unbooked_slot(self, photographer_id: int, slot_id: int) -> bool:
        with db_session(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, is_booked FROM availability WHERE id = ? AND photographer_id = ?",
                (slot_id, photographer_id),
            ).fetchone()
            if row is None:
                raise KeyError("Availability slot not found.")
            if row["is_booked"]:
                raise ValueError("Cannot delete a slot that is currently reserved by an active booking.")
            conn.execute("DELETE FROM availability WHERE id = ?", (slot_id,))
            return True


class BookingRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def create_atomic_booking(
        self,
        client_id: int,
        photographer_id: int,
        availability_id: int,
        event_type: str,
        event_location: str,
        notes: str,
    ) -> Dict[str, Any]:
        with db_session(self.db_path) as conn:
            conn.execute("BEGIN IMMEDIATE")
            slot = conn.execute(
                """
                SELECT a.id, a.photographer_id, a.available_date, a.time_slot, a.is_booked, p.starting_price
                FROM availability a
                JOIN photographers p ON p.id = a.photographer_id
                WHERE a.id = ? AND a.photographer_id = ?
                """,
                (availability_id, photographer_id),
            ).fetchone()

            if slot is None:
                raise KeyError("Selected availability slot does not exist for this photographer.")
            if slot["is_booked"]:
                raise ValueError("This time slot is already booked. Please select another slot.")

            updated = conn.execute(
                "UPDATE availability SET is_booked = 1 WHERE id = ? AND is_booked = 0",
                (availability_id,),
            )
            if updated.rowcount != 1:
                raise ValueError("This time slot was just reserved by another client.")

            cursor = conn.execute(
                """
                INSERT INTO bookings (
                    client_id, photographer_id, availability_id,
                    booking_date, time_slot, event_type, event_location,
                    notes, price, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
                """,
                (
                    client_id,
                    photographer_id,
                    availability_id,
                    slot["available_date"],
                    slot["time_slot"],
                    event_type,
                    event_location,
                    notes,
                    float(slot["starting_price"]),
                ),
            )
            booking = conn.execute("SELECT * FROM bookings WHERE id = ?", (cursor.lastrowid,)).fetchone()
            return dict(booking)

    def get_by_id(self, booking_id: int) -> Optional[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
            return _row_to_dict(row)
        finally:
            conn.close()

    def list_for_client(self, client_id: int) -> List[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """
                SELECT
                    b.*,
                    p.full_name AS photographer_name,
                    p.phone AS photographer_phone,
                    p.email AS photographer_email,
                    p.specialization AS photographer_specialization,
                    p.profile_photo AS photographer_photo,
                    EXISTS(SELECT 1 FROM reviews r WHERE r.booking_id = b.id) AS has_review
                FROM bookings b
                JOIN photographers p ON p.id = b.photographer_id
                WHERE b.client_id = ?
                ORDER BY b.booking_date DESC, b.created_at DESC
                """,
                (client_id,),
            ).fetchall()
            result = []
            for r in rows:
                item = dict(r)
                item["has_review"] = bool(item["has_review"])
                result.append(item)
            return result
        finally:
            conn.close()

    def list_for_photographer(self, photographer_id: int) -> List[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """
                SELECT
                    b.*,
                    c.full_name AS client_name,
                    c.email AS client_email,
                    c.phone AS client_phone
                FROM bookings b
                JOIN clients c ON c.id = b.client_id
                WHERE b.photographer_id = ?
                ORDER BY b.booking_date ASC, b.created_at DESC
                """,
                (photographer_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def update_status(self, booking_id: int, new_status: str, release_slot: bool = False) -> Dict[str, Any]:
        with db_session(self.db_path) as conn:
            booking = conn.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
            if booking is None:
                raise KeyError("Booking not found.")
            conn.execute(
                "UPDATE bookings SET status = ?, updated_at = datetime('now') WHERE id = ?",
                (new_status, booking_id),
            )
            if release_slot:
                conn.execute(
                    "UPDATE availability SET is_booked = 0 WHERE id = ?",
                    (booking["availability_id"],),
                )
            updated = conn.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
            return dict(updated)


class ReviewRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def list_for_photographer(self, photographer_id: int) -> List[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """
                SELECT r.*, c.full_name AS client_name
                FROM reviews r
                JOIN clients c ON c.id = r.client_id
                WHERE r.photographer_id = ?
                ORDER BY r.created_at DESC
                """,
                (photographer_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def create(self, booking_id: int, client_id: int, photographer_id: int, rating: int, comment: str) -> Dict[str, Any]:
        with db_session(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO reviews (booking_id, client_id, photographer_id, rating, comment)
                VALUES (?, ?, ?, ?, ?)
                """,
                (booking_id, client_id, photographer_id, rating, comment),
            )
            row = conn.execute("SELECT * FROM reviews WHERE id = ?", (cursor.lastrowid,)).fetchone()
            return dict(row)
