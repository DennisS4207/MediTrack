"""Tests für Plausibilitätsprüfung, Alarm-Eskalation und Behandlungs-Bestätigungs-Prozess. Übung 6.1"""
from datetime import date, datetime, timedelta
from uuid import uuid4

import pytest

from meditrack.alarmmanagement.application.alarm_service import AlarmService
from meditrack.alarmmanagement.domain.model import Schweregrad, Warnmeldung
from meditrack.alarmmanagement.infrastructure.in_memory_repositories import InMemoryWarnmeldungRepository
from meditrack.backend import MeditrackBackend
from meditrack.events import EventBus, WarnmeldungBestaetigt, WarnmeldungErstellt, WarnmeldungEskaliert
from meditrack.vitaldatenueberwachung.domain.model import Grenzwertregel, Messwert, Vitalmessung, Vitaltyp
from meditrack.vitaldatenueberwachung.domain.services import VitalwertPruefService


def test_unplausibler_wert_wird_abgelehnt_ohne_speicherung():
    backend = MeditrackBackend()
    patient = backend.patient_anlegen("Max", "Muster", date(1990, 5, 1))

    with pytest.raises(ValueError, match="Unplausibler Messwert"):
        backend.messung_erfassen(patient.patient_id, "Temperatur", -5.0)

    assert backend.messungen(patient.patient_id) == []


def test_bewertung_unterscheidet_kritischen_von_unplausiblem_wert():
    regel = Grenzwertregel(35.5, 38.0, Vitaltyp("Temperatur"), "°C", plausibel_min=25.0, plausibel_max=45.0)
    messung = Vitalmessung(uuid4(), uuid4(), datetime.now(), Messwert(39.2, "°C"), Vitaltyp("Temperatur"))

    assert VitalwertPruefService().bewerte_vitalwert(messung, regel) == (True, 38.0, "KRITISCH")


def test_anhaltend_kritischer_wert_eskaliert_offene_warnmeldung_statt_duplikat():
    bus = EventBus()
    events = []
    for typ in (WarnmeldungErstellt, WarnmeldungEskaliert):
        bus.abonnieren(typ, events.append)
    service = AlarmService(InMemoryWarnmeldungRepository(), bus)
    patient_id = uuid4()

    w1 = service.kritischen_vitalwert_verarbeiten(
        patient_id, 125, 120, "NIEDRIG", datetime.now() - timedelta(minutes=2), vitaltyp="Puls"
    )
    w2 = service.kritischen_vitalwert_verarbeiten(
        patient_id, 165, 120, "KRITISCH", datetime.now(), vitaltyp="Puls"
    )

    assert w1.warnmeldung_id == w2.warnmeldung_id
    assert w2.schweregrad is Schweregrad.KRITISCH
    assert [type(e) for e in events] == [WarnmeldungErstellt, WarnmeldungEskaliert]


def test_bestaetigte_warnmeldung_kann_nicht_eskaliert_werden():
    warnung = Warnmeldung(uuid4(), uuid4(), 130, 120, Schweregrad.HOCH, datetime.now()).als_bestaetigt()

    with pytest.raises(ValueError, match="Bestätigte Warnmeldung"):
        warnung.eskalieren_oder_aktualisieren(160, "KRITISCH", datetime.now())


def test_behandlung_mit_warnmeldung_bestaetigt_diese_automatisch_per_event():
    backend = MeditrackBackend()
    bestaetigt_events = []
    backend.event_bus.abonnieren(WarnmeldungBestaetigt, bestaetigt_events.append)

    arzt = backend.registrieren("dr.klein@meditrack.test", "sicheres-passwort", "MITARBEITER")
    patient = backend.patient_anlegen("Clara", "Berg", date(1975, 4, 10))
    _, warnung = backend.messung_erfassen(patient.patient_id, "Puls", 150)

    backend.behandlung_dokumentieren(
        patient.patient_id, arzt.benutzer_id, "Betablocker verabreicht", warnmeldung_id=warnung.warnmeldung_id
    )

    assert backend.offene_warnmeldungen(patient.patient_id) == []
    erledigt = backend.alarme.warnmeldung_abrufen(warnung.warnmeldung_id)
    assert erledigt.bestaetigt is True
    assert erledigt.bestaetigt_von == arzt.benutzer_id
    assert len(bestaetigt_events) == 1
