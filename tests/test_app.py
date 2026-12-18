"""Comprehensive test suite for CaptureMoments."""

import io
import logging
import os
import tempfile
from datetime import date, timedelta
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from app import create_app


@pytest.fixture()
def aws_mocks():
    mock_sns_client = MagicMock()
    mock_sns_client.publish.return_value = {"MessageId": "test-msg-id-123"}

    mock_table = MagicMock()
    mock_dynamodb_resource = MagicMock()
    mock_dynamodb_resource.Table.return_value = mock_table

    with patch("backend.notifications.boto3.client", return_value=mock_sns_client) as sns_ctor, \
         patch("backend.services.boto3.resource", return_value=mock_dynamodb_resource) as ddb_ctor:
        yield {
            "sns_ctor": sns_ctor,
            "sns_client": mock_sns_client,
            "ddb_ctor": ddb_ctor,
            "ddb_resource": mock_dynamodb_resource,
            "ddb_table": mock_table,
        }


@pytest.fixture()
def client_app(aws_mocks):
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    upload_dir = tempfile.mkdtemp()

    app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": db_path,
            "UPLOAD_FOLDER": upload_dir,
            "SECRET_KEY": "test-secret-key",
        }
    )
    yield app

    if os.path.exists(db_path):
        os.remove(db_path)


def test_landing_page_and_seed_data(client_app):
    client = client_app.test_client()
    res = client.get("/")
    assert res.status_code == 200
    assert b"Capture Your Moments, Find Your Perfect Photographer." in res.data
    assert b"Aarav Sharma" in res.data


def test_client_and_photographer_registration_and_role_guards(client_app):
    client = client_app.test_client()

    # Unauthenticated protected API checks
    assert client.get("/api/client/bookings").status_code == 401
    assert client.get("/api/photographer/dashboard").status_code == 401

    # Client registration
    res = client.post(
        "/api/auth/client/register",
        json={
            "full_name": "Test Client",
            "email": "testclient@example.com",
            "phone": "+1 555 111 2222",
            "password": "Password123",
        },
    )
    assert res.status_code == 201
    assert res.get_json()["user"]["role"] == "client"

    # Client cannot access photographer dashboard API
    assert client.get("/api/photographer/dashboard").status_code == 403

    # Logout and register a photographer
    client.post("/api/auth/logout")
    res = client.post(
        "/api/auth/photographer/register",
        json={
            "full_name": "Test Studio",
            "email": "studio@example.com",
            "phone": "+1 555 333 4444",
            "location": "Seattle, WA",
            "experience_years": 5,
            "specialization": "Portrait",
            "password": "Password123",
        },
    )
    assert res.status_code == 201
    assert res.get_json()["user"]["role"] == "photographer"

    # Photographer cannot access client bookings API
    assert client.get("/api/client/bookings").status_code == 403


def test_search_and_filters(client_app):
    client = client_app.test_client()

    res = client.get("/api/photographers?location=Mumbai&max_price=15000&min_rating=4.0")
    assert res.status_code == 200
    items = res.get_json()["photographers"]
    assert len(items) == 1
    assert items[0]["full_name"] == "Ananya Verma"


def test_booking_lifecycle_double_booking_prevention_and_earnings(client_app):
    c_session = client_app.test_client()
    p_session = client_app.test_client()

    # Login seeded photographer Aarav Sharma
    p_login = p_session.post(
        "/api/auth/login",
        json={"email": "aarav@capturemoments.in", "password": "Photo@123", "role": "photographer"},
    )
    assert p_login.status_code == 200

    # Add a fresh slot for this month
    slot_date = (date.today() + timedelta(days=1)).isoformat()
    slot_res = p_session.post(
        "/api/photographer/availability",
        json={"available_date": slot_date, "time_slot": "07:00 PM - 09:00 PM"},
    )
    assert slot_res.status_code == 201
    slot_id = slot_res.get_json()["slot"]["id"]
    photographer_id = slot_res.get_json()["slot"]["photographer_id"]

    # Login seeded client
    c_login = c_session.post(
        "/api/auth/login",
        json={"email": "client@capturemoments.in", "password": "Client@123", "role": "client"},
    )
    assert c_login.status_code == 200

    # Create booking
    b_res = c_session.post(
        "/api/bookings",
        json={
            "photographer_id": photographer_id,
            "availability_id": slot_id,
            "event_type": "Wedding & Pre-Wedding",
            "event_location": "Palace Grounds, Bengaluru",
            "notes": "Evening reception lighting",
        },
    )
    assert b_res.status_code == 201
    booking_id = b_res.get_json()["booking"]["id"]

    # Attempt double booking same slot -> MUST fail with 409
    dup_res = c_session.post(
        "/api/bookings",
        json={
            "photographer_id": photographer_id,
            "availability_id": slot_id,
            "event_type": "Wedding Ceremony",
            "event_location": "Brooklyn, NY",
            "notes": "",
        },
    )
    assert dup_res.status_code == 409

    # Photographer accepts and then completes booking
    assert p_session.post(f"/api/photographer/bookings/{booking_id}/accept").status_code == 200
    assert p_session.post(f"/api/photographer/bookings/{booking_id}/complete").status_code == 200

    # Client submits review for completed booking
    rev_res = c_session.post(
        "/api/reviews",
        json={"booking_id": booking_id, "rating": 5, "comment": "Outstanding photography session!"},
    )
    assert rev_res.status_code == 201

    # Check dashboard metrics reflect earnings and completed count
    dash = p_session.get("/api/photographer/dashboard").get_json()
    assert dash["metrics"]["completed_count"] >= 3
    assert dash["metrics"]["month_earnings"] > 0


