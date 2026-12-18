"""Generación criptográficamente segura de contraseñas, passphrases y tokens."""

from __future__ import annotations

import math
import secrets
import string
import uuid

from .wordlist import SPANISH_WORDS

MIN_LENGTH = 12
MAX_LENGTH = 128

AMBIGUOUS_CHARS = frozenset("Il1O0")
SAFE_SYMBOLS = "!@#$%^&*()-_=+[]{}.,:?"

MIN_WORDS = 4
MAX_WORDS = 16
ALLOWED_SEPARATORS = ("-", ".", "_", " ")

MIN_TOKEN_BYTES = 16
MAX_TOKEN_BYTES = 64
TOKEN_FORMATS = ("hex", "urlsafe", "uuid4")


def build_character_pools(
    *,
    lowercase: bool = True,
    uppercase: bool = True,
    digits: bool = True,
    symbols: bool = True,
    exclude_ambiguous: bool = False,
    safe_symbols: bool = False,
) -> tuple[list[str], int]:
    """Construye los pools de caracteres activos y devuelve (pools, tamaño_del_alfabeto)."""
    options = (lowercase, uppercase, digits, symbols, exclude_ambiguous, safe_symbols)
    if not all(isinstance(value, bool) for value in options):
        raise TypeError("Las opciones de caracteres deben ser booleanas.")

    raw_pools: list[str] = []
    if lowercase:
        raw_pools.append(string.ascii_lowercase)
    if uppercase:
        raw_pools.append(string.ascii_uppercase)
    if digits:
        raw_pools.append(string.digits)
    if symbols:
        raw_pools.append(SAFE_SYMBOLS if safe_symbols else string.punctuation)

    if exclude_ambiguous:
        pools = [
            "".join(ch for ch in pool if ch not in AMBIGUOUS_CHARS)
            for pool in raw_pools
        ]
        pools = [pool for pool in pools if pool]
    else:
        pools = raw_pools

    if not pools:
        raise ValueError("Selecciona al menos un tipo de carácter.")

    alphabet_size = len("".join(pools))
    return pools, alphabet_size


def generate_password(
    length: int,
    *,
    lowercase: bool = True,
    uppercase: bool = True,
    digits: bool = True,
    symbols: bool = True,
    exclude_ambiguous: bool = False,
    safe_symbols: bool = False,
) -> str:
    """Genera una contraseña con el RNG criptográfico de Python (secrets)."""
    if not isinstance(length, int) or isinstance(length, bool):
        raise TypeError("La longitud debe ser un número entero.")
    if length < MIN_LENGTH:
        raise ValueError(f"La longitud mínima es de {MIN_LENGTH} caracteres.")
    if length > MAX_LENGTH:
        raise ValueError(f"La longitud máxima es de {MAX_LENGTH} caracteres.")

    pools, _ = build_character_pools(
        lowercase=lowercase,
        uppercase=uppercase,
        digits=digits,
        symbols=symbols,
        exclude_ambiguous=exclude_ambiguous,
        safe_symbols=safe_symbols,
    )

    if length < len(pools):
        raise ValueError("La longitud es demasiado corta para los tipos seleccionados.")

    # Garantiza al menos un carácter de cada pool antes de completar y mezclar
    characters = [secrets.choice(pool) for pool in pools]
    alphabet = "".join(pools)
    characters.extend(secrets.choice(alphabet) for _ in range(length - len(pools)))

    secrets.SystemRandom().shuffle(characters)
    return "".join(characters)


def generate_passphrase(
    words: int = 5,
    separator: str = "-",
    capitalize: bool = False,
    include_number: bool = False,
) -> str:
    """Genera una passphrase memorable usando la lista local de palabras en español."""
    if not isinstance(words, int) or isinstance(words, bool):
        raise TypeError("La cantidad de palabras debe ser un número entero.")
    if words < MIN_WORDS or words > MAX_WORDS:
        raise ValueError(f"La cantidad de palabras debe estar entre {MIN_WORDS} y {MAX_WORDS}.")
    if not isinstance(separator, str) or separator not in ALLOWED_SEPARATORS:
        raise ValueError("El separador no está permitido.")
    if not isinstance(capitalize, bool) or not isinstance(include_number, bool):
        raise TypeError("Las opciones capitalize e include_number deben ser booleanas.")

    chosen = [secrets.choice(SPANISH_WORDS) for _ in range(words)]
    if capitalize:
        chosen = [word.capitalize() for word in chosen]
    if include_number:
        chosen.append(f"{secrets.randbelow(100):02d}")

    return separator.join(chosen)


def estimate_passphrase_entropy(words: int, include_number: bool = False) -> float:
    """Estima la entropía de la passphrase en bits según el tamaño real de la lista."""
    if words <= 0:
        return 0.0
    entropy = words * math.log2(len(SPANISH_WORDS))
    if include_number:
        entropy += math.log2(100)
    return round(entropy, 1)


def generate_token(format: str = "hex", bytes_length: int = 32) -> str:
    """Genera un token criptográficamente seguro para desarrolladores."""
    if not isinstance(format, str) or format not in TOKEN_FORMATS:
        raise ValueError("El formato de token no es válido.")
    if format == "uuid4":
        return str(uuid.uuid4())

    if not isinstance(bytes_length, int) or isinstance(bytes_length, bool):
        raise TypeError("La longitud en bytes debe ser un número entero.")
    if bytes_length < MIN_TOKEN_BYTES or bytes_length > MAX_TOKEN_BYTES:
        raise ValueError(
            f"La longitud en bytes debe estar entre {MIN_TOKEN_BYTES} y {MAX_TOKEN_BYTES}."
        )

    if format == "hex":
        return secrets.token_hex(bytes_length)
    return secrets.token_urlsafe(bytes_length)


def estimate_token_entropy(format: str, bytes_length: int = 32) -> float:
    """Devuelve la entropía exacta del token en bits."""
    if not isinstance(format, str) or format not in TOKEN_FORMATS:
        raise ValueError("El formato de token no es válido.")
    if format == "uuid4":
        return 122.0
    if not isinstance(bytes_length, int) or isinstance(bytes_length, bool):
        raise TypeError("La longitud en bytes debe ser un número entero.")
    if bytes_length < MIN_TOKEN_BYTES or bytes_length > MAX_TOKEN_BYTES:
        raise ValueError(
            f"La longitud en bytes debe estar entre {MIN_TOKEN_BYTES} y {MAX_TOKEN_BYTES}."
        )
    return float(bytes_length * 8)


def estimate_entropy(length: int, alphabet_size: int) -> float:
    """Estima la entropía de una contraseña en bits."""
    if length <= 0 or alphabet_size <= 1:
        return 0.0
    return round(length * math.log2(alphabet_size), 1)


def estimate_exhaustive_years(
    entropy: float,
    guesses_per_second: int = 100_000_000_000,
) -> float:
    """Estima el tiempo de búsqueda exhaustiva bajo una tasa fija de intentos."""
    if entropy <= 0 or guesses_per_second <= 0:
        return 0.0
    try:
        # Tope en 1000 bits para evitar OverflowError en float64
        seconds = math.pow(2.0, min(entropy, 1000.0)) / guesses_per_second
        return round(seconds / (60 * 60 * 24 * 365.25), 1)
    except OverflowError:
        return float("inf")
