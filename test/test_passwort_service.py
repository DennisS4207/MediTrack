from meditrack.benutzerverwaltung.infrastructure.passwort_service import (
    passwort_hash,
    passwort_pruefen,
)


def test_passwort_hash_erstellen():
    """Das Passwort wird nicht im Klartext gespeichert."""
    gespeichert = passwort_hash("test-passwort")

    assert gespeichert != "test-passwort"
    assert "$" in gespeichert


def test_korrektes_passwort():
    """Ein korrektes Passwort wird akzeptiert."""
    gespeichert = passwort_hash("test-passwort")

    assert passwort_pruefen("test-passwort", gespeichert)


def test_falsches_passwort():
    """Ein falsches Passwort wird abgelehnt."""
    gespeichert = passwort_hash("test-passwort")

    assert not passwort_pruefen("falsches-passwort", gespeichert)


def test_ungueltiger_hash():
    """Ein Hash ohne Trennzeichen wird abgelehnt."""
    assert not passwort_pruefen(
        "test-passwort",
        "ungueltiger-hash"
    )


def test_unterschiedliche_salts():
    """Gleiche Passwörter erzeugen unterschiedliche Hashes."""
    hash_1 = passwort_hash("test-passwort")
    hash_2 = passwort_hash("test-passwort")

    assert hash_1 != hash_2


def test_gleicher_salt():
    """Mit identischem Salt entsteht derselbe Hash."""
    salt = b"0123456789abcdef"

    hash_1 = passwort_hash("test-passwort", salt)
    hash_2 = passwort_hash("test-passwort", salt)

    assert hash_1 == hash_2
