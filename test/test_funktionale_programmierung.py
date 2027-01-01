from datetime import date, datetime, timedelta
from uuid import uuid4

import pytest

from frontend.uebersicht import patientenzeilen
from meditrack.alarmmanagement.domain.model import (
    Schweregrad,
    Warnmeldung,
)
from meditrack.alarmmanagement.domain.services import (
    gruppiere_nach_patient,
    offene_warnmeldungen_filtern,
    warnmeldungszahlen,
)
from meditrack.backend import MeditrackBackend
from meditrack.patientenverwaltung.domain.model import Patient
from meditrack.vitaldatenueberwachung.domain.model import (
    Grenzwertregel,
    Messwert,
    Vitalmessung,
    Vitaltyp,
)


ZEIT = datetime(2025, 1, 1, 12, 0)
HEUTE = date(2025, 1, 1)


def warnung(pid, grad, bestaetigt=False, zeitpunkt=ZEIT):
    return Warnmeldung(
        uuid4(), pid, 121, 120, grad, zeitpunkt, bestaetigt
    )


def messung(pid, typ, wert, einheit, zeitpunkt=ZEIT):
    return Vitalmessung(
        uuid4(),
        pid,
        zeitpunkt,
        Messwert(wert, einheit),
        Vitaltyp(typ)
    )


# Aufgabe 2: Funktionale Validierung

@pytest.mark.parametrize(
    "minimum,maximum",
    [(None, None), (0, None), (None, 200), (0, 200)]
)
def test_optionale_plausibilitaetsgrenzen(minimum, maximum):
    regel = Grenzwertregel(
        50, 120,
        plausibel_min=minimum,
        plausibel_max=maximum
    )

    assert regel.plausibel_min == minimum
    assert regel.plausibel_max == maximum


@pytest.mark.parametrize(
    "minimum,maximum",
    [
        (float("nan"), None),
        (None, float("inf")),
        (False, None),
        (None, True)
    ]
)
def test_ungueltige_plausibilitaetsgrenzen(minimum, maximum):
    with pytest.raises(
        ValueError,
        match="Plausibilitätsgrenzen müssen endlich sein"
    ):
        Grenzwertregel(
            50, 120,
            plausibel_min=minimum,
            plausibel_max=maximum
        )


@pytest.mark.parametrize(
    "minimum,maximum,fehler",
    [
        (51, None, "Plausibilitätsminimum"),
        (None, 119, "Plausibilitätsmaximum")
    ]
)
def test_fachliche_validierung(minimum, maximum, fehler):
    with pytest.raises(ValueError, match=fehler):
        Grenzwertregel(
            50, 120,
            plausibel_min=minimum,
            plausibel_max=maximum
        )


# Aufgabe 3: Filtering

def test_filter_kombiniert_mehrere_kriterien():
    a, b = uuid4(), uuid4()

    hoch = warnung(a, Schweregrad.HOCH)
    niedrig = warnung(a, Schweregrad.NIEDRIG)
    bestaetigt = warnung(a, Schweregrad.KRITISCH, True)
    fremd = warnung(b, Schweregrad.KRITISCH)

    daten = [hoch, niedrig, bestaetigt, fremd]
    original = daten.copy()

    assert offene_warnmeldungen_filtern(
        daten,
        [a],
        [Schweregrad.HOCH, Schweregrad.KRITISCH]
    ) == [hoch]

    assert offene_warnmeldungen_filtern(
        daten, [a]
    ) == [hoch, niedrig]

    assert offene_warnmeldungen_filtern(
        daten, [a, b]
    ) == [hoch, niedrig, fremd]

    assert offene_warnmeldungen_filtern(daten, [a], []) == []
    assert offene_warnmeldungen_filtern(daten, []) == []
    assert offene_warnmeldungen_filtern([], [a]) == []

    assert daten == original


# Aufgabe 3: Gruppierung

def test_gruppierung_nach_patient():
    a, b = uuid4(), uuid4()

    w1 = warnung(a, Schweregrad.NIEDRIG)
    w2 = warnung(b, Schweregrad.KRITISCH)
    w3 = warnung(a, Schweregrad.HOCH)

    daten = [w1, w2, w3]

    assert gruppiere_nach_patient(daten) == {
        a: [w1, w3],
        b: [w2]
    }

    assert gruppiere_nach_patient([]) == {}

    gruppen = gruppiere_nach_patient(daten)
    gruppen[a].clear()

    assert daten == [w1, w2, w3]


