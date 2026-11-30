"""Erzeugung von Beispieldaten für MediTrack."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

from meditrack.benutzerverwaltung.domain.model import Benutzerkonto
from meditrack.patientenverwaltung.domain.model import Patient

if TYPE_CHECKING:
    from meditrack.backend import MeditrackBackend


# Basiswerte für die Generierung der Demo-Messungen
BASISWERTE = {
    "Puls": 74,
    "Blutdruck systolisch": 125,
    "Blutdruck diastolisch": 78,
    "Sauerstoffsättigung": 97,
    "Temperatur": 36.8,
}


def _demo_patienten_anlegen(
    backend: MeditrackBackend
) -> list[Patient]:
    """Erstellt drei Patientenakten mit unterschiedlichen Kontostatus."""

    # Patientin mit bereits registriertem Benutzerkonto
    helga = backend.patient_anlegen_mit_email(
        "Helga",
        "Brandt",
        date(1948, 3, 12),
        "patient@meditrack.test"
    )

    backend.patient_registrieren(
        "patient@meditrack.test",
        "demo-passwort"
    )

    # Patient mit hinterlegter E-Mail, aber ohne Benutzerkonto
    karl = backend.patient_anlegen_mit_email(
        "Karl",
        "Neumann",
        date(1957, 9, 30),
        "karl@meditrack.test"
    )

    # Patientin ohne hinterlegte E-Mail
    sabine = backend.patient_anlegen(
        "Sabine",
        "Roth",
        date(1971, 1, 22)
    )

    return [helga, karl, sabine]


def _demo_messwert(
    vitaltyp: str,
    mittelwert: float,
    patient_index: int,
    stunden_index: int
) -> float:
    """Berechnet einen Demo-Messwert einschließlich kritischer Werte."""

    # Kleine Schwankungen um den jeweiligen Basiswert erzeugen
    faktor = 0.1 if vitaltyp == "Temperatur" else 1

    abweichung = (
        (stunden_index * 7 + patient_index * 3 + len(vitaltyp))
        % 5 - 2
    )

    wert = mittelwert + abweichung * faktor

    # Kritischer Sauerstoffwert für Karl
    if (
        stunden_index == 0
        and patient_index == 1
        and vitaltyp == "Sauerstoffsättigung"
    ):
        wert = 86

    # Erhöhter Puls für Sabine
    if (
        stunden_index == 0
        and patient_index == 2
        and vitaltyp == "Puls"
    ):
        wert = 128

    # Sauerstoffsättigung darf 100 Prozent nicht überschreiten
    if vitaltyp == "Sauerstoffsättigung":
        wert = min(wert, 100)

    return round(wert, 1)


def _messreihe_erzeugen(
    backend: MeditrackBackend,
    patient: Patient,
    patient_index: int,
    jetzt: datetime
) -> None:
    """Erzeugt historische Vitalmessungen für einen Patienten."""

    for stunden_index in range(12, -1, -1):

        zeitpunkt = jetzt - timedelta(
            hours=2 * stunden_index
        )

        for vitaltyp, mittelwert in BASISWERTE.items():

            wert = _demo_messwert(
                vitaltyp,
                mittelwert,
                patient_index,
                stunden_index
            )

            backend.messung_erfassen(
                patient.patient_id,
                vitaltyp,
                wert,
                zeitpunkt
            )


def demo_daten_laden(
    backend: MeditrackBackend
) -> Benutzerkonto:
    """Koordiniert die Erstellung aller Demo-Daten."""

    pfleger = backend.registrieren(
        "pflege@meditrack.test",
        "demo-passwort",
        "MITARBEITER"
    )

    jetzt = datetime.now().replace(
        minute=0,
        second=0,
        microsecond=0
    )

    patienten = _demo_patienten_anlegen(backend)

    for index, patient in enumerate(patienten):

        _messreihe_erzeugen(
            backend,
            patient,
            index,
            jetzt
        )

        backend.behandlung_dokumentieren(
            patient.patient_id,
            pfleger.benutzer_id,
            "Aufnahmegespräch und Erstuntersuchung"
        )

    return pfleger
