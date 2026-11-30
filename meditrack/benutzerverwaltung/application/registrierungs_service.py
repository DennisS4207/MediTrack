from ...events import EventBus, BenutzerRegistriert
from uuid import uuid4

from ..domain.model import Benutzerkonto
from ..domain.repositories import BenutzerRepository

# Übernimmt tatsächlichen Registrierungsablauf
# 1 Fragt Repository ob email schon registriert wurde
# Falls die E-Mail noch frei ist, erzeugt er eine neue UUID und ein Benutzerkonto.
# Er übergibt das neue Konto an das Repository.


class RegistrierungsService:
    """Verwaltet die Registrierung neuer Benutzerkonten."""

    class EmailBereitsRegistriertError(Exception):
        """Wird ausgelöst, wenn eine E-Mail bereits vergeben ist."""
        pass

    def __init__(self, repository: BenutzerRepository, event_bus=None):
        self.repository = repository
        self.events = event_bus if event_bus is not None else EventBus()

    def registrieren(
        self,
        email: str,
        passwort_hash: str,
        rolle: str
    ) -> Benutzerkonto:
        # Falls die E-Mail noch frei ist, erzeugt er eine neue UUID und ein Benutzerkonto.
        if self.repository.finde_nach_email(email) is not None:
            raise ValueError("E-Mail-Adresse ist bereits registriert")

        konto = Benutzerkonto(
            benutzer_id=uuid4(),
            email=email,
            passwort_hash=passwort_hash,
            rolle=rolle
        )

        self.repository.speichern(konto)
        self.events.publizieren(BenutzerRegistriert(konto.benutzer_id, konto.rolle.value))

        return konto  # Er übergibt das neue Konto an das Repository.
