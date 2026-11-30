"""Technische Funktionen zur sicheren Passwortverarbeitung."""

import hashlib
import hmac
import os


def passwort_hash(
    passwort: str,
    salt: bytes | None = None
) -> str:
    """Erzeugt einen gesalzenen Passwort-Hash."""

    salt = salt or os.urandom(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        passwort.encode(),
        salt,
        200_000
    )

    return f"{salt.hex()}${digest.hex()}"


def passwort_pruefen(
    passwort: str,
    gespeichert: str
) -> bool:
    """Vergleicht ein Passwort mit einem gespeicherten Hash."""

    try:
        salt_hex, _ = gespeichert.split("$", 1)
    except ValueError:
        return False

    return hmac.compare_digest(
        passwort_hash(passwort, bytes.fromhex(salt_hex)),
        gespeichert
    )
