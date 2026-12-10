import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException, Response
from starlette.requests import Request

from src import app
from src.teacher_auth import (
    create_session_token,
    hash_password,
    load_teacher_credentials,
    verify_password,
    verify_session_token,
)


def make_request(cookie: str | None = None) -> Request:
    headers = []
    if cookie:
        headers.append((b"cookie", f"teacher_session={cookie}".encode("ascii")))
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "query_string": b"",
            "headers": headers,
            "server": ("testserver", 80),
            "client": ("testclient", 1234),
            "scheme": "http",
        }
    )


class TeacherAuthTests(unittest.TestCase):
    def test_password_hash_verifies_without_storing_plaintext(self):
        stored = hash_password("a-long-test-password")

        self.assertNotIn("a-long-test-password", str(stored))
        self.assertTrue(verify_password("a-long-test-password", stored))
        self.assertFalse(verify_password("incorrect-password", stored))

    def test_credentials_file_loads_valid_hashed_password(self):
        credentials = {"teacher": hash_password("a-long-test-password")}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "teachers.json"
            path.write_text(json.dumps(credentials), encoding="utf-8")

            self.assertEqual(load_teacher_credentials(path), credentials)

    def test_signed_sessions_reject_tampering_and_expiration(self):
        secret = b"test-session-secret"
        token = create_session_token("teacher", 4_000_000_000, secret)
        expired_token = create_session_token("teacher", 1, secret)

        self.assertEqual(verify_session_token(token, secret), "teacher")
        self.assertIsNone(verify_session_token(token + "tampered", secret))
        self.assertIsNone(verify_session_token(expired_token, secret))

    def test_unauthenticated_teacher_actions_are_rejected(self):
        request = make_request()
        activity_name = next(iter(app.activities))
        original_participants = list(app.activities[activity_name]["participants"])

        with self.assertRaises(HTTPException) as signup_error:
            app.signup_for_activity(
                activity_name, "new-student@mergington.edu", request
            )
        self.assertEqual(signup_error.exception.status_code, 401)

        with self.assertRaises(HTTPException) as unregister_error:
            app.unregister_from_activity(
                activity_name, original_participants[0], request
            )
        self.assertEqual(unregister_error.exception.status_code, 401)
        self.assertEqual(app.activities[activity_name]["participants"], original_participants)

    def test_authenticated_teacher_can_manage_signups(self):
        secret = b"test-session-secret"
        token = create_session_token("teacher", 4_000_000_000, secret)
        request = make_request(token)
        activity_name = next(iter(app.activities))
        email = "teacher-test@mergington.edu"
        participants = app.activities[activity_name]["participants"]

        with (
            patch.object(app, "session_secret_bytes", secret),
            patch.object(app, "teacher_credentials", {"teacher": {}}),
        ):
            try:
                app.signup_for_activity(activity_name, email, request)
                self.assertIn(email, participants)
                app.unregister_from_activity(activity_name, email, request)
                self.assertNotIn(email, participants)
            finally:
                if email in participants:
                    participants.remove(email)

    def test_valid_session_authenticates_known_teacher(self):
        secret = b"test-session-secret"
        token = create_session_token("teacher", 4_000_000_000, secret)

        with (
            patch.object(app, "session_secret_bytes", secret),
            patch.object(app, "teacher_credentials", {"teacher": {}}),
        ):
            self.assertEqual(app.authenticated_teacher(make_request(token)), "teacher")

    def test_login_sets_http_only_strict_cookie(self):
        password = "a-long-test-password"
        with (
            patch.object(app, "session_secret_bytes", b"test-session-secret"),
            patch.object(
                app, "teacher_credentials", {"teacher": hash_password(password)}
            ),
        ):
            response = Response()
            result = app.login(
                app.LoginRequest(username="teacher", password=password), response
            )

        self.assertTrue(result["authenticated"])
        cookie = response.headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=strict", cookie)


if __name__ == "__main__":
    unittest.main()
