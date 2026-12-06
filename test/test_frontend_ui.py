"""UI-Tests der Streamlit-App mit streamlit.testing.v1.AppTest (headless, ohne Browser)."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "frontend" / "app.py")
sys.path[:0] = [str(Path(APP).parent.parent), str(Path(APP).parent)]


def _angemeldet():
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    at.text_input(key="login_email").input("pflege@meditrack.test")
    at.text_input(key="login_pw").input("demo-passwort")
    at.button[0].click().run()
    return at


def test_login_seite_wird_angezeigt():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert "MediTrack" in at.title[0].value


def test_falsches_passwort_zeigt_fehler():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="login_email").input("pflege@meditrack.test")
    at.text_input(key="login_pw").input("falsch")
    at.button[0].click().run()
    assert any("falsch" in e.value for e in at.error)


def test_anmeldung_zeigt_stationsuebersicht_mit_demodaten():
    at = _angemeldet()
    assert not at.exception
    assert at.title[0].value == "Stationsübersicht"
    assert at.metric[0].label == "Patienten" and int(at.metric[0].value) >= 3


def test_navigation_zu_allen_seiten_ohne_fehler():
    at = _angemeldet()
    for seite in ["Patientenakte", "Patient anlegen", "Warnmeldungen"]:
        at.radio(key="nav").set_value(seite).run()
        assert not at.exception, seite


def test_patient_anlegen_ueber_formular():
    at = _angemeldet()
    at.radio(key="nav").set_value("Patient anlegen").run()
    at.text_input(key="pat_vorname").input("Max")
    at.text_input(key="pat_nachname").input("Beispiel")
    at.text_input(key="pat_email").input("max@beispiel.de")
    at.button[0].click().run()
    assert not at.exception
    assert any("Max Beispiel" in s.value for s in at.success)


def test_patient_anlegen_ohne_email_zeigt_fehler():
    at = _angemeldet()
    at.radio(key="nav").set_value("Patient anlegen").run()
    at.text_input(key="pat_vorname").input("Eva")
    at.text_input(key="pat_nachname").input("Ohne")
    at.button[0].click().run()
    assert any("E-Mail" in e.value for e in at.error)


def test_patientenkonto_sieht_nur_die_eigene_akte_ohne_erfassen():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="login_email").input("patient@meditrack.test")
    at.text_input(key="login_pw").input("demo-passwort")
    at.button[0].click().run()
    assert not at.exception
    assert at.title[0].value == "Meine Akte"
    assert all(r.key != "nav" for r in at.radio)  # keine Personal-Navigation
    assert [t.label for t in at.tabs] == ["Vitalwerte", "Behandlungsverlauf"]


def test_registrierung_ohne_patientenakte_zeigt_fehler_und_legt_kein_konto_an():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="reg_email").input("fremd@mail.de")
    at.text_input(key="reg_pw").input("langes-passwort")
    at.text_input(key="reg_pw2").input("langes-passwort")
    at.button[1].click().run()
    assert any("Patientenakte" in e.value for e in at.error)
    assert all(s.key != "reg_rolle" for s in at.selectbox)  # keine Rollenauswahl mehr
    at.text_input(key="login_email").input("fremd@mail.de")
    at.text_input(key="login_pw").input("langes-passwort")
    at.button[0].click().run()
    assert any("falsch" in e.value for e in at.error)


# --- Übung 5, Aufgabe 2: kritische Abläufe der Oberfläche ---------------------------------


class _FakeSMTP:
    """Ersetzt smtplib.SMTP: Es wird keine echte E-Mail verschickt, nur mitgeschrieben."""

    gesendet = []
    fehler = False

    def __init__(self, host, port):
        if _FakeSMTP.fehler:
            raise OSError("SMTP-Server nicht erreichbar")
        self.host, self.port = host, port

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self):
        pass

    def login(self, user, passwort):
        pass

    def send_message(self, msg):
        _FakeSMTP.gesendet.append(msg)


@pytest.fixture
def smtp(monkeypatch):
    import smtplib
    monkeypatch.setattr(smtplib, "SMTP", _FakeSMTP)
    monkeypatch.setenv("SMTP_HOST", "smtp.test")
    monkeypatch.setenv("ALERT_MAIL_TO", "station@klinik.test")
    _FakeSMTP.gesendet, _FakeSMTP.fehler = [], False
    return _FakeSMTP


@pytest.fixture
def frisches_backend():
    """Leert den Streamlit-Cache, damit get_backend() neu mit der jeweiligen Umgebung startet."""
    import streamlit as st
    st.cache_resource.clear()
    yield
    st.cache_resource.clear()


def _button(at, label):
    return next(b for b in at.button if b.label == label)


def _messung_speichern(at, typ, wert):
    at.radio(key="nav").set_value("Patientenakte").run()
    at.selectbox(key="mess_typ").set_value(typ)
    at.number_input(key="mess_wert").set_value(wert)
    _button(at, "Messung speichern").click().run()
    return at


def test_registrierung_mit_unterschiedlichen_passwoertern_zeigt_fehler():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="reg_email").input("karl@meditrack.test")
    at.text_input(key="reg_pw").input("langes-passwort")
    at.text_input(key="reg_pw2").input("anderes-passwort")
    at.button[1].click().run()
    assert any("stimmen nicht überein" in e.value for e in at.error)


def test_normale_messung_zeigt_erfolg_ohne_warnmeldung(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    at = _messung_speichern(_angemeldet(), "Puls", 80.0)
    assert not at.exception
    assert any("Normalbereich" in s.value for s in at.success)


def test_kritische_messung_ohne_mailserver_erzeugt_warnmeldung_ohne_mail(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    at = _messung_speichern(_angemeldet(), "Puls", 160.0)
    meldungen = [e.value for e in at.error]
    assert any("Warnmeldung erzeugt" in m for m in meldungen)
    assert not any("E-Mail gesendet" in m for m in meldungen)


def test_kritische_messung_verschickt_alarm_mail(smtp):
    at = _messung_speichern(_angemeldet(), "Puls", 160.0)
    assert any("E-Mail gesendet" in e.value for e in at.error)
    assert len(smtp.gesendet) == 1
    assert smtp.gesendet[0]["To"] == "station@klinik.test"
    assert "Warnmeldung" in smtp.gesendet[0]["Subject"]


def test_fehler_beim_mailversand_bricht_die_app_nicht_ab(smtp):
    smtp.fehler = True
    at = _messung_speichern(_angemeldet(), "Puls", 160.0)
    assert not at.exception
    meldungen = [e.value for e in at.error]
    assert any("Warnmeldung erzeugt" in m for m in meldungen)
    assert not any("E-Mail gesendet" in m for m in meldungen)


def test_warnmeldung_in_der_uebersicht_bestaetigen():
    at = _angemeldet()
    vorher = int(at.metric[1].value)
    knoepfe = [b for b in at.button if b.key and b.key.startswith("ack_")]
    assert knoepfe, "Demodaten sollten offene Warnmeldungen enthalten"
    knoepfe[0].click().run()
    assert not at.exception
    assert int(at.metric[1].value) == vorher - 1


def test_behandlung_ueber_formular_dokumentieren():
    at = _angemeldet()
    at.radio(key="nav").set_value("Patientenakte").run()
    at.text_input(key="beh_massnahme").input("Verbandwechsel")
    _button(at, "Behandlung speichern").click().run()
    assert not at.exception
    assert any("Behandlung gespeichert" in s.value for s in at.success)


def test_behandlung_ohne_massnahme_zeigt_fehler():
    at = _angemeldet()
    at.radio(key="nav").set_value("Patientenakte").run()
    _button(at, "Behandlung speichern").click().run()
    assert at.error


def test_abmelden_fuehrt_zurueck_zur_anmeldung():
    at = _angemeldet()
    at.button(key="logout").click().run()
    assert not at.exception
    assert "MediTrack" in at.title[0].value
    assert at.text_input(key="login_email") is not None


def test_ohne_demodaten_zeigen_alle_seiten_leere_zustaende(monkeypatch, frisches_backend):
    monkeypatch.setenv("MEDITRACK_DEMO", "0")
    monkeypatch.setenv("MEDITRACK_ADMIN_EMAIL", "admin@klinik.test")
    monkeypatch.setenv("MEDITRACK_ADMIN_PASSWORD", "admin-passwort")
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="login_email").input("admin@klinik.test")
    at.text_input(key="login_pw").input("admin-passwort")
    at.button[0].click().run()
    assert any("Keine offenen Warnmeldungen" in s.value for s in at.success)
    assert any("Noch keine Patienten" in i.value for i in at.info)
    for seite, text in [("Patientenakte", "Noch keine Patienten"), ("Warnmeldungen", "Noch keine Warnmeldungen")]:
        at.radio(key="nav").set_value(seite).run()
        assert any(text in i.value for i in at.info), seite


def test_neuer_patient_ohne_messungen_und_behandlungen(monkeypatch, frisches_backend):
    monkeypatch.setenv("MEDITRACK_DEMO", "0")
    monkeypatch.setenv("MEDITRACK_ADMIN_EMAIL", "admin@klinik.test")
    monkeypatch.setenv("MEDITRACK_ADMIN_PASSWORD", "admin-passwort")
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="login_email").input("admin@klinik.test")
    at.text_input(key="login_pw").input("admin-passwort")
    at.button[0].click().run()
    at.radio(key="nav").set_value("Patient anlegen").run()
    at.text_input(key="pat_vorname").input("Lena")
    at.text_input(key="pat_nachname").input("Leer")
    at.text_input(key="pat_email").input("lena@klinik.test")
    _button(at, "Patient speichern").click().run()
    at.radio(key="nav").set_value("Patientenakte").run()
    infos = [i.value for i in at.info]
    assert any("Noch keine Messung" in i for i in infos)
    assert any("Noch keine Behandlung" in i for i in infos)


def test_admin_konto_aus_umgebung_kollidiert_nicht_mit_demodaten(monkeypatch, frisches_backend):
    monkeypatch.setenv("MEDITRACK_ADMIN_EMAIL", "pflege@meditrack.test")  # existiert schon in den Demodaten
    monkeypatch.setenv("MEDITRACK_ADMIN_PASSWORD", "anderes-passwort")
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    at.text_input(key="login_email").input("pflege@meditrack.test")
    at.text_input(key="login_pw").input("demo-passwort")  # das Demo-Konto bleibt unverändert
    at.button[0].click().run()
    assert at.title[0].value == "Stationsübersicht"


def test_registrierung_mit_hinterlegter_email_fuehrt_zur_eigenen_akte():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="reg_email").input("karl@meditrack.test")
    at.text_input(key="reg_pw").input("langes-passwort")
    at.text_input(key="reg_pw2").input("langes-passwort")
    at.button[1].click().run()
    assert any("Registrierung abgeschlossen" in x.value for x in at.success)
    at.text_input(key="login_email").input("karl@meditrack.test")
    at.text_input(key="login_pw").input("langes-passwort")
    at.button[0].click().run()
    assert at.title[0].value == "Meine Akte"
    assert all(r.key != "nav" for r in at.radio)  # kein Zugriff auf die Personal-Navigation
