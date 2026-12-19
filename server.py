#!/usr/bin/env python3
"""Go Mauritius local API and static-site server (Python standard library only)."""

from __future__ import annotations

import hashlib
import hmac
import http.cookies
import json
import os
import re
import secrets
import smtplib
import sqlite3
import ssl
import sys
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parent
LISTINGS_PATH = ROOT / "data" / "listings.json"
SESSION_COOKIE = "gm_session"
CSRF_COOKIE = "gm_csrf"
SESSION_SECONDS = 7 * 24 * 60 * 60
VERIFICATION_SECONDS = 24 * 60 * 60
HOLD_SECONDS = 10 * 60
MAX_BODY_BYTES = 16_384
PASSWORD_MIN_LENGTH = 12
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,}$")
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/assets/favicon.svg": ("assets/favicon.svg", "image/svg+xml"),
    "/assets/lagoon-house.svg": ("assets/lagoon-house.svg", "image/svg+xml"),
    "/assets/le-morne-day.svg": ("assets/le-morne-day.svg", "image/svg+xml"),
    "/assets/west-coast-sail.svg": ("assets/west-coast-sail.svg", "image/svg+xml"),
    "/assets/east-hideaway.svg": ("assets/east-hideaway.svg", "image/svg+xml"),
    "/assets/chamarel-table.svg": ("assets/chamarel-table.svg", "image/svg+xml"),
    "/assets/north-market.svg": ("assets/north-market.svg", "image/svg+xml"),
}
COOKIE_TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{32,128}$")


class APIError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def utc_now() -> int:
    return int(time.time())


def mauritius_today() -> date:
    return datetime.now(ZoneInfo("Indian/Mauritius")).date()


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def password_hash(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=64)


def read_listings() -> list[dict]:
    with LISTINGS_PATH.open(encoding="utf-8") as file:
        rows = json.load(file)
    if not isinstance(rows, list) or not rows:
        raise RuntimeError("data/listings.json must contain a non-empty array")
    return rows


