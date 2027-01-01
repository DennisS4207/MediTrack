from collections.abc import Callable, Iterable, Sequence
from datetime import date
from typing import Optional
from uuid import UUID

from meditrack.alarmmanagement.domain.model import Warnmeldung
from meditrack.alarmmanagement.domain.services import gruppiere_nach_patient
from meditrack.patientenverwaltung.domain.model import Patient
from meditrack.vitaldatenueberwachung.domain.model import Vitalmessung


SCHWERE = {
    "KRITISCH": "🔴 Kritisch",
    "HOCH": "🔴 Hoch",
    "MITTEL": "🟠 Mittel",
    "NIEDRIG": "🟡 Niedrig"
}

RANG = {
    "KRITISCH": 0,
    "HOCH": 1,
    "MITTEL": 2,
    "NIEDRIG": 3
}


def name(p: Patient) -> str:
    return f"{p.vorname} {p.nachname}"


def alter(geb: date, heute: Optional[date] = None) -> int:
    heute = heute if heute is not None else date.today()

    return heute.year - geb.year - (
        (heute.month, heute.day) < (geb.month, geb.day)
    )


def patientenzeile(
    patient: Patient,
    warnmeldungen: Sequence[Warnmeldung],
    messungen: Iterable[Vitalmessung],
    vitaltypen: Iterable[str],
    heute: date,
) -> dict[str, object]:
    """Transformiert Patientendaten in eine Tabellenzeile."""

    schlimmste = min(
        (w.schweregrad.value for w in warnmeldungen),
        key=RANG.get,
        default=None
    )

    letzte = {
        m.vitaltyp.bezeichnung: m.messwert.wert
        for m in messungen
    }

    return {
        "Dringlichkeit": RANG.get(schlimmste, 9),
        "Status": SCHWERE.get(schlimmste, "🟢 Stabil"),
        "Name": name(patient),
        "Alter": alter(patient.geburtsdatum, heute),
        **{typ: letzte.get(typ) for typ in vitaltypen}
    }


def patientenzeilen(
    patienten: Iterable[Patient],
    offene_warnmeldungen: Iterable[Warnmeldung],
    messungen_abrufen: Callable[[UUID], Iterable[Vitalmessung]],
    vitaltypen: Iterable[str],
    heute: date,
) -> list[dict[str, object]]:
    """Transformiert alle Patienten in Tabellenzeilen."""

    gruppen = gruppiere_nach_patient(offene_warnmeldungen)
    typen = tuple(vitaltypen)

    return [
        patientenzeile(
            p,
            gruppen.get(p.patient_id, []),
            messungen_abrufen(p.patient_id),
            typen,
            heute
        )
        for p in patienten
    ]
