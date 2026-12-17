# Umsetzungsplan: PDF → EPUB mit Python

**Ziel:** Aus einer PDF ein EPUB mit umfließendem Text erzeugen. Vorhandenen Text direkt übernehmen; OCR nur für Seiten oder Bereiche einsetzen, deren Text nicht zuverlässig auslesbar ist. Die PDF muss dafür nicht auf eine bestimmte Weise aufgebaut sein: Der Converter entscheidet **pro Seite und bei Bedarf pro Bereich**, nicht einmal für das ganze Dokument.

## 1. Fälle erkennen und behandeln

| Was die PDF enthält | Woran du es erkennst | Was der Converter tun soll |
|---|---|---|
| **Auslesbarer Text, einfache Seite** | Textblöcke sind lesbar und ihre Positionen plausibel; meist eine Spalte. | Text mit PyMuPDF extrahieren. Zeilen zu Absätzen verbinden, echte Absatzgrenzen erhalten. Keine OCR. |
| **Getaggter Text** | Strukturbaum mit Rollen wie Überschrift, Absatz oder Liste. | Wenn die Zuordnung zu den Seiteninhalten zuverlässig ist, Struktur und Lesereihenfolge übernehmen. Sonst wie ungetaggten Text behandeln. Unterstützung für den Strukturbaum separat nachrüsten; `get_text()` allein liefert ihn nicht. |
| **Auslesbarer Text, komplexes Layout** | Zwei Spalten, Textkästen, Tabellen, Bildunterschriften, Fußnoten oder Randnotizen. | Text samt Positionen übernehmen, Bereiche trennen und sinnvoll ordnen. Lässt sich eine Tabelle nicht zuverlässig rekonstruieren, als Ausschnitt mit Beschriftung übernehmen und im Bericht vermerken. |
| **Scan ohne Textschicht** | Keine brauchbaren Textblöcke, aber sichtbarer Text auf einem Seitenbild. | Seite rendern und OCR ausführen. Positionen und Konfidenzwerte übernehmen, damit die Texterkennung nicht die spätere Layoutanalyse ersetzt. |
| **Scan mit vorhandener OCR-Textschicht** | Seitenfüllendes Bild und darüber oder darunter eine Textschicht, oft unsichtbar. | Brauchbare Textschicht übernehmen. Nur bei deutlichen Qualitätsproblemen oder Lücken erneut OCR anwenden. Gescannten Hintergrund nicht zusätzlich als Ganzseitenbild ins EPUB übernehmen, wenn er nur denselben Text zeigt. |
| **Gemischte Seite** | Digitaler Text und ein Bildbereich mit zusätzlichem Text, z. B. ein eingebetteter Briefscan. | Digitalen Text beibehalten. Nur fehlende Textbereiche per OCR ergänzen. Überlappungen anhand von Position **und** Text prüfen, damit nichts doppelt erscheint. |
| **Textobjekte mit fehlerhafter Zeichenzuordnung** | Extraktion liefert Ersatzzeichen, unplausible Zeichenfolgen oder unbrauchbare Ligaturen, obwohl die Seite lesbar aussieht. | Zuerst mit einem zweiten Extraktor gegenprüfen. Nur wenn der Text weiterhin unbrauchbar ist, den betroffenen Bereich rendern und OCR verwenden. |
| **Buchstaben als Vektorpfade** | Sichtbarer Text, aber weder auslesbare Textobjekte noch unbedingt ein eingebettetes Bild. | Betroffenen Bereich oder die Seite rendern und OCR anwenden. Vektorgrafiken ohne Fließtext als Grafik behandeln. |
| **Illustrationen, Diagramme, Fotos oder leere Seiten** | Kein Text oder nur Beschriftungen; ein Bild allein beweist keinen Scan. | Relevante Grafiken erhalten. Kein Foto als Fließtext behandeln. Leerseiten in der umfließenden Ausgabe überspringen. |
| **Passwortgeschützte oder beschädigte Datei** | Datei lässt sich nicht öffnen oder einzelne Seiten lassen sich nicht lesen. | Bei Verschlüsselung nach einem berechtigt verfügbaren Passwort fragen; bei beschädigten Seiten einen nachvollziehbaren Fehler melden. Unvollständige Ergebnisse klar kennzeichnen, nichts stillschweigend auslassen. |

**Wichtig für die Erkennung:** „Ein bisschen Text gefunden“ reicht nicht. Bei einer gescannten Buchseite kann allein die Seitenzahl als digitaler Text vorliegen. Andersherum können wenige Zeichen auf einer Titelseite völlig korrekt sein. Nutze deshalb mehrere Signale: Textqualität, Position und Verteilung der Blöcke, Bildflächen sowie den sichtbaren Seiteninhalt bei Zweifelsfällen. Halte Schwellenwerte konfigurierbar und protokolliere die Entscheidung.

