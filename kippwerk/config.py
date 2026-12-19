"""Einstellungen aus kippwerk.json mit Vorgaben aus kippwerk.beispiel.json.

Aus dem Quellcode gestartet liegen Einstellungen und daten/ im Repo-Ordner (nicht committet).
Als installiertes Programm (PyInstaller) liegen sie in %APPDATA%\\Kippwerk und bleiben bei Updates erhalten.
"""
from __future__ import annotations

import json
import os
import sys

from .sensor import Decoder

if getattr(sys, "frozen", False):
    PROGRAMM = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    WURZEL = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "Kippwerk")
    os.makedirs(WURZEL, exist_ok=True)
else:
    PROGRAMM = WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATEI = os.path.join(WURZEL, "kippwerk.json")
BEISPIEL = os.path.join(PROGRAMM, "kippwerk.beispiel.json")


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
    """Schreibt Werte in einen Abschnitt von kippwerk.json (andere Einträge bleiben erhalten)."""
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
