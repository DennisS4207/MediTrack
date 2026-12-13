"""Aspektorientierte Programmierung (AOP) für MediTrack, Übung 6, Aufgabe 3.

Python hat kein Spring AOP. Die AOP-Konzepte werden hier mit Bordmitteln umgesetzt:

- Join Point:  ein Methodenaufruf auf einem Service-Objekt (Klasse JoinPoint).
- Pointcut:    eine Regel, welche Methoden betroffen sind (z. B. alle öffentlichen Methoden).
- Advice:      Code, der vor (Before), nach (AfterReturning / AfterThrowing) oder um (Around)
               den Methodenaufruf läuft (Methoden der Klasse Aspekt).
- Weaving:     Laufzeit-Weaving: weben() ersetzt die Methoden eines Objekts durch eine Hülle,
               die die Advices aufruft, ähnlich wie Spring einen Proxy um eine Bean legt.

Die Services selbst kennen die Aspekte nicht. Eingewoben wird zentral in meditrack/backend.py.

Datenschutz: Die Aspekte protokollieren nur Klassen- und Methodennamen, Dauer und Fehlertyp,
niemals die Argumente. Diese enthalten Patientendaten und Passwort-Hashes.
"""
from __future__ import annotations

import functools
import inspect
import logging
import time
from dataclasses import dataclass
from typing import Any, Callable

logger = logging.getLogger("meditrack.aop")


@dataclass(frozen=True)
class JoinPoint:
    """Ein konkreter Methodenaufruf, an dem ein Aspekt eingreift."""

    ziel: object
    methode: str
    args: tuple
    kwargs: dict

    @property
    def signatur(self) -> str:
        return f"{type(self.ziel).__name__}.{self.methode}"


Pointcut = Callable[[str], bool]


def oeffentliche_methoden(name: str) -> bool:
    """Pointcut: alle Methoden, die nicht mit einem Unterstrich beginnen."""
    return not name.startswith("_")


class Aspekt:
    """Basisklasse. Jede Advice-Methode tut standardmäßig nichts."""

    def vorher(self, jp: JoinPoint) -> None:
        """Before-Advice: läuft vor dem Methodenaufruf."""

    def nach_rueckgabe(self, jp: JoinPoint, ergebnis: Any) -> None:
        """AfterReturning-Advice: läuft nach erfolgreichem Aufruf."""

    def nach_fehler(self, jp: JoinPoint, fehler: BaseException) -> None:
        """AfterThrowing-Advice: läuft, wenn die Methode eine Ausnahme wirft."""

    def um(self, jp: JoinPoint, weiter: Callable[[], Any]) -> Any:
        """Around-Advice: umschließt den Aufruf und entscheidet, ob und wie er ausgeführt wird."""
        return weiter()


class LoggingAspekt(Aspekt):
    """Protokolliert jeden Aufruf und jeden Fehler, analog zum LoggingAspect im Übungsblatt."""

    def vorher(self, jp: JoinPoint) -> None:
        logger.info("Aufruf von: %s", jp.signatur)

    def nach_fehler(self, jp: JoinPoint, fehler: BaseException) -> None:
        logger.error("Fehler in %s: %s: %s", jp.signatur, type(fehler).__name__, fehler)


class PerformanceAspekt(Aspekt):
    """Misst die Dauer jedes Aufrufs und warnt, wenn er länger als der Grenzwert dauert."""

    def __init__(self, grenze_ms: float = 200.0):
        self.grenze_ms = grenze_ms

    def um(self, jp: JoinPoint, weiter: Callable[[], Any]) -> Any:
        start = time.perf_counter()
        try:
            return weiter()
        finally:
            dauer_ms = (time.perf_counter() - start) * 1000
            if dauer_ms > self.grenze_ms:
                logger.warning("Langsamer Aufruf: %s dauerte %.1f ms (Grenze %.0f ms)",
                               jp.signatur, dauer_ms, self.grenze_ms)
            else:
                logger.debug("%s dauerte %.1f ms", jp.signatur, dauer_ms)


def _huelle(ziel: object, name: str, methode: Callable, aspekte: tuple[Aspekt, ...]) -> Callable:
    """Baut die Hülle um eine Methode, die alle Advices in der richtigen Reihenfolge aufruft."""

    @functools.wraps(methode)
    def aufruf(*args, **kwargs):
        jp = JoinPoint(ziel, name, args, kwargs)
        for aspekt in aspekte:
            aspekt.vorher(jp)

        def ausfuehren(index: int = 0):
            # Around-Advices werden verschachtelt: der erste Aspekt umschließt alle weiteren.
            if index == len(aspekte):
                return methode(*args, **kwargs)
            return aspekte[index].um(jp, lambda: ausfuehren(index + 1))

        try:
            ergebnis = ausfuehren()
        except Exception as fehler:
            for aspekt in aspekte:
                aspekt.nach_fehler(jp, fehler)
            raise  # Die Ausnahme geht unverändert an den Aufrufer weiter.
        for aspekt in aspekte:
            aspekt.nach_rueckgabe(jp, ergebnis)
        return ergebnis

    aufruf.__aop_gewoben__ = True
    return aufruf


def weben(ziel: object, *aspekte: Aspekt, pointcut: Pointcut = oeffentliche_methoden) -> object:
    """Webt die Aspekte zur Laufzeit in ein Objekt ein und gibt es zurück.

    Nur dieses eine Objekt wird verändert, nicht die Klasse. Andere Instanzen bleiben unberührt.
    Betroffen sind nur echte Methoden (keine verschachtelten Klassen wie Exception-Typen).
    """
    for name in dir(type(ziel)):
        if not pointcut(name) or not inspect.isfunction(getattr(type(ziel), name, None)):
            continue
        methode = getattr(ziel, name)
        if getattr(methode, "__aop_gewoben__", False):
            continue  # nicht doppelt einweben
        setattr(ziel, name, _huelle(ziel, name, methode, aspekte))
    return ziel