## 2. Module und Schnittstellen

```text
projekt/
├── pyproject.toml
├── README.md
├── src/pdf2epub/
│   ├── cli.py               # Argumente, Ein-/Ausgabepfade, Modus wählen
│   ├── config.py            # Sprache(n), OCR-Modus, Schwellenwerte
│   ├── models.py            # Gemeinsame Datenmodelle, unabhängig von Bibliotheken
│   ├── pdf_source.py        # PDF öffnen, Text/Bilder erfassen, Bereiche rendern
│   ├── classify.py          # Entscheiden: direkt, OCR, gemischt, überspringen, prüfen
│   ├── ocr.py               # Austauschbarer OCR-Adapter, z. B. für Tesseract
│   ├── layout.py            # Bereiche zusammenführen und in Lesereihenfolge bringen
│   ├── structure.py         # Blöcke in Absätze, Kapitel, Listen und Abbildungen überführen
│   ├── epub_writer.py       # XHTML, Metadaten, Ressourcen und Navigation schreiben
│   ├── pipeline.py          # Arbeitsschritte koordinieren
│   └── report.py            # Entscheidungen, Warnungen und Fehler dokumentieren
└── tests/
    ├── fixtures/            # Kleine PDFs mit bekannten Soll-Ergebnissen
    ├── test_classify.py
    ├── test_layout.py
    └── test_pipeline.py
```

**Datenfluss:** PDF → `PageData` → `PagePlan` → geordnete Blöcke → `Document` → EPUB + Bericht.

- **`PageData`:** Seitennummer, Seitengröße, Textblöcke, Bildbereiche und optional Strukturhinweise. Ein Block enthält Text, Begrenzungsrechteck, Herkunft (`native` oder `ocr`) und optional Schriftmerkmale oder OCR-Konfidenz.
- **`PagePlan`:** Modus, optional OCR-Regionen und eine menschenlesbare Begründung. Eine unklare Seite erhält einen Prüfhinweis statt einer scheinbar sicheren Einstufung.
- **`Document`:** Kapitel mit typisierten Elementen (Absatz, Überschrift, Liste, Abbildung usw.) und Metadaten. Der EPUB-Writer kennt keine PDF-Seiten oder OCR-Details; das Modell ist auch für eine spätere HTML-Ausgabe verwendbar.
- **Koordinatenvertrag:** Intern durchgehend Seitenkoordinaten verwenden, z. B. Punkte mit Ursprung links oben auf der dargestellten Seite. OCR-Boxen aus Ausschnitten aus Pixeln zurückrechnen und Zuschnitt sowie Drehung berücksichtigen; die Transformation mit einer gedrehten Testseite prüfen.

## 3. Schritt für Schritt abarbeiten

### 1. Testmaterial und Projekt anlegen
- [ ] Kleine, rechtlich nutzbare Test-PDFs vorbereiten: einspaltiger digitaler Text, reiner Scan, Scan mit OCR-Schicht, gemischte Seite und zweispaltige Seite. Später Fälle für defekte Zeichen, Vektortext und gedrehte Seiten ergänzen.
- [ ] Erwartete Textausschnitte und ihre Lesereihenfolge notieren. Außerdem festlegen, bei welchen Seiten oder Bereichen OCR nötig sein soll.
- [ ] PyMuPDF als PDF-Adapter und zunächst EbookLib als EPUB-Writer vorsehen. Tesseract als separate, optionale Systemabhängigkeit mit passenden Sprachdaten dokumentieren, z. B. `deu` und `eng`.

### 2. Einen ersten durchgängigen Converter bauen
- [ ] Mit PyMuPDF Textblöcke samt Koordinaten auslesen, z. B. über `page.get_text("dict")`. Für den ersten Durchlauf nur gut lesbaren, einspaltigen Text unterstützen.
- [ ] Textblöcke auf einfache Absätze abbilden, HTML-Sonderzeichen maskieren und ein EPUB mit Titel, Sprache, einem Kapitel und Navigation schreiben. Metadaten aus der PDF übernehmen, wenn sie plausibel sind; sonst sinnvolle Vorgaben oder CLI-Optionen verwenden.
- [ ] **Fertig, wenn:** Das EPUB lässt sich öffnen, der Text ist durchsuchbar und beim Vergrößern der Schrift fließt er um. Es wurde keine OCR aufgerufen.

### 3. Seiteneinstufung und Diagnose hinzufügen
- [ ] Textqualität, Blockverteilung und Bildbereiche erfassen. Erst einfache Fälle unterscheiden: brauchbarer Text, kein brauchbarer Text, gemischt, leer oder unklar.
- [ ] Einen Diagnosemodus ohne EPUB-Ausgabe bauen, der pro Seite die Einstufung und Begründung meldet. Manuelle Überschreibungen vorsehen, z. B. OCR automatisch, aus oder für ausgewählte Seiten erzwingen.
- [ ] **Fertig, wenn:** Ein Dokument mit digitaler Seite, Scan und Leerseite drei nachvollziehbare Entscheidungen liefert. Eine einzelne digitale Seitenzahl verhindert keine OCR des Scans.

