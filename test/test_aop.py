"""Tests für die AOP-Aspekte (Übung 6, Aufgabe 3)."""
import logging
from datetime import date

import pytest

from meditrack import aop
from meditrack.aop import Aspekt, JoinPoint, LoggingAspekt, PerformanceAspekt, oeffentliche_methoden, weben
from meditrack.backend import MeditrackBackend


class Rechner:
    """Kleines Zielobjekt für die Tests, unabhängig von der Fachlogik."""

    def addieren(self, a, b):
        return a + b

    def teilen(self, a, b):
        return a / b

    def _intern(self):
        return "intern"

    class Fehler(Exception):
        pass


class Protokoll(Aspekt):
    """Schreibt mit, in welcher Reihenfolge die Advices aufgerufen werden."""

    def __init__(self, name, liste):
        self.name, self.liste = name, liste

    def vorher(self, jp):
        self.liste.append(f"{self.name}:vorher:{jp.methode}")

    def nach_rueckgabe(self, jp, ergebnis):
        self.liste.append(f"{self.name}:nachher:{ergebnis}")

    def nach_fehler(self, jp, fehler):
        self.liste.append(f"{self.name}:fehler:{type(fehler).__name__}")

    def um(self, jp, weiter):
        self.liste.append(f"{self.name}:um-start")
        ergebnis = weiter()
        self.liste.append(f"{self.name}:um-ende")
        return ergebnis


# --- Advice-Typen und Reihenfolge --------------------------------------------

def test_before_around_und_after_returning_in_der_richtigen_reihenfolge():
    liste = []
    r = weben(Rechner(), Protokoll("A", liste))

    assert r.addieren(2, 3) == 5
    assert liste == ["A:vorher:addieren", "A:um-start", "A:um-ende", "A:nachher:5"]


def test_after_throwing_meldet_fehler_und_gibt_ihn_unveraendert_weiter():
    liste = []
    r = weben(Rechner(), Protokoll("A", liste))

    with pytest.raises(ZeroDivisionError):
        r.teilen(1, 0)
    assert liste[-1] == "A:fehler:ZeroDivisionError"
    assert not any("nachher" in eintrag for eintrag in liste)


def test_mehrere_around_advices_werden_verschachtelt():
    liste = []
    r = weben(Rechner(), Protokoll("A", liste), Protokoll("B", liste))

    r.addieren(1, 1)
    um = [e for e in liste if "um-" in e]
    assert um == ["A:um-start", "B:um-start", "B:um-ende", "A:um-ende"]


def test_around_advice_kann_das_ergebnis_veraendern():
    class Verdoppeln(Aspekt):
        def um(self, jp, weiter):
            return weiter() * 2

    assert weben(Rechner(), Verdoppeln()).addieren(2, 3) == 10


# --- Pointcut und Weaving ----------------------------------------------------

def test_pointcut_oeffentliche_methoden():
    assert oeffentliche_methoden("patient_anlegen") is True
    assert oeffentliche_methoden("_intern") is False


def test_private_methoden_und_verschachtelte_klassen_werden_nicht_eingewoben():
    liste = []
    r = weben(Rechner(), Protokoll("A", liste))

    assert r._intern() == "intern"
    assert r.Fehler is Rechner.Fehler
    assert liste == []


def test_eigener_pointcut_waehlt_nur_bestimmte_methoden():
    liste = []
    r = weben(Rechner(), Protokoll("A", liste), pointcut=lambda name: name == "teilen")

    r.addieren(1, 2)
    assert liste == []
    r.teilen(4, 2)
    assert liste[0] == "A:vorher:teilen"


def test_weaving_veraendert_nur_das_eine_objekt_nicht_die_klasse():
    liste = []
    gewoben = weben(Rechner(), Protokoll("A", liste))
    normal = Rechner()

    normal.addieren(1, 1)
    assert liste == []
    gewoben.addieren(1, 1)
    assert liste


def test_doppeltes_weben_fuehrt_nicht_zu_doppelten_advices():
    liste = []
    r = weben(Rechner(), Protokoll("A", liste))
    weben(r, Protokoll("A", liste))

    r.addieren(1, 1)
    assert liste.count("A:vorher:addieren") == 1


def test_joinpoint_signatur():
    assert JoinPoint(Rechner(), "addieren", (), {}).signatur == "Rechner.addieren"


# --- Logging-Aspekt ----------------------------------------------------------

