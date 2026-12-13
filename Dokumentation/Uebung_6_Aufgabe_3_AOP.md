# Übung 6 – Aufgabe 3: Aspect Oriented Programming (AOP)

## (a) Kernkonzepte

| Begriff | Bedeutung | Umsetzung in MediTrack |
|---|---|---|
| **Cross-cutting Concern** | Ein Belang, der viele Klassen betrifft, aber nicht zu deren Fachlogik gehört, z. B. Logging oder Zeitmessung. | Logging und Performance-Monitoring aller Application Services |
| **Join Point** | Eine Stelle im Programmablauf, an der ein Aspekt eingreifen kann, z. B. ein Methodenaufruf. | Klasse `JoinPoint`: Zielobjekt, Methodenname, Argumente |
| **Pointcut** | Die Regel, welche Join Points betroffen sind. | `oeffentliche_methoden`: alle Methoden ohne führenden Unterstrich |
| **Advice** | Der Code, der am Join Point ausgeführt wird: **Before** (vorher), **After** (nachher, bei Erfolg oder Fehler), **Around** (umschließt den Aufruf). | Methoden `vorher`, `nach_rueckgabe`, `nach_fehler`, `um` der Klasse `Aspekt` |
| **Weaving** | Das Einfügen der Aspekte in den Code, zur Compile-, Lade- oder Laufzeit. | Laufzeit-Weaving: `weben()` ersetzt die Methoden eines Service-Objekts durch eine Hülle, ähnlich wie Spring einen Proxy um eine Bean legt |

## (b) AOP-Analyse des Projekts

MediTrack ist in fünf Bounded Contexts gegliedert, deren Application Services die Anwendungsfälle steuern. Beim Durchsehen des Codes fallen mehrere Belange auf, die quer zu diesen Bereichen liegen.

**Querschnittsbelange.** Bisher gab es im gesamten Projekt kein Logging. Fehler in den Services wurden nur als `ValueError` an die Oberfläche gereicht und dort angezeigt, aber nirgends protokolliert. Ebenso fehlte jede Messung, wie lange ein Anwendungsfall dauert. Beides betrifft alle fünf Services gleichermaßen und hat mit der Fachlichkeit nichts zu tun. Ein weiterer Querschnittsbelang ist die Zugriffskontrolle: Ob ein Konto Patient oder Personal ist, prüft heute nur das Frontend, nicht das Backend. Wer das Backend direkt aufruft, könnte also auch als Patient eine Behandlung dokumentieren.

**Wiederholende Funktionalitäten.** Jeder Service folgt demselben Muster: Objekt erzeugen, im Repository speichern, danach ein Domain Event veröffentlichen. Mehrfach wiederholt sich auch die Prüfung „Objekt nicht gefunden → `ValueError`“ (Patient, Warnmeldung). Auch der Standardzeitpunkt `zeitpunkt or datetime.now()` steht in drei Services (Alarm, Behandlung, Vitaldaten). In der Streamlit-Oberfläche steht der Block `try … except ValueError → st.error(...)` an fünf Stellen. Die Validierung in den Domänenobjekten (`__post_init__`) wiederholt sich zwar ebenfalls, ist aber bewusst kein AOP-Kandidat: Sie sichert die Invarianten des Modells und gehört nach DDD in die Domäne.

**Potenzielle AOP-Anwendungsfälle.**
1. **Logging** aller Service-Aufrufe und Fehler (umgesetzt).
2. **Performance-Monitoring** mit Warnung bei langsamen Aufrufen (umgesetzt).
3. **Sicherheitsprüfung**: ein Aspekt, der vor schreibenden Methoden die Rolle des angemeldeten Kontos prüft.
4. **Einheitliches Fehlerhandling** in der Oberfläche statt der wiederholten `try/except`-Blöcke.
5. **Event-Veröffentlichung** nach erfolgreichem Speichern als After-Returning-Advice. Hier ist Vorsicht geboten, weil die Events fachliche Bedeutung haben und für Leser sichtbar im Service bleiben sollten.

Für Logging und Performance-Monitoring spricht, dass sie keine fachliche Entscheidung treffen und daher ohne Risiko aus den Services herausgelöst werden können.

## (c) Umsetzung

- **`meditrack/aop.py`**: Join Point, Pointcut, die Basisklasse `Aspekt` mit allen Advice-Typen und die Funktion `weben()`. Mehrere Around-Advices werden verschachtelt; Ausnahmen werden protokolliert und unverändert weitergegeben.
- **`LoggingAspekt`** (Before + AfterThrowing): protokolliert jeden Aufruf und jeden Fehler, analog zum `LoggingAspect` im Übungsblatt.
- **`PerformanceAspekt`** (Around): misst die Dauer und warnt ab 200 ms.
- **Weaving** zentral in `meditrack/backend.py`: Alle fünf Application Services werden beim Start eingewoben. Die Services selbst enthalten keinen Code für Logging oder Zeitmessung und kennen die Aspekte nicht.
- **Datenschutz**: Protokolliert werden nur Klasse, Methode, Dauer und Fehlertyp, nie die Argumente, weil diese Patientendaten und Passwort-Hashes enthalten. Ein Test stellt das sicher.
- **Ausgabe**: Die Streamlit-App schreibt die Meldungen in die Konsole; die Stufe ist über `MEDITRACK_LOGLEVEL` einstellbar (z. B. `DEBUG` zeigt auch die Dauer jedes Aufrufs).
- **Tests**: `test/test_aop.py` mit 18 Tests (Reihenfolge der Advices, Pointcut, Weaving pro Objekt, Logging, Performance, Einbindung ins Backend, keine sensiblen Daten im Log).

**Entscheidung gegen Spring AOP:** Das Projekt ist in Python geschrieben; Spring AOP gibt es nur für Java. Statt einer zusätzlichen Bibliothek nutzt die Lösung Bordmittel von Python (Funktionshüllen mit `functools.wraps`), sodass keine neue Abhängigkeit entsteht.
