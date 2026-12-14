"""Koordiniert Erfassung, Prüfung und Veröffentlichung der Vitaldaten."""
from datetime import datetime
from uuid import uuid4
from ..domain.model import Messwert, Vitalmessung
from ..domain.services import VitalwertPruefService
from ...events import VitaldatenErfasst, KritischerVitalwertErkannt


class VitaldatenService:
    def __init__(self, repository, regel_repository, event_bus, patient_pruefen):
        self.repository = repository
        self.regeln = regel_repository
        self.events = event_bus
        # Injizierte Funktion statt direktem Import der Patientenverwaltung.
        self.patient_pruefen = patient_pruefen
        self.pruefer = VitalwertPruefService()

    def messung_erfassen(self, patient_id, vitaltyp, wert, einheit, zeitpunkt=None):
        self.patient_pruefen(patient_id)
        regeln = self.regeln.finde_nach_vitaltyp(vitaltyp)
        if len(regeln) != 1:
            raise ValueError("Keine eindeutige Grenzwertregel vorhanden")
        regel = regeln[0]
        messung = Vitalmessung(uuid4(), patient_id, zeitpunkt or datetime.now(),
                               Messwert(wert, einheit), vitaltyp)
        #kritisch = self.pruefer.pruefe_vitalwert(messung, regel)
        kritisch, grenze, schweregrad = self.pruefer.bewerte_vitalwert(messung, regeln[0])
        # Erst nach erfolgreicher Validierung speichern und Events senden.
        self.repository.speichern(messung)
        self.events.publizieren(VitaldatenErfasst(messung.messung_id, patient_id))
        if kritisch:
            #grenze = regel.minimum if wert < regel.minimum else regel.maximum
            self.events.publizieren(KritischerVitalwertErkannt(
                messung.messung_id, patient_id, vitaltyp.bezeichnung, wert,
                grenze, schweregrad, messung.zeitpunkt))
        return messung

    def verlauf_abrufen(self, patient_id):
        self.patient_pruefen(patient_id)
        return self.repository.finde_nach_patient(patient_id)