# Aufgabe 3: Aggregation und Reduktion

def test_warnmeldungszahlen():
    pid = uuid4()

    daten = [
        warnung(pid, grad)
        for grad in Schweregrad
    ]

    assert warnmeldungszahlen(daten) == (4, 2)
    assert warnmeldungszahlen([]) == (0, 0)

    assert warnmeldungszahlen(
        [warnung(pid, Schweregrad.MITTEL)]
    ) == (1, 0)


# Backend-Integration

def test_backend_filterung_und_sortierung(monkeypatch):
    backend = MeditrackBackend()

    b = backend.patient_anlegen("B", "Z", date(1980, 1, 1))
    a = backend.patient_anlegen("A", "A", date(1980, 1, 1))

    w_b = warnung(b.patient_id, Schweregrad.HOCH)
    w_a = warnung(a.patient_id, Schweregrad.HOCH)

    alt = warnung(
        a.patient_id,
        Schweregrad.HOCH,
        zeitpunkt=ZEIT - timedelta(days=1)
    )

    kritisch = warnung(b.patient_id, Schweregrad.KRITISCH)
    fremd = warnung(uuid4(), Schweregrad.KRITISCH)
    bestaetigt = warnung(a.patient_id, Schweregrad.KRITISCH, True)

    for w in (w_b, alt, w_a, kritisch, fremd, bestaetigt):
        backend.warn_repo.speichern(w)

    abrufe = []
    original = backend.warn_repo.alle_abrufen

    def alle_abrufen():
        abrufe.append(True)
        return original()

    monkeypatch.setattr(
        backend.warn_repo,
        "alle_abrufen",
        alle_abrufen
    )

    assert backend.offene_warnmeldungen() == [
        kritisch, w_a, w_b, alt
    ]

    assert len(abrufe) == 1

    assert backend.offene_warnmeldungen(
        a.patient_id, [Schweregrad.HOCH]
    ) == [w_a, alt]

    assert backend.offene_warnmeldungen(
        a.patient_id, [Schweregrad.KRITISCH]
    ) == []

    assert backend.offene_warnmeldungen(
        fremd.patient_id
    ) == [fremd]

    assert backend.offene_warnmeldungen(schweregrade=[]) == []


# Aufgabe 3: Transformation und Mapping

def test_mapping_patientenzeilen():
    a = Patient(uuid4(), "Anna", "Muster", date(1980, 2, 1))
    b = Patient(uuid4(), "Ben", "Muster", date(1990, 1, 1))

    a_alt = messung(a.patient_id, "Puls", 70, "bpm")

    a_neu = messung(
        a.patient_id,
        "Puls",
        80,
        "bpm",
        ZEIT + timedelta(minutes=5)
    )

    a_temp = messung(
        a.patient_id, "Temperatur", 37, "°C"
    )

    warnmeldungen = [
        warnung(a.patient_id, Schweregrad.HOCH),
        warnung(a.patient_id, Schweregrad.KRITISCH)
    ]

    messungen = {
        a.patient_id: [a_alt, a_temp, a_neu],
        b.patient_id: []
    }

    zeilen = patientenzeilen(
        [a, b],
        warnmeldungen,
        messungen.__getitem__,
        ["Puls", "Temperatur"],
        HEUTE
    )

    assert zeilen == [
        {
            "Dringlichkeit": 0,
            "Status": "🔴 Kritisch",
            "Name": "Anna Muster",
            "Alter": 44,
            "Puls": 80,
            "Temperatur": 37
        },
        {
            "Dringlichkeit": 9,
            "Status": "🟢 Stabil",
            "Name": "Ben Muster",
            "Alter": 35,
            "Puls": None,
            "Temperatur": None
        }
    ]

    assert messungen[a.patient_id] == [a_alt, a_temp, a_neu]
    assert len(warnmeldungen) == 2


def test_mapping_ohne_patienten():
    assert patientenzeilen(
        [],
        [],
        {}.__getitem__,
        ["Puls"],
        HEUTE
    ) == []
