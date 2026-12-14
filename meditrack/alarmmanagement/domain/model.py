from dataclasses import dataclass, replace
from datetime import datetime
from enum import Enum
from math import isfinite
from uuid import UUID

_SCHWEREGRAD_RANG = {"NIEDRIG": 1, "MITTEL": 2, "HOCH": 3, "KRITISCH": 4}

class Schweregrad(str, Enum):
    NIEDRIG = "NIEDRIG"
    MITTEL = "MITTEL"
    HOCH = "HOCH"
    KRITISCH = "KRITISCH"

    def ist_schwerwiegender_als(self, anderer: "Schweregrad") -> bool:
        return _SCHWEREGRAD_RANG[self.value] > _SCHWEREGRAD_RANG[anderer.value]

def _ist_endliche_zahl(wert: object) -> bool:
    """Prüft, ob wert eine endliche int/float-Zahl ist (bool zählt nicht als Zahl)."""
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        return False

    try:
        return isfinite(wert)
    except OverflowError:  # Ganzzahlen, die größer als float sind
        return False


@dataclass(frozen=True)
class Warnmeldung:
    warnmeldung_id: UUID
    patient_id: UUID
    aktueller_wert: float
    schwellwert: float
    schweregrad: Schweregrad
    zeitpunkt: datetime
    bestaetigt: bool = False
    vitaltyp: str | None = None
    bestaetigt_von: UUID | None = None

    def __post_init__(self):
        if not isinstance(self.warnmeldung_id, UUID):
            raise ValueError("Ungültige Warnmeldungs-ID")  # noqa: TRY004 (Domänenvalidierung wirft bewusst ValueError)

        if not isinstance(self.patient_id, UUID):
            raise ValueError("Ungültige Patienten-ID")  # noqa: TRY004 (Domänenvalidierung wirft bewusst ValueError)

        if not _ist_endliche_zahl(self.aktueller_wert):
            raise ValueError("Ungültiger aktueller Wert")

        if not _ist_endliche_zahl(self.schwellwert):
            raise ValueError("Ungültiger Schwellwert")

        # Text ("HOCH") wird in das Enum umgewandelt; unbekannte Werte -> ValueError.
        # Das Objekt ist frozen, daher object.__setattr__ statt normaler Zuweisung.
        try:
            object.__setattr__(self, "schweregrad", Schweregrad(self.schweregrad))
        except ValueError:
            raise ValueError("Ungültiger Schweregrad") from None

        if not isinstance(self.zeitpunkt, datetime):
            raise ValueError("Ungültiger Zeitpunkt")  # noqa: TRY004 (Domänenvalidierung wirft bewusst ValueError)

        # Mit Zeitzone des Zeitpunkts vergleichen, sonst TypeError bei naiv/aware-Mischung
        if self.zeitpunkt > datetime.now(self.zeitpunkt.tzinfo):
            raise ValueError("Zeitpunkt darf nicht in der Zukunft liegen")

        if self.vitaltyp is not None and (not isinstance(self.vitaltyp, str) or not self.vitaltyp.strip()):
            raise ValueError("Ungültiger Vitaltyp")

        if self.bestaetigt_von is not None and not isinstance(self.bestaetigt_von, UUID):
            raise ValueError("Ungültige Mitarbeiter-ID")

    def als_bestaetigt(self, bestaetigt_von: UUID | None = None) -> "Warnmeldung":
        """Liefert eine bestätigte Kopie; das Original bleibt unverändert."""
        if self.bestaetigt:
            return self
        return replace(self, bestaetigt=True, bestaetigt_von=bestaetigt_von)

    def eskalieren_oder_aktualisieren(
            self,
            neuer_wert: float,
            neuer_schweregrad: Schweregrad | str,
            zeitpunkt: datetime,
    ) -> tuple["Warnmeldung", bool]:
        """Aktualisiert eine offene Warnmeldung und meldet zurück, ob der Schweregrad gestiegen ist."""
        if self.bestaetigt:
            raise ValueError("Bestätigte Warnmeldung kann nicht aktualisiert werden")
        ziel_grad = Schweregrad(neuer_schweregrad)
        eskaliert = ziel_grad.ist_schwerwiegender_als(self.schweregrad)
        effektiv = ziel_grad if eskaliert else self.schweregrad
        return replace(self, aktueller_wert=neuer_wert, schweregrad=effektiv, zeitpunkt=zeitpunkt), eskaliert