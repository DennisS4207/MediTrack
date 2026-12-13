# Übung 6 – LLM-Einsatz für AOP

*(im Aufgabenblatt als Aufgabe 5 nummeriert; Grundlage ist die AOP-Umsetzung aus Aufgabe 3)*

## (a) Dokumentation des LLM-Einsatzes

Eingesetzt wurde Claude Code direkt im Projekt.

**Identifikation von Cross-cutting Concerns.** Das LLM hat den Quellcode durchsucht und festgestellt, dass es im ganzen Projekt kein Logging gab. Außerdem fand es wiederkehrende Muster: Speichern mit anschließendem Event in jedem Service, die Prüfung „nicht gefunden → `ValueError`“, den Standardzeitpunkt `datetime.now()` in drei Services und fünf gleichartige `try/except`-Blöcke in der Oberfläche. Es wies auch darauf hin, dass das Backend keine Rollen prüft. Die Validierung in den Domänenobjekten schloss es als AOP-Kandidat bewusst aus, weil sie nach DDD Fachlogik ist.

**Entwicklung der Aspekte.** Da es Spring AOP nur für Java gibt, schlug das LLM eine Umsetzung mit Python-Bordmitteln vor: Join Point, Pointcut, die vier Advice-Typen und Laufzeit-Weaving über Funktionshüllen. Darauf aufbauend entstanden ein Logging- und ein Performance-Aspekt, die zentral im Backend eingewoben werden, sodass die Services unverändert bleiben.

**Optimierung.** Beim Testen fiel auf, dass der erste Pointcut auch eine verschachtelte Exception-Klasse erfasst hätte; er wurde auf echte Methoden beschränkt. Ergänzt wurden der Schutz vor doppeltem Einweben, die unveränderte Weitergabe von Fehlern und eine simulierte Uhr in den Performance-Tests, damit diese nicht vom Rechner abhängen.

## (b) Reflexion

Nützlich war das LLM vor allem beim schnellen Durchsuchen des Codes und beim Übertragen des Java-Beispiels aus dem Übungsblatt auf Python. Eine Herausforderung war, dass Aussagen der Analyse zunächst nur Vermutungen waren; Zählungen wie die fünf `try/except`-Blöcke wurden deshalb am Code nachgeprüft. Wichtig war außerdem der Datenschutz: Ein naiver Logging-Aspekt hätte Argumente samt Patientendaten und Passwort-Hashes protokolliert. Gelöst wurde das, indem nur Klasse, Methode, Dauer und Fehlertyp geloggt werden und ein Test dies absichert. Offen bleibt, dass die Demodaten beim Start mehrere hundert Log-Zeilen erzeugen. Für künftige Entwicklung gilt: LLM-Vorschläge sind ein guter Startpunkt, müssen aber durch Tests und gezielte Prüfung am Code bestätigt werden.
