from ...events import EventBus, WarnmeldungErstellt, WarnmeldungBestaetigt, WarnmeldungEskaliert
from datetime import datetime
from uuid import UUID, uuid4
from collections.abc import Collection
from typing import Optional
from ..domain.services import offene_warnmeldungen_filtern

from ..domain.model import Schweregrad, Warnmeldung
from ..domain.repositories import WarnmeldungRepository


class AlarmService:

    def __init__(self, repository: WarnmeldungRepository, event_bus=None):
        self.repository = repository
        self.events = event_bus if event_bus is not None else EventBus()

    def warnmeldung_erzeugen(
        self,
        patient_id: UUID,
        aktueller_wert: float,
        schwellwert: float,
        schweregrad: Schweregrad | str,
        zeitpunkt: datetime | None = None,
        vitaltyp: str | None = None,
    ) -> Warnmeldung:

        warnmeldung = Warnmeldung(
            warnmeldung_id=uuid4(),
            patient_id=patient_id,
            aktueller_wert=aktueller_wert,
            schwellwert=schwellwert,
            schweregrad=schweregrad,
            zeitpunkt=zeitpunkt or datetime.now(),
            vitaltyp=vitaltyp,
        )

        self.repository.speichern(warnmeldung)
        self.events.publizieren(
            WarnmeldungErstellt(
                warnmeldung.warnmeldung_id,
                patient_id,
                warnmeldung.schweregrad.value,
                vitaltyp or ""
            )
        )
        return warnmeldung

    def kritischen_vitalwert_verarbeiten(
            self,
            patient_id: UUID,
            aktueller_wert: float,
            schwellwert: float,
            schweregrad: Schweregrad | str,
            zeitpunkt: datetime | None = None,
            vitaltyp: str | None = None,
    ) -> Warnmeldung:
        """Erzeugt eine Warnmeldung oder aktualisiert/eskaliert eine bestehende offene desselben Vitaltyps."""
        offene = self.repository.finde_offene_nach_patient(patient_id)
        bestehende = next((w for w in reversed(offene) if vitaltyp and w.vitaltyp == vitaltyp), None)
        effektiv_zeit = zeitpunkt or datetime.now()

        if bestehende is None:
            return self.warnmeldung_erzeugen(
                patient_id, aktueller_wert, schwellwert, schweregrad, effektiv_zeit, vitaltyp
            )

        aktualisiert, eskaliert = bestehende.eskalieren_oder_aktualisieren(
            aktueller_wert, schweregrad, effektiv_zeit
        )
        self.repository.speichern(aktualisiert)
        if eskaliert:
            self.events.publizieren(
                WarnmeldungEskaliert(
                    aktualisiert.warnmeldung_id, patient_id, aktualisiert.schweregrad.value, aktueller_wert
                )
            )
        return aktualisiert

    def warnmeldung_abrufen(self, warnmeldung_id: UUID) -> Warnmeldung:

        warnmeldung = self.repository.finde_nach_id(warnmeldung_id)

        if warnmeldung is None:
            raise ValueError("Warnmeldung wurde nicht gefunden")

        return warnmeldung

    def warnmeldung_bestaetigen(self, warnmeldung_id: UUID, bestaetigt_von: UUID | None = None) -> Warnmeldung:

        original = self.warnmeldung_abrufen(warnmeldung_id)
        if original.bestaetigt:
            return original
        bestaetigt = original.als_bestaetigt(bestaetigt_von=bestaetigt_von)

        self.repository.speichern(bestaetigt)
        self.events.publizieren(WarnmeldungBestaetigt(warnmeldung_id, bestaetigt.patient_id, bestaetigt_von))

        return bestaetigt

    def offene_warnmeldungen(self, patient_id: UUID) -> list[Warnmeldung]:
        return self.repository.finde_offene_nach_patient(patient_id)

    def offene_warnmeldungen_filtern(
        self,
        patient_ids: Collection[UUID],
        schweregrade: Optional[Collection[Schweregrad]] = None,
    ) -> list[Warnmeldung]:
        """Lädt den Bestand einmal und delegiert die Filterung."""

        return offene_warnmeldungen_filtern(
            self.repository.alle_abrufen(),
            patient_ids,
            schweregrade
        )
