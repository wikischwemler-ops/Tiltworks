"""Screenshots für die README mit Demo-Eingaben aufnehmen (ohne Board, ohne sichtbares Fenster).

    py tools/screenshots.py      -> docs/images/*.png
"""
from __future__ import annotations

import math
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

from tiltworks import config, oberflaeche  # noqa: E402
from tiltworks import profile as prof  # noqa: E402

ZIEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "images")
NAMEN = ["ruhepunkt", "sternfaenger", "ausweichen", "labyrinth", "zielscheibe", "slalom", "spurfolger"]


def demo_eingabe(app, t: float) -> tuple[float, float]:
    s = app.spiel
    if hasattr(s, "ziel") and not hasattr(s, "kugel"):          # Zielscheibe, Spurfolger: zum Ziel steuern
        zx, zy = s.ziel
        return zx * min(1, t / 2) + 0.03, zy * min(1, t / 2)
    if hasattr(s, "stern"):                                     # Sternfänger: Sterne gezielt einsammeln
        dx, dy = s.stern[0] - s.kugel[0], s.stern[1] - s.kugel[1]
        d = max(0.05, math.hypot(dx, dy))
        return dx / d * 0.7, dy / d * 0.7
    return 0.45 * math.sin(t * 0.9), 0.3 * math.sin(t * 0.6 + 1)


def bild(app, name: str) -> None:
    app.blende = 0.0
    app.blitz = (app.blitz[0], 0.0)
    app.zeichnen()
    pygame.image.save(app.fenster, os.path.join(ZIEL, f"{name}.png"))


def main() -> None:
    os.makedirs(ZIEL, exist_ok=True)
    oberflaeche.speichern = lambda ergebnis: None          # Demo-Läufe nicht in daten/ schreiben
    config.speichern = lambda *a, **k: None
    app = oberflaeche.App({"vollbild": False, "spieldauer_s": 60, "aufbereitung": {}}, None)
    app.fenster = pygame.display.set_mode((1280, 720))
    app.profile = prof.Profile([{"id": "1", "name": "Alex", "symbol": "blitz", "farbe": 0},       # Demo-Spieler
                                {"id": "2", "name": "Mia", "symbol": "herz", "farbe": 2},
                                {"id": "3", "name": "Opa Karl", "symbol": "krone", "farbe": 1}], "1",
                               pfad=os.path.join(tempfile.gettempdir(), "tiltworks-demo-spieler.json"))
    app.ergebnisse = [{"spieler": "1"}] * 23 + [{"spieler": "2"}] * 9 + [{"spieler": "3"}] * 4
    app.bestwerte = {("Sternfänger", "Mittel"): 140, ("Labyrinth", "Mittel"): 75, ("Slalom", "Mittel"): 95}
    app.wahl = 5
    for _ in range(60):
        app.schritt(1 / 60)
    bild(app, "menue")
    app.zustand = "spieler"
    app.spieler_wahl = 1
    for _ in range(60):
        app.schritt(1 / 60)
    bild(app, "spieler")
    app.spieler_bearbeiten(None)
    app.bearbeitung.update(name="Lea", symbol="stern", farbe=3)
    app.zeit = 0.1
    bild(app, "spieler_neu")
    app.spieler_bearbeiten_ende(False)
    app.zustand = "menue"
    for wahl, (name, sekunden) in enumerate(zip(NAMEN, (8, 12, 14, 6, 5, 10, 6))):
        app.wahl = wahl
        app.starten()
        app.countdown = 0
        t = 0.0
        while t < sekunden and not app.spiel.fertig:
            t += 1 / 60
            app.zeit += 1 / 60
            app.wert = demo_eingabe(app, t)
            vorher = getattr(app.spiel, "treffer", 0)
            app.spielpunkte_vorher = app.spiel.punkte
            if app.spiel.schritt(1 / 60, *app.wert):
                app.ereignis(app.spiel, getattr(app.spiel, "treffer", 0) > vorher)
            for pp in app.popups:
                pp[3] += 1 / 60
            app.popups = [pp for pp in app.popups if pp[3] < 1.2]
            app.wackeln = 0
            app.kugel_anzeige = list(getattr(app.spiel, "kugel", app.wert))
            for p in app.funken:
                p[0] += p[2] / 60
                p[1] += p[3] / 60
                p[4] -= 1 / 60
            app.funken = [p for p in app.funken if p[4] > 0]
        bild(app, name)
    app.zustand = "einstellungen"
    app.einst_wahl = 0
    app.wert = (-0.45, 0.2)
    bild(app, "einstellungen")
    app.wahl = 1
    app.starten()
    app.countdown = 0
    for _ in range(60 * 40):                                    # 40 s Sternfänger mit Demo-Steuerung
        app.spiel.schritt(1 / 60, *demo_eingabe(app, 3.0))
    app.bonus = 38
    app.beenden_spiel()
    app.ergebnis_seit = app.zeit - 5
    app.funken.clear()
    bild(app, "ergebnis")
    training(app)
    pygame.quit()
    print("gespeichert in", ZIEL)


def training(app) -> None:
    """Haltungswahl, eine laufende Übung und die Auswertung mit Demo-Eingabe."""
    app.ergebnis = None
    app.training_oeffnen()
    app.haltung_wahl = 1
    for _ in range(60):
        app.schritt(1 / 60)
    bild(app, "training_wahl")
    app.training_starten()
    s = app.spiel

    def lauf(sekunden: float) -> None:
        for _ in range(int(sekunden * 60)):
            app.zeit += 1 / 60
            zx, zy = s.ziel
            app.wert = (zx + 0.09 * math.sin(app.zeit * 1.7), zy + 0.07 * math.sin(app.zeit * 2.3))
            app.training_schritt(s, 1 / 60)
            for p in app.popups:
                p[3] += 1 / 60
            app.popups = [p for p in app.popups if p[3] < 1.2]
            if app.zustand != "spiel":
                return
    lauf(50)
    app.funken.clear()
    bild(app, "training_uebung")
    lauf(400)
    app.ausw_index = 2
    app.ergebnis_seit = app.zeit - 5
    app.funken.clear()
    bild(app, "training_auswertung")


if __name__ == "__main__":
    main()