def test_booking_cancellation_releases_slot_and_profile_upload(client_app):
    c_session = client_app.test_client()
    p_session = client_app.test_client()

    p_session.post(
        "/api/auth/login",
        json={"email": "priya@capturemoments.in", "password": "Photo@123", "role": "photographer"},
    )
    dash = p_session.get("/api/photographer/dashboard").get_json()
    open_slot = next(s for s in dash["availability"] if not s["is_booked"])
    photographer_id = dash["profile"]["id"]

    # Upload profile photo
    upload_res = p_session.post(
        "/api/photographer/profile/photo",
        data={"photo": (io.BytesIO(b"<svg></svg>"), "avatar.svg")},
        content_type="multipart/form-data",
    )
    assert upload_res.status_code == 200
    assert upload_res.get_json()["profile_photo"].startswith("/static/uploads/")

    # Client books and then cancels -> slot must become available again
    c_session.post(
        "/api/auth/login",
        json={"email": "client@capturemoments.in", "password": "Client@123", "role": "client"},
    )
    b_res = c_session.post(
        "/api/bookings",
        json={
            "photographer_id": photographer_id,
            "availability_id": open_slot["id"],
            "event_type": "Haldi & Sangeet",
            "event_location": "Banjara Hills, Hyderabad",
            "notes": "",
        },
    )
    assert b_res.status_code == 201
    booking_id = b_res.get_json()["booking"]["id"]

    cancel_res = c_session.post(f"/api/bookings/{booking_id}/cancel")
    assert cancel_res.status_code == 200

    # Slot is open again and can be rebooked
    rebook_res = c_session.post(
        "/api/bookings",
        json={
            "photographer_id": photographer_id,
            "availability_id": open_slot["id"],
            "event_type": "Haldi & Sangeet",
            "event_location": "Banjara Hills, Hyderabad",
            "notes": "Rebooked after schedule change",
        },
    )
    assert rebook_res.status_code == 201


def test_cross_user_isolation_validation_and_slot_management(client_app):
    p_maya = client_app.test_client()
    p_julian = client_app.test_client()
    c_other = client_app.test_client()

    # Invalid registration input rejected
    bad_reg = c_other.post(
        "/api/auth/client/register",
        json={"full_name": "", "email": "not-an-email", "phone": "12", "password": "123"},
    )
    assert bad_reg.status_code == 400

    # Aarav logs in, adds slot, updates profile, rejects duplicate slot, deletes unbooked slot
    p_maya.post(
        "/api/auth/login",
        json={"email": "aarav@capturemoments.in", "password": "Photo@123", "role": "photographer"},
    )
    upd = p_maya.put(
        "/api/photographer/profile",
        json={
            "full_name": "Aarav Sharma",
            "phone": "+91 98450 11223",
            "location": "Bengaluru, Karnataka",
            "experience_years": 9,
            "specialization": "Wedding & Pre-Wedding",
            "starting_price": 30000,
            "pricing_details": "Updated 2026 wedding package.",
            "about": "Updated editorial bio.",
        },
    )
    assert upd.status_code == 200
    assert upd.get_json()["profile"]["experience_years"] == 9

    test_date = (date.today() + timedelta(days=25)).isoformat()
    s1 = p_maya.post(
        "/api/photographer/availability",
        json={"available_date": test_date, "time_slot": "09:00 AM - 11:00 AM"},
    )
    assert s1.status_code == 201
    slot_id = s1.get_json()["slot"]["id"]

    # Duplicate slot blocked
    s_dup = p_maya.post(
        "/api/photographer/availability",
        json={"available_date": test_date, "time_slot": "09:00 AM - 11:00 AM"},
    )
    assert s_dup.status_code == 409

    # Delete unbooked slot succeeds
    assert p_maya.delete(f"/api/photographer/availability/{slot_id}").status_code == 200

    # Cross-photographer booking action forbidden
    maya_dash = p_maya.get("/api/photographer/dashboard").get_json()
    pending_booking = next(b for b in maya_dash["bookings"] if b["status"] == "pending")

    p_julian.post(
        "/api/auth/login",
        json={"email": "priya@capturemoments.in", "password": "Photo@123", "role": "photographer"},
    )
    forbidden = p_julian.post(f"/api/photographer/bookings/{pending_booking['id']}/accept")
    assert forbidden.status_code == 403

    # Cross-client booking cancellation forbidden
    c_other.post(
        "/api/auth/login",
        json={"email": "meera@example.in", "password": "Client@123", "role": "client"},
    )
    # Aarav's pending booking belongs to client_1 (Vikram), so Meera cannot cancel it
    assert c_other.post(f"/api/bookings/{pending_booking['id']}/cancel").status_code == 403


