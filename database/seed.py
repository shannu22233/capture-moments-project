"""Sample data seeder for local CaptureMoments India development."""

from datetime import date, timedelta
from werkzeug.security import generate_password_hash

from database.connection import get_connection, init_db
from database.repositories import (
    AvailabilityRepository,
    BookingRepository,
    ClientRepository,
    PhotographerRepository,
    ReviewRepository,
)


def seed_database_if_empty(db_path: str) -> None:
    """Populate realistic Indian sample photographers, availability, bookings, and reviews on first run."""
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        count = conn.execute("SELECT COUNT(*) FROM photographers").fetchone()[0]
    finally:
        conn.close()

    if count > 0:
        return

    client_repo = ClientRepository(db_path)
    photo_repo = PhotographerRepository(db_path)
    avail_repo = AvailabilityRepository(db_path)
    booking_repo = BookingRepository(db_path)
    review_repo = ReviewRepository(db_path)

    # Demo Clients (India)
    client_1 = client_repo.create(
        full_name="Vikram Iyer",
        email="client@capturemoments.in",
        phone="+91 99001 22334",
        password_hash=generate_password_hash("Client@123"),
    )
    client_2 = client_repo.create(
        full_name="Meera Krishnan",
        email="meera@example.in",
        phone="+91 98802 66778",
        password_hash=generate_password_hash("Client@123"),
    )

    # Demo Photographers across major Indian cities
    photographers_data = [
        {
            "full_name": "Aarav Sharma",
            "email": "aarav@capturemoments.in",
            "phone": "+91 98450 11223",
            "location": "Bengaluru, Karnataka",
            "experience_years": 8,
            "specialization": "Wedding & Pre-Wedding",
            "starting_price": 28000.0,
            "pricing_details": "Pre-wedding & muhurtham packages start at ₹28,000; full wedding documentary coverage ₹48,000.",
            "about": "Bengaluru-based candid and editorial wedding storyteller capturing South & North Indian weddings, palace ceremonies, and golden-hour pre-wedding shoots across Karnataka.",
            "profile_photo": "https://plus.unsplash.com/premium_photo-1682089787056-9ac0c78a2ac2?auto=format&fit=crop&w=900&q=80",
            "portfolio_images": [
                "https://plus.unsplash.com/premium_photo-1682092632793-c7d75b23718e?auto=format&fit=crop&w=1200&q=80",
                "https://images.unsplash.com/photo-1742891603141-95b87334ce00?auto=format&fit=crop&w=1200&q=80",
                "https://plus.unsplash.com/premium_photo-1663076211121-36754a46de8d?auto=format&fit=crop&w=1200&q=80",
                "https://plus.unsplash.com/premium_photo-1698500034742-098f7fc04163?auto=format&fit=crop&w=1200&q=80",
            ],
        },
        {
            "full_name": "Priya Reddy",
            "email": "priya@capturemoments.in",
            "phone": "+91 98490 33445",
            "location": "Hyderabad, Telangana",
            "experience_years": 7,
            "specialization": "Haldi & Sangeet",
            "starting_price": 22000.0,
            "pricing_details": "Haldi & Sangeet dual-photographer coverage starting at ₹22,000 with same-week highlight reels.",
            "about": "Hyderabad visual artist known for vibrant colour grading, candid family laughter during Haldi rituals, and high-energy Sangeet dance coverage.",
            "profile_photo": "https://plus.unsplash.com/premium_photo-1682089810582-f7b200217b67?auto=format&fit=crop&w=900&q=80",
            "portfolio_images": [
                "https://plus.unsplash.com/premium_photo-1698500034742-098f7fc04163?auto=format&fit=crop&w=1200&q=80",
                "https://plus.unsplash.com/premium_photo-1682092632793-c7d75b23718e?auto=format&fit=crop&w=1200&q=80",
                "https://images.unsplash.com/photo-1742891603141-95b87334ce00?auto=format&fit=crop&w=1200&q=80",
                "https://images.unsplash.com/photo-1561489396-888724a1543d?auto=format&fit=crop&w=1200&q=80",
            ],
        },
        {
            "full_name": "Karthik Nair",
            "email": "karthik@capturemoments.in",
            "phone": "+91 98401 55667",
            "location": "Chennai, Tamil Nadu",
            "experience_years": 10,
            "specialization": "Candid Event Photography",
            "starting_price": 18000.0,
            "pricing_details": "Event & reception packages from ₹18,000 (4 hours) including 200+ colour-graded candid photographs.",
            "about": "Seasoned Chennai documentary photographer specializing in receptions, naming ceremonies, temple weddings, and cultural celebrations.",
            "profile_photo": "https://plus.unsplash.com/premium_photo-1682092603230-1ce7cf8ca451?auto=format&fit=crop&w=900&q=80",
            "portfolio_images": [
                "https://images.unsplash.com/photo-1561489396-888724a1543d?auto=format&fit=crop&w=1200&q=80",
                "https://images.unsplash.com/photo-1534864610617-9e707350e704?auto=format&fit=crop&w=1200&q=80",
                "https://plus.unsplash.com/premium_photo-1663076211121-36754a46de8d?auto=format&fit=crop&w=1200&q=80",
                "https://images.unsplash.com/photo-1605270854320-07767ebafa10?auto=format&fit=crop&w=1200&q=80",
            ],
        },
        {
            "full_name": "Ananya Verma",
            "email": "ananya@capturemoments.in",
            "phone": "+91 98201 77889",
            "location": "Mumbai, Maharashtra",
            "experience_years": 6,
            "specialization": "Maternity & Baby Shoot",
            "starting_price": 12000.0,
            "pricing_details": "Studio & outdoor maternity or newborn milestone sessions starting at ₹12,000 with curated props & prints.",
            "about": "Warm natural-light maternity, newborn, and family portrait photographer in Mumbai creating timeless keepsakes for growing families.",
            "profile_photo": "https://plus.unsplash.com/premium_photo-1682092039530-584ae1d9da7f?auto=format&fit=crop&w=900&q=80",
            "portfolio_images": [
                "https://images.unsplash.com/photo-1494564930640-264a970b5241?auto=format&fit=crop&w=1200&q=80",
                "https://images.unsplash.com/photo-1617331140180-e8262094733a?auto=format&fit=crop&w=1200&q=80",
                "https://plus.unsplash.com/premium_photo-1664053011441-e61b42285903?auto=format&fit=crop&w=1200&q=80",
                "https://plus.unsplash.com/premium_photo-1663076211121-36754a46de8d?auto=format&fit=crop&w=1200&q=80",
            ],
        },
        {
            "full_name": "Rohan Deshmukh",
            "email": "rohan@capturemoments.in",
            "phone": "+91 98111 44556",
            "location": "Delhi, NCR",
            "experience_years": 9,
            "specialization": "Corporate & Portraits",
            "starting_price": 9500.0,
            "pricing_details": "Executive headshot & founder branding sessions from ₹9,500; full-day corporate summit coverage ₹32,000.",
            "about": "Delhi NCR portrait & corporate storyteller crafting crisp executive headshots, leadership profiles, and tech conference coverage.",
            "profile_photo": "https://images.unsplash.com/photo-1534864610617-9e707350e704?auto=format&fit=crop&w=900&q=80",
            "portfolio_images": [
                "https://images.unsplash.com/photo-1573166364839-1bfe9196c23e?auto=format&fit=crop&w=1200&q=80",
                "https://images.unsplash.com/photo-1561489396-888724a1543d?auto=format&fit=crop&w=1200&q=80",
                "https://images.unsplash.com/photo-1605270854320-07767ebafa10?auto=format&fit=crop&w=1200&q=80",
                "https://images.unsplash.com/photo-1534864610617-9e707350e704?auto=format&fit=crop&w=1200&q=80",
            ],
        },
        {
            "full_name": "Srinivas Rao",
            "email": "srinivas@capturemoments.in",
            "phone": "+91 98662 99001",
            "location": "Tirupati, Andhra Pradesh",
            "experience_years": 11,
            "specialization": "Wedding & Pre-Wedding",
            "starting_price": 15000.0,
            "pricing_details": "Traditional temple wedding & family ceremony packages starting at ₹15,000 with handcrafted photo album options.",
            "about": "Dedicated Tirupati & Rayalaseema wedding photographer experienced in traditional muhurthams, temple rituals, and scenic Tirumala hills pre-wedding portraits.",
            "profile_photo": "https://images.unsplash.com/photo-1605270854320-07767ebafa10?auto=format&fit=crop&w=900&q=80",
            "portfolio_images": [
                "https://images.unsplash.com/photo-1742891603141-95b87334ce00?auto=format&fit=crop&w=1200&q=80",
                "https://plus.unsplash.com/premium_photo-1682092632793-c7d75b23718e?auto=format&fit=crop&w=1200&q=80",
                "https://plus.unsplash.com/premium_photo-1698500034742-098f7fc04163?auto=format&fit=crop&w=1200&q=80",
                "https://plus.unsplash.com/premium_photo-1663076211121-36754a46de8d?auto=format&fit=crop&w=1200&q=80",
            ],
        },
    ]

    created_photographers = []
    for p in photographers_data:
        created = photo_repo.create(
            password_hash=generate_password_hash("Photo@123"),
            **p,
        )
        created_photographers.append(created)

    today = date.today()
    time_slots = ["09:00 AM - 11:00 AM", "02:00 PM - 04:00 PM", "04:30 PM - 06:30 PM"]

    for p in created_photographers:
        for offset in (2, 4, 6, 9, 12):
            d_str = (today + timedelta(days=offset)).isoformat()
            for ts in time_slots[:2]:
                avail_repo.add_slot(p["id"], d_str, ts)
        avail_repo.add_slot(p["id"], (today + timedelta(days=15)).isoformat(), time_slots[2])

    aarav = created_photographers[0]
    priya = created_photographers[1]
    karthik = created_photographers[2]
    ananya = created_photographers[3]
    rohan = created_photographers[4]
    srinivas = created_photographers[5]

    # Sample completed & upcoming bookings for Aarav Sharma (primary demo photographer)
    past_slot_1 = avail_repo.add_slot(aarav["id"], (today - timedelta(days=3)).isoformat(), "02:00 PM - 04:00 PM")
    past_slot_2 = avail_repo.add_slot(aarav["id"], (today - timedelta(days=35)).isoformat(), "09:00 AM - 11:00 AM")
    b1 = booking_repo.create_atomic_booking(
        client_1["id"], aarav["id"], past_slot_1["id"],
        "Wedding & Pre-Wedding", "Cubbon Park & Palace Grounds, Bengaluru",
        "Golden hour couple portraits in traditional silk attire.",
    )
    booking_repo.update_status(b1["id"], "completed", release_slot=False)
    review_repo.create(
        b1["id"], client_1["id"], aarav["id"], 5,
        "Aarav captured our pre-wedding shoot in Bengaluru effortlessly. Every portrait feels warm, natural, and timeless.",
    )

    b2 = booking_repo.create_atomic_booking(
        client_2["id"], aarav["id"], past_slot_2["id"],
        "Wedding & Pre-Wedding", "Taj West End, Bengaluru",
        "Morning muhurtham rituals & family group portraits.",
    )
    booking_repo.update_status(b2["id"], "completed", release_slot=False)
    review_repo.create(
        b2["id"], client_2["id"], aarav["id"], 5,
        "Super punctual for our 6 AM muhurtham and delivered our highlight gallery within 48 hours.",
    )

    aarav_slots = avail_repo.list_for_photographer(aarav["id"])
    future_open = [s for s in aarav_slots if not s["is_booked"]]
    if len(future_open) >= 2:
        b_conf = booking_repo.create_atomic_booking(
            client_2["id"], aarav["id"], future_open[0]["id"],
            "Wedding & Pre-Wedding", "ITC Windsor, Bengaluru",
            "Evening reception & candid couple portraits.",
        )
        booking_repo.update_status(b_conf["id"], "confirmed", release_slot=False)

        booking_repo.create_atomic_booking(
            client_1["id"], aarav["id"], future_open[1]["id"],
            "Haldi & Sangeet", "Indiranagar Courtyard, Bengaluru",
            "Looking for candid marigold flower shower frames.",
        )

    # Sample reviews for Priya, Karthik, Ananya, Rohan, and Srinivas
    sample_reviews = [
        (priya, "Haldi & Sangeet", "Banjara Hills, Hyderabad", "Priya's Haldi & Sangeet shots were bursting with joy and vibrant colours!", 5),
        (karthik, "Candid Event Photography", "Mylapore, Chennai", "Karthik blended right in with our guests and captured unforgettable candid moments.", 5),
        (ananya, "Maternity & Baby Shoot", "Bandra West, Mumbai", "Ananya was so patient and gentle during our newborn shoot. Worth every rupee!", 5),
        (rohan, "Corporate & Portraits", "Connaught Place, Delhi", "Crisp corporate headshots delivered the very next day for our leadership team.", 4),
        (srinivas, "Wedding & Pre-Wedding", "Alipiri Road, Tirupati", "Srinivas handled our entire temple wedding smoothly with wonderful family portraits.", 5),
    ]
    for idx, (photog, ev_type, loc, comment, score) in enumerate(sample_reviews, start=1):
        s_past = avail_repo.add_slot(photog["id"], (today - timedelta(days=4 + idx)).isoformat(), "11:30 AM - 01:30 PM")
        bk = booking_repo.create_atomic_booking(
            client_1["id"], photog["id"], s_past["id"],
            ev_type, loc, "Standard package booking.",
        )
        booking_repo.update_status(bk["id"], "completed", release_slot=False)
        review_repo.create(bk["id"], client_1["id"], photog["id"], score, comment)

    for p in created_photographers:
        photo_repo.recalculate_rating(p["id"])
