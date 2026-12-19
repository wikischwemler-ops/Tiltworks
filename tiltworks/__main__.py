"""Tiltworks starten.

    python -m tiltworks                      Spiele mit Board (findet ein GoBalance-Board von selbst)
    python -m tiltworks --maus               Spiele nur mit Maus/Pfeiltasten
    python -m tiltworks --fenster            im Fenster statt Vollbild
    python -m tiltworks --suchen             Bluetooth-Geräte in Reichweite anzeigen
    python -m tiltworks --mitschnitt ADR     Sensorpakete roh mitschreiben (--sekunden, --start-hex)
    python -m tiltworks --analyse DATEI      Mitschnitt auswerten
"""
from __future__ import annotations

import argparse
import os

from . import config


def main() -> None:
    p = argparse.ArgumentParser(prog="tiltworks", description="Balance-Training mit Bluetooth-Neigungssensor")
    p.add_argument("--maus", action="store_true", help="ohne Sensor, mit Maus/Pfeiltasten")
    p.add_argument("--fenster", action="store_true", help="im Fenster statt Vollbild")
    p.add_argument("--suchen", action="store_true", help="Bluetooth-Geräte suchen")
    p.add_argument("--mitschnitt", metavar="ADRESSE", help="Pakete des Sensors mitschreiben")
    p.add_argument("--sekunden", type=float, default=60, help="Dauer des Mitschnitts")
    p.add_argument("--start-hex", help="Bytes (hex), die nach dem Verbinden an den Sensor gehen")
    p.add_argument("--analyse", metavar="DATEI", help="Mitschnitt auswerten")
    p.add_argument("--selbsttest", action="store_true",
                   help="Bluetooth prüfen und Ergebnis in selbsttest.txt (Einstellungsordner) schreiben")
    a = p.parse_args()

    if a.suchen or a.mitschnitt or a.analyse:
        from . import mitschnitt
        if a.suchen:
            mitschnitt.suchen()
        if a.mitschnitt:
            mitschnitt.mitschnitt(a.mitschnitt, a.sekunden, a.start_hex)
        if a.analyse:
            mitschnitt.analyse(a.analyse)
        return

    if a.selbsttest:
        selbsttest()
        return

    cfg = config.laden()
    if a.fenster:
        cfg["vollbild"] = False
    neigung = None
    if not a.maus:
        from .sensor import Neigung, SensorThread
        neigung = Neigung()
        start = bytes.fromhex(cfg["start_hex"]) if cfg.get("start_hex") else None
        SensorThread(cfg.get("adresse"), config.decoder(cfg), neigung, start, cfg.get("kanal"),
                     os.path.join(config.WURZEL, "verbindung.log")).start()

    from .oberflaeche import App
    app = App(cfg, neigung)
    if cfg.get("update_pruefen", True):
        from . import update
        update.im_hintergrund(lambda gefunden: setattr(app, "update", gefunden))
    app.lauf()


def selbsttest() -> None:
    """Sucht 10 s nach Bluetooth-Geräten; Ergebnis landet in selbsttest.txt (auch ohne Konsole lesbar)."""
    import asyncio
    import platform
    import time
    from . import __version__, sensor
    zeilen = [f"Tiltworks {__version__} – Selbsttest {time.strftime('%Y-%m-%d %H:%M:%S')}",
              f"Windows {platform.version()}, Python {platform.python_version()}"]
    try:
        funde = asyncio.run(sensor.suchen(10.0))
        zeilen.append(f"Bluetooth funktioniert, {len(funde)} Geräte gefunden.")
        boards = [f for f in funde if f[2] == "GoBalance"]
        zeilen.append("GoBalance-Board: " + (", ".join(f"{g.address} ({adv.rssi} dBm)" for g, adv, _ in boards)
                                             if boards else "nicht gefunden – eingeschaltet? Handy-Bluetooth aus?"))
    except Exception as exc:  # noqa: BLE001
        zeilen.append(f"Bluetooth-Fehler: {type(exc).__name__}: {exc}")
    try:
        import pygame
        from .ton import ORDNER, Ton
        pygame.init()
        ton = Ton()
        anzahl = len([n for n in os.listdir(ORDNER) if n.endswith(".wav")]) if os.path.isdir(ORDNER) else 0
        zeilen.append(f"Ton: {'bereit' if ton.aktiv else 'kein Audiogerät oder Klänge fehlen'}, {anzahl} Klangdateien")
        pygame.quit()
    except Exception as exc:  # noqa: BLE001
        zeilen.append(f"Ton-Fehler: {type(exc).__name__}: {exc}")
    from . import fenster3d
    browser = fenster3d.browser_finden()
    zeilen.append(f"3D-Fenster: {browser or 'kein Edge/Chrome gefunden – Standardbrowser wird benutzt'}"
                  f", Seite {'vorhanden' if os.path.isfile(os.path.join(fenster3d.ORDNER, 'index.html')) else 'FEHLT'}")
    pfad = os.path.join(config.WURZEL, "selbsttest.txt")
    with open(pfad, "w", encoding="utf-8") as fh:
        fh.write("\n".join(zeilen) + "\n")
    print("\n".join(zeilen))


if __name__ == "__main__":
    main()
