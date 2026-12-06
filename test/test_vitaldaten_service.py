"""Tests für den kritischen Kern der Vitaldatenüberwachung (Übung 5, Aufgabe 2).

Geprüft werden der VitaldatenService, der fachliche Prüf-Service, die Schweregrad-Einstufung
und das Regel-Repository, also alles, was am Ende über eine Warnmeldung entscheidet.
"""
from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from meditrack.events import EventBus, KritischerVitalwertErkannt, VitaldatenErfasst
from meditrack.vitaldatenueberwachung.application.vitaldaten_service import VitaldatenService
from meditrack.vitaldatenueberwachung.domain.model import (
    Grenzwertregel,
    Messwert,
    Vitalmessung,
    Vitaltyp,
)
from meditrack.vitaldatenueberwachung.domain.services import VitalwertPruefService, schweregrad_fuer
from meditrack.vitaldatenueberwachung.infrastructure.in_memory_repositories import (
    InMemoryGrenzwertregelRepository,
    InMemoryVitalmessungRepository,
)

PULS = Vitaltyp("Puls")


def _service(regeln=(Grenzwertregel(50, 120, PULS, "bpm"),)):
    """Baut den Service mit echten In-Memory-Repositories und hört alle Events mit."""
    messungen = InMemoryVitalmessungRepository()
    regel_repo = InMemoryGrenzwertregelRepository()
    for regel in regeln:
        regel_repo.speichern(regel)
    bus = EventBus()
    events = []
    bus.abonnieren(VitaldatenErfasst, events.append)
    bus.abonnieren(KritischerVitalwertErkannt, events.append)
    service = VitaldatenService(messungen, regel_repo, bus, patient_pruefen=lambda patient_id: None)
    return service, messungen, events


def _messung(vitaltyp=PULS, wert=80, einheit="bpm", zeitpunkt=None):
    return Vitalmessung(uuid4(), uuid4(), zeitpunkt or datetime.now(), Messwert(wert, einheit), vitaltyp)


# --- VitaldatenService --------------------------------------------------------

def test_messung_ohne_grenzwertregel_wird_abgelehnt_und_nichts_gespeichert():
    service, messungen, events = _service(regeln=())

    with pytest.raises(ValueError, match="Grenzwertregel"):
        service.messung_erfassen(uuid4(), PULS, 80, "bpm")

    assert messungen.messungen == {}
    assert events == []


def test_kritischer_wert_unter_dem_minimum_meldet_das_minimum_als_grenze():
    service, _, events = _service()

    service.messung_erfassen(uuid4(), PULS, 40, "bpm")

    kritisch = [e for e in events if isinstance(e, KritischerVitalwertErkannt)]
    assert len(kritisch) == 1
    assert kritisch[0].grenze == 50
    assert kritisch[0].vitaltyp == "Puls"


def test_kritischer_wert_ueber_dem_maximum_meldet_das_maximum_als_grenze():
    service, _, events = _service()

    service.messung_erfassen(uuid4(), PULS, 150, "bpm")

    kritisch = [e for e in events if isinstance(e, KritischerVitalwertErkannt)]
    assert kritisch[0].grenze == 120


@pytest.mark.parametrize("wert", [50, 120])
def test_wert_genau_auf_der_grenze_erzeugt_kein_kritisches_event(wert):
    service, _, events = _service()

    service.messung_erfassen(uuid4(), PULS, wert, "bpm")

    assert [type(e) for e in events] == [VitaldatenErfasst]


def test_ungueltige_messung_sendet_keine_events():
    service, messungen, events = _service()

    with pytest.raises(ValueError):
        service.messung_erfassen(uuid4(), PULS, float("nan"), "bpm")

    assert messungen.messungen == {}
    assert events == []