def test_logging_aspekt_protokolliert_aufruf_und_fehler(caplog):
    r = weben(Rechner(), LoggingAspekt())

    with caplog.at_level(logging.INFO, logger="meditrack.aop"):
        r.addieren(1, 2)
        with pytest.raises(ZeroDivisionError):
            r.teilen(1, 0)

    meldungen = [rec.getMessage() for rec in caplog.records]
    assert "Aufruf von: Rechner.addieren" in meldungen
    assert any(m.startswith("Fehler in Rechner.teilen: ZeroDivisionError") for m in meldungen)
    assert any(rec.levelno == logging.ERROR for rec in caplog.records)


# --- Performance-Aspekt ------------------------------------------------------

def test_performance_aspekt_warnt_bei_langsamen_aufrufen(caplog, monkeypatch):
    zeiten = iter([0.0, 0.5])  # simulierter Aufruf von 500 ms
    monkeypatch.setattr(aop.time, "perf_counter", lambda: next(zeiten))
    r = weben(Rechner(), PerformanceAspekt(grenze_ms=200))

    with caplog.at_level(logging.WARNING, logger="meditrack.aop"):
        r.addieren(1, 1)

    assert any("Langsamer Aufruf: Rechner.addieren dauerte 500.0 ms" in rec.getMessage() for rec in caplog.records)


def test_performance_aspekt_bleibt_bei_schnellen_aufrufen_still(caplog, monkeypatch):
    zeiten = iter([0.0, 0.01])  # 10 ms
    monkeypatch.setattr(aop.time, "perf_counter", lambda: next(zeiten))
    r = weben(Rechner(), PerformanceAspekt(grenze_ms=200))

    with caplog.at_level(logging.WARNING, logger="meditrack.aop"):
        assert r.addieren(1, 1) == 2

    assert caplog.records == []


def test_performance_aspekt_misst_auch_bei_fehlern(caplog, monkeypatch):
    zeiten = iter([0.0, 0.5])
    monkeypatch.setattr(aop.time, "perf_counter", lambda: next(zeiten))
    r = weben(Rechner(), PerformanceAspekt(grenze_ms=200))

    with caplog.at_level(logging.WARNING, logger="meditrack.aop"), pytest.raises(ZeroDivisionError):
        r.teilen(1, 0)

    assert any("Rechner.teilen" in rec.getMessage() for rec in caplog.records)


# --- Einbindung in MediTrack -------------------------------------------------

def test_alle_application_services_des_backends_sind_eingewoben():
    b = MeditrackBackend()

    for service in (b.patienten, b.alarme, b.behandlungen, b.registrierung, b.vitaldaten):
        oeffentlich = [n for n in dir(type(service)) if oeffentliche_methoden(n) and callable(getattr(service, n))]
        assert oeffentlich, type(service).__name__
        assert all(getattr(getattr(service, n), "__aop_gewoben__", False)
                   for n in oeffentlich if n[0].islower()), type(service).__name__


def test_fachlicher_aufruf_wird_protokolliert(caplog):
    b = MeditrackBackend()

    with caplog.at_level(logging.INFO, logger="meditrack.aop"):
        b.patient_anlegen("Anna", "Muster", date(1980, 1, 1))

    assert "Aufruf von: PatientenService.patient_anlegen" in [r.getMessage() for r in caplog.records]


def test_fachlicher_fehler_wird_protokolliert_und_weitergegeben(caplog):
    b = MeditrackBackend()

    with caplog.at_level(logging.ERROR, logger="meditrack.aop"), pytest.raises(ValueError):
        b.patient_anlegen("", "Muster", date(1980, 1, 1))

    assert any(r.getMessage().startswith("Fehler in PatientenService.patient_anlegen: ValueError")
               for r in caplog.records)


def test_log_enthaelt_keine_personenbezogenen_daten_oder_passwoerter(caplog):
    b = MeditrackBackend()

    with caplog.at_level(logging.DEBUG, logger="meditrack.aop"):
        b.registrieren("anna@example.org", "geheimes-passwort", "MITARBEITER")
        b.patient_anlegen("Anna", "Vertraulich", date(1980, 1, 1))

    protokoll = " ".join(r.getMessage() for r in caplog.records)
    for sensibel in ("anna@example.org", "geheimes-passwort", "Vertraulich", "1980-01-01"):
        assert sensibel not in protokoll
