from __future__ import annotations
from dataclasses import dataclass
from math import isfinite
from datetime import datetime
from uuid import UUID


def _ist_endliche_zahl(wert):
    """Schließt bool, Fremdtypen und nicht darstellbare Zahlen aus."""
    try:
        return not isinstance(wert, bool) and isinstance(wert, (int, float)) and isfinite(wert)
    except OverflowError:
        return False


@dataclass(frozen=True)
class Messwert:
    wert: float
    einheit: str

    def __post_init__(self):
        if not _ist_endliche_zahl(self.wert):
            raise ValueError("Ungültiger Messwert")

        if not isinstance(self.einheit, str) or not self.einheit.strip():
            raise ValueError("Einheit darf nicht leer sein")


@dataclass(frozen=True)
class Grenzwertregel:
    minimum: float
    maximum: float
    vitaltyp: Vitaltyp | None = None
    einheit: str | None = None
    plausibel_min: float | None = None
    plausibel_max: float | None = None

    def __post_init__(self):
        if not _ist_endliche_zahl(self.minimum) or not _ist_endliche_zahl(self.maximum):
            raise ValueError("Grenzwerte müssen endlich sein")
        if self.vitaltyp is not None and not isinstance(self.vitaltyp, Vitaltyp):
            raise ValueError("Ungültiger Vitaltyp")
        if self.einheit is not None and (not isinstance(self.einheit, str) or not self.einheit.strip()):
            raise ValueError("Ungültige Einheit")
        if self.minimum > self.maximum:
            raise ValueError("Minimum darf nicht größer als Maximum sein")
        self._pruefe_plausibilitaetsgrenzen()

    def _pruefe_plausibilitaetsgrenzen(self) -> None:
        grenzen = (self.plausibel_min, self.plausibel_max)

        if not all(grenze is None or _ist_endliche_zahl(grenze)
                   for grenze in grenzen):
            raise ValueError("Plausibilitätsgrenzen müssen endlich sein")
        if self.plausibel_min is not None and self.plausibel_min > self.minimum:
            raise ValueError("Plausibilitätsminimum darf nicht über dem Minimum liegen")
        if self.plausibel_max is not None and self.plausibel_max < self.maximum:
            raise ValueError("Plausibilitätsmaximum darf nicht unter dem Maximum liegen")

    def ist_kritisch(self, wert: float) -> bool:
        if not _ist_endliche_zahl(wert):
            raise ValueError("Ungültiger Vitalwert")
        if (self.plausibel_min is not None and wert < self.plausibel_min) or (
                self.plausibel_max is not None and wert > self.plausibel_max
        ):
            raise ValueError("Unplausibler Messwert")

        return wert < self.minimum or wert > self.maximum


@dataclass(frozen=True)
class Vitaltyp:
    bezeichnung: str

    def __post_init__(self):
        if not isinstance(self.bezeichnung, str):
            raise ValueError("Vitaltyp muss ein Text sein")

        if not self.bezeichnung.strip():
            raise ValueError("Vitaltyp darf nicht leer sein")


@dataclass(frozen=True)
class Vitalmessung:
    messung_id: UUID
    patient_id: UUID
    zeitpunkt: datetime
    messwert: Messwert
    vitaltyp: Vitaltyp

    def __post_init__(self):
        if not isinstance(self.messung_id, UUID):
            raise ValueError("Ungültige Messungs-ID")

        if not isinstance(self.patient_id, UUID):
            raise ValueError("Ungültige Patienten-ID")

        if not isinstance(self.zeitpunkt, datetime):
            raise ValueError("Ungültiger Zeitpunkt")

        if self.zeitpunkt > datetime.now(self.zeitpunkt.tzinfo):
            raise ValueError("Zeitpunkt darf nicht in der Zukunft liegen")

        if not isinstance(self.messwert, Messwert):
            raise ValueError("Ungültiger Messwert")

        if not isinstance(self.vitaltyp, Vitaltyp):
            raise ValueError("Ungültiger Vitaltyp")
