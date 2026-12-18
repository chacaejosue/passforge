import re
import string
import unittest
import uuid

from backend.passforge.app import create_app
from backend.passforge.generator import (
    AMBIGUOUS_CHARS,
    MIN_LENGTH,
    SAFE_SYMBOLS,
    build_character_pools,
    estimate_entropy,
    estimate_passphrase_entropy,
)
from backend.passforge.wordlist import SPANISH_WORDS


class TestPasswordAPI(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "ok")

    def test_generates_password(self):
        response = self.client.post("/api/passwords", json={"length": 24})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["length"], 24)
        self.assertEqual(len(response.json["password"]), 24)
        self.assertIn("estimated_exhaustive_years", response.json)
        self.assertEqual(response.json["guesses_per_second"], 100_000_000_000)

    def test_entropy_estimate_for_minimum_length(self):
        response = self.client.post("/api/passwords", json={"length": 12})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["entropy"], 78.7)
        self.assertGreater(response.json["estimated_exhaustive_years"], 100_000)

    def test_rejects_length_below_minimum(self):
        response = self.client.post("/api/passwords", json={"length": MIN_LENGTH - 1})
        self.assertEqual(response.status_code, 400)

    def test_rejects_invalid_options(self):
        response = self.client.post(
            "/api/passwords",
            json={"length": 20, "symbols": "yes"},
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_invalid_new_boolean_options(self):
        for field in ("exclude_ambiguous", "safe_symbols"):
            response = self.client.post(
                "/api/passwords",
                json={"length": 20, field: "true"},
            )
            self.assertEqual(response.status_code, 400)

    def test_rejects_boolean_length(self):
        response = self.client.post("/api/passwords", json={"length": True})
        self.assertEqual(response.status_code, 400)

    def test_rejects_length_above_maximum(self):
        response = self.client.post("/api/passwords", json={"length": 256})
        self.assertEqual(response.status_code, 400)

    def test_rejects_all_disabled_options(self):
        response = self.client.post(
            "/api/passwords",
            json={
                "length": 16,
                "lowercase": False,
                "uppercase": False,
                "digits": False,
                "symbols": False,
            },
        )
        self.assertEqual(response.status_code, 400)

    def test_generates_digits_only_when_selected(self):
        response = self.client.post(
            "/api/passwords",
            json={
                "length": 18,
                "lowercase": False,
                "uppercase": False,
                "digits": True,
                "symbols": False,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(all(ch in string.digits for ch in response.json["password"]))

    def test_exclude_ambiguous_and_entropy(self):
        response = self.client.post(
            "/api/passwords",
            json={"length": 64, "exclude_ambiguous": True},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(any(ch in AMBIGUOUS_CHARS for ch in response.json["password"]))
        _, size = build_character_pools(exclude_ambiguous=True)
        self.assertEqual(response.json["entropy"], estimate_entropy(64, size))

    def test_safe_symbols_and_entropy(self):
        unsafe = set(string.punctuation) - set(SAFE_SYMBOLS)
        response = self.client.post(
            "/api/passwords",
            json={"length": 64, "safe_symbols": True},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(any(ch in unsafe for ch in response.json["password"]))
        _, size = build_character_pools(safe_symbols=True)
        self.assertEqual(response.json["entropy"], estimate_entropy(64, size))

    def test_security_and_cors_headers(self):
        response = self.client.post(
            "/api/passwords",
            json={"length": 16},
            headers={"Origin": "http://localhost:4321"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("Access-Control-Allow-Origin"),
            "http://localhost:4321",
        )
        self.assertIn("no-store", response.headers.get("Cache-Control", ""))
        self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(response.headers.get("X-Frame-Options"), "DENY")

    def test_rate_limiting_applies_across_all_api_post_endpoints(self):
        limited_client = create_app(rate_limit_per_minute=2).test_client()
        self.assertEqual(
            limited_client.post("/api/passwords", json={"length": 16}).status_code,
            200,
        )
        self.assertEqual(
            limited_client.post("/api/passphrases", json={"words": 5}).status_code,
            200,
        )
        blocked_token = limited_client.post(
            "/api/tokens", json={"format": "hex", "bytes_length": 16}
        )
        self.assertEqual(blocked_token.status_code, 429)
        self.assertIn("Retry-After", blocked_token.headers)


class TestPassphrasesAPI(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_options_cors(self):
        response = self.client.options(
            "/api/passphrases", headers={"Origin": "http://localhost:4321"}
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(
            response.headers.get("Access-Control-Allow-Origin"),
            "http://localhost:4321",
        )

    def test_generates_default_passphrase(self):
        response = self.client.post("/api/passphrases", json={})
        self.assertEqual(response.status_code, 200)
        data = response.json
        self.assertEqual(data["words"], 5)
        self.assertEqual(data["length"], len(data["passphrase"]))
        self.assertEqual(data["entropy"], estimate_passphrase_entropy(5, False))
        self.assertIn("estimated_exhaustive_years", data)
        self.assertEqual(data["guesses_per_second"], 100_000_000_000)
        parts = data["passphrase"].split("-")
        self.assertEqual(len(parts), 5)
        for part in parts:
            self.assertIn(part, SPANISH_WORDS)

    def test_generates_custom_passphrase(self):
        response = self.client.post(
            "/api/passphrases",
            json={
                "words": 6,
                "separator": "_",
                "capitalize": True,
                "include_number": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json
        self.assertEqual(data["words"], 6)
        self.assertEqual(data["entropy"], estimate_passphrase_entropy(6, True))
        parts = data["passphrase"].split("_")
        self.assertEqual(len(parts), 7)
        self.assertRegex(parts[-1], r"^\d{2}$")
        for word in parts[:-1]:
            self.assertTrue(word[0].isupper())

    def test_generates_12_and_16_word_passphrases_excellent_entropy(self):
        for words in (12, 16):
            response = self.client.post("/api/passphrases", json={"words": words})
            self.assertEqual(response.status_code, 200)
            data = response.json
            self.assertEqual(data["words"], words)
            self.assertEqual(len(data["passphrase"].split("-")), words)
            self.assertGreaterEqual(data["entropy"], 120.0)

    def test_rejects_invalid_passphrase_inputs(self):
        invalid_payloads = [
            {"words": 3},
            {"words": 17},
            {"words": True},
            {"separator": "/"},
            {"capitalize": "yes"},
            {"include_number": 1},
        ]
        for payload in invalid_payloads:
            response = self.client.post("/api/passphrases", json=payload)
            self.assertEqual(response.status_code, 400, f"Expected 400 for {payload}")


class TestTokensAPI(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_options_cors(self):
        response = self.client.options(
            "/api/tokens", headers={"Origin": "http://localhost:4321"}
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(
            response.headers.get("Access-Control-Allow-Origin"),
            "http://localhost:4321",
        )

    def test_generates_hex_token(self):
        response = self.client.post(
            "/api/tokens", json={"format": "hex", "bytes_length": 32}
        )
        self.assertEqual(response.status_code, 200)
        data = response.json
        self.assertEqual(data["format"], "hex")
        self.assertEqual(data["length"], 64)
        self.assertEqual(len(data["token"]), 64)
        self.assertEqual(data["entropy"], 256.0)
        self.assertRegex(data["token"], r"^[0-9a-f]+$")

    def test_generates_urlsafe_token(self):
        response = self.client.post(
            "/api/tokens", json={"format": "urlsafe", "bytes_length": 24}
        )
        self.assertEqual(response.status_code, 200)
        data = response.json
        self.assertEqual(data["format"], "urlsafe")
        self.assertEqual(data["length"], len(data["token"]))
        self.assertEqual(data["entropy"], 192.0)
        self.assertTrue(re.fullmatch(r"[A-Za-z0-9_-]+", data["token"]))

    def test_generates_uuid4_token(self):
        response = self.client.post(
            "/api/tokens", json={"format": "uuid4", "bytes_length": 999}
        )
        self.assertEqual(response.status_code, 200)
        data = response.json
        self.assertEqual(data["format"], "uuid4")
        self.assertEqual(data["entropy"], 122.0)
        self.assertEqual(data["length"], len(data["token"]))
        self.assertEqual(uuid.UUID(data["token"]).version, 4)

    def test_rejects_invalid_token_inputs(self):
        invalid_payloads = [
            {"format": "base64"},
            {"format": "hex", "bytes_length": 8},
            {"format": "hex", "bytes_length": 128},
            {"format": "urlsafe", "bytes_length": True},
            {"format": "hex", "bytes_length": "32"},
        ]
        for payload in invalid_payloads:
            response = self.client.post("/api/tokens", json=payload)
            self.assertEqual(response.status_code, 400, f"Expected 400 for {payload}")


if __name__ == "__main__":
    unittest.main()
