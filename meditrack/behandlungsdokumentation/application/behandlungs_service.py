from ...events import EventBus, BehandlungDokumentiert

# Importiert datetime, um den Zeitpunkt einer Behandlung festzuhalten
from datetime import datetime

# UUID für eindeutige IDs und uuid4 zum Erzeugen neuer IDs
from uuid import UUID, uuid4

# Importiert das Datenmodell einer Behandlung
from ..domain.model import Behandlung

# Importiert die Schnittstelle für die Speicherung von Behandlungen
from ..domain.repositories import BehandlungsRepository


# Application Service zur Dokumentation und Abfrage von Behandlungen
class BehandlungsService:

    # Konstruktor: Übergibt das Repository an den Service
    def __init__(self, repository: BehandlungsRepository, event_bus=None):
        self.repository = repository
        self.events = event_bus if event_bus is not None else EventBus()

    # Erstellt und speichert eine neue Behandlungsdokumentation
    def behandlung_dokumentieren(
        self,
        patient_id: UUID,              # Eindeutige ID des Patienten
        mitarbeiter_id: UUID,          # ID des behandelnden Mitarbeiters
        massnahme: str,                # Durchgeführte Behandlung/Maßnahme
        zeitpunkt: datetime | None = None,  # Optionaler Zeitpunkt
        notiz: str = "",                # Optionale zusätzliche Notiz
        warnmeldung_id: UUID | None = None,  # eindeutige Warnmeldung-ID
    ) -> Behandlung:

        # Erstellt ein neues Behandlungsobjekt
        behandlung = Behandlung(
            behandlung_id=uuid4(),     # Generiert eine eindeutige Behandlungs-ID
            patient_id=patient_id,     # Ordnet die Behandlung einem Patienten zu
            mitarbeiter_id=mitarbeiter_id,  # Ordnet den Mitarbeiter zu
            massnahme=massnahme,       # Speichert die durchgeführte Maßnahme
            zeitpunkt=zeitpunkt or datetime.now(),  # Aktuelle Zeit als Standard
            notiz=notiz,               # Speichert die zusätzliche Notiz
            warnmeldung_id=warnmeldung_id,  # Ordnet die Warnmeldung einem Patienten zu
                )

        # Speichert die Behandlung über das Repository
        self.repository.speichern(behandlung)
        self.events.publizieren(BehandlungDokumentiert(behandlung.behandlung_id, patient_id, mitarbeiter_id, warnmeldung_id))

        # Gibt das erstellte Behandlungsobjekt zurück
        return behandlung

    # Ruft alle dokumentierten Behandlungen eines Patienten ab
    def verlauf_abrufen(self, patient_id: UUID) -> list[Behandlung]:

        # Sucht anhand der Patienten-ID nach allen Behandlungen
        return self.repository.finde_nach_patient(patient_id)
