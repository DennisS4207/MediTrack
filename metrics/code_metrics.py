import ast
from pathlib import Path


# Hauptverzeichnis des Projekts bestimmen
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "meditrack"


def parameter_zaehlen(methode):
    """Zählt die Parameter einer Methode ohne self und cls."""

    argumente = methode.args

    parameter = (
        argumente.posonlyargs
        + argumente.args
        + argumente.kwonlyargs
    )

    anzahl = sum(
        1 for p in parameter
        if p.arg not in ("self", "cls")
    )

    # Variable Parameter berücksichtigen
    if argumente.vararg:
        anzahl += 1

    if argumente.kwarg:
        anzahl += 1

    return anzahl


def analysieren():
    """Analysiert alle Python-Dateien des Projekts."""

    klassen = []
    methoden = []

    for datei in sorted(SOURCE.rglob("*.py")):

        code = datei.read_text(encoding="utf-8")
        baum = ast.parse(code)

        for element in ast.walk(baum):

            if not isinstance(element, ast.ClassDef):
                continue

            # Direkt in der Klasse definierte Methoden
            klassenmethoden = [
                m for m in element.body
                if isinstance(
                    m, (ast.FunctionDef, ast.AsyncFunctionDef)
                )
            ]

            klassen.append(
                (element.name, len(klassenmethoden))
            )

            for methode in klassenmethoden:

                parameter = parameter_zaehlen(methode)

                zeilen = (
                    methode.end_lineno
                    - methode.lineno + 1
                )

                methoden.append((
                    element.name,
                    methode.name,
                    parameter,
                    zeilen
                ))

    # Methodenanzahl pro Klasse ausgeben
    print("\nMETHODENANZAHL PRO KLASSE")
    print("-" * 70)

    for name, anzahl in sorted(
        klassen, key=lambda k: k[1], reverse=True
    ):
        print(f"{name:40} {anzahl:3}")

    # Parameteranzahl pro Methode ausgeben
    print("\nPARAMETERANZAHL PRO METHODE")
    print("-" * 100)

    for klasse, methode, parameter, zeilen in sorted(
        methoden, key=lambda m: m[2], reverse=True
    ):
        print(
            f"{klasse + '.' + methode:65} "
            f"Parameter: {parameter:2} "
            f"Zeilen: {zeilen:3}"
        )

    print("\nZUSAMMENFASSUNG")
    print("-" * 70)

    print(f"Klassen insgesamt: {len(klassen)}")
    print(f"Methoden insgesamt: {len(methoden)}")

    if methoden:
        durchschnitt = sum(
            m[2] for m in methoden
        ) / len(methoden)

        print(
            f"Durchschnittliche Parameteranzahl: "
            f"{durchschnitt:.2f}"
        )


if __name__ == "__main__":
    analysieren()