def test_unbekannter_patient_wird_vor_der_speicherung_abgelehnt():
    messungen = InMemoryVitalmessungRepository()
    regel_repo = InMemoryGrenzwertregelRepository()
    regel_repo.speichern(Grenzwertregel(50, 120, PULS, "bpm"))

    def patient_pruefen(patient_id):
        raise ValueError("Patient wurde nicht gefunden")

    service = VitaldatenService(messungen, regel_repo, EventBus(), patient_pruefen)

    with pytest.raises(ValueError, match="Patient"):
        service.messung_erfassen(uuid4(), PULS, 80, "bpm")
    assert messungen.messungen == {}


def test_verlauf_ist_chronologisch_sortiert_auch_bei_ungeordneter_erfassung():
    service, _, _ = _service()
    patient_id = uuid4()
    jetzt = datetime.now()

    spaet = service.messung_erfassen(patient_id, PULS, 80, "bpm", jetzt)
    frueh = service.messung_erfassen(patient_id, PULS, 75, "bpm", jetzt - timedelta(hours=2))

    assert service.verlauf_abrufen(patient_id) == [frueh, spaet]


# --- VitalwertPruefService ----------------------------------------------------

def test_pruefservice_lehnt_falschen_vitaltyp_ab():
    regel = Grenzwertregel(50, 120, PULS, "bpm")

    with pytest.raises(ValueError, match="Vitaltyp"):
        VitalwertPruefService().pruefe_vitalwert(_messung(vitaltyp=Vitaltyp("Temperatur")), regel)


def test_pruefservice_ohne_typ_und_einheit_in_der_regel_prueft_nur_den_wert():
    regel = Grenzwertregel(50, 120)

    assert VitalwertPruefService().pruefe_vitalwert(_messung(wert=130, einheit="beliebig"), regel) is True


# --- Schweregrad-Einstufung (Grenzfälle an den Schwellen) ---------------------

@pytest.mark.parametrize(
    "wert, erwartet",
    [
        (104.9, "NIEDRIG"),   # 4,9 % über dem Bereich
        (105, "MITTEL"),      # genau 5 % -> nicht mehr NIEDRIG
        (114.9, "MITTEL"),
        (115, "HOCH"),        # genau 15 %
        (129.9, "HOCH"),
        (130, "KRITISCH"),    # genau 30 %
        (-5, "MITTEL"),       # Unterschreitung wird gleich behandelt
    ],
)
def test_schweregrad_an_den_schwellen(wert, erwartet):
    regel = Grenzwertregel(0, 100)

    assert schweregrad_fuer(regel, wert) == erwartet


def test_schweregrad_bei_identischen_grenzen_ohne_division_durch_null():
    regel = Grenzwertregel(80, 80)

    assert schweregrad_fuer(regel, 81) == "KRITISCH"


# --- In-Memory-Repositories ---------------------------------------------------

def test_messung_wird_ueber_ihre_id_gefunden():
    repo = InMemoryVitalmessungRepository()
    messung = _messung()
    repo.speichern(messung)

    assert repo.finde_nach_id(messung.messung_id) is messung
    assert repo.finde_nach_id(uuid4()) is None


def test_regel_ohne_vitaltyp_kann_nicht_gespeichert_werden():
    with pytest.raises(ValueError, match="Vitaltyp"):
        InMemoryGrenzwertregelRepository().speichern(Grenzwertregel(50, 120))


def test_neue_regel_ersetzt_die_alte_fuer_denselben_vitaltyp():
    repo = InMemoryGrenzwertregelRepository()
    repo.speichern(Grenzwertregel(50, 120, PULS, "bpm"))
    repo.speichern(Grenzwertregel(60, 100, PULS, "bpm"))

    regeln = repo.finde_nach_vitaltyp(PULS)
    assert len(regeln) == 1 and regeln[0].maximum == 100


def test_unbekannter_vitaltyp_liefert_keine_regel():
    assert InMemoryGrenzwertregelRepository().finde_nach_vitaltyp(PULS) == []
