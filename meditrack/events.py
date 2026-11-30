"""Gemeinsame Ereignisverträge: nur IDs und fachliche Daten, keine Kontextimporte."""
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class BenutzerRegistriert:
    benutzer_id: UUID
    rolle: str


@dataclass(frozen=True)
class DatenAktualisiert:
    patient_id: UUID


@dataclass(frozen=True)
class VitaldatenErfasst:
    messung_id: UUID
    patient_id: UUID


@dataclass(frozen=True)
class KritischerVitalwertErkannt:
    messung_id: UUID
    patient_id: UUID
    vitaltyp: str
    wert: float
    grenze: float
    schweregrad: str
    zeitpunkt: datetime


@dataclass(frozen=True)
class WarnmeldungErstellt:
    warnmeldung_id: UUID
    patient_id: UUID


@dataclass(frozen=True)
class WarnmeldungBestaetigt:
    warnmeldung_id: UUID
    patient_id: UUID


@dataclass(frozen=True)
class BehandlungDokumentiert:
    behandlung_id: UUID
    patient_id: UUID


class EventBus:
    """Synchroner Dispatcher im Arbeitsspeicher; Handler laufen sofort."""

    def __init__(self):
        self._handler = {}

    def abonnieren(self, eventtyp, handler):
        """Registriert einen Empfänger für einen bestimmten Ereignistyp."""
        self._handler.setdefault(eventtyp, []).append(handler)

    def publizieren(self, event):
        """Leitet ein Ereignis an alle registrierten Empfänger weiter."""
        for handler in tuple(self._handler.get(type(event), ())):
            handler(event)
