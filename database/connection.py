import sqlite3
from contextlib import contextmanager


def get_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection with foreign keys and Row factory enabled."""
    conn = sqlite3.connect(db_path, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: str):
    """Transactional context manager that commits on success and rolls back on error."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str) -> None:
    """Initialize all SQLite tables and double-booking protection indexes."""
    with db_session(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                phone TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS photographers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                phone TEXT NOT NULL,
                location TEXT NOT NULL,
                experience_years INTEGER NOT NULL DEFAULT 0,
                specialization TEXT NOT NULL,
                about TEXT NOT NULL DEFAULT '',
                starting_price REAL NOT NULL DEFAULT 12000.0,
                pricing_details TEXT NOT NULL DEFAULT 'Includes 4-hour coverage and 150 edited high-resolution photos.',
                profile_photo TEXT NOT NULL DEFAULT 'https://plus.unsplash.com/premium_photo-1682089787056-9ac0c78a2ac2?auto=format&fit=crop&w=900&q=80',
                portfolio_images TEXT NOT NULL DEFAULT '[]',
                rating REAL NOT NULL DEFAULT 5.0,
                review_count INTEGER NOT NULL DEFAULT 0,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS availability (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                photographer_id INTEGER NOT NULL,
                available_date TEXT NOT NULL,
                time_slot TEXT NOT NULL,
                is_booked INTEGER NOT NULL DEFAULT 0 CHECK (is_booked IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (photographer_id) REFERENCES photographers(id) ON DELETE CASCADE,
                UNIQUE (photographer_id, available_date, time_slot)
            );

            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL,
                photographer_id INTEGER NOT NULL,
                availability_id INTEGER NOT NULL,
                booking_date TEXT NOT NULL,
                time_slot TEXT NOT NULL,
                event_type TEXT NOT NULL,
                event_location TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                price REAL NOT NULL DEFAULT 0.0,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'confirmed', 'completed', 'cancelled', 'rejected')),
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE,
                FOREIGN KEY (photographer_id) REFERENCES photographers(id) ON DELETE CASCADE,
                FOREIGN KEY (availability_id) REFERENCES availability(id) ON DELETE RESTRICT
            );

            -- Database-level guarantee preventing double-booking on active slots
            CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_active_slot_booking
                ON bookings (availability_id)
                WHERE status IN ('pending', 'confirmed', 'completed');

            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_id INTEGER NOT NULL UNIQUE,
                client_id INTEGER NOT NULL,
                photographer_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                comment TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
                FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE,
                FOREIGN KEY (photographer_id) REFERENCES photographers(id) ON DELETE CASCADE
            );
            """
        )
