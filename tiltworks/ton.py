"""Musik und Töne. Alle Klänge sind eigene, mit tools/klaenge_erzeugen.py erzeugte WAV-Dateien.

Drei Musikschleifen laufen ständig mit und werden nur über die Lautstärke weich überblendet:
Menü, Spiel-Grundschicht und Spiel-Antrieb (Beat, Arpeggio). Die beiden Spielschichten sind gleich lang
und starten gemeinsam, bleiben also im Takt; die Antriebsschicht wird mit der Spannung lauter.
Ohne Audiogerät bleibt alles still, das Spiel läuft trotzdem.
"""
from __future__ import annotations

import math
import os

import pygame

ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "klaenge")
TOENE = ("klick", "countdown", "los", "erfolg", "kombo", "fehler", "bestwert", "ende")


class Ton:
    def __init__(self, musik: bool = True, effekte: bool = True, lautstaerke: float = 0.8):
        self.musik_an, self.effekte_an, self.lautstaerke = musik, effekte, lautstaerke
        self.aktiv = False
        self.toene: dict[str, pygame.mixer.Sound] = {}
        self.kanaele: dict[str, pygame.mixer.Channel] = {}
        self.ist = {"menue": 0.0, "basis": 0.0, "antrieb": 0.0}
        self.soll = dict(self.ist)
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, 512)
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(3)
            for name in TOENE:
                self.toene[name] = pygame.mixer.Sound(os.path.join(ORDNER, f"{name}.wav"))
            self.musik = {n: pygame.mixer.Sound(os.path.join(ORDNER, f"{d}.wav"))
                          for n, d in (("menue", "menue"), ("basis", "spiel_basis"), ("antrieb", "spiel_antrieb"))}
            for i, name in enumerate(("menue", "basis", "antrieb")):
                kanal = pygame.mixer.Channel(i)
                kanal.set_volume(0.0)
                kanal.play(self.musik[name], loops=-1)
                self.kanaele[name] = kanal
            self.aktiv = True
        except (pygame.error, FileNotFoundError, OSError):
            self.aktiv = False

    def spiel_neu(self) -> None:
        """Spielschichten gemeinsam vom ersten Takt an starten (beim Spielbeginn)."""
        if not self.aktiv:
            return
        for name in ("basis", "antrieb"):
            self.kanaele[name].play(self.musik[name], loops=-1)
            self.kanaele[name].set_volume(self.ist[name] * self.lautstaerke)

    def stimmung(self, zustand: str, spannung: float = 0.0) -> None:
        """Ziel-Lautstärken je Seite; spannung 0..1 steuert die Antriebsschicht im Spiel."""
        an = 1.0 if self.musik_an else 0.0
        if zustand == "spiel":
            self.soll = {"menue": 0.0, "basis": 0.55 * an, "antrieb": (0.1 + 0.6 * max(0.0, min(1.0, spannung))) * an}
        else:
            self.soll = {"menue": 0.5 * an, "basis": 0.0, "antrieb": 0.0}

    def schritt(self, dt: float) -> None:
        if not self.aktiv:
            return
        for name, kanal in self.kanaele.items():
            neu = self.soll[name] + (self.ist[name] - self.soll[name]) * math.exp(-dt * 2.5)
            if abs(neu - self.ist[name]) > 1e-4:
                self.ist[name] = neu
                kanal.set_volume(neu * self.lautstaerke)

    def spielen(self, name: str, laut: float = 1.0) -> None:
        if self.aktiv and self.effekte_an and name in self.toene:
            kanal = self.toene[name].play()
            if kanal:
                kanal.set_volume(laut * self.lautstaerke)
