"""Einstellungen aus tiltworks.json mit Vorgaben aus tiltworks.beispiel.json.

Aus dem Quellcode gestartet liegen Einstellungen und daten/ im Repo-Ordner (nicht committet).
Als installiertes Programm (PyInstaller) liegen sie in %APPDATA%\\Tiltworks und bleiben bei Updates erhalten.
Bis Version 1.5 hieß das Programm Kippwerk: dessen Einstellungen, Profile und Ergebnisse werden beim ersten
Start einmalig übernommen (kopiert, der alte Ordner bleibt unverändert).
"""
from __future__ import annotations

import json
import os
import shutil
import sys

from .sensor import Decoder

ALTER_NAME = "Kippwerk"


def alte_daten_uebernehmen(alt: str, neu: str) -> bool:
    """Kopiert den Datenordner des alten Kippwerk nach neu, falls neu noch keine Daten hat."""
    if not os.path.isdir(alt) or (os.path.isdir(neu) and os.listdir(neu)):
        return False
    # 3d-fenster ist nur der Browser-Zwischenspeicher der 3D-Spiele, er entsteht neu
    shutil.copytree(alt, neu, dirs_exist_ok=True, ignore=shutil.ignore_patterns("3d-fenster"))
    altdatei = os.path.join(neu, ALTER_NAME.lower() + ".json")
    if os.path.exists(altdatei) and not os.path.exists(os.path.join(neu, "tiltworks.json")):
        os.replace(altdatei, os.path.join(neu, "tiltworks.json"))
    return True


if getattr(sys, "frozen", False):
    PROGRAMM = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    _appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
    WURZEL = os.path.join(_appdata, "Tiltworks")
    try:
        alte_daten_uebernehmen(os.path.join(_appdata, ALTER_NAME), WURZEL)
    except OSError:
        pass
    os.makedirs(WURZEL, exist_ok=True)
else:
    PROGRAMM = WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATEI = os.path.join(WURZEL, "tiltworks.json")
BEISPIEL = os.path.join(PROGRAMM, "tiltworks.beispiel.json")


def laden(pfad: str | None = None) -> dict:
    with open(BEISPIEL, encoding="utf-8") as fh:
        cfg = json.load(fh)
    pfad = pfad or DATEI
    if os.path.exists(pfad):
        with open(pfad, encoding="utf-8") as fh:
            eigen = json.load(fh)
        for k, v in eigen.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    return {k: v for k, v in cfg.items() if not k.startswith("_")}


def speichern(abschnitt: str, werte: dict, pfad: str | None = None) -> None:
    """Schreibt Werte in einen Abschnitt von tiltworks.json (andere Einträge bleiben erhalten)."""
    pfad = pfad or DATEI
    eigen = {}
    if os.path.exists(pfad):
        with open(pfad, encoding="utf-8") as fh:
            eigen = json.load(fh)
    eigen.setdefault(abschnitt, {}).update(werte)
    with open(pfad, "w", encoding="utf-8") as fh:
        json.dump(eigen, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def decoder(cfg: dict) -> Decoder:
    d = {k: v for k, v in cfg.get("decoder", {}).items() if not k.startswith("_")}
    return Decoder(**d)
