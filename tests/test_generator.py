import math
import re
import string
import unittest
import uuid

from backend.passforge.wordlist import SPANISH_WORDS
from src.generator import (
    ALLOWED_SEPARATORS,
    AMBIGUOUS_CHARS,
    MAX_LENGTH,
    MAX_TOKEN_BYTES,
    MAX_WORDS,
    MIN_LENGTH,
    MIN_TOKEN_BYTES,
    MIN_WORDS,
    SAFE_SYMBOLS,
    build_character_pools,
    estimate_entropy,
    estimate_passphrase_entropy,
    estimate_token_entropy,
    generate_passphrase,
    generate_password,
    generate_token,
)


class TestGeneratePassword(unittest.TestCase):

    def test_returns_string(self):
        password = generate_password(16)
        self.assertIsInstance(password, str)

    def test_respects_requested_length(self):
        password = generate_password(16)
        self.assertEqual(len(password), 16)

    def test_rejects_length_below_minimum(self):
        with self.assertRaises(ValueError):
            generate_password(MIN_LENGTH - 1)

    def test_includes_lowercase_letter(self):
        password = generate_password(16)
        self.assertTrue(
            any(character in string.ascii_lowercase for character in password)
        )

    def test_includes_uppercase_letter(self):
        password = generate_password(16)
        self.assertTrue(
            any(character in string.ascii_uppercase for character in password)
        )

    def test_includes_digit(self):
        password = generate_password(16)
        self.assertTrue(
            any(character in string.digits for character in password)
        )

    def test_includes_symbol(self):
        password = generate_password(16)
        self.assertTrue(
            any(character in string.punctuation for character in password)
        )

    def test_rejects_length_above_maximum(self):
        with self.assertRaises(ValueError):
            generate_password(MAX_LENGTH + 1)

    def test_rejects_boolean_length(self):
        with self.assertRaises(TypeError):
            generate_password(True)

    def test_rejects_no_character_sets_enabled(self):
        with self.assertRaises(ValueError):
            generate_password(
                16,
                lowercase=False,
                uppercase=False,
                digits=False,
                symbols=False,
            )

    def test_respects_single_character_set_selection(self):
        password = generate_password(
            20,
            lowercase=False,
            uppercase=False,
            digits=True,
            symbols=False,
        )
        self.assertTrue(all(ch in string.digits for ch in password))

    def test_build_character_pools_exact_size(self):
        _, full_size = build_character_pools()
        self.assertEqual(full_size, 26 + 26 + 10 + len(string.punctuation))

        _, no_amb_size = build_character_pools(exclude_ambiguous=True)
        self.assertEqual(no_amb_size, full_size - len(AMBIGUOUS_CHARS))

        _, safe_size = build_character_pools(safe_symbols=True)
        self.assertEqual(safe_size, 26 + 26 + 10 + len(SAFE_SYMBOLS))

        _, both_size = build_character_pools(exclude_ambiguous=True, safe_symbols=True)
        self.assertEqual(
            both_size, 26 + 26 + 10 + len(SAFE_SYMBOLS) - len(AMBIGUOUS_CHARS)
        )

    def test_exclude_ambiguous_removes_all_ambiguous_chars(self):
        for _ in range(25):
            password = generate_password(MAX_LENGTH, exclude_ambiguous=True)
            self.assertFalse(any(ch in AMBIGUOUS_CHARS for ch in password))

    def test_safe_symbols_excludes_unsafe_punctuation(self):
        unsafe = set(string.punctuation) - set(SAFE_SYMBOLS)
        for _ in range(25):
            password = generate_password(MAX_LENGTH, safe_symbols=True)
            self.assertFalse(any(ch in unsafe for ch in password))
            self.assertTrue(any(ch in SAFE_SYMBOLS for ch in password))

    def test_entropy_changes_with_alphabet_options(self):
        _, full_size = build_character_pools()
        _, no_amb_size = build_character_pools(exclude_ambiguous=True)
        _, safe_size = build_character_pools(safe_symbols=True)

        full_entropy = estimate_entropy(20, full_size)
        no_amb_entropy = estimate_entropy(20, no_amb_size)
        safe_entropy = estimate_entropy(20, safe_size)

        self.assertLess(no_amb_entropy, full_entropy)
        self.assertLess(safe_entropy, full_entropy)


class TestWordlistAndPassphrase(unittest.TestCase):

    def test_wordlist_size_and_purity(self):
        self.assertGreaterEqual(len(SPANISH_WORDS), 512)
        self.assertEqual(len(SPANISH_WORDS), len(set(SPANISH_WORDS)))
        for word in SPANISH_WORDS:
            self.assertRegex(word, r"^[a-z]+$")

    def test_generate_passphrase_defaults(self):
        phrase = generate_passphrase()
        parts = phrase.split("-")
        self.assertEqual(len(parts), 5)
        for part in parts:
            self.assertIn(part, SPANISH_WORDS)

    def test_generate_passphrase_options(self):
        for sep in ALLOWED_SEPARATORS:
            phrase = generate_passphrase(
                words=6, separator=sep, capitalize=True, include_number=True
            )
            parts = phrase.split(sep)
            self.assertEqual(len(parts), 7)
            for word in parts[:-1]:
                self.assertTrue(word[0].isupper())
                self.assertIn(word.lower(), SPANISH_WORDS)
            self.assertRegex(parts[-1], r"^\d{2}$")

    def test_passphrase_entropy_calculation(self):
        expected_base = round(5 * math.log2(len(SPANISH_WORDS)), 1)
        expected_with_num = round(5 * math.log2(len(SPANISH_WORDS)) + math.log2(100), 1)
        self.assertEqual(estimate_passphrase_entropy(5, include_number=False), expected_base)
        self.assertEqual(estimate_passphrase_entropy(5, include_number=True), expected_with_num)

    def test_passphrase_validation_errors(self):
        with self.assertRaises(ValueError):
            generate_passphrase(words=MIN_WORDS - 1)
        with self.assertRaises(ValueError):
            generate_passphrase(words=MAX_WORDS + 1)
        with self.assertRaises(TypeError):
            generate_passphrase(words=True)
        with self.assertRaises(ValueError):
            generate_passphrase(separator="/")
        with self.assertRaises(TypeError):
            generate_passphrase(capitalize="yes")


class TestGenerateToken(unittest.TestCase):

    def test_hex_token(self):
        token = generate_token("hex", 32)
        self.assertEqual(len(token), 64)
        self.assertRegex(token, r"^[0-9a-f]+$")
        self.assertEqual(estimate_token_entropy("hex", 32), 256.0)

    def test_urlsafe_token(self):
        token = generate_token("urlsafe", 24)
        self.assertTrue(re.fullmatch(r"[A-Za-z0-9_-]+", token))
        self.assertEqual(estimate_token_entropy("urlsafe", 24), 192.0)

    def test_uuid4_token_ignores_bytes_length(self):
        token = generate_token("uuid4", bytes_length=999)
        parsed = uuid.UUID(token)
        self.assertEqual(parsed.version, 4)
        self.assertEqual(estimate_token_entropy("uuid4", bytes_length=999), 122.0)

    def test_token_validation_errors(self):
        with self.assertRaises(ValueError):
            generate_token("base64", 32)
        with self.assertRaises(ValueError):
            generate_token("hex", MIN_TOKEN_BYTES - 1)
        with self.assertRaises(ValueError):
            generate_token("hex", MAX_TOKEN_BYTES + 1)
        with self.assertRaises(TypeError):
            generate_token("hex", True)


if __name__ == "__main__":
    unittest.main()
