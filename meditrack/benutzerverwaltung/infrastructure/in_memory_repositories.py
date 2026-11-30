from ..domain.model import Benutzerkonto
from ..domain.repositories import BenutzerRepository


class InMemoryBenutzerRepository(BenutzerRepository):
    # Hier wird die Speicherung tatsächlich umgesetzt
    # Die Daten werden nur im Arbeitsspeicher gehalten. Wenn das Programm beendet wird, sind sie weg.
    # Wir sollen mit in_memory_repository arbeiten bis wir zu datenbanken kommen
    def __init__(self):
        # self.benutzer = {} erstellt ein Dictionary. Das ist eine Art Tabelle im Arbeitsspeicher.
        self.benutzer = {}

    def speichern(self, konto: Benutzerkonto) -> None:
        self.benutzer[konto.email.lower()] = konto

    def finde_nach_email(self, email: str) -> Benutzerkonto | None:
        return self.benutzer.get(email.strip().lower())
