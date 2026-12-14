"""Fachliche Prüfung unabhängig von Speicherung und Oberfläche."""
from .model import Grenzwertregel, Vitalmessung


class VitalwertPruefService:
    def pruefe_vitalwert(self, messung: Vitalmessung, regel: Grenzwertregel) -> bool:
        if regel.vitaltyp is not None and messung.vitaltyp != regel.vitaltyp:
            raise ValueError("Vitaltyp stimmt nicht überein")
        if regel.einheit is not None and messung.messwert.einheit != regel.einheit:
            raise ValueError("Einheit stimmt nicht überein")
        return regel.ist_kritisch(messung.messwert.wert)

    def bewerte_vitalwert(
            self, messung: Vitalmessung, regel: Grenzwertregel
    ) -> tuple[bool, float | None, str | None]:
        """Liefert (ist_kritisch, verletzte_grenze, schweregrad) aus der Domäne."""
        if not self.pruefe_vitalwert(messung, regel):
            return False, None, None
        wert = messung.messwert.wert
        grenze = regel.minimum if wert < regel.minimum else regel.maximum
        return True, grenze, schweregrad_fuer(regel, wert)


def schweregrad_fuer(regel, wert):
    """Übernommene Demo-Heuristik, keine medizinisch validierte Einstufung."""
    abstand = max(regel.minimum - wert, wert - regel.maximum, 0)
    anteil = abstand / max(regel.maximum - regel.minimum, 1e-9)
    if anteil < 0.05:
        return "NIEDRIG"
    if anteil < 0.15:
        return "MITTEL"
    if anteil < 0.30:
        return "HOCH"
    return "KRITISCH"
