from __future__ import annotations

import json
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import uuid
from datetime import date, datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parent
PUBLIC_DIR = ROOT / "public"
DATABASE_DIR = ROOT / ".data"
DATABASE_PATH = DATABASE_DIR / "bookings.sqlite3"
SESSION_COOKIE = "go_mauritius_session"
SESSION_DURATION_SECONDS = 60 * 60 * 24 * 14
PASSWORD_ITERATIONS = 310_000

STAYS: list[dict[str, Any]] = [
    {
        "id": "north-shore-hideaway",
        "name": "North Shore Hideaway",
        "location": "Grand Baie",
        "region": "North Coast",
        "category": "Boutique hotel",
        "price_per_night": 4850,
        "rating": 4.9,
        "review_count": 128,
        "capacity": 2,
        "image": "https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=1000&q=85",
        "badge": "Guest favourite",
        "summary": "A calm, design-led hideaway minutes from the lagoon.",
        "amenities": ["Pool", "Breakfast", "Free Wi-Fi"],
        "deal": {"label": "Island early-bird", "discount_percent": 15, "tag": "Save 15%"},
    },
    {
        "id": "salt-and-sun-villa",
        "name": "Salt & Sun Villa",
        "location": "Flic en Flac",
        "region": "West Coast",
        "category": "Private villa",
        "price_per_night": 7200,
        "rating": 4.96,
        "review_count": 84,
        "capacity": 4,
        "image": "https://images.unsplash.com/photo-1613490493576-7fde63acd811?auto=format&fit=crop&w=1000&q=85",
        "badge": "Loved for the sunsets",
        "summary": "Slow mornings, a private pool, and the west coast at your door.",
        "amenities": ["Private pool", "Kitchen", "Free Wi-Fi"],
        "deal": {"label": "West coast weekender", "discount_percent": 12, "tag": "Save 12%"},
    },
    {
        "id": "le-morne-lagoon-lodge",
        "name": "Le Morne Lagoon Lodge",
        "location": "Le Morne",
        "region": "South Coast",
        "category": "Beachfront stay",
        "price_per_night": 8950,
        "rating": 4.92,
        "review_count": 96,
        "capacity": 2,
        "image": "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?auto=format&fit=crop&w=1000&q=85",
        "badge": "Beachfront",
        "summary": "Wake up beside the lagoon beneath the iconic mountain.",
        "amenities": ["Beach access", "Breakfast", "Air conditioning"],
        "deal": {"label": "Lagoon days", "discount_percent": 18, "tag": "Save 18%"},
    },
    {
        "id": "belle-mare-blue",
        "name": "Belle Mare Blue",
        "location": "Belle Mare",
        "region": "East Coast",
        "category": "Ocean-view suite",
        "price_per_night": 6500,
        "rating": 4.88,
        "review_count": 71,
        "capacity": 3,
        "image": "https://images.unsplash.com/photo-1575429198097-0414ec08e8cd?auto=format&fit=crop&w=1000&q=85",
        "badge": "A little more space",
        "summary": "An airy island suite with a long stretch of sand nearby.",
        "amenities": ["Ocean view", "Pool", "Free Wi-Fi"],
        "deal": {"label": "East coast escape", "discount_percent": 10, "tag": "Save 10%"},
    },
    {
        "id": "port-louis-city-nest",
        "name": "Port Louis City Nest",
        "location": "Port Louis",
        "region": "Central Mauritius",
        "category": "City apartment",
        "price_per_night": 3400,
        "rating": 4.78,
        "review_count": 53,
        "capacity": 2,
        "image": "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?auto=format&fit=crop&w=1000&q=85",
        "badge": "Close to everything",
        "summary": "A bright base for markets, museums, and the city's food scene.",
        "amenities": ["Kitchen", "City centre", "Free Wi-Fi"],
    },
    {
        "id": "trou-aux-biches-retreat",
        "name": "Trou aux Biches Retreat",
        "location": "Trou aux Biches",
        "region": "North Coast",
        "category": "Garden bungalow",
        "price_per_night": 5600,
        "rating": 4.91,
        "review_count": 62,
        "capacity": 4,
        "image": "https://images.unsplash.com/photo-1564013799919-ab600027ffc6?auto=format&fit=crop&w=1000&q=85",
        "badge": "Great for families",
        "summary": "A leafy bungalow near one of the island's favourite beaches.",
        "amenities": ["Garden", "Kitchen", "Family friendly"],
    },
]


