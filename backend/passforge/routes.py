"""Rutas HTTP de la API de PassForge."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from .generator import (
    ALLOWED_SEPARATORS,
    MAX_LENGTH,
    MAX_TOKEN_BYTES,
    MAX_WORDS,
    MIN_LENGTH,
    MIN_TOKEN_BYTES,
    MIN_WORDS,
    TOKEN_FORMATS,
    build_character_pools,
    estimate_entropy,
    estimate_exhaustive_years,
    estimate_passphrase_entropy,
    estimate_token_entropy,
    generate_passphrase,
    generate_password,
    generate_token,
)

api = Blueprint("api", __name__)

DEFAULT_GUESSES_PER_SECOND = 100_000_000_000


@api.get("/health")
def health():
    return jsonify(status="ok", service="passforge-api")


@api.route("/passwords", methods=["POST", "OPTIONS"])
def passwords():
    if request.method == "OPTIONS":
        return "", 204

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="El cuerpo debe ser un objeto JSON."), 400

    length = payload.get("length", 20)
    if isinstance(length, bool) or not isinstance(length, int):
        return jsonify(error="La longitud debe ser un número entero."), 400
    if length < MIN_LENGTH:
        return jsonify(error=f"La longitud mínima es de {MIN_LENGTH} caracteres."), 400
    if length > MAX_LENGTH:
        return jsonify(error=f"La longitud máxima es de {MAX_LENGTH} caracteres."), 400

    options = {
        "lowercase": payload.get("lowercase", True),
        "uppercase": payload.get("uppercase", True),
        "digits": payload.get("digits", True),
        "symbols": payload.get("symbols", True),
        "exclude_ambiguous": payload.get("exclude_ambiguous", False),
        "safe_symbols": payload.get("safe_symbols", False),
    }
    if not all(isinstance(value, bool) for value in options.values()):
        return jsonify(error="Las opciones de caracteres deben ser booleanas."), 400

    try:
        _, alphabet_size = build_character_pools(**options)
        password = generate_password(length, **options)
    except (TypeError, ValueError) as exc:
        return jsonify(error=str(exc)), 400

    entropy = estimate_entropy(len(password), alphabet_size)
    return jsonify(
        password=password,
        length=len(password),
        entropy=entropy,
        estimated_exhaustive_years=estimate_exhaustive_years(
            entropy, DEFAULT_GUESSES_PER_SECOND
        ),
        guesses_per_second=DEFAULT_GUESSES_PER_SECOND,
        entropy_note="Estimación para una selección uniforme del alfabeto indicado.",
        minimum_length=MIN_LENGTH,
        maximum_length=MAX_LENGTH,
    )


@api.route("/passphrases", methods=["POST", "OPTIONS"])
def passphrases():
    if request.method == "OPTIONS":
        return "", 204

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="El cuerpo debe ser un objeto JSON."), 400

    words = payload.get("words", 5)
    if isinstance(words, bool) or not isinstance(words, int):
        return jsonify(error="La cantidad de palabras debe ser un número entero."), 400
    if words < MIN_WORDS or words > MAX_WORDS:
        return (
            jsonify(
                error=f"La cantidad de palabras debe estar entre {MIN_WORDS} y {MAX_WORDS}."
            ),
            400,
        )

    separator = payload.get("separator", "-")
    if not isinstance(separator, str) or separator not in ALLOWED_SEPARATORS:
        return jsonify(error="El separador no está permitido."), 400

    capitalize = payload.get("capitalize", False)
    include_number = payload.get("include_number", False)
    if not isinstance(capitalize, bool) or not isinstance(include_number, bool):
        return jsonify(error="Las opciones booleanas no son válidas."), 400

    try:
        passphrase = generate_passphrase(
            words=words,
            separator=separator,
            capitalize=capitalize,
            include_number=include_number,
        )
    except (TypeError, ValueError) as exc:
        return jsonify(error=str(exc)), 400

    entropy = estimate_passphrase_entropy(words=words, include_number=include_number)
    return jsonify(
        passphrase=passphrase,
        words=words,
        length=len(passphrase),
        entropy=entropy,
        estimated_exhaustive_years=estimate_exhaustive_years(
            entropy, DEFAULT_GUESSES_PER_SECOND
        ),
        guesses_per_second=DEFAULT_GUESSES_PER_SECOND,
    )


@api.route("/tokens", methods=["POST", "OPTIONS"])
def tokens():
    if request.method == "OPTIONS":
        return "", 204

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="El cuerpo debe ser un objeto JSON."), 400

    token_format = payload.get("format", "hex")
    if not isinstance(token_format, str) or token_format not in TOKEN_FORMATS:
        return jsonify(error="El formato de token no es válido."), 400

    bytes_length = payload.get("bytes_length", 32)
    if token_format != "uuid4":
        if isinstance(bytes_length, bool) or not isinstance(bytes_length, int):
            return jsonify(error="La longitud en bytes debe ser un número entero."), 400
        if bytes_length < MIN_TOKEN_BYTES or bytes_length > MAX_TOKEN_BYTES:
            return (
                jsonify(
                    error=f"La longitud en bytes debe estar entre {MIN_TOKEN_BYTES} y {MAX_TOKEN_BYTES}."
                ),
                400,
            )

    try:
        token = generate_token(format=token_format, bytes_length=bytes_length)
        entropy = estimate_token_entropy(format=token_format, bytes_length=bytes_length)
    except (TypeError, ValueError) as exc:
        return jsonify(error=str(exc)), 400

    return jsonify(
        token=token,
        format=token_format,
        length=len(token),
        entropy=entropy,
    )
