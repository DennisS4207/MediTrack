from ...events import EventBus, DatenAktualisiert
from datetime import date
from uuid import UUID, uuid4

from ..domain.model import Patient
from ..domain.repositories import PatientenRepository

# Der Service bietet zwei Funktionen.

# patient_anlegen() erstellt einen Patienten mit einer neuen UUID,
# überprüft seine Stammdaten über die Klasse Patient und speichert ihn im Repository.

# patient_abrufen() sucht einen Patienten anhand seiner UUID.


class PatientenService:

    def __init__(self, repository: PatientenRepository, event_bus=None):
        self.repository = repository
        self.events = event_bus if event_bus is not None else EventBus()

    def patient_anlegen(
        self,
        vorname: str,
        nachname: str,
        geburtsdatum: date
    ) -> Patient:

        patient = Patient(
            patient_id=uuid4(),
            vorname=vorname,
            nachname=nachname,
            geburtsdatum=geburtsdatum
        )

        self.repository.speichern(patient)

        return patient

    def patient_abrufen(self, patient_id: UUID) -> Patient:

        patient = self.repository.finde_nach_id(patient_id)

        if patient is None:
            raise ValueError("Patient wurde nicht gefunden")

        return patient

    def patient_aktualisieren(self, patient_id, vorname, nachname, geburtsdatum):
        """Ersetzt Stammdaten nach Validierung; die Patienten-ID bleibt erhalten."""
        self.patient_abrufen(patient_id)
        patient = Patient(patient_id, vorname, nachname, geburtsdatum)
        self.repository.speichern(patient)
        self.events.publizieren(DatenAktualisiert(patient_id))
        return patient