class Application:
    def __init__(self, database_path: str, environment: str = "development", public_base_url: str = ""):
        self.database_path = database_path
        self.environment = environment
        self.public_base_url = public_base_url.rstrip("/")
        self.secure_cookies = environment == "production"
        self.listings = {item["id"]: item for item in read_listings()}
        self._initialize_database()
        self.dummy_salt = secrets.token_bytes(16)
        self.dummy_password_hash = password_hash("not-a-real-user-password", self.dummy_salt)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        return connection

    def _initialize_database(self) -> None:
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    display_name TEXT NOT NULL,
                    password_salt BLOB NOT NULL,
                    password_hash BLOB NOT NULL,
                    email_verified INTEGER NOT NULL DEFAULT 0,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    csrf_hash TEXT NOT NULL,
                    expires_at INTEGER NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS sessions_user_idx ON sessions(user_id);
                CREATE TABLE IF NOT EXISTS email_verifications (
                    token_hash TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    expires_at INTEGER NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS auth_limits (
                    bucket TEXT PRIMARY KEY,
                    window_started INTEGER NOT NULL,
                    attempts INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS inventory (
                    listing_id TEXT NOT NULL,
                    service_date TEXT NOT NULL,
                    remaining INTEGER NOT NULL CHECK (remaining >= 0),
                    PRIMARY KEY (listing_id, service_date)
                );
                CREATE TABLE IF NOT EXISTS bookings (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id),
                    listing_id TEXT NOT NULL,
                    service_date TEXT NOT NULL,
                    quantity INTEGER NOT NULL CHECK (quantity > 0),
                    amount_minor INTEGER NOT NULL CHECK (amount_minor >= 0),
                    currency TEXT NOT NULL CHECK (currency = 'MUR'),
                    status TEXT NOT NULL,
                    hold_until INTEGER NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    created_at INTEGER NOT NULL,
                    UNIQUE (user_id, idempotency_key)
                );
                CREATE INDEX IF NOT EXISTS bookings_user_idx ON bookings(user_id, created_at DESC);
                CREATE TABLE IF NOT EXISTS points_ledger (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id),
                    booking_id TEXT REFERENCES bookings(id),
                    event_key TEXT NOT NULL UNIQUE,
                    event_type TEXT NOT NULL,
                    delta INTEGER NOT NULL,
                    created_at INTEGER NOT NULL,
                    reason TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS points_user_idx ON points_ledger(user_id, created_at DESC);
                """
            )

    def new_session(self, db: sqlite3.Connection, user_id: str) -> tuple[str, str]:
        token = secrets.token_urlsafe(48)
        csrf = secrets.token_urlsafe(32)
        now = utc_now()
        db.execute(
            "INSERT INTO sessions(token_hash, user_id, csrf_hash, expires_at, created_at) VALUES (?, ?, ?, ?, ?)",
            (token_hash(token), user_id, token_hash(csrf), now + SESSION_SECONDS, now),
        )
        return token, csrf

    def verify_email_token(self, token: str) -> None:
        if not COOKIE_TOKEN_RE.fullmatch(token):
            raise APIError(400, "invalid_verification_token", "The verification link is invalid or expired.")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            record = db.execute(
                "SELECT user_id, expires_at FROM email_verifications WHERE token_hash = ?",
                (token_hash(token),),
            ).fetchone()
            if not record or record["expires_at"] < utc_now():
                db.execute("DELETE FROM email_verifications WHERE token_hash = ?", (token_hash(token),))
                db.commit()
                raise APIError(400, "invalid_verification_token", "The verification link is invalid or expired.")
            db.execute("UPDATE users SET email_verified = 1 WHERE id = ?", (record["user_id"],))
            db.execute("DELETE FROM email_verifications WHERE user_id = ?", (record["user_id"],))
            db.commit()

    def send_verification_email(self, email: str, token: str) -> str | None:
        base_url = self.public_base_url or "http://127.0.0.1:8000"
        verification_url = f"{base_url}/?verify={token}"
        smtp_host = os.environ.get("GM_SMTP_HOST")
        if not smtp_host:
            if self.environment == "production":
                raise RuntimeError("GM_SMTP_HOST is required in production")
            print(f"Development-only email verification link for {email}: {verification_url}", file=sys.stderr)
            return verification_url

        message = EmailMessage()
        message["Subject"] = "Verify your Go Mauritius account"
        message["From"] = os.environ.get("GM_SMTP_FROM", "")
        message["To"] = email
        message.set_content(f"Verify your Go Mauritius account using this link:\n\n{verification_url}\n")
        port = int(os.environ.get("GM_SMTP_PORT", "587"))
        username = os.environ.get("GM_SMTP_USERNAME")
        password = os.environ.get("GM_SMTP_PASSWORD")
        timeout = 15
        if os.environ.get("GM_SMTP_TLS", "starttls").lower() == "ssl":
            with smtplib.SMTP_SSL(smtp_host, port, timeout=timeout, context=ssl.create_default_context()) as server:
                if username:
                    server.login(username, password or "")
                server.send_message(message)
        else:
            with smtplib.SMTP(smtp_host, port, timeout=timeout) as server:
                server.starttls(context=ssl.create_default_context())
                if username:
                    server.login(username, password or "")
                server.send_message(message)
        return None

    def session_user(self, token: str | None) -> sqlite3.Row | None:
        if not token or not COOKIE_TOKEN_RE.fullmatch(token):
            return None
        with self.connect() as db:
            row = db.execute(
                """
                SELECT users.id, users.email, users.display_name, users.email_verified,
                       sessions.csrf_hash, sessions.expires_at
                FROM sessions JOIN users ON users.id = sessions.user_id
                WHERE sessions.token_hash = ?
                """,
                (token_hash(token),),
            ).fetchone()
            if row and row["expires_at"] >= utc_now():
                return row
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(token),))
            return None

    def limit_auth_attempt(self, bucket: str, maximum: int = 8) -> None:
        now = utc_now()
        window = 15 * 60
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT window_started, attempts FROM auth_limits WHERE bucket = ?", (bucket,)).fetchone()
            if row and row["window_started"] + window > now and row["attempts"] >= maximum:
                db.rollback()
                raise APIError(429, "rate_limited", "Too many attempts. Please wait and try again.")
            if not row or row["window_started"] + window <= now:
                db.execute(
                    "INSERT INTO auth_limits(bucket, window_started, attempts) VALUES (?, ?, 1) "
                    "ON CONFLICT(bucket) DO UPDATE SET window_started=excluded.window_started, attempts=1",
                    (bucket, now),
                )
            else:
                db.execute("UPDATE auth_limits SET attempts = attempts + 1 WHERE bucket = ?", (bucket,))
            db.commit()

    def clear_auth_limit(self, bucket: str) -> None:
        with self.connect() as db:
            db.execute("DELETE FROM auth_limits WHERE bucket = ?", (bucket,))

    def expire_holds(self, db: sqlite3.Connection) -> None:
        now = utc_now()
        expired = db.execute(
            "SELECT id, listing_id, service_date, quantity FROM bookings WHERE status = 'held' AND hold_until <= ?",
            (now,),
        ).fetchall()
        for booking in expired:
            db.execute(
                "UPDATE inventory SET remaining = remaining + ? WHERE listing_id = ? AND service_date = ?",
                (booking["quantity"], booking["listing_id"], booking["service_date"]),
            )
            db.execute("UPDATE bookings SET status = 'expired' WHERE id = ?", (booking["id"],))


class GoMauritiusServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, application: Application):
        self.application = application
        super().__init__(address, RequestHandler)


class RequestHandler(BaseHTTPRequestHandler):
    server: GoMauritiusServer
    protocol_version = "HTTP/1.1"

    @property
    def app(self) -> Application:
        return self.server.application

    def log_message(self, fmt: str, *args) -> None:
        path = urlsplit(self.path).path
        sys.stderr.write(f"{self.address_string()} {self.command} {path}\n")

    def send_response_headers(
        self, status: int, content_type: str, length: int, cookies: list[str] | None = None
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "font-src 'self'; img-src 'self' data:; "
            "connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'",
        )
        self.send_header("Cache-Control", "no-store")
        for cookie in cookies or []:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()

    def send_json(self, status: int, payload: dict, cookies: list[str] | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response_headers(status, "application/json; charset=utf-8", len(body), cookies)
        self.wfile.write(body)

    def send_static(self, filename: str, content_type: str) -> None:
        body = (ROOT / filename).read_bytes()
        self.send_response_headers(HTTPStatus.OK, content_type, len(body))
        self.wfile.write(body)

    def cookie(self, name: str) -> str | None:
        cookie = http.cookies.SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except http.cookies.CookieError:
            return None
        morsel = cookie.get(name)
        return morsel.value if morsel else None

    def set_cookie(self, name: str, value: str, max_age: int, http_only: bool) -> str:
        cookie = http.cookies.SimpleCookie()
        cookie[name] = value
        cookie[name]["path"] = "/"
        cookie[name]["max-age"] = str(max_age)
        cookie[name]["samesite"] = "Lax" if http_only else "Strict"
        if http_only:
            cookie[name]["httponly"] = True
        if self.app.secure_cookies:
            cookie[name]["secure"] = True
        return cookie[name].OutputString()

    def clear_cookie(self, name: str, http_only: bool) -> str:
        return self.set_cookie(name, "", 0, http_only)

    def body_json(self) -> dict:
        if hasattr(self, "_parsed_body"):
            return self._parsed_body
        raw_body = self._raw_body if hasattr(self, "_raw_body") else self.read_raw_body()
        if not raw_body:
            raise APIError(400, "invalid_body_size", "Invalid request body.")
        if self.headers.get_content_type() != "application/json":
            raise APIError(415, "unsupported_media_type", "Send a JSON request body.")
        try:
            body = json.loads(raw_body)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise APIError(400, "invalid_json", "Request body must be valid JSON.") from error
        if not isinstance(body, dict):
            raise APIError(400, "invalid_json", "Request body must be a JSON object.")
        self._parsed_body = body
        return body

    def read_raw_body(self) -> bytes:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise APIError(400, "invalid_content_length", "Invalid request.") from error
        if length < 0 or length > MAX_BODY_BYTES:
            raise APIError(413, "invalid_body_size", "Invalid request body.")
        return self.rfile.read(length) if length else b""

    def require_csrf(self, session: sqlite3.Row | None = None) -> None:
        origin = self.headers.get("Origin")
        host = self.headers.get("Host", "")
        if origin:
            parsed = urlsplit(origin)
            if parsed.netloc.lower() != host.lower() or parsed.scheme not in ("http", "https"):
                raise APIError(403, "invalid_origin", "Request origin was rejected.")
        csrf_cookie = self.cookie(CSRF_COOKIE)
        csrf_header = self.headers.get("X-CSRF-Token", "")
        if not csrf_cookie or not hmac.compare_digest(csrf_cookie, csrf_header):
            raise APIError(403, "csrf_failed", "Refresh the page and try again.")
        if session and not hmac.compare_digest(token_hash(csrf_cookie), session["csrf_hash"]):
            raise APIError(403, "csrf_failed", "Refresh the page and try again.")

    def current_user(self) -> sqlite3.Row:
        user = self.app.session_user(self.cookie(SESSION_COOKIE))
        if not user:
            raise APIError(401, "authentication_required", "Sign in to continue.")
        return user

    def do_GET(self) -> None:
        try:
            self.route_get()
        except APIError as error:
            self.send_json(error.status, {"error": {"code": error.code, "message": error.message}})
        except (sqlite3.Error, OSError) as error:
            request_id = str(uuid.uuid4())
            print(f"Request {request_id} failed: {type(error).__name__}", file=sys.stderr)
            self.send_json(503, {"error": {"code": "service_unavailable", "message": "The service is temporarily unavailable.", "request_id": request_id}})
        except Exception as error:
            request_id = str(uuid.uuid4())
            print(f"Request {request_id} failed: {type(error).__name__}", file=sys.stderr)
            self.send_json(500, {"error": {"code": "internal_error", "message": "The request could not be completed.", "request_id": request_id}})

    def route_get(self) -> None:
        path = urlsplit(self.path).path
        if path == "/api/v1/session":
            self.get_session()
            return
        if path == "/api/v1/listings":
            self.get_listings()
            return
        if path == "/api/v1/me":
            user = self.current_user()
            self.send_json(200, {"user": self.public_user(user)})
            return
        if path == "/api/v1/me/bookings":
            self.get_bookings()
            return
        if path == "/api/v1/me/points":
            self.get_points()
            return
        if path in STATIC_FILES:
            filename, content_type = STATIC_FILES[path]
            self.send_static(filename, content_type)
            return
        self.send_json(404, {"error": {"code": "not_found", "message": "Page not found."}})

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        routes = {
            "/api/v1/auth/register": self.register,
            "/api/v1/auth/login": self.login,
            "/api/v1/auth/logout": self.logout,
            "/api/v1/auth/verify/resend": self.resend_verification,
            "/api/v1/auth/verify": self.verify_email,
            "/api/v1/bookings": self.create_booking,
        }
        try:
            self._raw_body = self.read_raw_body()
            if path.startswith("/api/v1/bookings/") and path.endswith("/cancel"):
                self.cancel_booking(path)
                return
            if path.startswith("/api/v1/bookings/") and path.endswith("/payment"):
                self.payment_unavailable()
                return
            route = routes.get(path)
            if not route:
                self.send_json(404, {"error": {"code": "not_found", "message": "API route not found."}})
                return
            route()
        except APIError as error:
            self.send_json(error.status, {"error": {"code": error.code, "message": error.message}})
        except (sqlite3.Error, OSError) as error:
            request_id = str(uuid.uuid4())
            print(f"Request {request_id} failed: {type(error).__name__}", file=sys.stderr)
            self.send_json(503, {"error": {"code": "service_unavailable", "message": "The service is temporarily unavailable.", "request_id": request_id}})
        except Exception as error:
            request_id = str(uuid.uuid4())
            print(f"Request {request_id} failed: {type(error).__name__}", file=sys.stderr)
            self.send_json(500, {"error": {"code": "internal_error", "message": "The request could not be completed.", "request_id": request_id}})

    def do_PUT(self) -> None:
        self.send_json(405, {"error": {"code": "method_not_allowed", "message": "Method not allowed."}})

    def do_DELETE(self) -> None:
        self.send_json(405, {"error": {"code": "method_not_allowed", "message": "Method not allowed."}})

    def do_OPTIONS(self) -> None:
        self.send_json(405, {"error": {"code": "method_not_allowed", "message": "Method not allowed."}})

    @staticmethod
    def public_user(user: sqlite3.Row) -> dict:
        return {
            "id": user["id"],
            "email": user["email"],
            "display_name": user["display_name"],
            "email_verified": bool(user["email_verified"]),
        }

    def get_session(self) -> None:
        csrf = self.cookie(CSRF_COOKIE)
        if not csrf or not COOKIE_TOKEN_RE.fullmatch(csrf):
            csrf = secrets.token_urlsafe(32)
        user = self.app.session_user(self.cookie(SESSION_COOKIE))
        cookies = []
        if self.cookie(CSRF_COOKIE) != csrf:
            cookies.append(self.set_cookie(CSRF_COOKIE, csrf, SESSION_SECONDS, False))
        self.send_json(
            200,
            {"user": self.public_user(user) if user else None, "csrf_token": csrf},
            cookies,
        )

    def get_listings(self) -> None:
        query = parse_qs(urlsplit(self.path).query)
        term = query.get("q", [""])[0].strip().casefold()
        region = query.get("region", [""])[0]
        category = query.get("category", [""])[0]
        result = []
        for listing in self.app.listings.values():
            searchable = " ".join(
                [listing["region"], *listing["name"].values(), *listing["location"].values(), *listing["description"].values()]
            ).casefold()
            if term and term not in searchable:
                continue
            if region and region != "all" and region != listing["region"]:
                continue
            if category and category != "all" and category != listing["category"]:
                continue
            result.append({key: value for key, value in listing.items() if key != "capacity"})
        self.send_json(200, {"listings": result, "currency": "MUR"})

    def register(self) -> None:
        self.require_csrf()
        body = self.body_json()
        email = str(body.get("email", "")).strip().lower()
        display_name = str(body.get("display_name", "")).strip()
        password = body.get("password", "")
        if not isinstance(password, str) or not EMAIL_RE.fullmatch(email) or not 1 <= len(display_name) <= 80:
            raise APIError(400, "invalid_registration", "Enter a valid email, display name and password.")
        if len(password) < PASSWORD_MIN_LENGTH or len(password) > 128:
            raise APIError(400, "invalid_password", f"Password must be between {PASSWORD_MIN_LENGTH} and 128 characters.")
        if any(ord(char) < 32 for char in display_name):
            raise APIError(400, "invalid_registration", "Enter a valid email, display name and password.")
        bucket = f"register:{self.client_bucket()}:{token_hash(email)}"
        self.app.limit_auth_attempt(bucket)
        user_id = str(uuid.uuid4())
        verification_token = secrets.token_urlsafe(32)
        salt = secrets.token_bytes(16)
        now = utc_now()
        try:
            with self.app.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute(
                    "INSERT INTO users(id, email, display_name, password_salt, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (user_id, email, display_name, salt, password_hash(password, salt), now),
                )
                db.execute(
                    "INSERT INTO email_verifications(token_hash, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
                    (token_hash(verification_token), user_id, now + VERIFICATION_SECONDS, now),
                )
                session_token, csrf = self.app.new_session(db, user_id)
                db.commit()
        except sqlite3.IntegrityError as error:
            raise APIError(409, "account_exists", "An account with this email already exists. Sign in instead.") from error

        try:
            verification_url = self.app.send_verification_email(email, verification_token)
        except (OSError, smtplib.SMTPException, RuntimeError) as error:
            print(f"Verification delivery failed for account {user_id}: {type(error).__name__}", file=sys.stderr)
            raise APIError(503, "verification_delivery_failed", "Your account was created, but verification could not be sent. Contact support before trying again.") from error
        cookies = [
            self.set_cookie(SESSION_COOKIE, session_token, SESSION_SECONDS, True),
            self.set_cookie(CSRF_COOKIE, csrf, SESSION_SECONDS, False),
        ]
        response = {"user": {"id": user_id, "email": email, "display_name": display_name, "email_verified": False}}
        if verification_url and self.app.environment != "production":
            response["development_verification_url"] = verification_url
        self.send_json(201, response, cookies)

    def login(self) -> None:
        self.require_csrf()
        body = self.body_json()
        email = str(body.get("email", "")).strip().lower()
        password = body.get("password", "")
        if not isinstance(password, str) or len(password) > 128:
            raise APIError(400, "invalid_credentials", "Email or password is incorrect.")
        bucket = f"login:{self.client_bucket()}:{token_hash(email)}"
        self.app.limit_auth_attempt(bucket)
        with self.app.connect() as db:
            user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            salt = user["password_salt"] if user else self.app.dummy_salt
            expected = user["password_hash"] if user else self.app.dummy_password_hash
            actual = password_hash(password, salt)
            if not user or not hmac.compare_digest(actual, expected):
                raise APIError(401, "invalid_credentials", "Email or password is incorrect.")
            db.execute("DELETE FROM sessions WHERE expires_at < ?", (utc_now(),))
            session_token, csrf = self.app.new_session(db, user["id"])
        self.app.clear_auth_limit(bucket)
        cookies = [
            self.set_cookie(SESSION_COOKIE, session_token, SESSION_SECONDS, True),
            self.set_cookie(CSRF_COOKIE, csrf, SESSION_SECONDS, False),
        ]
        self.send_json(200, {"user": self.public_user(user)}, cookies)

    def resend_verification(self) -> None:
        user = self.current_user()
        self.require_csrf(user)
        if user["email_verified"]:
            self.send_json(200, {"email_verified": True})
            return
        self.app.limit_auth_attempt(f"verify-resend:{user['id']}", maximum=3)
        token = secrets.token_urlsafe(32)
        now = utc_now()
        with self.app.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM email_verifications WHERE user_id = ?", (user["id"],))
            db.execute(
                "INSERT INTO email_verifications(token_hash, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
                (token_hash(token), user["id"], now + VERIFICATION_SECONDS, now),
            )
            db.commit()
        try:
            verification_url = self.app.send_verification_email(user["email"], token)
        except (OSError, smtplib.SMTPException, RuntimeError) as error:
            print(f"Verification resend failed for account {user['id']}: {type(error).__name__}", file=sys.stderr)
            raise APIError(503, "verification_delivery_failed", "Verification could not be sent. Please try again later.") from error
        response = {"email_verified": False}
        if verification_url and self.app.environment != "production":
            response["development_verification_url"] = verification_url
        self.send_json(200, response)

    def logout(self) -> None:
        user = self.app.session_user(self.cookie(SESSION_COOKIE))
        self.require_csrf(user)
        session_token = self.cookie(SESSION_COOKIE)
        if session_token:
            with self.app.connect() as db:
                db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(session_token),))
        cookies = [self.clear_cookie(SESSION_COOKIE, True), self.clear_cookie(CSRF_COOKIE, False)]
        self.send_json(200, {"logged_out": True}, cookies)

    def verify_email(self) -> None:
        self.require_csrf()
        token = self.body_json().get("token", "")
        if not isinstance(token, str):
            raise APIError(400, "invalid_verification_token", "The verification link is invalid or expired.")
        self.app.verify_email_token(token)
        self.send_json(200, {"email_verified": True})

    def get_bookings(self) -> None:
        user = self.current_user()
        with self.app.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self.app.expire_holds(db)
            rows = db.execute(
                "SELECT id, listing_id, service_date, quantity, amount_minor, currency, status, hold_until, created_at "
                "FROM bookings WHERE user_id = ? ORDER BY created_at DESC",
                (user["id"],),
            ).fetchall()
            db.commit()
        self.send_json(200, {"bookings": [dict(row) for row in rows]})

    def get_points(self) -> None:
        user = self.current_user()
        with self.app.connect() as db:
            rows = db.execute(
                "SELECT id, booking_id, event_type, delta, created_at, reason FROM points_ledger "
                "WHERE user_id = ? ORDER BY created_at DESC",
                (user["id"],),
            ).fetchall()
        total = sum(row["delta"] for row in rows)
        self.send_json(200, {"available": max(0, total), "ledger": [dict(row) for row in rows]})

    def create_booking(self) -> None:
        user = self.current_user()
        if not user["email_verified"]:
            raise APIError(403, "email_verification_required", "Verify your email before requesting a booking.")
        self.require_csrf(user)
        body = self.body_json()
        listing_id = body.get("listing_id")
        service_date = body.get("service_date")
        quantity = body.get("quantity")
        idempotency_key = self.headers.get("Idempotency-Key", "")
        if not isinstance(listing_id, str) or listing_id not in self.app.listings:
            raise APIError(400, "invalid_listing", "Choose an available listing.")
        today = mauritius_today()
        try:
            requested_date = date.fromisoformat(service_date)
        except (TypeError, ValueError) as error:
            raise APIError(400, "invalid_date", "Choose a valid service date.") from error
        if requested_date <= today or requested_date > today + timedelta(days=365):
            raise APIError(400, "invalid_date", "Choose a date within the next 12 months.")
        if type(quantity) is not int or not 1 <= quantity <= 10:
            raise APIError(400, "invalid_quantity", "Quantity must be between 1 and 10.")
        if not isinstance(idempotency_key, str) or not 16 <= len(idempotency_key) <= 128:
            raise APIError(400, "idempotency_key_required", "A valid Idempotency-Key header is required.")

        listing = self.app.listings[listing_id]
        amount_minor = int(listing["price"]) * 100 * quantity
        now = utc_now()
        booking_id = str(uuid.uuid4())
        with self.app.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self.app.expire_holds(db)
            existing = db.execute(
                "SELECT id, listing_id, service_date, quantity, amount_minor, currency, status, hold_until, created_at "
                "FROM bookings WHERE user_id = ? AND idempotency_key = ?",
                (user["id"], idempotency_key),
            ).fetchone()
            if existing:
                if (
                    existing["listing_id"] != listing_id
                    or existing["service_date"] != service_date
                    or existing["quantity"] != quantity
                ):
                    db.rollback()
                    raise APIError(409, "idempotency_conflict", "This Idempotency-Key was already used for a different request.")
                db.commit()
                self.send_json(200, {"booking": dict(existing), "replayed": True})
                return
            db.execute(
                "INSERT OR IGNORE INTO inventory(listing_id, service_date, remaining) VALUES (?, ?, ?)",
                (listing_id, service_date, listing["capacity"]),
            )
            stock = db.execute(
                "SELECT remaining FROM inventory WHERE listing_id = ? AND service_date = ?",
                (listing_id, service_date),
            ).fetchone()
            if stock["remaining"] < quantity:
                db.rollback()
                raise APIError(409, "inventory_unavailable", "That experience no longer has enough availability.")
            db.execute(
                "UPDATE inventory SET remaining = remaining - ? WHERE listing_id = ? AND service_date = ?",
                (quantity, listing_id, service_date),
            )
            hold_until = now + HOLD_SECONDS
            db.execute(
                "INSERT INTO bookings(id, user_id, listing_id, service_date, quantity, amount_minor, currency, status, hold_until, idempotency_key, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, 'MUR', 'held', ?, ?, ?)",
                (booking_id, user["id"], listing_id, service_date, quantity, amount_minor, hold_until, idempotency_key, now),
            )
            db.commit()
        self.send_json(
            201,
            {
                "booking": {
                    "id": booking_id,
                    "listing_id": listing_id,
                    "service_date": service_date,
                    "quantity": quantity,
                    "amount_minor": amount_minor,
                    "currency": "MUR",
                    "status": "held",
                    "hold_until": hold_until,
                    "created_at": now,
                }
            },
        )

    def cancel_booking(self, path: str) -> None:
        user = self.current_user()
        self.require_csrf(user)
        booking_id = path.removeprefix("/api/v1/bookings/").removesuffix("/cancel")
        if not re.fullmatch(r"[0-9a-f-]{36}", booking_id):
            raise APIError(404, "booking_not_found", "Booking not found.")
        with self.app.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self.app.expire_holds(db)
            booking = db.execute(
                "SELECT * FROM bookings WHERE id = ? AND user_id = ?",
                (booking_id, user["id"]),
            ).fetchone()
            if not booking:
                db.rollback()
                raise APIError(404, "booking_not_found", "Booking not found.")
            if booking["status"] != "held":
                db.rollback()
                raise APIError(409, "booking_not_cancellable", "Only an active unpaid hold can be cancelled.")
            db.execute(
                "UPDATE inventory SET remaining = remaining + ? WHERE listing_id = ? AND service_date = ?",
                (booking["quantity"], booking["listing_id"], booking["service_date"]),
            )
            db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
            db.commit()
        self.send_json(200, {"booking_id": booking_id, "status": "cancelled"})

    def payment_unavailable(self) -> None:
        self.current_user()
        raise APIError(503, "payment_provider_not_configured", "Online payment is not configured. No payment was taken.")

    def client_bucket(self) -> str:
        return token_hash(self.client_address[0])[:24]


def make_server(host: str = "127.0.0.1", port: int = 8000, database_path: str | None = None) -> GoMauritiusServer:
    environment = os.environ.get("GM_ENV", "development").lower()
    if environment not in ("development", "production"):
        raise RuntimeError("GM_ENV must be development or production")
    public_base_url = os.environ.get("GM_PUBLIC_BASE_URL", "")
    if environment == "production":
        if not public_base_url.startswith("https://"):
            raise RuntimeError("Set GM_PUBLIC_BASE_URL to the public HTTPS origin")
        if not os.environ.get("GM_SMTP_HOST") or not os.environ.get("GM_SMTP_FROM"):
            raise RuntimeError("Configure GM_SMTP_HOST and GM_SMTP_FROM before production")
    elif not public_base_url:
        public_base_url = f"http://{host}:{port}"
    app = Application(
        database_path or os.environ.get("GM_DATABASE_PATH", str(ROOT / "data" / "go-mauritius.sqlite3")),
        environment=environment,
        public_base_url=public_base_url,
    )
    return GoMauritiusServer((host, port), app)


def main() -> None:
    host = os.environ.get("GM_HOST", "127.0.0.1")
    port = int(os.environ.get("GM_PORT", "8000"))
    server = make_server(host, port)
    print(f"Go Mauritius server listening on http://{host}:{port} ({server.application.environment})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Go Mauritius server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
