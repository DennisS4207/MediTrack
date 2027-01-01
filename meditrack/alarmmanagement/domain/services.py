"""Seiteneffektfreie Auswertungen von Warnmeldungen."""

from collections import defaultdict
from collections.abc import Collection, Iterable
from functools import reduce
from operator import attrgetter
from typing import Optional
from uuid import UUID

from .model import Schweregrad, Warnmeldung


def offene_warnmeldungen_filtern(
    warnmeldungen: Iterable[Warnmeldung],
    patient_ids: Collection[UUID],
    schweregrade: Optional[Collection[Schweregrad]] = None,
) -> list[Warnmeldung]:
    """Filtert nach Patienten-ID, Status und Schweregrad."""

    ids = frozenset(patient_ids)
    grade = None if schweregrade is None else frozenset(schweregrade)

    return list(filter(
        lambda w: w.patient_id in ids and not w.bestaetigt
        and (grade is None or w.schweregrad in grade),
        warnmeldungen,
    ))


def gruppiere_nach_patient(
    warnmeldungen: Iterable[Warnmeldung],
) -> dict[UUID, list[Warnmeldung]]:
    """Gruppiert Warnmeldungen nach Patienten-ID."""

    gruppen: dict[UUID, list[Warnmeldung]] = defaultdict(list)

    for warnmeldung in warnmeldungen:
        gruppen[warnmeldung.patient_id].append(warnmeldung)

    return dict(gruppen)


def warnmeldungszahlen(
    warnmeldungen: Iterable[Warnmeldung],
) -> tuple[int, int]:
    """Liefert Gesamtanzahl und Anzahl schwerwiegender Warnmeldungen."""

    def addiere(
        anzahl: tuple[int, int],
        grad: Schweregrad
    ) -> tuple[int, int]:
        return (
            anzahl[0] + 1,
            anzahl[1] + int(
                grad in (Schweregrad.HOCH, Schweregrad.KRITISCH)
            )
        )

    return reduce(
        addiere,
        map(attrgetter("schweregrad"), warnmeldungen),
        (0, 0)
    )
