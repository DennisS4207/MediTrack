"""Speicherung der Vitaldaten und typbezogenen Regeln im Arbeitsspeicher."""
from ..domain.repositories import VitalmessungRepository, GrenzwertregelRepository


class InMemoryVitalmessungRepository(VitalmessungRepository):
    def __init__(self):
        self.messungen = {}

    def speichern(self, messung):
        self.messungen[messung.messung_id] = messung

    def finde_nach_id(self, messung_id):
        return self.messungen.get(messung_id)

    def finde_nach_patient(self, patient_id):
        return sorted((m for m in self.messungen.values()
                       if m.patient_id == patient_id), key=lambda m: m.zeitpunkt.timestamp())


class InMemoryGrenzwertregelRepository(GrenzwertregelRepository):
    def __init__(self):
        self.regeln = {}

    def speichern(self, regel):
        # Pro Vitaltyp gilt genau eine aktive Regel.
        if regel.vitaltyp is None:
            raise ValueError("Vitaltyp fehlt")
        self.regeln[regel.vitaltyp] = regel

    def finde_nach_vitaltyp(self, vitaltyp):
        regel = self.regeln.get(vitaltyp)
        return [regel] if regel is not None else []
