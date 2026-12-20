import unittest
from datetime import date, timedelta
import json
import tempfile
import threading
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import server as app
from server import GoMauritiusHandler


class BookingValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        arrival = date.today() + timedelta(days=14)
        departure = arrival + timedelta(days=7)
        self.payload = {
            "stay_id": "north-shore-hideaway",
            "guest_name": "  Example Guest  ",
            "email": "example@example.com",
            "check_in": arrival.isoformat(),
            "check_out": departure.isoformat(),
            "guests": 2,
            "message": "",
        }

    def test_valid_request_is_normalized(self) -> None:
        booking, error = GoMauritiusHandler._validate_booking(self.payload)

        self.assertIsNone(error)
        self.assertEqual(booking["guest_name"], "Example Guest")

    def test_checkout_must_follow_checkin(self) -> None:
        payload = {**self.payload, "check_out": self.payload["check_in"]}

        _, error = GoMauritiusHandler._validate_booking(payload)

        self.assertEqual(error, "Check-out must be after check-in.")

    def test_stay_capacity_is_enforced(self) -> None:
        payload = {**self.payload, "guests": 3}

        _, error = GoMauritiusHandler._validate_booking(payload)

        self.assertEqual(error, "This stay does not have capacity for that many guests.")

    def test_unknown_stay_is_rejected(self) -> None:
        payload = {**self.payload, "stay_id": "not-a-stay"}

        _, error = GoMauritiusHandler._validate_booking(payload)

        self.assertEqual(error, "Please choose a valid stay.")


class ApiWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.original_database_dir = app.DATABASE_DIR
        cls.original_database_path = app.DATABASE_PATH
        app.DATABASE_DIR = Path(cls.temp_dir.name)
        app.DATABASE_PATH = Path(cls.temp_dir.name) / "test.sqlite3"
        app.initialize_database()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), GoMauritiusHandler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.httpd.server_port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join()
        app.DATABASE_DIR = cls.original_database_dir
        app.DATABASE_PATH = cls.original_database_path
        cls.temp_dir.cleanup()

    def setUp(self) -> None:
        self.cookies = CookieJar()
        self.client = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookies)
        )

    def request(
        self,
        path: str,
        payload: dict[str, object] | None = None,
    ) -> tuple[int, dict[str, Any], str]:
        data = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers={"Content-Type": "application/json"},
        )
        try:
            with self.client.open(request) as response:
                return response.status, json.load(response), response.headers.get(
                    "Set-Cookie", ""
                )
        except urllib.error.HTTPError as error:
            return error.code, json.load(error), error.headers.get("Set-Cookie", "")

    def test_deals_endpoint_returns_sample_offers(self) -> None:
        status, response, _ = self.request("/api/deals")

        self.assertEqual(status, 200)
        self.assertEqual(response["count"], 4)

    def test_booking_request_saves_discounted_estimate(self) -> None:
        arrival = date.today() + timedelta(days=30)
        departure = arrival + timedelta(days=3)
        status, response, _ = self.request(
            "/api/bookings",
            {
                "stay_id": "north-shore-hideaway",
                "guest_name": "Example Guest",
                "email": "example@example.com",
                "check_in": arrival.isoformat(),
                "check_out": departure.isoformat(),
                "guests": 2,
                "message": "",
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response["estimated_total"], 4123 * 3)
        self.assertEqual(response["currency"], "MUR")

    def test_account_register_session_login_and_logout(self) -> None:
        status, response, cookie = self.request(
            "/api/register",
            {
                "name": "Example Guest",
                "email": "example@example.com",
                "password": "LongTestPassword123",
            },
        )
        self.assertEqual(status, 201)
        self.assertIn("HttpOnly", cookie)
        self.assertEqual(response["user"]["email"], "example@example.com")
        self.assertEqual(self.request("/api/session")[1]["user"]["name"], "Example Guest")

        self.assertEqual(
            self.request(
                "/api/login",
                {"email": "example@example.com", "password": "not-the-password"},
            )[0],
            401,
        )
        self.assertEqual(
            self.request(
                "/api/login",
                {"email": "EXAMPLE@example.com", "password": "LongTestPassword123"},
            )[0],
            200,
        )
        self.assertEqual(self.request("/api/logout", {})[0], 200)
        self.assertIsNone(self.request("/api/session")[1]["user"])


if __name__ == "__main__":
    unittest.main()
