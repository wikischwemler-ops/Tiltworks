# Anforderungen: Spielerlebnis wie bei der Hersteller-App

Clean Room: Grundlage sind nur die öffentlichen Bildschirmfotos der Hersteller-App im Play Store (angesehen am
2026-12-19). Nichts davon wird übernommen: keine Namen, Figuren, Grafiken, Texte, Level oder Farben. Tiltworks baut
die beobachteten **Spielarten** mit eigener Umsetzung nach.

| Nr. | Beobachtet (Spielart) | Umsetzung in Tiltworks | Status |
|---|---|---|---|
| F-SP-01 | Spielauswahl als Kartenreihe mit Vorschaubild | Kartenraster mit animierten Symbolen (vorhanden) | erfüllt |
| F-SP-02 | Abfahrt in Perspektive: lenken durch Kippen, Tore passieren, Hindernisse, Zeit, Bestwert | **Abfahrt**: Hang bei Abendlicht, Tore, Bäume und Felsen, Tempo durch Vorlehnen | jetzt |
| F-SP-03 | Flug durch einen Tunnel in Perspektive, Hindernissen ausweichen, Punkte | **Tunnelflug**: Leuchttunnel, Wände mit Loch und Querbalken, Ringe einsammeln, Leben | jetzt |
| F-SP-04 | Kipp-Labyrinth | Labyrinth (vorhanden) | erfüllt |
| F-SP-05 | Sammelspiel (Unterwasser) | Sternfänger (vorhanden) | erfüllt |
| F-TR-01 | Geführtes Training: Übung mit Name und Anleitung, Start-Countdown, Zeit je Übung | **Training**: 8 Übungen mit eigener Anleitung, „Start in 3“, Restzeit je Übung | jetzt |
| F-TR-02 | Halte-Übungen und Nachfahr-Übungen (z. B. Acht) | Halten (Mitte, links, rechts, vorn, hinten, Stütz) und Nachfahren (Kreis, liegende Acht, Wippe) | jetzt |
| F-TR-03 | Wert in % nach jeder Übung, Restzeit des ganzen Trainings | % je Übung (Anteil der Zeit im Zielkreis), Fortschrittsleiste, Liste mit Häkchen | jetzt |
| F-TR-04 | Zusammenfassung: Dauer, Anzahl Übungen, Halte- und Nachfahr-Wert, „5 Minuten mehr“ | Ergebnisseite Training mit Gesamtwert, Halten %, Nachfahren %, Balken je Übung, Enter = weitere Runde | jetzt |
| F-PR-01 | Profil mit Name und Bild, Ziele | Spielerprofile und Fortschritt nach Tag/Woche | später |

Offene Fragen
- Wie die Hersteller-App den %-Wert genau berechnet, ist nicht sichtbar (Bedeutung: gering). Annahme: Anteil der Zeit im
  Zielkreis.
- Ob die Übungen auf dem Board stehend, kniend oder im Stütz gemacht werden, zeigen die Bilder nur teilweise. Tiltworks
  schreibt die Haltung in jede Anleitung.