### 4. OCR für ganze Seiten und Regionen ergänzen
- [ ] Zuerst Ganzseiten-OCR umsetzen: testweise mit etwa 300 dpi rendern, Sprache(n) konfigurieren und Text **mit** Wort- oder Zeilenpositionen und Konfidenz auslesen. Drehung oder Schräglage bei Bedarf korrigieren.
- [ ] Danach Ausschnitt-OCR bauen: nur unversorgte Textbereiche erkennen lassen und die Treffer in Seitenkoordinaten zurückführen. Bei Überschneidungen den brauchbaren nativen Text bevorzugen.
- [ ] Fehlende OCR-Installation, fehlende Sprachdaten und unleserliche Passagen explizit melden. Native Seiten müssen auch ohne installierte OCR funktionieren.
- [ ] **Fertig, wenn:** Ein reiner Scan durchsuchbaren Text liefert, ein Scan mit brauchbarer Textschicht nicht neu erkannt wird und der Text eines eingebetteten Scans genau einmal erscheint.

### 5. Lesereihenfolge und Absätze verbessern
- [ ] Spalten zuerst als Bereiche erkennen und dann innerhalb jeder Spalte sortieren, statt alle Blöcke nur nach ihrer Höhe anzuordnen. Seitenbreite Überschriften separat einordnen.
- [ ] Zeilen anhand von Abständen, Einzügen und Schriftmerkmalen zu Absätzen zusammenfassen. Wiederkehrende Kopf- und Fußzeilen erst nach Vergleich mehrerer Seiten entfernen. Trennstriche nur dann auflösen, wenn ein Umbruchwort plausibel ist; echte Bindestriche behalten.
- [ ] Kapitel aus verlässlichen Struktur-Tags oder passenden PDF-Lesezeichen ableiten, sonst Überschriften vorsichtig über Typografie und Abstände erkennen. Lesezeichen liefern mögliche Ziele, aber keine vollständige Absatzstruktur.
- [ ] **Fertig, wenn:** Ein zweispaltiger Test zuerst die linke und dann die rechte Spalte liest, ohne eine seitenbreite Überschrift mitten in den Text zu setzen.

### 6. Bilder und schwierige Inhalte behandeln
- [ ] Relevante Fotos, Grafiken und Bildunterschriften an passenden Positionen einfügen. Bei zusammengesetzten Grafiken kann ein gerenderter Ausschnitt sinnvoller sein als der Export einzelner Bildobjekte.
- [ ] Einfache Tabellen später als HTML-Tabellen ausgeben; komplexe Tabellen oder Formeln zunächst als Ausschnitt erhalten und im Bericht kennzeichnen. Fußnoten erst dann verlinken, wenn der Bezug zuverlässig erkannt wird.
- [ ] Optional einen **separaten** bildbasierten Fixed-Layout-Modus für Faksimiles anbieten. Das bewahrt das Seitenbild, ersetzt aber kein durchsuchbares, umfließendes EPUB.
- [ ] **Fertig, wenn:** Eine Beispielseite mit Abbildung, Unterschrift und schwieriger Tabelle keine Inhalte stillschweigend verliert.

### 7. Ausgabe automatisiert prüfen und absichern
- [ ] EPUBCheck einsetzen und zusätzlich auf mindestens einem EPUB-Reader prüfen: Navigation, Schriftgrößenänderung, Lesereihenfolge, Sonderzeichen, Abbildungen und mögliche Textduplikate.
- [ ] Integrationstests mit und ohne OCR ausführen. Stichproben mit Solltext vergleichen; ein formal gültiges EPUB kann trotzdem inhaltlich falsch sein.
- [ ] Einen JSON-Bericht schreiben: pro Seite Methode, bearbeitete Regionen, Warnungen und gegebenenfalls Grund für Bild-Fallback oder Auslassung. OCR-Ergebnisse bei Bedarf über Dateiidentität, Region und Einstellungen zwischenspeichern.

## 4. Sinnvolle erste Version

Baue zuerst **Schritt 1–4** für einspaltige Dokumente. Verschiebe automatische Tabellenerkennung, vollständige Tag-Auswertung und Fixed Layout, bis der durchgängige Ablauf stabil ist. Die wichtigste Abnahmeprobe ist ein einziges Testdokument mit **digitaler Textseite → Vollscan → digitaler Seite mit eingebettetem Scan**. Im Bericht sollten die Methoden **direkt → OCR → gemischt** stehen; im EPUB sollte jeder Text genau einmal und in der erwarteten Reihenfolge vorkommen.
