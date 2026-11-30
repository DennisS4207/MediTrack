"""Integrationstests der fachlichen Abläufe ohne Streamlit oder Datenbank."""
from datetime import date
from uuid import uuid4

import pytest

from meditrack.backend import MeditrackBackend
from meditrack.events import (
    BenutzerRegistriert, DatenAktualisiert, VitaldatenErfasst,
    KritischerVitalwertErkannt, WarnmeldungErstellt, WarnmeldungBestaetigt,
    BehandlungDokumentiert,
)
from meditrack.vitaldatenueberwachung.domain.model import Vitaltyp


def test_komplette_eventkette():
    backend = MeditrackBackend()
    events = []
    for typ in (BenutzerRegistriert, DatenAktualisiert, VitaldatenErfasst,
                KritischerVitalwertErkannt, WarnmeldungErstellt,
                WarnmeldungBestaetigt, BehandlungDokumentiert):
        backend.event_bus.abonnieren(typ, events.append)
    konto = backend.registrieren('arzt@example.org', 'test-passwort', 'MITARBEITER')
    patient = backend.patient_anlegen('Anna', 'Test', date(1980, 1, 1))
    backend.patienten.patient_aktualisieren(patient.patient_id, 'Anne', 'Test', date(1980, 1, 1))
    _, warnung = backend.messung_erfassen(patient.patient_id, 'Puls', 150)
    backend.warnung_bestaetigen(warnung.warnmeldung_id)
    backend.warnung_bestaetigen(warnung.warnmeldung_id)
    backend.behandlung_dokumentieren(patient.patient_id, konto.benutzer_id, 'Demo')
    # Der Alarm-Handler läuft synchron; sein Folgeevent kann vor dem äußeren Beobachter eintreffen.
    assert [type(e) for e in events] == [BenutzerRegistriert, DatenAktualisiert,
                                         VitaldatenErfasst, WarnmeldungErstellt, KritischerVitalwertErkannt,
                                         WarnmeldungBestaetigt, BehandlungDokumentiert]
    assert backend.patienten.patient_abrufen(patient.patient_id).vorname == 'Anne'
    assert backend.offene_warnmeldungen(patient.patient_id) == []


@pytest.mark.parametrize('wert', [50, 80, 120])
def test_normale_messung_ohne_alarm(wert):
    b = MeditrackBackend()
    p = b.patient_anlegen('Anna', 'Test', date(1980, 1, 1))
    _, warnung = b.messung_erfassen(p.patient_id, 'Puls', wert)
    assert warnung is None


def test_falsche_einheit_und_unbekannter_patient_ohne_speicherung():
    b = MeditrackBackend()
    p = b.patient_anlegen('Anna', 'Test', date(1980, 1, 1))
    with pytest.raises(ValueError):
        b.vitaldaten.messung_erfassen(p.patient_id, Vitaltyp('Puls'), 80, 'kg')
    with pytest.raises(ValueError):
        b.messung_erfassen(uuid4(), 'Puls', 80)
    assert not b.vital_repo.messungen


def test_wiederholtes_kritisches_event_erzeugt_keinen_zweiten_alarm():
    b = MeditrackBackend()
    p = b.patient_anlegen('Anna', 'Test', date(1980, 1, 1))
    events = []
    b.event_bus.abonnieren(KritischerVitalwertErkannt, events.append)
    b.messung_erfassen(p.patient_id, 'Puls', 150)
    b.event_bus.publizieren(events[0])
    assert len(b.alle_warnmeldungen()) == 1
