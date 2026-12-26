# Tiltworks

Balance-Training am Windows-PC mit dem **GoBalance-Board**: zwölf Spiele (fünf davon in 3D) in drei Stufen, geführtes Training und eigene Profile für mehrere Spieler, im Vollbild am Monitor oder per HDMI am Fernseher. Tiltworks findet das eingeschaltete Board von selbst und verbindet sich über Bluetooth LE – ohne Kopplung in Windows, ohne Einrichtung. Ohne Board lässt sich alles mit Maus oder Pfeiltasten spielen.

![Menü](docs/images/menue.png)

## Installation
1. `Tiltworks-Setup-<Version>.exe` aus den [Releases](https://github.com/wikischwemler-ops/Tiltworks/releases) laden und starten – keine Administratorrechte nötig, Python wird nicht gebraucht.
2. Board einschalten und **Bluetooth am Handy ausschalten** (das Board hält nur eine Verbindung gleichzeitig).
3. Tiltworks starten – oben rechts zeigt die Anzeige „suche Board …“ und dann grün „Board verbunden“.

Der Installer bietet Ordnerwahl, Startmenü-Ordner, Desktop-Symbol und Autostart. Im Startmenü gibt es zusätzlich „Tiltworks (im Fenster)“ und „Tiltworks (ohne Board, mit Maus)“. Einstellungen und Ergebnisse liegen in `%APPDATA%\Tiltworks` und bleiben bei Updates erhalten.

**Früher Kippwerk:** Bis Version 1.5 hieß das Programm Kippwerk. Das Setup von Tiltworks ersetzt eine vorhandene Kippwerk-Installation; beim ersten Start übernimmt Tiltworks Spieler, Ergebnisse und Einstellungen aus `%APPDATA%\Kippwerk` (kopiert, der alte Ordner bleibt unverändert).

**Updates:** Beim Start fragt Tiltworks bei GitHub nach einem neueren Release. Gibt es eins, steht im Menü „Neue Version … verfügbar“; `U` lädt den Installer und startet ihn. (Funktioniert, sobald das Repository öffentlich ist und Releases mit dem Installer als Anhang hat.)

## Spiele
| Spiel | Ziel |
|---|---|
| **Ruhepunkt** | Den Punkt im Zielkreis halten – der Kreis wird mit der Zeit kleiner. Punkte für Zeit im Kreis und längste Serie. |
| **Sternfänger** | Die Kugel durch Kippen bewegen und möglichst viele Sterne einsammeln. |
| **Ausweichen** | Fallenden Brocken ausweichen; sie werden mit der Zeit mehr und schneller. Leben je nach Stufe. |
| **Labyrinth** | Die Kugel durch einen Irrgarten ins grüne Ziel kippen; danach kommt ein größerer. |
| **Zielscheibe** | Der Punkt folgt der Neigung. In der Scheibe halten, bis der Ring voll ist; schnelle Treffer geben Bonus. |
| **Slalom** | Tore mit einer Lücke kommen von oben – die Kugel hindurchsteuern, die Stange kostet ein Leben. |
| **Spurfolger** | Ein Leuchtpunkt zieht ruhige Bahnen; den eigenen Punkt möglichst dicht daran halten. |
| **Schluchtflug** (3D) | Tiefflug durch eine Wüstenschlucht: durch die leuchtenden Steinbögen fliegen, Felsnadeln und Wänden ausweichen. Kippen links/rechts lenkt, vor/zurück ändert die Höhe. |
| **Abfahrt** (3D) | Ein verschneiter Hang im Abendlicht: durch die Tore fahren, Bäumen und Felsen ausweichen. Vor kippen beschleunigt, zurück bremst. |
| **Tunnelflug** (3D) | Ein Leuchttunnel: durch die Löcher in den Wänden und an drehenden Balken vorbei, goldene Ringe sammeln. Leben je nach Stufe. |
| **Wolkenbahn** (3D) | Die Kugel rollt über schwebende Plattformen hoch über den Wolken: Lücken umfahren, Kristalle einsammeln. Vor kippen beschleunigt. |
| **Wellenreiten** (3D) | Auf dem Brett über das Meer bei Sonnenuntergang: Bojen ausweichen, Sterne über den Wellen einsammeln. |

### 3D-Spiele
Die 3D-Spiele laufen in einem eigenen Vollbildfenster mit Licht, Schatten und Leuchteffekten (three.js). Tiltworks öffnet dafür Microsoft Edge oder Google Chrome im App-Modus, ohne Adressleiste; ist keiner davon installiert, öffnet sich der Standardbrowser. Die Verbindung zum Board, Musik, Töne, Zeit und Wertung bleiben in Tiltworks: Das 3D-Fenster bekommt die Neigung über eine Verbindung nur auf diesem PC (127.0.0.1, mit Zufallskennwort) und meldet Punkte und Treffer zurück. Im 3D-Fenster gelten Leertaste (Pause), Esc (Pause, noch einmal: zurück ins Menü) und C (Nullpunkt). Am Ende schließt es sich und Tiltworks zeigt das Ergebnis.

| Schluchtflug | Abfahrt | Tunnelflug |
|---|---|---|
| ![Schluchtflug](docs/images/schluchtflug.png) | ![Abfahrt](docs/images/abfahrt.png) | ![Tunnelflug](docs/images/tunnelflug.png) |
| **Wolkenbahn** | **Wellenreiten** | |
| ![Wolkenbahn](docs/images/wolkenbahn.png) | ![Wellenreiten](docs/images/wellenreiten.png) | |

Jedes Spiel gibt es in den Stufen **Leicht**, **Mittel** und **Schwer** (größere oder kleinere Ziele, mehr oder weniger Tempo und Leben). Bestwerte werden je Spieler, Spiel und Stufe gemerkt. Nach jedem Spiel zeigt die Ergebnisseite Ruhe-Wert (0–100), größten Ausschlag und wohin gekippt wurde (links/rechts, vorne/hinten).

| Slalom | Labyrinth | Spurfolger |
|---|---|---|
| ![Slalom](docs/images/slalom.png) | ![Labyrinth](docs/images/labyrinth.png) | ![Spurfolger](docs/images/spurfolger.png) |
| **Ausweichen** | **Zielscheibe** | **Sternfänger** |
| ![Ausweichen](docs/images/ausweichen.png) | ![Zielscheibe](docs/images/zielscheibe.png) | ![Sternfänger](docs/images/sternfaenger.png) |
| **Ruhepunkt** | **Ergebnis** | **Einstellungen** |
| ![Ruhepunkt](docs/images/ruhepunkt.png) | ![Ergebnis](docs/images/ergebnis.png) | ![Einstellungen](docs/images/einstellungen.png) |

## Spieler
Mehrere Leute können Tiltworks nutzen: Jeder Spieler hat einen Namen, ein Symbol und eine Farbe und bekommt eigene Bestwerte und Runden. Die Pille oben links zeigt, wer gerade spielt; ein Klick darauf oder `S` öffnet „Wer spielt?“. Sind mehrere Spieler angelegt, fragt Tiltworks beim Start zuerst, wer spielt. Ergebnisse aus der Zeit vor den Profilen gehören dem ersten Spieler.

| Wer spielt? | Neuer Spieler |
|---|---|
| ![Wer spielt?](docs/images/spieler.png) | ![Neuer Spieler](docs/images/spieler_neu.png) |

Auf „Wer spielt?“ wählt `Enter` den Spieler, `B` bearbeitet ihn, `Entf` (zweimal) löscht ihn; die Karte „Neuer Spieler“ legt einen an (bis zu acht). Im Editor wird der Name getippt, `←` `→` wählt das Symbol, `↑` `↓` die Farbe.

## Training
Mit `P` oder dem Knopf **Training** unten rechts im Menü geht es zum geführten Training. Es gibt vier Haltungen mit je sechs eigenen Übungen:

| Haltung | Worum es geht |
|---|---|
| **Gleichgewicht** | Stehend auf dem Board: ruhig stehen, Gewicht wechseln, Ballen/Fersen, Hüftkreis, liegende Acht, Kniebeuge |
| **Stütz** | Unterarme oder Hände auf dem Board: Unterarmstütz, Knie zum Ellbogen, Wippe, Kreis, hoher Stütz, vor und zurück |
| **Boot** | Sitzend, Beine angehoben: Boot halten, Rudern, Wippe, Kreis, Acht, Boot tief |
| **Brücke** | Rücken auf dem Boden, Füße auf dem Board: Brücke halten, Bein im Wechsel, Wippe, Fersen/Ballen, Kreis, hohe Brücke |

Jede Übung beginnt mit Name, Anleitung, Haltungsfigur und „Start in 3“. Danach wird je nach Art ein Punkt gehalten (**Halten**), im Takt zwischen zwei Seiten gewechselt (**Wechsel**) oder einem Leuchtpunkt auf einer Bahn gefolgt (**Nachfahren**: Kreis, Acht, Wippe). Gewertet wird der Anteil der Zeit im Zielkreis in Prozent; beim Wechsel zählt die kurze Umstiegszeit nicht. Rechts steht die Übungsliste mit Häkchen und Werten, unten die Restzeit des ganzen Trainings. `Leertaste` pausiert.

Die Auswertung zeigt je Übung (mit `←` `→` blättern) die Haltungsfigur, den Wert, die gefahrene Spur im Kreis mit den Anteilen je Viertel und den Verlauf links/rechts und vor/zurück über die Zeit. Rechts stehen Trainingsdauer, Anzahl der Übungen nach Art und der Gesamtwert mit Stabilität (Halten und Wechsel) und Genauigkeit (Nachfahren). `Enter` startet **noch eine Runde** derselben Haltung in neuer Reihenfolge. Die Stufe bestimmt Dauer je Übung (20, 30 oder 40 s) und Größe des Zielkreises.

| Haltung wählen | Übung | Auswertung |
|---|---|---|
| ![Haltung wählen](docs/images/training_wahl.png) | ![Übung](docs/images/training_uebung.png) | ![Auswertung](docs/images/training_auswertung.png) |

### Spannung, Musik und Töne
- **Kombos:** Erfolge kurz hintereinander (innerhalb von 3 s) bauen eine Kombo auf und geben Bonuspunkte. Ein Treffer setzt sie zurück, das Bild wackelt.
- **Serien:** Bei Ruhepunkt und Spurfolger gibt es alle 5 s ununterbrochener Serie einen Bonus.
- **Musik:** Im Menü läuft ruhige Musik. Im Spiel kommen zwei Schichten im gleichen Takt dazu: ein ruhiger Grund und eine treibende Schicht mit Beat, die mit Spielfortschritt und Kombo lauter wird.
- **Töne** für Countdown, Start, Erfolg, Kombo, Treffer, Spielende und Bestwert.
- Alle Klänge sind eigene, per Programm erzeugte Klänge (`tools/klaenge_erzeugen.py`), ohne fremde Aufnahmen.

### Einstellungen
Mit `E` oder dem Knopf unten links öffnet sich die Einstellungsseite. Dort lassen sich links/rechts und vor/zurück umdrehen, die Achsen tauschen, Empfindlichkeit und Spieldauer einstellen, Musik und Töne schalten und der Nullpunkt setzen. Rechts zeigt eine Live-Anzeige, wohin der Punkt beim Kippen wandert; so sieht man sofort, ob eine Richtung umgedreht werden muss. Alles wird gespeichert.

## Bedienung
| Taste | Wirkung |
|---|---|
| `←` `→` oder `1`–`0` | Spiel wählen (auch per Maus; 11 und 12 mit Pfeilen oder Maus) |
| `↑` `↓` | Stufe wählen |
| `Enter` / Klick | Spiel starten – die aktuelle Haltung auf dem Board wird zum Nullpunkt |
| `C` | Nullpunkt neu setzen |
| `X` / `Y` | links/rechts bzw. vor/zurück umdrehen (wird gespeichert) |
| `T` | Achsen tauschen (wird gespeichert) |
| `S` | Spieler wechseln, anlegen, bearbeiten |
| `P` | Training (Haltung wählen, geführte Übungen) |
| `Leertaste` | im Spiel oder Training: Pause |
| `E` | Einstellungen (Achsen, Empfindlichkeit, Spieldauer, Musik, Töne) |
| `N` / `L` | Musik / Töne an oder aus (wird gespeichert) |
| `M` | zwischen Board und Maus/Pfeiltasten umschalten |
| `U` | angebotenes Update installieren |
| `F11` | Vollbild umschalten; das Fenster liegt danach immer ganz auf dem Bildschirm (13 bis 27 Zoll) |
| `Esc` | im Spiel oder Training: Pause, noch einmal: Spiel verlassen; sonst zurück. Esc allein beendet Tiltworks nie |
| `Strg`+`Esc` oder `Strg`+`Q` | Tiltworks beenden (bei `Strg`+`Esc` kann zusätzlich das Windows-Startmenü aufgehen) |

## Wenn das Board nicht verbindet
- Board ein- und ausschalten oder kurz daraufstellen, damit es aufwacht; Handy-Bluetooth aus.
- Den PC möglichst nah ans Board stellen – der Funk des Boards ist schwach. Abbrüche verbindet Tiltworks von selbst neu.
- `Tiltworks.exe --selbsttest` schreibt nach `%APPDATA%\Tiltworks\selbsttest.txt`, ob Bluetooth funktioniert und das Board zu sehen ist. Verbindungsereignisse stehen in `%APPDATA%\Tiltworks\verbindung.log`.

## Entwicklung
```
py -m pip install -r requirements.txt
py -m tiltworks                   (Vollbild, mit Board)
py -m tiltworks --maus --fenster  (ohne Board, im Fenster)
py -m pytest -q                  (Tests)
py tools/screenshots.py          (Screenshots für die README mit Demo-Eingaben)
powershell -ExecutionPolicy Bypass -File tools\build_installer.ps1   (EXE + Installer, braucht PyInstaller, Pillow, Inno Setup 6)
```
Aus dem Quellcode gestartet liegen `tiltworks.json` und `daten/` im Repo-Ordner (nicht committet). Die Version steht in `tiltworks/__init__.py`; ein Release bekommt den Tag `v<Version>` und den Installer als Anhang.

### Das GoBalance-Board
Bluetooth-Name `GoBalance …`, eigener Messkanal `856b152b-734a-5546-bf2b-ed4898184e12` (sendet ohne Startbefehl). Etwa 10 Pakete pro Sekunde, 20 Bytes `41 … 42`, drei Beschleunigungswerte als vorzeichenbehaftete Bytes (jeder dreifach); waagerecht ist x ≈ 0, y ≈ 0, z ≈ 30. Die Vorgaben in `tiltworks.beispiel.json` passen dazu; Ausschlag und Glättung lassen sich in `tiltworks.json` (`decoder.skala`, `aufbereitung.empfindlichkeit`, `aufbereitung.zeitkonstante`) anpassen.

### Andere Sensoren
Sensoren mit einem UART-Dienst (`6e400001-…`) lassen sich einrichten: `--suchen` (Adresse), `--mitschnitt <ADRESSE>` (60 s kippen), `--analyse daten/mitschnitt-….csv` (Byte-Positionen), dann `adresse`, ggf. `start_hex` und `decoder` in `tiltworks.json` eintragen.

## Dateien
| Datei | Zweck |
|---|---|
| `tiltworks/sensor.py` | Bluetooth LE: Board suchen und verbinden, Decoder, Hintergrund-Thread mit Wiederverbinden und Protokoll |
| `tiltworks/logik.py` | Nullpunkt, Glättung, Statistik, die Spiele und ihre Stufen (ohne Grafik, getestet) |
| `tiltworks/oberflaeche.py` | Oberfläche mit pygame: Menü, Spiele, Ergebnis, Animationen |
| `tiltworks/fensterlage.py` | Größe und Lage des Fensters ohne Vollbild, auch nach einem Bildschirmwechsel (getestet) |
| `tiltworks/ton.py`, `tiltworks/klaenge/` | Musik in Schichten und Töne (pygame.mixer), läuft auch ohne Audiogerät still weiter |
| `tiltworks/fenster3d.py`, `tiltworks/web3d/` | 3D-Spiele: Webserver nur auf 127.0.0.1, Browserfenster im App-Modus, Seite mit three.js |
| `tiltworks/profile.py` | Spielerprofile (Name, Symbol, Farbe) und Bestwerte je Spieler, gespeichert in `daten/spieler.json` |
| `tiltworks/update.py` | Update-Prüfung über GitHub-Releases |
| `tiltworks/mitschnitt.py` | Geräte suchen, Pakete mitschreiben, Paketformat auswerten |
| `tiltworks.spec`, `packaging/` | EXE-Bauplan, Installer (`tiltworks.iss`), Symbol und Assistenten-Grafiken (`make_graphics.py`) |
| `tools/` | Installer bauen, Screenshots (`screenshots.py`, 3D: `screenshot_3d.py`), Klänge erzeugen (`klaenge_erzeugen.py`, braucht numpy), Git-Hooks einrichten |
| `tests/` | `py -m pytest -q` |

## Branch-Namen
Neue Branches nur zweistufig als `xxx/yyy`, klein geschrieben: `xxx` = Präfix (`feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `ci` oder der eigene Windows-Benutzername), `yyy` = funktionaler Name, z. B. `feat/sensor-anbindung`. Flache Namen (`feat-sensor`) und tiefere (`feat/a/b`) werden beim Push abgelehnt.
- **Regeln:** `.githooks/branch-rules.json`
- **Einrichten:** einmal je Klon `tools\git_hooks_einrichten.bat` ausführen (oder `git config core.hooksPath .githooks`).
- Einzelnen Namen prüfen: `py .githooks/branch_check.py --name feat/sensor-anbindung`

## Lizenz
MIT – siehe [LICENSE](LICENSE).

Enthält [three.js](https://threejs.org) 0.170 (MIT-Lizenz, © three.js authors), siehe `tiltworks/web3d/lib/LICENSE.txt`.
