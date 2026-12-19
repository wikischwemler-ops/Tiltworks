"""Spielerprofile: Name, Symbol und Farbe je Spieler, dazu Bestwerte und Runden je Spieler.

Gespeichert in daten/spieler.json (neben ergebnisse.json). Jedes Ergebnis trägt die Kennung des Spielers.
Ergebnisse aus der Zeit vor den Profilen (ohne Kennung) zählen für den ersten Spieler.
"""
from __future__ import annotations

import json
import os

from .config import WURZEL

SYMBOLE = ("stern", "herz", "blitz", "krone", "blatt", "welle", "mond", "diamant")
FARBEN = ((0, 200, 210), (255, 214, 90), (240, 110, 190), (72, 214, 130),
          (128, 116, 255), (255, 138, 90), (150, 196, 255), (236, 104, 88))
MAX_NAME = 14
MAX_SPIELER = 8


def datei() -> str:
    return os.path.join(WURZEL, "daten", "spieler.json")


class Profile:
    def __init__(self, spieler: list[dict] | None = None, aktiv: str | None = None, pfad: str | None = None):
        self.pfad = pfad
        self.spieler: list[dict] = [dict(s) for s in (spieler or [])]
        if not self.spieler:
            self.spieler = [{"id": "1", "name": "Spieler 1", "symbol": SYMBOLE[0], "farbe": 0}]
        for s in self.spieler:
            s["name"] = name_bereinigen(s.get("name", "")) or "Spieler"
            if s.get("symbol") not in SYMBOLE:
                s["symbol"] = SYMBOLE[0]
            s["farbe"] = int(s.get("farbe", 0)) % len(FARBEN)
        ids = [s["id"] for s in self.spieler]
        self.aktiv = aktiv if aktiv in ids else ids[0]

    # ---- Laden und Speichern ------------------------------------------------------------
    @classmethod
    def laden(cls, pfad: str | None = None) -> "Profile":
        pfad = pfad or datei()
        try:
            with open(pfad, encoding="utf-8") as fh:
                d = json.load(fh)
            return cls(d.get("spieler"), d.get("aktiv"), pfad)
        except (OSError, ValueError, AttributeError, TypeError):
            return cls(pfad=pfad)

    def speichern(self) -> None:
        pfad = self.pfad or datei()
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        with open(pfad, "w", encoding="utf-8") as fh:
            json.dump({"aktiv": self.aktiv, "spieler": self.spieler}, fh, ensure_ascii=False, indent=1)

    # ---- Abfragen -----------------------------------------------------------------------
    @property
    def erster(self) -> str:
        return self.spieler[0]["id"]

    def finden(self, sid: str) -> dict | None:
        return next((s for s in self.spieler if s["id"] == sid), None)

    @property
    def aktueller(self) -> dict:
        return self.finden(self.aktiv) or self.spieler[0]

    # ---- Ändern -------------------------------------------------------------------------
    def neu(self, name: str, symbol: str, farbe: int) -> dict | None:
        if len(self.spieler) >= MAX_SPIELER:
            return None
        nummer = max((int(s["id"]) for s in self.spieler if str(s["id"]).isdigit()), default=0) + 1
        s = {"id": str(nummer), "name": name_bereinigen(name) or f"Spieler {nummer}",
             "symbol": symbol if symbol in SYMBOLE else SYMBOLE[0], "farbe": int(farbe) % len(FARBEN)}
        self.spieler.append(s)
        return s

    def aendern(self, sid: str, name: str, symbol: str, farbe: int) -> None:
        s = self.finden(sid)
        if s is not None:
            s["name"] = name_bereinigen(name) or s["name"]
            s["symbol"] = symbol if symbol in SYMBOLE else s["symbol"]
            s["farbe"] = int(farbe) % len(FARBEN)

    def loeschen(self, sid: str) -> bool:
        """Entfernt einen Spieler (nicht den letzten). Seine Ergebnisse bleiben in ergebnisse.json stehen."""
        if len(self.spieler) <= 1 or self.finden(sid) is None:
            return False
        erster_vorher = self.erster
        self.spieler = [s for s in self.spieler if s["id"] != sid]
        if sid == erster_vorher:
            # Alte Ergebnisse ohne Kennung gehörten dem ersten Spieler: nicht an den nächsten weiterreichen
            self.spieler[0].setdefault("seit_loeschen", True)
        if self.aktiv == sid:
            self.aktiv = self.spieler[0]["id"]
        return True


def name_bereinigen(name: str) -> str:
    name = "".join(c for c in str(name) if c.isprintable()).strip()
    return " ".join(name.split())[:MAX_NAME]


def bestwerte(ergebnisse: list[dict], profile: Profile, sid: str) -> dict:
    """Bestwert je (Spiel, Stufe) für einen Spieler. Ältere Einträge ohne Stufe zählen als „Mittel“."""
    from .logik import STUFEN
    best: dict = {}
    for e in ergebnisse:
        if not isinstance(e, dict) or not gehoert(e, profile, sid):
            continue
        schluessel = (e.get("spiel"), e.get("stufe", STUFEN[1]))
        if schluessel[0] and e.get("punkte", 0) > best.get(schluessel, 0):
            best[schluessel] = e.get("punkte", 0)
    return best


def runden(ergebnisse: list[dict], profile: Profile, sid: str) -> int:
    return sum(1 for e in ergebnisse if isinstance(e, dict) and gehoert(e, profile, sid))


def gehoert(e: dict, profile: Profile, sid: str) -> bool:
    """Ob ein Ergebnis zu diesem Spieler zählt (alte Ergebnisse ohne Kennung: erster Spieler)."""
    if "spieler" in e:
        return str(e["spieler"]) == sid
    erster = profile.spieler[0]
    return sid == erster["id"] and not erster.get("seit_loeschen")