def test_booking_writes_to_dynamodb_and_sends_sns_alert_in_ap_southeast_2(client_app, aws_mocks, caplog):
    c_session = client_app.test_client()
    p_session = client_app.test_client()

    p_session.post(
        "/api/auth/login",
        json={"email": "aarav@capturemoments.in", "password": "Photo@123", "role": "photographer"},
    )
    dash = p_session.get("/api/photographer/dashboard").get_json()
    open_slot = next(s for s in dash["availability"] if not s["is_booked"])
    photographer_id = dash["profile"]["id"]

    c_session.post(
        "/api/auth/login",
        json={"email": "client@capturemoments.in", "password": "Client@123", "role": "client"},
    )

    with caplog.at_level(logging.INFO):
        res = c_session.post(
            "/api/bookings",
            json={
                "photographer_id": photographer_id,
                "availability_id": open_slot["id"],
                "event_type": "Portrait Session",
                "event_location": "Cubbon Park, Bengaluru",
                "notes": "Morning light",
            },
        )

    assert res.status_code == 201
    booking = res.get_json()["booking"]

    aws_mocks["sns_ctor"].assert_called_with("sns", region_name="ap-southeast-2")
    aws_mocks["ddb_ctor"].assert_called_with("dynamodb", region_name="ap-southeast-2")
    aws_mocks["ddb_resource"].Table.assert_called_with("capturemoments-bookings")

    aws_mocks["ddb_table"].put_item.assert_called_once()
    put_kwargs = aws_mocks["ddb_table"].put_item.call_args.kwargs
    assert put_kwargs["Item"]["booking_id"] == str(booking["id"])
    assert put_kwargs["Item"]["event_type"] == "Portrait Session"

    aws_mocks["sns_client"].publish.assert_called_once()
    pub_kwargs = aws_mocks["sns_client"].publish.call_args.kwargs
    assert pub_kwargs["PhoneNumber"].startswith("+")
    assert "BOOKING_CREATED" in pub_kwargs["Message"]
    assert "test-msg-id-123" in caplog.text


def test_booking_logs_clean_client_errors_on_aws_failure(client_app, aws_mocks, caplog):
    c_session = client_app.test_client()
    p_session = client_app.test_client()

    p_session.post(
        "/api/auth/login",
        json={"email": "priya@capturemoments.in", "password": "Photo@123", "role": "photographer"},
    )
    dash = p_session.get("/api/photographer/dashboard").get_json()
    open_slot = next(s for s in dash["availability"] if not s["is_booked"])
    photographer_id = dash["profile"]["id"]

    c_session.post(
        "/api/auth/login",
        json={"email": "client@capturemoments.in", "password": "Client@123", "role": "client"},
    )

    aws_mocks["ddb_table"].put_item.side_effect = ClientError(
        {"Error": {"Code": "ResourceNotFoundException", "Message": "Requested resource not found"}},
        "PutItem",
    )
    aws_mocks["sns_client"].publish.side_effect = ClientError(
        {"Error": {"Code": "InvalidParameter", "Message": "Invalid parameter: PhoneNumber"}},
        "Publish",
    )

    with caplog.at_level(logging.ERROR):
        res = c_session.post(
            "/api/bookings",
            json={
                "photographer_id": photographer_id,
                "availability_id": open_slot["id"],
                "event_type": "Engagement",
                "event_location": "Jubilee Hills, Hyderabad",
                "notes": "",
            },
        )

    assert res.status_code == 201
    assert "DynamoDB ClientError" in caplog.text
    assert "ResourceNotFoundException" in caplog.text
    assert "SNS ClientError" in caplog.text
    assert "InvalidParameter" in caplog.text

