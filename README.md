# CaptureMoments — Full-Stack Photographer Booking Platform

CaptureMoments connects clients with professional photographers, enabling talent discovery, portfolio inspection, real-time calendar slot reservation with double-booking prevention, and dedicated dashboards for both Clients and Photographers.

## Folder Structure

```text
CaptureMoments/
├── app.py                        # Flask application factory & entry point
├── config.py                     # Local config & future AWS integration switches
├── requirements.txt              # Python dependencies (Flask, Werkzeug, pytest)
├── README.md                     # Documentation & run instructions
├── capturemoments.db             # Auto-created SQLite database on first launch
├── backend/
│   ├── auth.py                   # Password hashing, session management, role guards
│   ├── notifications.py          # Notification interface (local log now; Amazon SNS later)
│   ├── routes_api.py             # REST API endpoints (/api/...)
│   ├── routes_pages.py           # Server-rendered HTML page routes
│   ├── services.py               # Booking workflows & monthly earnings calculations
│   └── validators.py             # Strict backend input validation
├── database/
│   ├── connection.py             # SQLite connection, transactions, schema initialization
│   ├── repositories.py           # Modular Repository classes (ready for DynamoDB swap)
│   └── seed.py                   # Realistic sample photographers, slots, bookings & reviews
├── templates/
│   ├── base.html                 # Shared navigation, footer & toast system
│   ├── index.html                # Landing page with Client / Photographer gateways
│   ├── auth.html                 # Dual-role Login & Registration
│   ├── client_dashboard.html     # Search & filter photographers
│   ├── photographer_profile.html # Detailed profile, gallery, reviews & booking calendar
│   ├── client_bookings.html      # Client My Bookings (Upcoming, Completed, Cancelled)
│   └── photographer_dashboard.html # Studio dashboard (Schedules, Bookings, Earnings, Profile)
├── static/
│   ├── css/styles.css            # Responsive commercial photography UI stylesheet
│   ├── js/                       # Modular frontend scripts per page
│   ├── images/                   # Brand logo & editorial photography assets
│   └── uploads/                  # Uploaded photographer profile photos
└── tests/
    └── test_app.py               # Pytest suite covering auth, booking, slots & earnings
```

## Running Locally on Windows

1. Ensure **Python 3.10+** is installed on your Windows laptop (`python --version`).
2. Open PowerShell inside the `CaptureMoments` folder:
   ```powershell
   cd C:\Users\shann\.gemini\antigravity\scratch\CaptureMoments
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. Run the application:
   ```powershell
   python app.py
   ```
4. Open your browser to `http://127.0.0.1:5000`.

## Running the Automated Tests

```powershell
pytest -v
```

## Demo Accounts (Pre-seeded on First Run)

- **Client:** `client@capturemoments.in` / `Client@123`
- **Photographer:** `aarav@capturemoments.in` / `Photo@123`

## Future AWS Migration Readiness

- **Amazon DynamoDB:** Replace repository implementations in `database/repositories.py` while keeping `backend/services.py` and `backend/routes_api.py` unchanged.
- **Amazon SNS:** Implement SNS publishing inside `backend/notifications.py` (`NotificationService`).
- **Amazon EC2 / IAM / CloudWatch:** Deploy `app.py` behind Gunicorn/Waitress on EC2 with an IAM role for DynamoDB/SNS and CloudWatch logging.
