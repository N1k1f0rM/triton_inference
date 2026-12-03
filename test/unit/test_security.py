import unittest

import jwt

import test._env  # noqa: F401
from app.security.security import (
    create_access_token,
    create_refresh_token,
    decode_password,
    get_password_hash,
    get_token_hash,
    verify_password,
)


class PasswordTests(unittest.TestCase):
    def test_hash_is_not_the_password_itself(self):
        hashed = get_password_hash("secret")
        self.assertNotEqual(hashed, "secret")
        self.assertTrue(verify_password("secret", hashed))
        self.assertFalse(verify_password("other", hashed))


class TokenTests(unittest.TestCase):
    def test_access_token_roundtrip(self):
        token = create_access_token({"sub": "7"})
        payload = decode_password(token, expected_type="access")
        self.assertEqual(payload["sub"], "7")
        self.assertEqual(payload["type"], "access")

    def test_refresh_token_is_rejected_as_access(self):
        token = create_refresh_token({"sub": "7"})
        with self.assertRaises(jwt.InvalidTokenError):
            decode_password(token, expected_type="access")

    def test_same_string_hashes_the_same(self):
        self.assertEqual(get_token_hash("abc"), get_token_hash("abc"))
        self.assertNotEqual(get_token_hash("abc"), get_token_hash("abd"))
