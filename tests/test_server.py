import http.cookiejar
import json
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener
from urllib.parse import urlsplit, parse_qs

from server import Application, GoMauritiusServer


class APIClient:
    def __init__(self, base_url):
        self.base_url = base_url
        self.cookies = http.cookiejar.CookieJar()
        self.opener = build_opener(HTTPCookieProcessor(self.cookies))
        self.csrf = ""

    def request(self, method, path, body=None, headers=None, expected_status=None):
        request_headers = {"Accept": "application/json"}
        request_headers.update(headers or {})
        if body is not None:
            request_headers["Content-Type"] = "application/json"
            request_headers.setdefault("X-CSRF-Token", self.csrf)
        raw_body = json.dumps(body).encode() if body is not None else None
        request = Request(self.base_url + path, data=raw_body, headers=request_headers, method=method)
        try:
            response = self.opener.open(request, timeout=3)
            status = response.status
            result = json.loads(response.read())
        except HTTPError as error:
            status = error.code
            result = json.loads(error.read())
        if expected_status is not None:
            assert status == expected_status, (status, result)
        return status, result

    def initialize_csrf(self):
        status, response = self.request("GET", "/api/v1/session")
        assert status == 200
        self.csrf = response["csrf_token"]
        return response


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        app = Application(f"{self.tempdir.name}/test.sqlite3")
        self.server = GoMauritiusServer(("127.0.0.1", 0), app)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        host, port = self.server.server_address
        self.base_url = f"http://{host}:{port}"
        self.client = APIClient(self.base_url)
        self.client.initialize_csrf()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
        self.tempdir.cleanup()

    def register(self, client=None, email="resident@example.mu"):
        client = client or self.client
        response = client.request(
            "POST",
            "/api/v1/auth/register",
            {"display_name": "Island Guest", "email": email, "password": "a-long-test-password-2026"},
            expected_status=201,
        )[1]
        client.initialize_csrf()
        return response

    def verify(self, client, response):
        token = parse_qs(urlsplit(response["development_verification_url"]).query)["verify"][0]
        status, result = client.request("POST", "/api/v1/auth/verify", {"token": token})
        self.assertEqual(status, 200, result)

    def test_registration_verification_login_persistence_and_logout(self):
        registered = self.register()
        self.assertFalse(registered["user"]["email_verified"])
        self.assertEqual(self.client.request("GET", "/api/v1/me")[0], 200)

        self.verify(self.client, registered)
        self.assertTrue(self.client.request("GET", "/api/v1/me")[1]["user"]["email_verified"])

        self.assertEqual(self.client.request("POST", "/api/v1/auth/logout", {}, expected_status=200)[0], 200)
        self.assertEqual(self.client.request("GET", "/api/v1/me")[0], 401)

        self.client.initialize_csrf()
        logged_in = self.client.request(
            "POST",
            "/api/v1/auth/login",
            {"email": "resident@example.mu", "password": "a-long-test-password-2026"},
            expected_status=200,
        )[1]
        self.assertEqual(logged_in["user"]["email"], "resident@example.mu")
        self.client.initialize_csrf()
        self.assertEqual(self.client.request("GET", "/api/v1/me")[0], 200)

    def test_duplicate_identity_and_invalid_password_are_rejected(self):
        self.register()
        status, result = self.client.request(
            "POST",
            "/api/v1/auth/register",
            {"display_name": "Another Guest", "email": "RESIDENT@example.mu", "password": "a-long-test-password-2026"},
        )
        self.assertEqual(status, 409)
        self.assertEqual(result["error"]["code"], "account_exists")
        status, result = self.client.request(
            "POST",
            "/api/v1/auth/register",
            {"display_name": "Short", "email": "short@example.mu", "password": "short"},
        )
        self.assertEqual(status, 400)
        self.assertEqual(result["error"]["code"], "invalid_password")

    def test_login_errors_are_generic_and_logout_revokes_session(self):
        self.register()
        status, result = self.client.request(
            "POST",
            "/api/v1/auth/login",
            {"email": "resident@example.mu", "password": "wrong-password"},
        )
        self.assertEqual(status, 401)
        self.assertEqual(result["error"]["message"], "Email or password is incorrect.")
        self.client.request("POST", "/api/v1/auth/logout", {}, expected_status=200)
        self.assertEqual(self.client.request("GET", "/api/v1/me")[0], 401)

    def test_account_can_have_independent_sessions_on_multiple_devices(self):
        self.register()
        second_device = APIClient(self.base_url)
        second_device.initialize_csrf()
        second_device.request(
            "POST",
            "/api/v1/auth/login",
            {"email": "resident@example.mu", "password": "a-long-test-password-2026"},
            expected_status=200,
        )
        self.assertEqual(self.client.request("GET", "/api/v1/me")[0], 200)
        self.assertEqual(second_device.request("GET", "/api/v1/me")[0], 200)
        second_device.initialize_csrf()
        second_device.request("POST", "/api/v1/auth/logout", {}, expected_status=200)
        self.assertEqual(second_device.request("GET", "/api/v1/me")[0], 401)
        self.assertEqual(self.client.request("GET", "/api/v1/me")[0], 200)

    def test_email_verification_is_required_for_booking(self):
        self.register()
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        status, result = self.client.request(
            "POST",
            "/api/v1/bookings",
            {"listing_id": "lagoon-house", "service_date": tomorrow, "quantity": 1},
            headers={"Idempotency-Key": "hold-unverified-user-1"},
        )
        self.assertEqual(status, 403)
        self.assertEqual(result["error"]["code"], "email_verification_required")

    def test_booking_holds_are_idempotent_and_cancellable(self):
        registered = self.register()
        self.verify(self.client, registered)
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        body = {"listing_id": "lagoon-house", "service_date": tomorrow, "quantity": 2}
        key = "test-booking-idempotency-0001"
        status, created = self.client.request(
            "POST", "/api/v1/bookings", body, headers={"Idempotency-Key": key}
        )
        self.assertEqual(status, 201, created)
        booking = created["booking"]
        self.assertEqual(booking["amount_minor"], 1_240_000)
        self.assertEqual(booking["currency"], "MUR")
        self.assertEqual(booking["status"], "held")

        status, replay = self.client.request(
            "POST", "/api/v1/bookings", body, headers={"Idempotency-Key": key}
        )
        self.assertEqual(status, 200)
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["booking"]["id"], booking["id"])

        status, conflict = self.client.request(
            "POST",
            "/api/v1/bookings",
            {**body, "quantity": 1},
            headers={"Idempotency-Key": key},
        )
        self.assertEqual(status, 409)
        self.assertEqual(conflict["error"]["code"], "idempotency_conflict")

        self.client.request("POST", f"/api/v1/bookings/{booking['id']}/cancel", {}, expected_status=200)
        bookings = self.client.request("GET", "/api/v1/me/bookings")[1]["bookings"]
        self.assertEqual(bookings[0]["status"], "cancelled")
        points = self.client.request("GET", "/api/v1/me/points")[1]
        self.assertEqual(points["available"], 0)

    def test_inventory_is_not_oversold(self):
        first = self.register(email="first@example.mu")
        self.verify(self.client, first)
        second_client = APIClient(self.base_url)
        second_client.initialize_csrf()
        second = self.register(second_client, email="second@example.mu")
        self.verify(second_client, second)
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        barrier = threading.Barrier(2)

        def reserve(client, key):
            barrier.wait(timeout=3)
            return client.request(
                "POST",
                "/api/v1/bookings",
                {"listing_id": "lagoon-house", "service_date": tomorrow, "quantity": 3},
                headers={"Idempotency-Key": key},
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(
                lambda args: reserve(*args),
                [(self.client, "first-customer-hold-0001"), (second_client, "second-customer-hold-01")],
            ))
        self.assertEqual(sorted(status for status, _ in results), [201, 409])
        rejected = next(result for status, result in results if status == 409)
        self.assertEqual(rejected["error"]["code"], "inventory_unavailable")

    def test_booking_data_is_customer_scoped_and_payment_is_disabled(self):
        first = self.register(email="first@example.mu")
        self.verify(self.client, first)
        second_client = APIClient(self.base_url)
        second_client.initialize_csrf()
        self.register(second_client, email="second@example.mu")
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        _, created = self.client.request(
            "POST",
            "/api/v1/bookings",
            {"listing_id": "west-coast-sail", "service_date": tomorrow, "quantity": 1},
            headers={"Idempotency-Key": "private-booking-first-001"},
        )
        booking_id = created["booking"]["id"]
        status, result = second_client.request(
            "POST", f"/api/v1/bookings/{booking_id}/cancel", {}, expected_status=404
        )
        self.assertEqual(status, 404)
        self.assertEqual(result["error"]["code"], "booking_not_found")
        status, result = self.client.request("POST", f"/api/v1/bookings/{booking_id}/payment", {}, expected_status=503)
        self.assertEqual(status, 503)
        self.assertEqual(result["error"]["code"], "payment_provider_not_configured")

    def test_csrf_and_cross_origin_requests_are_rejected(self):
        self.register()
        status, result = self.client.request(
            "POST",
            "/api/v1/auth/logout",
            {},
            headers={"X-CSRF-Token": "invalid-token"},
        )
        self.assertEqual(status, 403)
        self.assertEqual(result["error"]["code"], "csrf_failed")
        status, result = self.client.request(
            "POST",
            "/api/v1/auth/logout",
            {},
            headers={"Origin": "https://attacker.example"},
        )
        self.assertEqual(status, 403)
        self.assertEqual(result["error"]["code"], "invalid_origin")

    def test_public_catalogue_hides_inventory_capacity(self):
        status, response = self.client.request("GET", "/api/v1/listings")
        self.assertEqual(status, 200)
        self.assertEqual(len(response["listings"]), 6)
        self.assertNotIn("capacity", response["listings"][0])


if __name__ == "__main__":
    unittest.main()