def initialize_database() -> None:
    DATABASE_DIR.mkdir(exist_ok=True)
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS booking_requests (
                id TEXT PRIMARY KEY,
                stay_id TEXT NOT NULL,
                guest_name TEXT NOT NULL,
                email TEXT NOT NULL,
                check_in TEXT NOT NULL,
                check_out TEXT NOT NULL,
                guests INTEGER NOT NULL,
                message TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                deal_discount_percent INTEGER NOT NULL DEFAULT 0,
                estimated_total INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(booking_requests)")
        }
        if "deal_discount_percent" not in columns:
            connection.execute(
                "ALTER TABLE booking_requests ADD COLUMN deal_discount_percent INTEGER NOT NULL DEFAULT 0"
            )
        if "estimated_total" not in columns:
            connection.execute(
                "ALTER TABLE booking_requests ADD COLUMN estimated_total INTEGER NOT NULL DEFAULT 0"
            )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash BLOB NOT NULL,
                password_salt BLOB NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            )
            """
        )


class GoMauritiusHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.pending_cookie: str | None = None
        super().__init__(*args, directory=str(PUBLIC_DIR), **kwargs)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if self.pending_cookie:
            self.send_header("Set-Cookie", self.pending_cookie)
            self.pending_cookie = None
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed_url = urlparse(self.path)
        if parsed_url.path == "/api/health":
            self._send_json(200, {"status": "ok", "service": "go-mauritius"})
            return

        if parsed_url.path == "/api/session":
            user = self._current_user()
            self._send_json(200, {"user": user})
            return

        if parsed_url.path == "/api/deals":
            deals = [stay for stay in STAYS if "deal" in stay]
            self._send_json(200, {"deals": deals, "count": len(deals)})
            return

        if parsed_url.path.startswith("/api/stays/"):
            stay_id = parsed_url.path.removeprefix("/api/stays/")
            stay = next((item for item in STAYS if item["id"] == stay_id), None)
            if stay is None:
                self._send_json(404, {"error": "Stay not found."})
                return
            self._send_json(200, {"stay": stay})
            return

        if parsed_url.path == "/api/stays":
            query = parse_qs(parsed_url.query)
            destination = query.get("destination", [""])[0].strip().casefold()
            try:
                guests = int(query.get("guests", ["1"])[0])
            except ValueError:
                self._send_json(400, {"error": "Guests must be a whole number."})
                return

            if not 1 <= guests <= 10:
                self._send_json(400, {"error": "Guests must be between 1 and 10."})
                return

            filtered_stays = [
                stay
                for stay in STAYS
                if guests <= stay["capacity"]
                and (
                    not destination
                    or destination in stay["location"].casefold()
                    or destination in stay["region"].casefold()
                )
            ]
            self._send_json(
                200,
                {"stays": filtered_stays, "count": len(filtered_stays)},
            )
            return

        if parsed_url.path.startswith("/api/"):
            self._send_json(404, {"error": "API endpoint not found."})
            return

        self.path = parsed_url.path or "/"
        super().do_GET()

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path not in {"/api/bookings", "/api/register", "/api/login", "/api/logout"}:
            self._send_json(404, {"error": "API endpoint not found."})
            return

        payload, error = self._read_json_body()
        if error:
            self._send_json(400, {"error": error})
            return

        if path == "/api/register":
            self._register(payload)
            return
        if path == "/api/login":
            self._login(payload)
            return
        if path == "/api/logout":
            self._logout()
            return

        self._create_booking(payload)

    def _read_json_body(self) -> tuple[dict[str, Any], str | None]:
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return {}, "Invalid request body."

        if content_length <= 0 or content_length > 20_000:
            return {}, "Request body must be between 1 byte and 20 KB."

        try:
            payload = json.loads(self.rfile.read(content_length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}, "Request body must be valid JSON."

        if not isinstance(payload, dict):
            return {}, "Request body must be a JSON object."
        return payload, None

    def _create_booking(self, payload: dict[str, Any]) -> None:
        booking, error = self._validate_booking(payload)
        if error:
            self._send_json(400, {"error": error})
            return

        request_id = uuid.uuid4().hex[:10].upper()
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        stay = next(item for item in STAYS if item["id"] == booking["stay_id"])
        discount_percent = stay.get("deal", {}).get("discount_percent", 0)
        nightly_rate = int(
            stay["price_per_night"] * (1 - discount_percent / 100) + 0.5
        )
        nights = (date.fromisoformat(booking["check_out"]) - date.fromisoformat(booking["check_in"])).days
        estimated_total = nightly_rate * nights
        with sqlite3.connect(DATABASE_PATH) as connection:
            connection.execute(
                """
                INSERT INTO booking_requests (
                    id, stay_id, guest_name, email, check_in, check_out,
                    guests, message, created_at, deal_discount_percent, estimated_total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request_id,
                    booking["stay_id"],
                    booking["guest_name"],
                    booking["email"],
                    booking["check_in"],
                    booking["check_out"],
                    booking["guests"],
                    booking["message"],
                    created_at,
                    discount_percent,
                    estimated_total,
                ),
            )

        self._send_json(
            201,
            {
                "request_id": request_id,
                "status": "received",
                "message": "Your request is saved. The host will need to confirm availability.",
                "estimated_total": estimated_total,
                "currency": "MUR",
            },
        )

    def _register(self, payload: dict[str, Any]) -> None:
        name = payload.get("name")
        email = payload.get("email")
        password = payload.get("password")
        if not isinstance(name, str) or not 2 <= len(name.strip()) <= 100:
            self._send_json(400, {"error": "Name must be between 2 and 100 characters."})
            return
        if not isinstance(email, str) or len(email) > 254 or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()
        ):
            self._send_json(400, {"error": "Please enter a valid email address."})
            return
        if not isinstance(password, str) or not 10 <= len(password) <= 128:
            self._send_json(400, {"error": "Password must be between 10 and 128 characters."})
            return

        normalized_email = email.strip().casefold()
        salt = secrets.token_bytes(16)
        password_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
        )
        user_id = uuid.uuid4().hex
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            with sqlite3.connect(DATABASE_PATH) as connection:
                connection.execute(
                    """
                    INSERT INTO users (id, name, email, password_hash, password_salt, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (user_id, name.strip(), normalized_email, password_hash, salt, created_at),
                )
        except sqlite3.IntegrityError:
            self._send_json(409, {"error": "An account with that email already exists."})
            return

        self._start_session(user_id)
        self._send_json(
            201,
            {"user": {"id": user_id, "name": name.strip(), "email": normalized_email}},
        )

    def _login(self, payload: dict[str, Any]) -> None:
        email = payload.get("email")
        password = payload.get("password")
        if not isinstance(email, str) or not isinstance(password, str):
            self._send_json(400, {"error": "Enter your email and password."})
            return

        with sqlite3.connect(DATABASE_PATH) as connection:
            connection.row_factory = sqlite3.Row
            user = connection.execute(
                "SELECT id, name, email, password_hash, password_salt FROM users WHERE email = ?",
                (email.strip().casefold(),),
            ).fetchone()
        if user is None:
            self._send_json(401, {"error": "Email or password is incorrect."})
            return

        candidate_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), user["password_salt"], PASSWORD_ITERATIONS
        )
        if not hmac.compare_digest(candidate_hash, user["password_hash"]):
            self._send_json(401, {"error": "Email or password is incorrect."})
            return

        self._start_session(user["id"])
        self._send_json(
            200,
            {"user": {"id": user["id"], "name": user["name"], "email": user["email"]}},
        )

    def _start_session(self, user_id: str) -> None:
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("ascii")).hexdigest()
        expires_at = int(datetime.now(timezone.utc).timestamp()) + SESSION_DURATION_SECONDS
        with sqlite3.connect(DATABASE_PATH) as connection:
            connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (int(datetime.now(timezone.utc).timestamp()),))
            connection.execute(
                "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
                (token_hash, user_id, expires_at),
            )
        secure = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
        self.pending_cookie = (
            f"{SESSION_COOKIE}={token}; Path=/; Max-Age={SESSION_DURATION_SECONDS}; "
            f"HttpOnly; SameSite=Lax{secure}"
        )

    def _current_user(self) -> dict[str, str] | None:
        cookie_header = self.headers.get("Cookie", "")
        cookies = {}
        for item in cookie_header.split(";"):
            name, separator, value = item.strip().partition("=")
            if separator:
                cookies[name] = value
        token = cookies.get(SESSION_COOKIE)
        if not token:
            return None

        token_hash = hashlib.sha256(token.encode("ascii", errors="ignore")).hexdigest()
        now = int(datetime.now(timezone.utc).timestamp())
        with sqlite3.connect(DATABASE_PATH) as connection:
            connection.row_factory = sqlite3.Row
            row = connection.execute(
                """
                SELECT users.id, users.name, users.email
                FROM sessions JOIN users ON users.id = sessions.user_id
                WHERE sessions.token_hash = ? AND sessions.expires_at > ?
                """,
                (token_hash, now),
            ).fetchone()
            connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
        if row is None:
            return None
        return {"id": row["id"], "name": row["name"], "email": row["email"]}

    def _logout(self) -> None:
        cookie_header = self.headers.get("Cookie", "")
        token = None
        for item in cookie_header.split(";"):
            name, separator, value = item.strip().partition("=")
            if separator and name == SESSION_COOKIE:
                token = value
                break
        if token:
            token_hash = hashlib.sha256(token.encode("ascii", errors="ignore")).hexdigest()
            with sqlite3.connect(DATABASE_PATH) as connection:
                connection.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
        self.pending_cookie = (
            f"{SESSION_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"
        )
        self._send_json(200, {"status": "signed_out"})

    @staticmethod
    def _validate_booking(
        payload: dict[str, Any],
    ) -> tuple[dict[str, Any], str | None]:
        stay_id = payload.get("stay_id")
        guest_name = payload.get("guest_name")
        email = payload.get("email")
        check_in = payload.get("check_in")
        check_out = payload.get("check_out")
        guests = payload.get("guests")
        message = payload.get("message", "")

        stay_ids = {stay["id"] for stay in STAYS}
        if not isinstance(stay_id, str) or stay_id not in stay_ids:
            return {}, "Please choose a valid stay."
        if not isinstance(guest_name, str) or not 2 <= len(guest_name.strip()) <= 100:
            return {}, "Please enter your name (2 to 100 characters)."
        if not isinstance(email, str) or len(email) > 254 or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+", email
        ):
            return {}, "Please enter a valid email address."
        if not isinstance(check_in, str) or not isinstance(check_out, str):
            return {}, "Please choose check-in and check-out dates."

        try:
            arrival = date.fromisoformat(check_in)
            departure = date.fromisoformat(check_out)
        except ValueError:
            return {}, "Dates must use the YYYY-MM-DD format."

        if arrival < date.today():
            return {}, "Check-in date cannot be in the past."
        if departure <= arrival:
            return {}, "Check-out must be after check-in."
        if isinstance(guests, bool) or not isinstance(guests, int) or not 1 <= guests <= 10:
            return {}, "Guests must be a whole number between 1 and 10."
        if guests > next(stay["capacity"] for stay in STAYS if stay["id"] == stay_id):
            return {}, "This stay does not have capacity for that many guests."
        if not isinstance(message, str) or len(message) > 1000:
            return {}, "Message must be 1,000 characters or fewer."

        return {
            "stay_id": stay_id,
            "guest_name": guest_name.strip(),
            "email": email.strip(),
            "check_in": arrival.isoformat(),
            "check_out": departure.isoformat(),
            "guests": guests,
            "message": message.strip(),
        }, None


def main() -> None:
    initialize_database()
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), GoMauritiusHandler)
    print(f"Go Mauritius is running at http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Go Mauritius.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
