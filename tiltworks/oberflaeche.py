"""Vollbild-Oberfläche mit pygame: Menü mit Spielkarten und Stufenwahl, sieben Spiele, Ergebnisseite.

Tasten: 1–0 / ← → Spiel wählen · ↑ ↓ Stufe · Enter starten · S Spieler · E Einstellungen · C Nullpunkt · M Maus/Board
        X/Y Richtung umdrehen · T Achsen tauschen · N Musik · L Töne · U Update · F11 Vollbild · Esc Pause/zurück ·
        Strg+Esc oder Strg+Q beenden.
Ohne Board steuern Maus oder Pfeiltasten. Gezeichnet wird mit 60 Bildern pro Sekunde; Schriften, Hintergründe
und Leuchteffekte werden einmal erzeugt und danach nur noch kopiert.
"""
from __future__ import annotations

import json
import math
import os
import random
import time

import pygame

from . import config, fenster3d, logik
from . import profile as prof
from .config import WURZEL
from .fensterlage import ENTWURF, Fensterlage
from .sensor import Neigung
from .ton import Ton

# ---- Farben ------------------------------------------------------------------------------
GRUND_OBEN = (16, 24, 40)
GRUND_UNTEN = (7, 11, 19)
KARTE = (22, 32, 51)
KARTE_HELL = (32, 46, 72)
LINIE = (44, 62, 92)
TEXT = (232, 238, 247)
GEDAEMPFT = (128, 144, 170)
AKZENT = (0, 200, 210)
VIOLETT = (128, 116, 255)
GUT = (72, 214, 130)
WARN = (250, 176, 64)
FEHLER = (240, 96, 96)
STERN = (255, 214, 90)
BROCKEN = (236, 104, 88)
WAND = (52, 76, 116)
ROSA = (240, 110, 190)
SAND = (255, 176, 92)
SCHNEE = (150, 196, 255)
NEON = (255, 92, 200)
WIESE = (72, 214, 130)
KORALLE = (255, 138, 90)

SPIELE = [("Ruhepunkt", "Punkt im kleiner werdenden Kreis", logik.Ruhepunkt, AKZENT),
          ("Sternfänger", "Kugel kippen, Sterne einsammeln", logik.Sternfaenger, STERN),
          ("Ausweichen", "Fallenden Brocken ausweichen", logik.Ausweichen, BROCKEN),
          ("Labyrinth", "Kugel durch den Irrgarten", logik.Labyrinth, GUT),
          ("Zielscheibe", "Halten, bis der Ring voll ist", logik.Zielscheibe, VIOLETT),
          ("Slalom", "Durch die Lücken der Tore steuern", logik.Slalom, WARN),
          ("Spurfolger", "Dem Leuchtpunkt dicht folgen", logik.Spurfolger, ROSA),
          ("Schluchtflug", "3D: durch die Felsbögen fliegen", logik.Schluchtflug, SAND),
          ("Abfahrt", "3D: durch die Tore am Hang", logik.Abfahrt, SCHNEE),
          ("Tunnelflug", "3D: durch den Leuchttunnel", logik.Tunnelflug, NEON),
          ("Wolkenbahn", "3D: über Plattformen rollen", logik.Wolkenbahn, WIESE),
          ("Wellenreiten", "3D: auf dem Brett übers Meer", logik.Wellenreiten, KORALLE)]
STUFEN_FARBEN = (GUT, WARN, FEHLER)


def mischen(a, b, t: float):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def annaehern(ist: float, soll: float, dt: float, tempo: float = 12.0) -> float:
    """Weiche, bildratenunabhängige Annäherung für Animationen."""
    return soll + (ist - soll) * math.exp(-tempo * dt)


class App:
    def __init__(self, cfg: dict, neigung: Neigung | None):
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        pygame.display.set_caption("Tiltworks")
        for symbol in (os.path.join(config.PROGRAMM, "tiltworks.png"),
                       os.path.join(config.PROGRAMM, "packaging", "tiltworks.png")):
            if os.path.exists(symbol):
                pygame.display.set_icon(pygame.image.load(symbol))
                break
        self.vollbild = bool(cfg.get("vollbild", True))
        self.lage = Fensterlage()
        self.fenster = self._fenster()
        self.uhr = pygame.time.Clock()
        self.cfg = cfg
        self.neigung = neigung
        self.maus = neigung is None
        self.auf = logik.Aufbereitung(**cfg.get("aufbereitung", {}))
        spiel_cfg = cfg.get("spiel") if isinstance(cfg.get("spiel"), dict) else {}
        ton_cfg = cfg.get("ton") if isinstance(cfg.get("ton"), dict) else {}
        self.dauer = float(spiel_cfg.get("dauer", cfg.get("spieldauer_s", 60)))
        self.wahl = 0
        self.stufe = int(spiel_cfg.get("stufe", 1))
        self.ton = Ton(bool(ton_cfg.get("musik", True)), bool(ton_cfg.get("effekte", True)))
        self.spielpunkte_vorher = 0
        self.kombo = 0                    # Erfolge kurz hintereinander
        self.kombo_zeit = -9.0
        self.bonus = 0                    # Kombo- und Serienbonus zusätzlich zu den Spielpunkten
        self.popups: list = []            # [Text, x, y (Feld), Alter, Farbe, Größe]
        self.wackeln = 0.0                # Bildschirmwackeln nach einem Treffer
        self.wackel_xy = (0, 0)
        self.blitz = ((232, 238, 247), 0.0)          # kurzer Farbschleier
        self.serie_stufe = 0
        self.letzte_zahl = 0
        self.letzte_wahl = 0
        self.einst_wahl = 0
        self.haltung_wahl = 0             # Training: gewählte Haltung
        self.haltung_hervor = [0.0] * len(logik.HALTUNGEN)
        self.training_runde = 0
        self.auswertung: logik.Training | None = None
        self.ausw_index = 0
        self.pausiert = False
        self.bruecke = None               # 3D-Fenster (fenster3d.Bruecke) während eines 3D-Spiels
        self.bruecke_art = ""
        self.bruecke_seit = 0.0
        self.zustand = "menue"
        self.spiel = None
        self.ergebnis: dict | None = None
        self.neuer_bestwert = False
        self.countdown = 0.0
        self.roh = (0.0, 0.0)
        self.wert = (0.0, 0.0)
        self.zeit = 0.0
        self.blende = 0.0                 # 1 = dunkel, blendet nach 0 aus (Übergang zwischen Seiten)
        self.hinweis = ("", 0.0)          # kurze Meldung unten, mit Ablaufzeit
        self.hervor = [0.0] * len(SPIELE)
        self.stufe_anzeige = float(self.stufe)
        self.kugel_anzeige = [0.0, 0.0]   # gezeichnete Kugelposition (weich nachgeführt)
        self.punkte_puls = 0.0
        self.letzte_punkte = 0
        self.funken: list = []            # Partikel: [x, y, vx, vy, leben, farbe, größe]
        self.zufall = random.Random()
        self.profile = prof.Profile.laden()
        self.ergebnisse = ergebnisse_laden()
        self.bestwerte = prof.bestwerte(self.ergebnisse, self.profile, self.profile.aktiv)
        self.spieler_wahl = next(i for i, sp in enumerate(self.profile.spieler) if sp["id"] == self.profile.aktiv)
        self.spieler_hervor = [0.0] * (prof.MAX_SPIELER + 1)
        self.loeschen_frage = ("", 0.0)  # (Spieler-Kennung, bis wann) – zweites Entf löscht
        self.bearbeitung: dict | None = None   # Spieler im Editor: id (None = neu), name, symbol, farbe
        if len(self.profile.spieler) > 1:
            self.zustand = "spieler"      # mehrere Spieler: zuerst fragen, wer spielt
        self.update = None                # (Version, Download-Adresse), wenn ein Update bereitsteht
        self._fonts: dict = {}
        self._texte: dict = {}
        self._cache: dict = {}

    # ---- Fenster und Zeichenhilfen ----------------------------------------------------------
    def _fenster(self):
        if self.vollbild:
            return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        pygame.display.set_mode(ENTWURF, pygame.RESIZABLE)
        self.lage.oeffnen()
        pygame.event.pump()          # pygame übernimmt dabei die neue Größe
        return pygame.display.get_surface()

    def schrift(self, anteil: float, fett: bool = False) -> pygame.font.Font:
        groesse = max(12, int(self.fenster.get_height() * anteil))
        schluessel = (groesse, fett)
        if schluessel not in self._fonts:
            self._fonts[schluessel] = pygame.font.SysFont("segoeuisemibold" if fett else "segoeui", groesse)
        return self._fonts[schluessel]

    def textbild(self, s: str, anteil: float, farbe, fett: bool = False) -> pygame.Surface:
        schluessel = (s, anteil, tuple(farbe), fett, self.fenster.get_height())
        bild = self._texte.get(schluessel)
        if bild is None:
            if len(self._texte) > 800:
                self._texte.clear()
            bild = self._texte[schluessel] = self.schrift(anteil, fett).render(s, True, farbe)
        return bild

    def text(self, s: str, anteil: float, farbe, pos, fett: bool = False, anker: str = "center",
             alpha: int = 255) -> pygame.Rect:
        bild = self.textbild(s, anteil, farbe, fett)
        rect = bild.get_rect(**{anker: (int(pos[0]), int(pos[1]))})
        if alpha < 255:
            bild = bild.copy()
            bild.set_alpha(alpha)
        self.fenster.blit(bild, rect)
        return rect

    def zwischengespeichert(self, name: str, erzeugen):
        schluessel = (name, self.fenster.get_size())
        if schluessel not in self._cache:
            self._cache[schluessel] = erzeugen()
        return self._cache[schluessel]

    def hintergrund(self) -> pygame.Surface:
        def erzeugen():
            b, h = self.fenster.get_size()
            fl = pygame.Surface((b, h))
            for y in range(h):
                pygame.draw.line(fl, mischen(GRUND_OBEN, GRUND_UNTEN, y / max(1, h - 1)), (0, y), (b, y))
            for mitte, farbe, staerke, g in (((0.85, 0.05), AKZENT, 30, 0.9), ((0.08, 0.98), VIOLETT, 24, 0.8)):
                licht = leuchten(int(min(b, h) * g), farbe, staerke)
                fl.blit(licht, licht.get_rect(center=(int(b * mitte[0]), int(h * mitte[1]))),
                        special_flags=pygame.BLEND_ADD)
            return fl.convert()
        return self.zwischengespeichert("hintergrund", erzeugen)

    def leuchtbild(self, radius: int, farbe, staerke: int = 90) -> pygame.Surface:
        schluessel = ("leuchten", max(2, radius), tuple(farbe), staerke)
        if schluessel not in self._cache:
            self._cache[schluessel] = leuchten(max(2, radius), farbe, staerke)
        return self._cache[schluessel]

    def licht(self, pos, radius: int, farbe, staerke: int = 70) -> None:
        bild = self.leuchtbild(radius, farbe, staerke)
        self.fenster.blit(bild, bild.get_rect(center=(int(pos[0]), int(pos[1]))), special_flags=pygame.BLEND_ADD)

    def kugel(self, pos, radius: int, farbe) -> None:
        """Kugel mit Leuchten, Schattenkante und Glanzpunkt."""
        f = self.fenster
        pos = (int(pos[0]), int(pos[1]))
        self.licht(pos, radius * 3, farbe, 60)
        pygame.draw.aacircle(f, mischen(farbe, (0, 0, 0), 0.35), pos, radius)
        pygame.draw.aacircle(f, farbe, (pos[0] - radius // 12, pos[1] - radius // 12), max(2, int(radius * 0.88)))
        pygame.draw.aacircle(f, mischen(farbe, (255, 255, 255), 0.7),
                             (pos[0] - radius // 3, pos[1] - radius // 3), max(2, radius // 4))

    def karte(self, rect: pygame.Rect, farbe=KARTE, rand=LINIE, radius: int = 18, breite: int = 1) -> None:
        pygame.draw.rect(self.fenster, farbe, rect, border_radius=radius)
        if breite:
            pygame.draw.rect(self.fenster, rand, rect, breite, border_radius=radius)

    def melden(self, s: str, sekunden: float = 2.5) -> None:
        self.hinweis = (s, self.zeit + sekunden)

    def funken_spruehen(self, pos, farbe, anzahl: int = 22, kraft: float = 1.0) -> None:
        for _ in range(anzahl):
            w = self.zufall.uniform(0, 2 * math.pi)
            v = self.zufall.uniform(0.25, 0.9) * kraft
            self.funken.append([pos[0], pos[1], math.cos(w) * v, math.sin(w) * v, self.zufall.uniform(0.4, 0.9),
                                farbe, self.zufall.uniform(0.006, 0.014)])

    # ---- Eingabe -------------------------------------------------------------------------
    def rohneigung(self) -> tuple[float, float]:
        if not self.maus and self.neigung is not None:
            with self.neigung.lock:
                return self.neigung.x, self.neigung.y
        b, h = self.fenster.get_size()
        mx, my = pygame.mouse.get_pos()
        _, cy, r = self.feld()
        x = (mx - b / 2) / r
        y = (my - cy) / r
        t = pygame.key.get_pressed()
        if t[pygame.K_LEFT] or t[pygame.K_RIGHT] or t[pygame.K_UP] or t[pygame.K_DOWN]:
            x = (t[pygame.K_RIGHT] - t[pygame.K_LEFT]) * 0.6
            y = (t[pygame.K_DOWN] - t[pygame.K_UP]) * 0.6
        return max(-1.0, min(1.0, x)), max(-1.0, min(1.0, y))

    def board_verbunden(self) -> bool:
        return bool(not self.maus and self.neigung is not None and self.neigung.verbunden)

    # ---- Ablauf -------------------------------------------------------------------------
    def training_starten(self, runde: int = 0) -> None:
        haltung = list(logik.HALTUNGEN)[self.haltung_wahl]
        self.training_runde = runde
        self.starten(logik.spiel_erzeugen(logik.Training, self.stufe, haltung=haltung, runde=runde))
        self.countdown = 0.0              # das Training hat eine eigene Vorbereitung je Übung

    def starten(self, spiel=None) -> None:
        self.spiel = spiel or logik.spiel_erzeugen(SPIELE[self.wahl][2], self.stufe, self.dauer)
        self.pausiert = False
        if not self.maus:
            self.auf.kalibrieren(*self.roh)   # aktuelle Stellung = Nullpunkt
        self.countdown = 3.0
        self.zustand = "spiel"
        self.blende = 1.0
        self.kugel_anzeige = [0.0, 0.0]
        self.funken.clear()
        self.letzte_punkte = 0
        self.kombo, self.kombo_zeit, self.bonus = 0, -9.0, 0
        self.popups.clear()
        self.serie_stufe = 0
        self.letzte_zahl = 4
        self.ton.spiel_neu()
        self.fenster3d_schliessen()
        if isinstance(self.spiel, logik.Extern3D):
            self.fenster3d_oeffnen(self.spiel)

    def beenden_spiel(self) -> None:
        s = self.spiel
        name = SPIELE[self.wahl][0]
        if isinstance(s, logik.Training):
            name = f"Training {s.haltung}"
            self.auswertung = s
            self.ausw_index = 0
        else:
            self.auswertung = None
        stufe = logik.STUFEN[self.stufe]
        punkte = s.punkte + self.bonus
        self.ergebnis = {"spiel": name, "stufe": stufe, "punkte": punkte, "bonus": self.bonus,
                         "spieler": self.profile.aktiv,
                         "zeit": time.strftime("%Y-%m-%d %H:%M"), **s.statistik.als_dict()}
        if isinstance(s, logik.Training):
            self.ergebnis.update({"uebungen": [list(e) for e in s.ergebnisse], "halten": s.wert("halten", "wechsel"),
                                  "nachfahren": s.wert("nachfahren")})
        self.neuer_bestwert = punkte > 0 and punkte > self.bestwerte.get((name, stufe), 0)
        if self.neuer_bestwert:
            self.bestwerte[(name, stufe)] = punkte
        self.ton.spielen("bestwert" if self.neuer_bestwert else "ende")
        if self.bruecke is not None:                  # 3D-Fenster zeigt kurz „Geschafft!“ und schließt sich
            self.bruecke.setzen(ende=True, rest=0.0)
            self.bruecke.schliessen(2.5)
            self.bruecke = None
            pygame.time.set_timer(pygame.USEREVENT + 1, 2700, loops=1)
        speichern(self.ergebnis)
        self.ergebnisse.append(self.ergebnis)
        self.zustand = "ergebnis"
        self.blende = 1.0
        self.ergebnis_seit = self.zeit
        b, h = self.fenster.get_size()
        if self.neuer_bestwert:
            for k in range(3):
                self.funken_spruehen((b / 2 / h + (k - 1) * 0.25, 0.3), (STERN, AKZENT, VIOLETT)[k], 40, 1.6)

    # ---- 3D-Fenster -----------------------------------------------------------------------
    def fenster3d_oeffnen(self, s) -> None:
        self.bruecke = fenster3d.Bruecke()
        self.bruecke_seit = self.zeit
        self.bruecke_art = self.bruecke.oeffnen(spiel=s.web, **{k: v for k, v in s.werte.items()})
        if self.bruecke_art == "fehlt":
            self.melden("Kein Browser für das 3D-Fenster gefunden", 6)

    def fenster3d_schliessen(self) -> None:
        if self.bruecke is not None:
            self.bruecke.schliessen()
            self.bruecke = None

    def fenster3d_schritt(self, s) -> bool:
        """Ereignisse aus dem 3D-Fenster übernehmen und Zustand senden. True = Spiel wartet noch auf das Fenster."""
        b = self.bruecke
        if b is None:
            return False
        for e in b.abholen():
            art = e.get("art")
            if art == "esc":
                self.taste(pygame.K_ESCAPE)        # erst Pause, dann zurück ins Menü
                if self.zustand != "spiel":
                    return True
            elif art == "pause":
                self.pausiert = not self.pausiert
            elif art == "nullpunkt":
                self.auf.kalibrieren(*self.roh)
                self.melden("Nullpunkt gesetzt")
            ton = s.melden(e)
            if ton == "erfolg":
                self.ton.spielen("kombo" if (e.get("serie") or 0) >= 3 else "erfolg")
            elif ton == "treffer":
                self.ton.spielen("fehler")
                self.wackeln = 1.0
        wartet = not b.verbunden and self.bruecke_art == "app" and self.zeit - self.bruecke_seit < 12
        if self.bruecke_art == "app" and not b.fenster_offen and self.zeit - self.bruecke_seit > 3:
            self.zurueck()                             # Fenster wurde geschlossen
            return True
        b.setzen(x=round(self.wert[0], 4), y=round(self.wert[1], 4), board=self.board_verbunden(),
                 countdown=round(max(0.0, self.countdown), 2) if not wartet else 3.0, pause=self.pausiert,
                 rest=round(max(0.0, s.dauer - s.zeit), 1))
        return wartet

    def stufe_setzen(self, n: int) -> None:
        self.stufe = max(0, min(2, n))
        config.speichern("spiel", {"stufe": self.stufe})

    def ton_speichern(self) -> None:
        config.speichern("ton", {"musik": self.ton.musik_an, "effekte": self.ton.effekte_an})

    def zurueck(self) -> None:
        """Aus Spiel, Ergebnis oder Unterseite eine Ebene zurück."""
        training = isinstance(self.spiel, logik.Training) and self.zustand in ("spiel", "ergebnis")
        self.fenster3d_schliessen()
        self.zustand = "training_wahl" if training else "menue"
        self.pausiert = False
        self.blende = 1.0

    def taste(self, k: int, mod: int = 0) -> bool:
        """Taste verarbeiten. False = Programm beenden (nur mit Strg, Esc allein beendet nie)."""
        # AltGr meldet sich unter Windows als Strg+Alt (AltGr+Q = @), deshalb Alt ausschließen
        if k in (pygame.K_ESCAPE, pygame.K_q) and mod & pygame.KMOD_CTRL and not mod & (pygame.KMOD_ALT | pygame.KMOD_MODE):
            return False
        if self.zustand in ("spieler", "spieler_name") and k != pygame.K_F11:
            self.spieler_taste(k)
            return True
        if self.zustand == "einstellungen" and k != pygame.K_ESCAPE and k != pygame.K_F11:
            self.einstellung_taste(k)
            return True
        if self.zustand == "training_wahl" and k not in (pygame.K_ESCAPE, pygame.K_F11):
            anzahl = len(logik.HALTUNGEN)
            if k == pygame.K_LEFT:
                self.haltung_wahl = (self.haltung_wahl - 1) % anzahl
                self.ton.spielen("klick", 0.6)
            elif k == pygame.K_RIGHT:
                self.haltung_wahl = (self.haltung_wahl + 1) % anzahl
                self.ton.spielen("klick", 0.6)
            elif k == pygame.K_UP:
                self.stufe_setzen(self.stufe - 1)
            elif k == pygame.K_DOWN:
                self.stufe_setzen(self.stufe + 1)
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.training_starten()
            return True
        if self.zustand == "spiel" and k in (pygame.K_SPACE, pygame.K_p):
            self.pausiert = not self.pausiert
            return True
        if self.zustand == "ergebnis" and self.auswertung is not None and k in (pygame.K_LEFT, pygame.K_RIGHT):
            n = len(self.auswertung.ergebnisse)
            self.ausw_index = (self.ausw_index + (1 if k == pygame.K_RIGHT else -1)) % max(1, n)
            self.ton.spielen("klick", 0.6)
            return True
        if k == pygame.K_ESCAPE:
            if self.zustand == "menue":
                self.melden("Beenden mit Strg+Esc oder Strg+Q", 3)
            elif self.zustand == "spiel" and not self.pausiert:
                self.pausiert = True
            else:
                self.zurueck()
        elif k == pygame.K_F11:
            self.vollbild = not self.vollbild
            self.fenster = self._fenster()
        elif k == pygame.K_c:
            self.auf.kalibrieren(*self.roh)
            self.melden("Nullpunkt gesetzt")
        elif k in (pygame.K_x, pygame.K_y, pygame.K_t) and not self.maus:
            feld = {pygame.K_x: "x_umkehren", pygame.K_y: "y_umkehren", pygame.K_t: "tauschen"}[k]
            setattr(self.auf, feld, not getattr(self.auf, feld))
            config.speichern("aufbereitung", {feld: getattr(self.auf, feld)})
            self.melden({"x_umkehren": "Links/rechts umgedreht", "y_umkehren": "Vor/zurück umgedreht",
                         "tauschen": "Achsen getauscht"}[feld] + " – gespeichert")
        elif k == pygame.K_n:
            self.ton.musik_an = not self.ton.musik_an
            self.ton_speichern()
            self.melden("Musik an" if self.ton.musik_an else "Musik aus")
        elif k == pygame.K_l:
            self.ton.effekte_an = not self.ton.effekte_an
            self.ton_speichern()
            self.melden("Töne an" if self.ton.effekte_an else "Töne aus")
        elif k == pygame.K_e and self.zustand == "menue":
            self.einstellungen_oeffnen()
        elif k == pygame.K_p and self.zustand == "menue":
            self.training_oeffnen()
        elif k == pygame.K_s and self.zustand == "menue":
            self.spieler_oeffnen()
        elif k == pygame.K_m and self.neigung is not None:
            self.maus = not self.maus
            self.melden("Steuerung: Maus/Pfeile" if self.maus else "Steuerung: Board")
        elif k == pygame.K_u and self.update and self.zustand == "menue":
            from . import update
            self.melden(f"Lade Version {self.update[0]} …", 60)
            self.zeichnen()
            pygame.display.flip()
            if update.installieren(self.update[1]):
                return False                      # Installer läuft, Programm beenden
            self.melden("Update konnte nicht geladen werden")
        elif self.zustand == "menue":
            ziffern = {getattr(pygame, f"K_{(n + 1) % 10}"): n for n in range(min(10, len(SPIELE)))}
            ziffern.update({getattr(pygame, f"K_KP{(n + 1) % 10}"): n for n in range(min(10, len(SPIELE)))})
            if k in ziffern:
                self.wahl = ziffern[k]
            elif k == pygame.K_LEFT:
                self.wahl = (self.wahl - 1) % len(SPIELE)
            elif k == pygame.K_RIGHT:
                self.wahl = (self.wahl + 1) % len(SPIELE)
            elif k == pygame.K_UP:
                self.stufe_setzen(self.stufe - 1)
            elif k == pygame.K_DOWN:
                self.stufe_setzen(self.stufe + 1)
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.starten()
        elif self.zustand == "ergebnis" and k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if self.auswertung is not None:
                self.training_starten(self.training_runde + 1)      # „5 Minuten mehr“
            else:
                self.starten()
        return True

    def klick(self, pos) -> None:
        if self.zustand in ("spieler", "spieler_name"):
            self.spieler_klick(pos)
            return
        if self.zustand == "einstellungen":
            for i, rect in enumerate(self.einstellungsflaechen()):
                if rect.collidepoint(pos):
                    self.einst_wahl = i
                    self.einstellung_taste(pygame.K_RIGHT if pos[0] > rect.right - rect.height * 3 else pygame.K_RETURN)
            return
        if self.zustand == "training_wahl":
            for i, rect in enumerate(self.haltungsflaechen()):
                if rect.collidepoint(pos):
                    if i == self.haltung_wahl:
                        self.training_starten()
                    self.haltung_wahl = i
            return
        if self.zustand == "ergebnis" and self.auswertung is not None:
            links, rechts = self.auswertungspfeile()
            if links.collidepoint(pos) or rechts.collidepoint(pos):
                self.taste(pygame.K_LEFT if links.collidepoint(pos) else pygame.K_RIGHT)
                return
            knopf_zurueck, knopf_mehr = self.auswertungsknoepfe()
            if knopf_zurueck.collidepoint(pos):
                self.taste(pygame.K_ESCAPE)
            elif knopf_mehr.collidepoint(pos):
                self.training_starten(self.training_runde + 1)
            return
        if self.zustand == "menue":
            if self.knopf_spieler().collidepoint(pos):
                self.spieler_oeffnen()
                return
            if self.knopf_einstellungen().collidepoint(pos):
                self.einstellungen_oeffnen()
                return
            if self.knopf_training().collidepoint(pos):
                self.training_oeffnen()
                return
            for i, rect in enumerate(self.stufenflaechen()):
                if rect.collidepoint(pos):
                    self.stufe_setzen(i)
                    return
            for i, rect in enumerate(self.kartenflaechen()):
                if rect.collidepoint(pos):
                    if i == self.wahl:
                        self.starten()
                    else:
                        self.wahl = i
                    return
        elif self.zustand == "ergebnis":
            self.starten()

    def lauf(self) -> None:
        aktiv = True
        fokus_bis = 0.0
        while aktiv:
            dt = min(0.05, self.uhr.tick(60) / 1000)
            if not self.vollbild:
                self.lage.pruefen(time.monotonic())
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    aktiv = False
                elif e.type == pygame.USEREVENT + 1:
                    fenster_nach_vorn()
                elif e.type == pygame.KEYDOWN:
                    aktiv = self.taste(e.key, e.mod) and aktiv
                elif e.type == pygame.TEXTINPUT and self.zustand == "spieler_name":
                    self.spieler_text(e.text)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    self.klick(e.pos)
                elif e.type == pygame.MOUSEMOTION and self.zustand == "spieler":
                    for i, rect in enumerate(self.spielerflaechen()):
                        if rect.collidepoint(e.pos):
                            self.spieler_wahl = i
                elif e.type == pygame.MOUSEMOTION and self.zustand == "menue":
                    for i, rect in enumerate(self.kartenflaechen()):
                        if rect.collidepoint(e.pos):
                            self.wahl = i
            # Windows behält Strg+Esc für das Startmenü und nimmt dem Fenster dabei den Fokus: kurz nachwirken lassen
            jetzt = time.monotonic()
            if pygame.key.get_focused():
                fokus_bis = jetzt + 0.3
            if jetzt < fokus_bis and strg_esc_gedrueckt():
                aktiv = False
            self.schritt(dt)
            self.zeichnen()
            pygame.display.flip()
        self.fenster3d_schliessen()
        pygame.quit()

    def schritt(self, dt: float) -> None:
        self.zeit += dt
        self.roh = self.rohneigung()
        self.wert = self.auf(*self.roh, dt) if not self.maus else self.roh
        self.blende = max(0.0, self.blende - dt * 4)
        for i in range(len(SPIELE)):
            self.hervor[i] = annaehern(self.hervor[i], 1.0 if i == self.wahl else 0.0, dt)
        self.stufe_anzeige = annaehern(self.stufe_anzeige, float(self.stufe), dt, 16)
        for i in range(len(self.spieler_hervor)):
            self.spieler_hervor[i] = annaehern(self.spieler_hervor[i], 1.0 if i == self.spieler_wahl else 0.0, dt)
        for i in range(len(self.haltung_hervor)):
            self.haltung_hervor[i] = annaehern(self.haltung_hervor[i], 1.0 if i == self.haltung_wahl else 0.0, dt)
        self.punkte_puls = max(0.0, self.punkte_puls - dt * 4)
        self.wackeln = max(0.0, self.wackeln - dt * 3)
        if self.wackeln > 0:
            amp = self.fenster.get_height() * 0.012 * self.wackeln
            self.wackel_xy = (int(self.zufall.uniform(-amp, amp)), int(self.zufall.uniform(-amp, amp)))
        else:
            self.wackel_xy = (0, 0)
        farbe, staerke = self.blitz
        self.blitz = (farbe, max(0.0, staerke - dt * 1.5))
        for p in self.popups:
            p[3] += dt
        self.popups = [p for p in self.popups if p[3] < 1.2]
        if self.zustand == "menue" and self.wahl != self.letzte_wahl:
            self.ton.spielen("klick", 0.6)
        self.letzte_wahl = self.wahl
        if self.zustand == "spiel" and isinstance(self.spiel, logik.Training):
            self.ton.stimmung("spiel", 0.0 if self.pausiert or self.spiel.phase == "vorbereiten" else 0.35)
        elif self.zustand == "spiel" and self.spiel is not None:
            spannung = 0.0 if self.countdown > 0 else self.spiel.zeit / self.spiel.dauer * 0.75 + min(0.3, self.kombo * 0.06)
            self.ton.stimmung("spiel", spannung)
        else:
            self.ton.stimmung(self.zustand)
        self.ton.schritt(dt)
        for p in self.funken:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 0.6 * dt                      # etwas Schwerkraft
            p[4] -= dt
        self.funken = [p for p in self.funken if p[4] > 0]
        if self.zustand != "spiel":
            return
        s = self.spiel
        halten = isinstance(s, logik.Extern3D) and self.fenster3d_schritt(s)
        if self.zustand != "spiel" or self.pausiert or halten:
            return
        if isinstance(s, logik.Training):
            self.training_schritt(s, dt)
            return
        if self.countdown > 0:
            self.countdown -= dt
            zahl = math.ceil(self.countdown) if self.countdown > 0 else 0
            if zahl != self.letzte_zahl:
                self.ton.spielen("countdown" if zahl > 0 else "los")
                self.letzte_zahl = zahl
        else:
            vorher_treffer = getattr(s, "treffer", 0)
            self.spielpunkte_vorher = s.punkte          # für das „+N“-Popup
            ereignis = s.schritt(dt, *self.wert)
            if ereignis:
                self.ereignis(s, getattr(s, "treffer", 0) > vorher_treffer)
            if isinstance(s, (logik.Ruhepunkt, logik.Spurfolger)):
                self.serie_pruefen(s)
            if s.punkte + self.bonus != self.letzte_punkte:
                self.letzte_punkte = s.punkte + self.bonus
                self.punkte_puls = 1.0
            if s.fertig:
                self.beenden_spiel()
                return
        ziel = s.kugel if hasattr(s, "kugel") else self.wert
        self.kugel_anzeige[0] = annaehern(self.kugel_anzeige[0], ziel[0], dt, 30)
        self.kugel_anzeige[1] = annaehern(self.kugel_anzeige[1], ziel[1], dt, 30)

    def ereignis(self, s, getroffen: bool) -> None:
        """Erfolg: Funken, Punkte-Popup, Kombo und Ton. Treffer: rote Funken, Wackeln, Kombo weg."""
        if isinstance(s, (logik.Ruhepunkt, logik.Spurfolger)):
            return                               # melden jedes Bild „im Ziel“ – dort zählt die Serie
        pos = list(self.kugel_anzeige)
        if isinstance(s, logik.Zielscheibe):
            pos = list(self.wert)
        farbe = SPIELE[self.wahl][3]
        if getroffen:
            self.kombo = 0
            self.wackeln = 1.0
            self.blitz = (BROCKEN, 0.35)
            self.funken_spruehen(pos, BROCKEN, 30, 1.2)
            self.popup("Autsch!", pos, BROCKEN)
            self.ton.spielen("fehler")
            return
        self.kombo = self.kombo + 1 if self.zeit - self.kombo_zeit < 3.0 else 1
        self.kombo_zeit = self.zeit
        extra = min(10, 2 * (self.kombo - 1))       # Kombo-Bonus, gedeckelt
        self.bonus += extra
        gewinn = s.punkte - self.spielpunkte_vorher + extra
        gross = isinstance(s, logik.Labyrinth) or self.kombo >= 3
        self.funken_spruehen(pos, farbe, 40 if gross else 22, 1.4 if gross else 1.0)
        self.popup(f"+{max(gewinn, 1)}", pos, farbe, 1.0 + min(0.6, self.kombo * 0.1))
        if self.kombo >= 2:
            self.popup(f"Kombo x{self.kombo}", (pos[0], pos[1] - 0.12), STERN, 0.8)
        self.blitz = (farbe, min(0.25, 0.08 + 0.03 * self.kombo))
        self.ton.spielen("kombo" if gross else "erfolg")

    def serie_pruefen(self, s) -> None:
        """Ruhepunkt und Spurfolger: alle 5 s ununterbrochener Serie gibt es Bonus und Applaus."""
        stufe = int(s.serie // 5)
        if stufe > self.serie_stufe:
            extra = 5 * stufe
            self.bonus += extra
            pos = list(self.kugel_anzeige)
            self.popup(f"Serie {5 * stufe} s  +{extra}", (pos[0], pos[1] - 0.1), STERN, 1.1)
            self.funken_spruehen(pos, SPIELE[self.wahl][3], 30, 1.2)
            self.blitz = (SPIELE[self.wahl][3], 0.15)
            self.ton.spielen("kombo")
        self.serie_stufe = stufe

    def popup(self, text: str, pos, farbe, groesse: float = 1.0) -> None:
        self.popups.append([text, pos[0], pos[1], 0.0, farbe, groesse])

    # ---- Zeichnen -----------------------------------------------------------------------
    def zeichnen(self) -> None:
        f = self.fenster
        f.blit(self.hintergrund(), (0, 0))
        {"menue": self.zeichne_menue, "spiel": self.zeichne_spiel, "ergebnis": self.zeichne_ergebnis,
         "einstellungen": self.zeichne_einstellungen, "training_wahl": self.zeichne_training_wahl,
         "spieler": self.zeichne_spieler, "spieler_name": self.zeichne_spieler_bearbeiten}[self.zustand]()
        if self.pausiert and self.zustand == "spiel":
            b, h = self.fenster.get_size()
            schleier = pygame.Surface((b, h), pygame.SRCALPHA)
            schleier.fill((5, 8, 15, 170))
            self.fenster.blit(schleier, (0, 0))
            self.text("Pause", 0.09, TEXT, (b // 2, int(h * 0.45)), fett=True)
            self.text("Leertaste: weiter  ·  Esc: Spiel verlassen", 0.026, GEDAEMPFT, (b // 2, int(h * 0.55)))
        self.zeichne_funken()
        if self.zustand == "spiel":
            self.zeichne_popups()
        farbe, staerke = self.blitz
        if staerke > 0:
            # additiv aufhellen: die Farbe selbst wird abgeschwächt (Alpha wirkt bei BLEND_ADD nicht)
            f.fill(tuple(int(c * 0.45 * staerke) for c in farbe), special_flags=pygame.BLEND_ADD)
        if self.zustand != "spiel":
            self.zeichne_kopf()
        self.zeichne_verbindung()
        self.zeichne_fuss()
        if self.blende > 0:
            schleier = self.zwischengespeichert("schleier", lambda: pygame.Surface(f.get_size()))
            schleier.fill(GRUND_UNTEN)
            schleier.set_alpha(int(255 * self.blende ** 2))
            f.blit(schleier, (0, 0))

    def zeichne_funken(self) -> None:
        if not self.funken:
            return
        _, _, r = self.feld()
        h = self.fenster.get_height()
        for x, y, _, _, leben, farbe, g in self.funken:
            if self.zustand == "spiel":
                pos = self.punkt(x, y)
                groesse = max(2, int(g * r * 2 * min(1.0, leben * 2)))
            else:
                pos = (int(x * h), int(y * h))
                groesse = max(2, int(g * h * 1.5 * min(1.0, leben * 2)))
            self.licht(pos, groesse * 3, farbe, int(120 * min(1.0, leben * 2)))
            pygame.draw.aacircle(self.fenster, mischen(farbe, (255, 255, 255), 0.4), pos, groesse)

    def zeichne_kopf(self) -> None:
        h = self.fenster.get_height()
        rand = int(h * 0.04)
        y = int(h * 0.06)
        symbol = self.zwischengespeichert("kopfsymbol", lambda: kopfsymbol(int(h * 0.05)))
        self.fenster.blit(symbol, symbol.get_rect(midleft=(rand, y)))
        self.text("Tiltworks", 0.04, TEXT, (rand + int(h * 0.065), y), fett=True, anker="midleft")
        if self.zustand in ("spieler", "spieler_name"):
            return
        knopf = self.knopf_spieler()
        sp = self.profile.aktueller
        farbe = prof.FARBEN[sp["farbe"]]
        ueber = self.zustand == "menue" and knopf.collidepoint(pygame.mouse.get_pos())
        self.karte(knopf, KARTE_HELL if ueber else KARTE, farbe if ueber else LINIE, knopf.height // 2)
        r = knopf.height // 2 - 4
        spieler_avatar(self.fenster, sp, (knopf.x + r + 4, knopf.centery), r)
        self.text(sp["name"], 0.022, TEXT, (knopf.x + 2 * r + int(h * 0.018), knopf.centery), anker="midleft", fett=True)

    def zeichne_verbindung(self) -> None:
        """Pille rechts oben: ob das Board verbunden ist."""
        b, h = self.fenster.get_size()
        rand = int(h * 0.04)
        y = int(h * 0.06) if self.zustand != "spiel" else h - int(h * 0.04)
        if self.maus:
            farbe, s = GEDAEMPFT, "Maus / Pfeiltasten"
        elif self.board_verbunden():
            farbe, s = GUT, "Board verbunden"
        else:
            farbe = WARN if "such" in self.neigung.status else FEHLER
            s = self.neigung.status
        bild = self.textbild(s, 0.022, TEXT)
        punkt = max(4, int(h * 0.008))
        rect = pygame.Rect(0, 0, bild.get_width() + int(h * 0.065), int(h * 0.046))
        rect.midright = (b - rand, y)
        self.karte(rect, KARTE, LINIE, rect.height // 2)
        mitte = (rect.x + int(h * 0.024), rect.centery)
        if farbe == GUT:
            self.licht(mitte, punkt * 4, GUT, 90)
            pygame.draw.aacircle(self.fenster, GUT, mitte, punkt)
        else:
            puls = 0.55 + 0.45 * math.sin(self.zeit * 5)
            pygame.draw.aacircle(self.fenster, mischen(KARTE, farbe, puls), mitte, punkt)
        self.fenster.blit(bild, bild.get_rect(midleft=(mitte[0] + punkt * 2, rect.centery)))

    def zeichne_fuss(self) -> None:
        b, h = self.fenster.get_size()
        y = h - int(h * 0.04)
        meldung, bis = self.hinweis
        if meldung and self.zeit < bis:
            alpha = int(255 * min(1.0, (bis - self.zeit) * 3))
            bild = self.textbild(meldung, 0.026, TEXT)
            rect = bild.get_rect().inflate(int(h * 0.06), int(h * 0.028))
            rect.center = (b // 2, y - int(h * 0.075))
            flaeche = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(flaeche, KARTE_HELL + (alpha,), flaeche.get_rect(), border_radius=rect.height // 2)
            self.fenster.blit(flaeche, rect)
            bild = bild.copy()
            bild.set_alpha(alpha)
            self.fenster.blit(bild, bild.get_rect(center=rect.center))
        if self.zustand == "menue":
            teile = ["← → Spiel", "↑ ↓ Stufe", "Enter starten", "S Spieler", "P Training", "E Einstellungen", "N Musik",
                     "L Töne", "M Maus/Board", "F11 Vollbild", "Strg+Esc beenden"]
        elif self.zustand == "spieler":
            teile = ["← → Spieler", "Enter spielen", "B bearbeiten", "Entf löschen", "Esc zurück"]
        elif self.zustand == "spieler_name":
            teile = ["Tippen: Name", "← → Symbol", "↑ ↓ Farbe", "Enter speichern", "Esc abbrechen"]
        elif self.zustand == "einstellungen":
            teile = ["↑ ↓ auswählen", "Enter / ← → ändern", "Esc zurück"]
        elif self.zustand == "ergebnis" and self.auswertung is not None:
            teile = ["← → Übung", "Enter noch eine Runde", "Esc zurück"]
        elif self.zustand == "training_wahl":
            teile = ["← → Haltung", "↑ ↓ Stufe", "Enter Training starten", "Esc zurück"]
        elif self.zustand == "spiel" and isinstance(self.spiel, logik.Training):
            teile = ["C Nullpunkt", "Leertaste / Esc Pause"]
        elif self.zustand == "spiel":
            teile = ["C Nullpunkt", "Leertaste / Esc Pause"]
        else:
            teile = ["Enter nochmal", "Esc Menü"]
        x = int(h * 0.04) if self.zustand == "spiel" else b // 2
        self.text("    ·    ".join(teile), 0.019, GEDAEMPFT, (x, y), anker="midleft" if self.zustand == "spiel" else "center")

    # Menü ---------------------------------------------------------------------------------
    def kartenflaechen(self) -> list[pygame.Rect]:
        b, h = self.fenster.get_size()
        abstand = int(h * 0.022)
        spalten = (len(SPIELE) + 1) // 2
        breite = min(int((b * 0.9 - (spalten - 1) * abstand) / spalten), int(h * 0.27))
        hoehe = int(min(breite * 0.86, h * 0.25))
        flaechen = []
        for reihe, anzahl in ((0, spalten), (1, len(SPIELE) - spalten)):
            gesamt = anzahl * breite + (anzahl - 1) * abstand
            x0 = (b - gesamt) // 2
            y = int(h * 0.2) + reihe * (hoehe + abstand)
            flaechen += [pygame.Rect(x0 + i * (breite + abstand), y, breite, hoehe) for i in range(anzahl)]
        return flaechen

    def stufenflaechen(self) -> list[pygame.Rect]:
        b, h = self.fenster.get_size()
        breite, hoehe = int(h * 0.15), int(h * 0.055)
        y = self.kartenflaechen()[-1].bottom + int(h * 0.045)
        x0 = b // 2 - int(breite * 1.5)
        return [pygame.Rect(x0 + i * breite, y, breite, hoehe) for i in range(3)]

    def zeichne_menue(self) -> None:
        b, h = self.fenster.get_size()
        self.text("Wähle ein Spiel und deine Stufe", 0.026, GEDAEMPFT, (b // 2, int(h * 0.15)))
        for i, (rect, (name, info, _, farbe)) in enumerate(zip(self.kartenflaechen(), SPIELE)):
            t = self.hervor[i]
            r = rect.inflate(int(rect.width * 0.05 * t), int(rect.height * 0.05 * t))
            r.y -= int(h * 0.01 * t)
            if t > 0.02:
                self.licht(r.center, int(r.width * 0.75), farbe, int(40 * t))
            self.karte(r, mischen(KARTE, KARTE_HELL, t), mischen(LINIE, farbe, t), 20, 2)
            self.spielsymbol(i, (r.centerx, r.y + int(r.height * 0.36)), int(r.height * 0.22), farbe, t)
            self.text(str(i + 1), 0.02, mischen(GEDAEMPFT, farbe, t), (r.x + int(h * 0.018), r.y + int(h * 0.014)),
                      anker="topleft", fett=True)
            self.text(name, 0.03, TEXT, (r.centerx, r.y + int(r.height * 0.7)), fett=True)
            self.text(info, 0.0165, GEDAEMPFT, (r.centerx, r.y + int(r.height * 0.82)))
            best = self.bestwerte.get((name, logik.STUFEN[self.stufe]))
            if best:
                rect = self.text(str(best), 0.019, farbe, (r.right - int(h * 0.018), r.y + int(h * 0.014)),
                                 anker="topright", fett=True)
                stern(self.fenster, (rect.x - int(h * 0.014), rect.centery), int(h * 0.009), farbe)
        # Stufenwahl als Segmentschalter mit gleitender Markierung
        flaechen = self.stufenflaechen()
        gesamt = flaechen[0].unionall(flaechen)
        self.karte(gesamt.inflate(8, 8), KARTE, LINIE, gesamt.height // 2 + 4)
        mark = flaechen[0].copy()
        mark.x = int(flaechen[0].x + (flaechen[1].x - flaechen[0].x) * self.stufe_anzeige)
        a = self.stufe_anzeige
        farbe = mischen(STUFEN_FARBEN[0], STUFEN_FARBEN[1], a) if a <= 1 else mischen(STUFEN_FARBEN[1], STUFEN_FARBEN[2], a - 1)
        self.licht(mark.center, mark.width // 2, farbe, 40)
        pygame.draw.rect(self.fenster, mischen(KARTE_HELL, farbe, 0.35), mark, border_radius=mark.height // 2)
        pygame.draw.rect(self.fenster, farbe, mark, 2, border_radius=mark.height // 2)
        for i, rect in enumerate(flaechen):
            self.text(logik.STUFEN[i], 0.024, TEXT if i == self.stufe else GEDAEMPFT, rect.center, fett=i == self.stufe)
        knopf = self.knopf_einstellungen()
        ueber = knopf.collidepoint(pygame.mouse.get_pos())
        self.karte(knopf, KARTE_HELL if ueber else KARTE, AKZENT if ueber else LINIE, knopf.height // 2)
        zahnrad(self.fenster, (knopf.x + knopf.height // 2 + 4, knopf.centery), knopf.height // 4, TEXT)
        self.text("Einstellungen  (E)", 0.021, TEXT, (knopf.x + knopf.height + 2, knopf.centery), anker="midleft")
        knopf = self.knopf_training()
        ueber = knopf.collidepoint(pygame.mouse.get_pos())
        puls = 0.5 + 0.5 * math.sin(self.zeit * 2.0)
        self.licht(knopf.center, knopf.width // 2, AKZENT, int(18 + 22 * puls))
        self.karte(knopf, mischen(KARTE, AKZENT, 0.25 if ueber else 0.12), AKZENT, knopf.height // 2, 2)
        hantel(self.fenster, (knopf.x + knopf.height // 2 + 6, knopf.centery), knopf.height // 4, AKZENT)
        self.text("Training  (P)", 0.023, TEXT, (knopf.x + knopf.height + 8, knopf.centery), anker="midleft", fett=True)
        y = gesamt.bottom + int(h * 0.06)
        if self.update:
            self.text(f"Neue Version {self.update[0]} verfügbar – U drücken zum Installieren", 0.024, AKZENT,
                      (b // 2, y), fett=True)
        else:
            puls = 0.5 + 0.5 * math.sin(self.zeit * 2.2)
            self.text(f"Enter oder Klick: {SPIELE[self.wahl][0]} starten", 0.024, mischen(GEDAEMPFT, TEXT, puls), (b // 2, y))

    def zeichne_extern(self) -> None:
        """Hinter dem 3D-Fenster: Stand und Hinweise, falls das Fenster nicht vorn ist."""
        b, h = self.fenster.get_size()
        s = self.spiel
        name, _, _, farbe = SPIELE[self.wahl]
        self.licht((b // 2, int(h * 0.42)), int(h * 0.3), farbe, 30)
        self.spielsymbol(self.wahl, (b // 2, int(h * 0.36)), int(h * 0.13), farbe, 1.0)
        self.text(name, 0.06, TEXT, (b // 2, int(h * 0.58)), fett=True)
        if self.bruecke_art == "fehlt":
            zeile = "Kein Browser gefunden – bitte Microsoft Edge oder Google Chrome installieren"
        elif self.bruecke is not None and not self.bruecke.verbunden:
            zeile = "3D-Fenster wird geöffnet …"
        else:
            zeile = "Läuft im 3D-Fenster"
        self.text(zeile, 0.028, GEDAEMPFT, (b // 2, int(h * 0.65)))
        rest = max(0, math.ceil(s.dauer - s.zeit))
        self.text(f"{s.punkte} Punkte   ·   {rest // 60}:{rest % 60:02d}", 0.034, farbe, (b // 2, int(h * 0.73)), fett=True)

    def spielsymbol(self, i: int, mitte, r: int, farbe, t: float) -> None:
        """Kleines, leicht animiertes Bild je Spiel auf der Karte."""
        f = self.fenster
        cx, cy = mitte
        z = self.zeit
        bewegt = 0.4 + 0.6 * t                    # gewählte Karte bewegt sich stärker
        pygame.draw.aacircle(f, mischen(KARTE, LINIE, 0.8), mitte, r, 2)
        if i == 0:
            ring = int(r * (0.55 + 0.08 * math.sin(z * 2)))
            pygame.draw.circle(f, farbe, mitte, ring, 3)
            self.kugel((cx + r * 0.18 * math.sin(z * 1.3) * bewegt, cy + r * 0.12 * math.cos(z * 1.7) * bewegt),
                       max(4, r // 6), TEXT)
        elif i == 1:
            stern(f, (cx + int(r * 0.35), cy - int(r * 0.3)), int(r * 0.3), farbe, z * bewegt)
            self.kugel((cx - r * 0.3 + r * 0.1 * math.sin(z * 2) * bewegt, cy + r * 0.25), max(4, r // 5), AKZENT)
        elif i == 2:
            for k, (dx, rr) in enumerate(((-0.45, 0.15), (0.25, 0.2), (-0.05, 0.12))):
                yy = ((z * 0.6 * bewegt + k * 0.33) % 1.0) * 1.6 - 0.8
                pygame.draw.aacircle(f, farbe, (cx + int(r * dx), cy + int(r * yy)), max(3, int(r * rr)))
            self.kugel((cx + int(r * 0.4 * math.sin(z * 1.5 * bewegt)), cy + int(r * 0.6)), max(4, r // 6), AKZENT)
        elif i == 3:
            k = int(r * 0.6)
            dicke = max(3, r // 9)
            pygame.draw.rect(f, WAND, (cx - k, cy - k, 2 * k, 2 * k), dicke, border_radius=3)
            pygame.draw.line(f, WAND, (cx - k, cy - k // 3), (cx + k // 3, cy - k // 3), dicke)
            pygame.draw.line(f, WAND, (cx - k // 3, cy + k // 3), (cx + k, cy + k // 3), dicke)
            pygame.draw.aacircle(f, farbe, (cx + k // 2, cy + int(k * 0.68)), max(3, r // 8))
            self.kugel((cx - k // 2 + int(k * 0.4 * (0.5 + 0.5 * math.sin(z * 1.2 * bewegt))), cy - int(k * 0.68)),
                       max(3, r // 9), AKZENT)
        elif i == 4:
            for j, ff in enumerate((0.75, 0.5, 0.25)):
                pygame.draw.aacircle(f, mischen(KARTE_HELL, farbe, 0.35 + j * 0.3), mitte, int(r * ff))
            rect = pygame.Rect(0, 0, int(r * 1.7), int(r * 1.7))
            rect.center = mitte
            voll = (z * 0.5 * bewegt) % 1.0
            pygame.draw.arc(f, GUT, rect, math.pi / 2, math.pi / 2 + 2 * math.pi * voll, max(3, r // 9))
        elif i == 5:
            for k in range(2):
                yy = cy + int(r * (((z * 0.4 * bewegt + k * 0.5) % 1.0) * 1.4 - 0.7))
                luecke = cx + int(r * 0.35 * math.sin(k * 2.1 + 1))
                breite = math.sqrt(max(0.0, r * r - (yy - cy) ** 2))
                if luecke - r * 0.22 > cx - breite:
                    pygame.draw.line(f, farbe, (cx - breite, yy), (luecke - r * 0.22, yy), max(3, r // 9))
                if luecke + r * 0.22 < cx + breite:
                    pygame.draw.line(f, farbe, (luecke + r * 0.22, yy), (cx + breite, yy), max(3, r // 9))
            self.kugel((cx, cy + int(r * 0.55)), max(4, r // 7), AKZENT)
        elif i == 6:
            punkte = [(cx + r * 0.6 * math.sin(k * 0.25 * 0.9 + z * bewegt),
                       cy + r * 0.5 * math.sin(k * 0.25 * 1.3 + 0.8 + z * bewegt)) for k in range(-12, 1)]
            pygame.draw.aalines(f, mischen(KARTE, farbe, 0.6), False, punkte)
            self.licht(punkte[-1], r // 2, farbe, 80)
            pygame.draw.aacircle(f, farbe, (int(punkte[-1][0]), int(punkte[-1][1])), max(3, r // 7))
        elif i == 8:
            # Hang mit Tor und Tanne
            pygame.draw.polygon(f, mischen(KARTE, TEXT, 0.25), [(cx - r * 0.85, cy + r * 0.55), (cx + r * 0.85, cy - r * 0.15),
                                                               (cx + r * 0.85, cy + r * 0.55)])
            for k, (tx, ty) in enumerate(((-0.55, 0.15), (0.55, -0.35))):
                bx, by = cx + r * tx, cy + r * ty
                pygame.draw.polygon(f, (40, 110, 96), [(bx, by - r * 0.4), (bx - r * 0.2, by + r * 0.1), (bx + r * 0.2, by + r * 0.1)])
            versatz = r * 0.15 * math.sin(z * 1.5) * bewegt
            for sx in (-1, 1):
                pygame.draw.line(f, farbe, (cx + versatz + sx * r * 0.22, cy - r * 0.2), (cx + versatz + sx * r * 0.22, cy + r * 0.2), 3)
            pygame.draw.line(f, farbe, (cx + versatz - r * 0.22, cy - r * 0.2), (cx + versatz + r * 0.22, cy - r * 0.2), 3)
            self.licht((int(cx), int(cy + r * 0.35)), r // 4, AKZENT, 90)
            pygame.draw.aacircle(f, AKZENT, (int(cx), int(cy + r * 0.35)), max(3, r // 7))
        elif i == 9:
            # Leuchttunnel: Ringe laufen auf den Betrachter zu
            for k in range(5):
                tiefe = ((k + z * 0.8 * bewegt) % 5) / 5
                rr = int(r * (0.12 + 0.75 * tiefe))
                pygame.draw.aacircle(f, mischen(KARTE, farbe if k % 2 else AKZENT, 0.35 + 0.6 * tiefe), (cx, cy), rr, 2)
            pygame.draw.polygon(f, TEXT, [(cx, cy - r * 0.08), (cx + r * 0.3, cy + r * 0.06), (cx, cy + r * 0.01),
                                          (cx - r * 0.3, cy + r * 0.06)])
        elif i == 10:
            # Plattformen in Perspektive mit Lücke und Kristall
            for reihe in range(4):
                y0, y1 = cy + r * (0.55 - reihe * 0.28), cy + r * (0.32 - reihe * 0.28)
                b0, b1 = r * (0.75 - reihe * 0.14), r * (0.61 - reihe * 0.14)
                for k in range(-2, 3):
                    if (reihe + k) % 4 == 3:
                        continue
                    pygame.draw.polygon(f, mischen(KARTE, farbe, 0.85 - reihe * 0.15),
                                        [(cx + b0 * (k - 0.45) / 2.5, y0), (cx + b0 * (k + 0.45) / 2.5, y0),
                                         (cx + b1 * (k + 0.45) / 2.5, y1), (cx + b1 * (k - 0.45) / 2.5, y1)])
            kx = cx + r * 0.25 * math.sin(z * 1.3) * bewegt
            self.licht((int(kx), int(cy + r * 0.28)), r // 4, AKZENT, 90)
            pygame.draw.aacircle(f, AKZENT, (int(kx), int(cy + r * 0.28)), max(3, r // 7))
        elif i == 11:
            # Wellen mit Brett
            for k in range(3):
                punkte = [(cx - r * 0.85 + j * r * 0.085, cy + r * (0.1 + k * 0.22) + r * 0.08 * math.sin(j * 0.7 + z * 2 * bewegt + k))
                          for j in range(21)]
                pygame.draw.aalines(f, mischen(KARTE, (90, 140, 230), 0.9 - k * 0.2), False, punkte)
            bx = cx + r * 0.2 * math.sin(z * 1.1) * bewegt
            by = cy + r * 0.05 * math.sin(z * 2 * bewegt)
            pygame.draw.ellipse(f, farbe, pygame.Rect(bx - r * 0.35, by - r * 0.08, r * 0.7, r * 0.16))
            self.licht((int(bx), int(by - r * 0.18)), r // 4, AKZENT, 90)
            pygame.draw.aacircle(f, AKZENT, (int(bx), int(by - r * 0.18)), max(3, r // 8))
        else:
            # Schlucht in Fluchtperspektive mit Steinbogen und Gleiter
            wand = mischen(KARTE, farbe, 0.45)
            for seite in (-1, 1):
                pygame.draw.polygon(f, wand, [(cx + seite * r * 0.85, cy - r * 0.75), (cx + seite * r * 0.18, cy - r * 0.05),
                                              (cx + seite * r * 0.18, cy + r * 0.05), (cx + seite * r * 0.85, cy + r * 0.75)])
            tiefe = (z * 0.6 * bewegt) % 1.0
            br = int(r * (0.15 + 0.5 * tiefe))
            bogen = pygame.Rect(0, 0, br * 2, br * 2)
            bogen.center = (cx, cy + int(br * 0.2))
            pygame.draw.arc(f, mischen(KARTE, farbe, 0.9), bogen, 0, math.pi, max(2, br // 5))
            gx = cx + r * 0.2 * math.sin(z * 1.4) * bewegt
            gy = cy + r * 0.45
            pygame.draw.polygon(f, TEXT, [(gx, gy - r * 0.1), (gx + r * 0.38, gy + r * 0.06), (gx, gy + r * 0.01),
                                          (gx - r * 0.38, gy + r * 0.06)])
            self.licht((int(gx), int(gy + r * 0.04)), r // 4, farbe, 90)

    # Spiel --------------------------------------------------------------------------------
    def feld(self, ruhig: bool = False) -> tuple[int, int, int]:
        b, h = self.fenster.get_size()
        if self.zustand == "spiel" and isinstance(self.spiel, logik.Training):
            return b // 2, int(h * 0.53), int(h * 0.22)
        r = int(min(b, h) * 0.37)
        dx, dy = (0, 0) if ruhig else self.wackel_xy
        return b // 2 + dx, int(h * 0.55) + dy, r

    def punkt(self, x: float, y: float) -> tuple[int, int]:
        cx, cy, r = self.feld()
        return int(cx + x * r), int(cy + y * r)

    def spielfeld(self) -> pygame.Surface:
        def erzeugen():
            _, _, r = self.feld()
            g = r * 2 + 8
            m = g // 2
            fl = pygame.Surface((g, g), pygame.SRCALPHA)
            for k in range(r, 0, -2):                    # radialer Verlauf
                pygame.draw.circle(fl, mischen((32, 46, 74), (14, 21, 35), k / r) + (255,), (m, m), k)
            for k in (0.25, 0.5, 0.75):
                pygame.draw.aacircle(fl, (38, 55, 85, 255), (m, m), int(r * k), 1)
            pygame.draw.line(fl, (32, 47, 73), (m - r, m), (m + r, m))
            pygame.draw.line(fl, (32, 47, 73), (m, m - r), (m, m + r))
            return fl
        return self.zwischengespeichert(f"spielfeld{self.feld()[2]}", erzeugen)

    def feldrand(self) -> pygame.Surface:
        """Deckt alles außerhalb des runden Felds mit dem Hintergrund ab (für Dinge, die hereinfliegen)."""
        def erzeugen():
            cx, cy, r = self.feld(ruhig=True)
            fl = self.hintergrund().copy()
            fl.set_colorkey((255, 0, 255))
            pygame.draw.circle(fl, (255, 0, 255), (cx, cy), r)
            return fl
        return self.zwischengespeichert(f"feldrand{self.feld()[2]}", erzeugen)

    def zeichne_spiel(self) -> None:
        if isinstance(self.spiel, logik.Training):
            self.zeichne_training()
            return
        if isinstance(self.spiel, logik.Extern3D):
            self.zeichne_extern()
            return
        f = self.fenster
        b, h = f.get_size()
        cx, cy, r = self.feld()
        s = self.spiel
        name, _, _, farbe = SPIELE[self.wahl]
        feldbild = self.spielfeld()
        self.licht((cx, cy), int(r * 1.15), farbe, 18)
        f.blit(feldbild, feldbild.get_rect(center=(cx, cy)))
        kugel = (int(cx + self.kugel_anzeige[0] * r), int(cy + self.kugel_anzeige[1] * r))
        abdecken = False
        if isinstance(s, logik.Ruhepunkt):
            innen = math.hypot(*self.wert) <= s.radius
            ring = GUT if innen else WARN
            self.licht((cx, cy), int(s.radius * r * 1.4), ring, 35 if innen else 20)
            pygame.draw.circle(f, ring, (cx, cy), int(s.radius * r), max(4, r // 60))
            self.kugel(kugel, max(10, r // 16), TEXT)
            info = [("Im Kreis", f"{s.zeit_innen:.1f} s"), ("Serie", f"{s.serie:.1f} s")]
        elif isinstance(s, logik.Sternfaenger):
            sx, sy = self.punkt(*s.stern)
            sy += int(math.sin(self.zeit * 3) * r * 0.012)
            self.licht((sx, sy), r // 6, STERN, 70)
            stern(f, (sx, sy), r // 13, STERN, self.zeit * 0.8)
            self.kugel(kugel, max(12, r // 15), AKZENT)
            info = [("Sterne", str(s.gefangen))]
        elif isinstance(s, logik.Ausweichen):
            for bx, by, br, _ in s.brocken:
                p = self.punkt(bx, by)
                rr = max(6, int(br * r))
                pygame.draw.aacircle(f, mischen(BROCKEN, (0, 0, 0), 0.35), p, rr)
                pygame.draw.aacircle(f, BROCKEN, (p[0] - rr // 8, p[1] - rr // 8), int(rr * 0.85))
            abdecken = True
            if s.schutz <= 0 or int(s.schutz * 10) % 2 == 0:     # blinkt nach einem Treffer
                self.kugel(kugel, max(10, int(s.kugel_radius * r)), AKZENT)
            info = [("Leben", "●" * max(0, s.leben - s.treffer) + "○" * min(s.leben, s.treffer)),
                    ("Ausgewichen", str(s.ausgewichen))]
        elif isinstance(s, logik.Labyrinth):
            links = -s.groesse / 2
            kante = math.ceil(s.block * r)
            for z, zeile in enumerate(s.wand):
                for sp, ist_wand in enumerate(zeile):
                    if ist_wand:
                        x0, y0 = self.punkt(links + sp * s.block, links + z * s.block)
                        pygame.draw.rect(f, WAND, (x0, y0, kante + 1, kante + 1))
            zp = self.punkt(*s.ziel)
            self.licht(zp, int(s.block * r * (1.1 + 0.2 * math.sin(self.zeit * 4))), GUT, 80)
            pygame.draw.aacircle(f, GUT, zp, max(6, int(s.block * 0.36 * r)))
            self.kugel(kugel, max(5, int(s.kugel_radius * r)), AKZENT)
            info = [("Geschafft", str(s.geschafft))]
        elif isinstance(s, logik.Zielscheibe):
            zx, zy = self.punkt(*s.ziel)
            zr = int(s.radius * r)
            self.licht((zx, zy), int(zr * 1.6), VIOLETT, 30)
            for j, ff in enumerate((1.0, 0.66, 0.33)):
                pygame.draw.aacircle(f, mischen(KARTE_HELL, VIOLETT, 0.25 + j * 0.3), (zx, zy), max(4, int(zr * ff)))
            if s.fortschritt > 0:
                rect = pygame.Rect(0, 0, 2 * zr + 18, 2 * zr + 18)
                rect.center = (zx, zy)
                pygame.draw.arc(f, GUT, rect, math.pi / 2, math.pi / 2 + 2 * math.pi * min(1.0, s.fortschritt), 7)
            self.kugel(kugel, max(10, r // 22), TEXT)
            info = [("Treffer", str(s.treffer))]
        elif isinstance(s, logik.Slalom):
            dicke = max(6, int(r * 0.035))
            for ty, mitte, status in s.tore:
                yy = cy + int(ty * r)
                farbe_tor = {None: WARN, "durch": GUT, "treffer": BROCKEN}[status]
                l0, l1 = cx + int((mitte - s.luecke / 2) * r), cx + int((mitte + s.luecke / 2) * r)
                pygame.draw.line(f, farbe_tor, (cx - r - 10, yy), (l0, yy), dicke)
                pygame.draw.line(f, farbe_tor, (l1, yy), (cx + r + 10, yy), dicke)
                for x in (l0, l1):
                    pygame.draw.aacircle(f, mischen(farbe_tor, (255, 255, 255), 0.4), (x, yy), dicke)
            abdecken = True
            self.kugel(kugel, max(10, int(s.kugel_radius * r)), AKZENT)
            info = [("Leben", "●" * max(0, s.leben - s.treffer) + "○" * min(s.leben, s.treffer)),
                    ("Durch", str(s.durch)), ("Serie", str(s.serie))]
        else:
            zx, zy = self.punkt(*s.ziel)
            spur = [self.punkt(*spurpunkt(s, -k * 0.05)) for k in range(14)]
            for k in range(len(spur) - 1):
                pygame.draw.line(f, mischen(KARTE, ROSA, 0.6 * (1 - k / len(spur))), spur[k], spur[k + 1], 4)
            nah = math.dist(self.wert, s.ziel) <= s.radius
            self.licht((zx, zy), int(s.radius * r * 1.5), GUT if nah else ROSA, 55)
            pygame.draw.aacircle(f, GUT if nah else ROSA, (zx, zy), int(s.radius * r), 3)
            pygame.draw.aacircle(f, ROSA, (zx, zy), max(5, r // 40))
            self.kugel(kugel, max(10, r // 22), TEXT)
            info = [("Dran", f"{s.zeit_nah:.1f} s"), ("Serie", f"{s.serie:.1f} s")]
        if abdecken:
            f.blit(self.feldrand(), self.wackel_xy)
        pygame.draw.aacircle(f, mischen(LINIE, farbe, 0.35), (cx, cy), r, 3)
        self.zeichne_anzeige(name, farbe, info)
        if self.countdown > 0:
            zahl = math.ceil(self.countdown)
            anteil = self.countdown - (zahl - 1)          # 1 → 0 innerhalb jeder Sekunde
            bild = pygame.transform.smoothscale_by(self.textbild(str(zahl), 0.2, TEXT, True), 0.75 + 0.45 * anteil)
            bild.set_alpha(int(255 * min(1.0, anteil * 2.5)))
            self.licht((cx, cy), int(r * 0.5), farbe, int(50 * anteil))
            f.blit(bild, bild.get_rect(center=(cx, cy)))
            self.text("Ruhig stehen – gleich geht's los", 0.028, GEDAEMPFT, (cx, cy + int(h * 0.15)))

    def zeichne_anzeige(self, name: str, farbe, info) -> None:
        """Leiste oben: Spielname mit Stufe, Werte, Punkte, Zeitbalken."""
        b, h = self.fenster.get_size()
        s = self.spiel
        rand = int(h * 0.04)
        y = int(h * 0.06)
        rect = self.text(name, 0.038, TEXT, (rand, y - int(h * 0.012)), fett=True, anker="midleft")
        self.text(logik.STUFEN[self.stufe], 0.02, STUFEN_FARBEN[self.stufe], (rand, rect.bottom + int(h * 0.012)),
                  anker="midleft", fett=True)
        anteil = max(0.0, 1 - s.zeit / s.dauer)
        balken = pygame.Rect(rand, int(h * 0.125), b - 2 * rand, max(4, int(h * 0.006)))
        pygame.draw.rect(self.fenster, KARTE_HELL, balken, border_radius=balken.height)
        voll = balken.copy()
        voll.width = int(balken.width * anteil)
        if voll.width > 0:
            pygame.draw.rect(self.fenster, WARN if anteil < 0.15 else farbe, voll, border_radius=balken.height)
            self.licht(voll.midright, int(h * 0.02), farbe, 60)
        chips = [("Zeit", f"{max(0.0, s.dauer - s.zeit):.0f} s")] + info
        breite = int(h * 0.17)
        x = b // 2 - (len(chips) * breite) // 2
        for titel, wert in chips:
            self.text(titel.upper(), 0.016, GEDAEMPFT, (x + breite // 2, int(h * 0.04)))
            self.text(wert, 0.032, TEXT, (x + breite // 2, int(h * 0.075)), fett=True)
            x += breite
        # Punkte rechts oben, springen kurz bei jeder Änderung
        bild = self.textbild(str(s.punkte + self.bonus), 0.05, farbe, True)
        if self.punkte_puls > 0:
            bild = pygame.transform.smoothscale_by(bild, 1 + 0.25 * self.punkte_puls)
        rect = self.fenster.blit(bild, bild.get_rect(midright=(b - rand, y - int(h * 0.005))))
        if self.kombo >= 2 and self.zeit - self.kombo_zeit < 3.0:   # Kombo-Plakette links neben den Punkten
            rest = 1 - (self.zeit - self.kombo_zeit) / 3.0
            plakette = self.textbild(f"KOMBO x{self.kombo}", 0.022, STERN, True)
            pr = plakette.get_rect(midright=(rect.left - int(h * 0.025), y))
            rahmen = pr.inflate(int(h * 0.03), int(h * 0.016))
            pygame.draw.rect(self.fenster, mischen(KARTE, STERN, 0.18), rahmen, border_radius=rahmen.height // 2)
            unten = pygame.Rect(rahmen.x + 6, rahmen.bottom - 4, int((rahmen.width - 12) * rest), 2)
            pygame.draw.rect(self.fenster, STERN, unten)
            self.fenster.blit(plakette, pr)
        self.text("PUNKTE", 0.016, GEDAEMPFT, (b - rand, y + int(h * 0.035)), anker="midright")

    # Ergebnis -----------------------------------------------------------------------------
    def zeichne_ergebnis(self) -> None:
        if self.auswertung is not None:
            self.zeichne_auswertung()
            return
        b, h = self.fenster.get_size()
        e = self.ergebnis or {}
        farbe = next((s[3] for s in SPIELE if s[0] == e.get("spiel")), AKZENT)
        seit = self.zeit - getattr(self, "ergebnis_seit", self.zeit - 10)
        zaehler = int(e.get("punkte", 0) * min(1.0, seit / 0.9))          # Punkte zählen hoch
        self.text(f"{self.profile.aktueller['name']}  ·  {e.get('spiel', '')}  ·  {e.get('stufe', '')}", 0.03, GEDAEMPFT,
                  (b // 2, int(h * 0.17)))
        self.licht((b // 2, int(h * 0.28)), int(h * 0.22), farbe, 45)
        self.text(str(zaehler), 0.13, TEXT, (b // 2, int(h * 0.28)), fett=True)
        if e.get("bonus"):
            self.text(f"davon {e['bonus']} Bonus aus Kombos und Serien", 0.019, GEDAEMPFT, (b // 2, int(h * 0.41)))
        rect = self.text("Neuer Bestwert!" if self.neuer_bestwert else "Punkte", 0.03,
                         STERN if self.neuer_bestwert else GEDAEMPFT, (b // 2, int(h * 0.375)), fett=self.neuer_bestwert)
        if self.neuer_bestwert:
            for x in (rect.x - int(h * 0.03), rect.right + int(h * 0.03)):
                stern(self.fenster, (x, rect.centery), int(h * 0.016), STERN, self.zeit)
        werte = [("Ruhe", f"{e.get('ruhe', 0)}", "von 100"), ("Größter Ausschlag", f"{e.get('max_ausschlag', 0)}", ""),
                 ("Dauer", f"{e.get('sekunden', 0)}", "Sekunden")]
        kb, kh, ab = int(h * 0.27), int(h * 0.15), int(h * 0.025)
        x0 = b // 2 - (3 * kb + 2 * ab) // 2
        for i, (titel, wert, einheit) in enumerate(werte):
            auf = min(1.0, max(0.0, (seit - 0.15 * i) / 0.4))              # Karten gleiten nacheinander herein
            rect = pygame.Rect(x0 + i * (kb + ab), int(h * 0.44 + (1 - auf) ** 2 * h * 0.05), kb, kh)
            self.karte(rect, mischen(GRUND_UNTEN, KARTE, auf), mischen(GRUND_UNTEN, LINIE, auf))
            a = int(255 * auf)
            self.text(titel, 0.02, GEDAEMPFT, (rect.centerx, rect.y + int(kh * 0.22)), alpha=a)
            self.text(wert, 0.05, TEXT, (rect.centerx, rect.y + int(kh * 0.55)), fett=True, alpha=a)
            if einheit:
                self.text(einheit, 0.017, GEDAEMPFT, (rect.centerx, rect.y + int(kh * 0.84)), alpha=a)
        rect = pygame.Rect(x0, int(h * 0.62), 3 * kb + 2 * ab, int(h * 0.16))
        self.karte(rect)
        self.text("Wohin du gekippt hast", 0.018, GEDAEMPFT, (rect.centerx, rect.y + int(h * 0.022)))
        paare = [("Links", e.get("links_s", 0), "Rechts", e.get("rechts_s", 0)),
                 ("Vorne", e.get("vorne_s", 0), "Hinten", e.get("hinten_s", 0))]
        for j, (a_name, a, b_name, bb) in enumerate(paare):
            y = rect.y + int(rect.height * (0.45 + j * 0.32))
            summe = (a or 0) + (bb or 0)
            anteil = 0.5 if summe <= 0 else a / summe
            anteil = 0.5 + (anteil - 0.5) * min(1.0, seit / 0.8)
            innen = pygame.Rect(rect.x + int(rect.width * 0.22), y - int(h * 0.008), int(rect.width * 0.56),
                                int(h * 0.016))
            pygame.draw.rect(self.fenster, KARTE_HELL, innen, border_radius=innen.height)
            links = innen.copy()
            links.width = int(innen.width * anteil)
            pygame.draw.rect(self.fenster, farbe, links, border_radius=innen.height)
            pygame.draw.line(self.fenster, TEXT, (innen.centerx, innen.y - 4), (innen.centerx, innen.bottom + 4), 2)
            self.text(f"{a_name}  {a} s", 0.02, TEXT, (innen.x - int(h * 0.02), y), anker="midright")
            self.text(f"{bb} s  {b_name}", 0.02, TEXT, (innen.right + int(h * 0.02), y), anker="midleft")


    # Einstellungen ------------------------------------------------------------------------
    DAUERN = (30, 45, 60, 90, 120)

    def einstellungen_oeffnen(self) -> None:
        self.zustand = "einstellungen"
        self.blende = 1.0

    def einstellungszeilen(self) -> list[tuple[str, str, str]]:
        """(Titel, Wert als Text, Art) – Art: schalter, wert oder aktion."""
        a = self.auf
        return [("Links/rechts umdrehen", "an" if a.x_umkehren else "aus", "schalter"),
                ("Vor/zurück umdrehen", "an" if a.y_umkehren else "aus", "schalter"),
                ("Achsen tauschen", "an" if a.tauschen else "aus", "schalter"),
                ("Empfindlichkeit", f"{a.empfindlichkeit:.1f}×", "wert"),
                ("Spieldauer", f"{self.dauer:.0f} s", "wert"),
                ("Musik", "an" if self.ton.musik_an else "aus", "schalter"),
                ("Töne", "an" if self.ton.effekte_an else "aus", "schalter"),
                ("Nullpunkt jetzt setzen", "", "aktion")]

    def einstellung_taste(self, k: int) -> None:
        zeilen = self.einstellungszeilen()
        if k == pygame.K_UP:
            self.einst_wahl = (self.einst_wahl - 1) % len(zeilen)
            self.ton.spielen("klick", 0.6)
            return
        if k == pygame.K_DOWN:
            self.einst_wahl = (self.einst_wahl + 1) % len(zeilen)
            self.ton.spielen("klick", 0.6)
            return
        if k not in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_LEFT, pygame.K_RIGHT):
            return
        richtung = -1 if k == pygame.K_LEFT else 1
        i, a = self.einst_wahl, self.auf
        if i in (0, 1, 2):
            feld = ("x_umkehren", "y_umkehren", "tauschen")[i]
            setattr(a, feld, not getattr(a, feld))
            config.speichern("aufbereitung", {feld: getattr(a, feld)})
        elif i == 3:
            a.empfindlichkeit = round(max(0.5, min(2.5, a.empfindlichkeit + 0.1 * richtung)), 1)
            config.speichern("aufbereitung", {"empfindlichkeit": a.empfindlichkeit})
        elif i == 4:
            dauern = self.DAUERN
            j = min(range(len(dauern)), key=lambda n: abs(dauern[n] - self.dauer))
            self.dauer = float(dauern[(j + richtung) % len(dauern)])
            config.speichern("spiel", {"dauer": self.dauer})
        elif i == 5:
            self.ton.musik_an = not self.ton.musik_an
            self.ton_speichern()
        elif i == 6:
            self.ton.effekte_an = not self.ton.effekte_an
            self.ton_speichern()
        else:
            self.auf.kalibrieren(*self.roh)
            self.melden("Nullpunkt gesetzt")
        self.ton.spielen("klick")

    def einstellungsflaechen(self) -> list[pygame.Rect]:
        b, h = self.fenster.get_size()
        breite, hoehe, abstand = int(b * 0.36), int(h * 0.068), int(h * 0.012)
        x = int(b * 0.08)
        y0 = int(h * 0.2)
        return [pygame.Rect(x, y0 + i * (hoehe + abstand), breite, hoehe) for i in range(len(self.einstellungszeilen()))]

    def knopf_training(self) -> pygame.Rect:
        b, h = self.fenster.get_size()
        rect = pygame.Rect(0, 0, int(h * 0.24), int(h * 0.05))
        rect.midright = (b - int(h * 0.04), h - int(h * 0.1))
        return rect

    def knopf_einstellungen(self) -> pygame.Rect:
        b, h = self.fenster.get_size()
        rect = pygame.Rect(0, 0, int(h * 0.26), int(h * 0.05))
        rect.midleft = (int(h * 0.04), h - int(h * 0.1))
        return rect

    def zeichne_einstellungen(self) -> None:
        b, h = self.fenster.get_size()
        self.text("Einstellungen", 0.045, TEXT, (int(b * 0.08), int(h * 0.15)), fett=True, anker="midleft")
        for i, (rect, (titel, wert, art)) in enumerate(zip(self.einstellungsflaechen(), self.einstellungszeilen())):
            gewaehlt = i == self.einst_wahl
            self.karte(rect, KARTE_HELL if gewaehlt else KARTE, AKZENT if gewaehlt else LINIE, rect.height // 2, 2 if gewaehlt else 1)
            self.text(titel, 0.026, TEXT, (rect.x + int(h * 0.03), rect.centery), anker="midleft", fett=gewaehlt)
            if art == "schalter":
                an = wert == "an"
                schalter = pygame.Rect(0, 0, int(rect.height * 1.4), int(rect.height * 0.56))
                schalter.midright = (rect.right - int(h * 0.025), rect.centery)
                pygame.draw.rect(self.fenster, GUT if an else LINIE, schalter, border_radius=schalter.height // 2)
                knopf_x = schalter.right - schalter.height // 2 if an else schalter.x + schalter.height // 2
                pygame.draw.aacircle(self.fenster, TEXT, (knopf_x, schalter.centery), schalter.height // 2 - 3)
            elif art == "wert":
                self.text(f"‹  {wert}  ›", 0.026, AKZENT if gewaehlt else TEXT,
                          (rect.right - int(h * 0.03), rect.centery), anker="midright", fett=True)
            else:
                self.text("Enter", 0.02, GEDAEMPFT, (rect.right - int(h * 0.03), rect.centery), anker="midright")
        # Live-Vorschau der Neigung
        r = int(h * 0.27)
        cx, cy = int(b * 0.72), int(h * 0.5)
        self.licht((cx, cy), int(r * 1.1), AKZENT, 18)
        pygame.draw.circle(self.fenster, (20, 30, 48), (cx, cy), r)
        for k in (0.33, 0.66):
            pygame.draw.aacircle(self.fenster, LINIE, (cx, cy), int(r * k), 1)
        pygame.draw.aacircle(self.fenster, mischen(LINIE, AKZENT, 0.4), (cx, cy), r, 3)
        pygame.draw.line(self.fenster, LINIE, (cx - r, cy), (cx + r, cy))
        pygame.draw.line(self.fenster, LINIE, (cx, cy - r), (cx, cy + r))
        for text, pos in (("links", (cx - r - int(h * 0.015), cy)), ("rechts", (cx + r + int(h * 0.015), cy)),
                          ("vorne", (cx, cy - r - int(h * 0.025))), ("hinten", (cx, cy + r + int(h * 0.025)))):
            anker = {"links": "midright", "rechts": "midleft"}.get(text, "center")
            self.text(text, 0.02, GEDAEMPFT, pos, anker=anker)
        x, y = self.wert
        self.kugel((int(cx + max(-1, min(1, x)) * r), int(cy + max(-1, min(1, y)) * r)), max(10, r // 12), AKZENT)
        self.text("Live-Anzeige: Kipp nach links – der Punkt muss nach links wandern.", 0.021, GEDAEMPFT,
                  (cx, cy + r + int(h * 0.075)))
        self.text("Stimmt eine Richtung nicht, links die passende Umkehrung einschalten.", 0.021, GEDAEMPFT,
                  (cx, cy + r + int(h * 0.11)))

    def zeichne_popups(self) -> None:
        for text, x, y, alter, farbe, groesse in self.popups:
            px, py = self.punkt(x, y)
            py -= int(alter * self.fenster.get_height() * 0.08)
            alpha = int(255 * max(0.0, min(1.0, (1.2 - alter) * 2.5)))
            bild = self.textbild(text, 0.034, farbe, True)
            wachsen = groesse * (1.0 + 0.4 * max(0.0, 0.15 - alter) / 0.15)
            if abs(wachsen - 1) > 0.02:
                bild = pygame.transform.smoothscale_by(bild, wachsen)
            else:
                bild = bild.copy()
            bild.set_alpha(alpha)
            self.fenster.blit(bild, bild.get_rect(center=(px, py)))


    # Spieler ------------------------------------------------------------------------------
    def knopf_spieler(self) -> pygame.Rect:
        """Pille in der Kopfzeile mit Symbol und Namen des aktiven Spielers."""
        h = self.fenster.get_height()
        titel = self.textbild("Tiltworks", 0.04, TEXT, True)
        name = self.textbild(self.profile.aktueller["name"], 0.022, TEXT, True)
        hoehe = int(h * 0.05)
        rect = pygame.Rect(0, 0, hoehe + name.get_width() + int(h * 0.04), hoehe)
        rect.midleft = (int(h * 0.04) + int(h * 0.065) + titel.get_width() + int(h * 0.04), int(h * 0.06))
        return rect

    def spieler_oeffnen(self) -> None:
        self.zustand = "spieler"
        self.spieler_wahl = next(i for i, sp in enumerate(self.profile.spieler) if sp["id"] == self.profile.aktiv)
        self.loeschen_frage = ("", 0.0)
        self.blende = 1.0

    def spieler_anzahl_karten(self) -> int:
        return len(self.profile.spieler) + (1 if len(self.profile.spieler) < prof.MAX_SPIELER else 0)

    def spielerflaechen(self) -> list[pygame.Rect]:
        b, h = self.fenster.get_size()
        n = self.spieler_anzahl_karten()
        spalten = min(n, 5)
        breite, hoehe, abstand = int(h * 0.23), int(h * 0.27), int(h * 0.025)
        reihen = [spalten, n - spalten] if n > spalten else [n]
        y0 = int(h * 0.24) if len(reihen) == 2 else int(h * 0.34)
        flaechen = []
        for reihe, anzahl in enumerate(reihen):
            x0 = (b - (anzahl * breite + (anzahl - 1) * abstand)) // 2
            y = y0 + reihe * (hoehe + abstand)
            flaechen += [pygame.Rect(x0 + i * (breite + abstand), y, breite, hoehe) for i in range(anzahl)]
        return flaechen

    def spielerknoepfe(self) -> tuple[pygame.Rect, pygame.Rect]:
        b, h = self.fenster.get_size()
        bearbeiten = pygame.Rect(0, 0, int(h * 0.25), int(h * 0.055))
        loeschen = bearbeiten.copy()
        bearbeiten.midright = (b // 2 - int(h * 0.015), int(h * 0.86))
        loeschen.midleft = (b // 2 + int(h * 0.015), int(h * 0.86))
        return bearbeiten, loeschen

    def spieler_aktivieren(self, i: int) -> None:
        sp = self.profile.spieler[i]
        self.profile.aktiv = sp["id"]
        self.profile.speichern()
        self.bestwerte = prof.bestwerte(self.ergebnisse, self.profile, sp["id"])
        self.zustand = "menue"
        self.blende = 1.0
        self.ton.spielen("klick")
        self.melden(f"Hallo {sp['name']}!")

    def spieler_bearbeiten(self, i: int | None) -> None:
        """Editor öffnen: i = Index eines Spielers oder None für einen neuen."""
        if i is None:
            belegt = {sp["farbe"] for sp in self.profile.spieler}
            farbe = next((k for k in range(len(prof.FARBEN)) if k not in belegt), 0)
            symbol = prof.SYMBOLE[len(self.profile.spieler) % len(prof.SYMBOLE)]
            self.bearbeitung = {"id": None, "name": "", "symbol": symbol, "farbe": farbe}
        else:
            sp = self.profile.spieler[i]
            self.bearbeitung = {"id": sp["id"], "name": sp["name"], "symbol": sp["symbol"], "farbe": sp["farbe"]}
        self.zustand = "spieler_name"
        self.blende = 1.0
        pygame.key.start_text_input()

    def spieler_bearbeiten_ende(self, speichern_: bool) -> None:
        pygame.key.stop_text_input()
        e = self.bearbeitung
        if speichern_ and e is not None:
            if e["id"] is None:
                sp = self.profile.neu(e["name"], e["symbol"], e["farbe"])
                if sp is not None:
                    self.spieler_wahl = len(self.profile.spieler) - 1
            else:
                self.profile.aendern(e["id"], e["name"], e["symbol"], e["farbe"])
            self.profile.speichern()
            self.ton.spielen("erfolg")
        self.bearbeitung = None
        self.zustand = "spieler"
        self.blende = 1.0

    def spieler_text(self, text: str) -> None:
        if self.bearbeitung is not None:
            self.bearbeitung["name"] = (self.bearbeitung["name"] + prof.name_bereinigen(text) +
                                        (" " if text == " " else ""))[:prof.MAX_NAME]

    def spieler_loeschen(self, i: int) -> None:
        if i >= len(self.profile.spieler):
            return
        sp = self.profile.spieler[i]
        if len(self.profile.spieler) <= 1:
            self.melden("Der letzte Spieler bleibt")
            return
        sid, bis = self.loeschen_frage
        if sid != sp["id"] or self.zeit > bis:
            self.loeschen_frage = (sp["id"], self.zeit + 4.0)
            self.melden(f"Nochmal Entf: {sp['name']} wirklich löschen?", 4.0)
            return
        self.profile.loeschen(sp["id"])
        self.profile.speichern()
        self.loeschen_frage = ("", 0.0)
        self.bestwerte = prof.bestwerte(self.ergebnisse, self.profile, self.profile.aktiv)
        self.spieler_wahl = min(self.spieler_wahl, self.spieler_anzahl_karten() - 1)
        self.melden(f"{sp['name']} gelöscht")

    def spieler_taste(self, k: int) -> None:
        if self.zustand == "spieler_name":
            e = self.bearbeitung
            if k == pygame.K_ESCAPE:
                self.spieler_bearbeiten_ende(False)
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.spieler_bearbeiten_ende(True)
            elif k == pygame.K_BACKSPACE:
                e["name"] = e["name"][:-1]
            elif k in (pygame.K_LEFT, pygame.K_RIGHT):
                j = prof.SYMBOLE.index(e["symbol"]) + (1 if k == pygame.K_RIGHT else -1)
                e["symbol"] = prof.SYMBOLE[j % len(prof.SYMBOLE)]
                self.ton.spielen("klick", 0.6)
            elif k in (pygame.K_UP, pygame.K_DOWN):
                e["farbe"] = (e["farbe"] + (1 if k == pygame.K_DOWN else -1)) % len(prof.FARBEN)
                self.ton.spielen("klick", 0.6)
            return
        n = self.spieler_anzahl_karten()
        neu = self.spieler_wahl >= len(self.profile.spieler)
        if k == pygame.K_ESCAPE:
            self.zurueck()
        elif k in (pygame.K_LEFT, pygame.K_RIGHT):
            self.spieler_wahl = (self.spieler_wahl + (1 if k == pygame.K_RIGHT else -1)) % n
            self.ton.spielen("klick", 0.6)
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if neu:
                self.spieler_bearbeiten(None)
            else:
                self.spieler_aktivieren(self.spieler_wahl)
        elif k in (pygame.K_b, pygame.K_F2) and not neu:
            self.spieler_bearbeiten(self.spieler_wahl)
        elif k in (pygame.K_DELETE, pygame.K_BACKSPACE) and not neu:
            self.spieler_loeschen(self.spieler_wahl)

    def spieler_klick(self, pos) -> None:
        if self.zustand == "spieler_name":
            symbole, farben, speichern_, abbrechen = self.editorflaechen()
            for i, rect in enumerate(symbole):
                if rect.collidepoint(pos):
                    self.bearbeitung["symbol"] = prof.SYMBOLE[i]
            for i, rect in enumerate(farben):
                if rect.collidepoint(pos):
                    self.bearbeitung["farbe"] = i
            if speichern_.collidepoint(pos):
                self.spieler_bearbeiten_ende(True)
            elif abbrechen.collidepoint(pos):
                self.spieler_bearbeiten_ende(False)
            return
        for i, rect in enumerate(self.spielerflaechen()):
            if rect.collidepoint(pos):
                self.spieler_wahl = i
                self.spieler_taste(pygame.K_RETURN)
                return
        bearbeiten, loeschen = self.spielerknoepfe()
        if bearbeiten.collidepoint(pos):
            self.spieler_taste(pygame.K_b)
        elif loeschen.collidepoint(pos):
            self.spieler_taste(pygame.K_DELETE)

    def zeichne_spieler(self) -> None:
        b, h = self.fenster.get_size()
        self.text("Wer spielt?", 0.05, TEXT, (b // 2, int(h * 0.12)), fett=True)
        self.text("Jeder Spieler hat eigene Bestwerte und eigenen Fortschritt", 0.024, GEDAEMPFT, (b // 2, int(h * 0.175)))
        for i, rect in enumerate(self.spielerflaechen()):
            t = self.spieler_hervor[i]
            r = rect.inflate(int(rect.width * 0.05 * t), int(rect.height * 0.05 * t))
            r.y -= int(h * 0.01 * t)
            if i >= len(self.profile.spieler):                  # „Neuer Spieler“
                farbe = mischen(GEDAEMPFT, AKZENT, t)
                self.karte(r, mischen(KARTE, KARTE_HELL, t), mischen(LINIE, AKZENT, t), 22, 2)
                mitte = (r.centerx, r.y + int(r.height * 0.38))
                rad = int(h * 0.065)
                for k in range(24):                              # gestrichelter Kreis
                    w0, w1 = k * math.tau / 24, (k + 0.55) * math.tau / 24
                    pygame.draw.arc(self.fenster, farbe, (mitte[0] - rad, mitte[1] - rad, 2 * rad, 2 * rad), w0, w1, 3)
                d = int(rad * 0.45)
                pygame.draw.line(self.fenster, farbe, (mitte[0] - d, mitte[1]), (mitte[0] + d, mitte[1]), 5)
                pygame.draw.line(self.fenster, farbe, (mitte[0], mitte[1] - d), (mitte[0], mitte[1] + d), 5)
                self.text("Neuer Spieler", 0.028, TEXT, (r.centerx, r.y + int(r.height * 0.72)), fett=True)
                continue
            sp = self.profile.spieler[i]
            farbe = prof.FARBEN[sp["farbe"]]
            if t > 0.02:
                self.licht(r.center, int(r.width * 0.8), farbe, int(40 * t))
            self.karte(r, mischen(KARTE, KARTE_HELL, t), mischen(LINIE, farbe, t), 22, 2)
            schweben = math.sin(self.zeit * 2.4 + i) * h * 0.006 * t
            spieler_avatar(self.fenster, sp, (r.centerx, int(r.y + r.height * 0.38 + schweben)), int(h * 0.068 * (1 + 0.08 * t)))
            self.text(sp["name"], 0.03, TEXT, (r.centerx, r.y + int(r.height * 0.72)), fett=True)
            anzahl = prof.runden(self.ergebnisse, self.profile, sp["id"])
            self.text("noch keine Runde" if anzahl == 0 else f"{anzahl} Runde{'n' if anzahl != 1 else ''}", 0.019,
                      GEDAEMPFT, (r.centerx, r.y + int(r.height * 0.86)))
            if sp["id"] == self.profile.aktiv:
                pille = self.text("spielt", 0.016, farbe, (r.right - int(h * 0.02), r.y + int(h * 0.02)), anker="topright",
                                  fett=True)
                pygame.draw.aacircle(self.fenster, farbe, (pille.x - int(h * 0.012), pille.centery), max(3, int(h * 0.005)))
        if self.spieler_wahl < len(self.profile.spieler):
            for rect, titel, farbe in zip(self.spielerknoepfe(), ("Bearbeiten  (B)", "Löschen  (Entf)"), (AKZENT, FEHLER)):
                ueber = rect.collidepoint(pygame.mouse.get_pos())
                self.karte(rect, mischen(KARTE, farbe, 0.2 if ueber else 0.08), farbe if ueber else LINIE, rect.height // 2)
                self.text(titel, 0.022, TEXT, rect.center)

    def editorflaechen(self) -> tuple[list[pygame.Rect], list[pygame.Rect], pygame.Rect, pygame.Rect]:
        b, h = self.fenster.get_size()
        g, abstand = int(h * 0.075), int(h * 0.018)
        x0 = (b - (len(prof.SYMBOLE) * g + (len(prof.SYMBOLE) - 1) * abstand)) // 2
        symbole = [pygame.Rect(x0 + i * (g + abstand), int(h * 0.58), g, g) for i in range(len(prof.SYMBOLE))]
        f = int(h * 0.05)
        x0 = (b - (len(prof.FARBEN) * f + (len(prof.FARBEN) - 1) * abstand * 2)) // 2
        farben = [pygame.Rect(x0 + i * (f + abstand * 2), int(h * 0.71), f, f) for i in range(len(prof.FARBEN))]
        speichern_ = pygame.Rect(0, 0, int(h * 0.25), int(h * 0.058))
        abbrechen = speichern_.copy()
        speichern_.midleft = (b // 2 + int(h * 0.015), int(h * 0.85))
        abbrechen.midright = (b // 2 - int(h * 0.015), int(h * 0.85))
        return symbole, farben, speichern_, abbrechen

    def zeichne_spieler_bearbeiten(self) -> None:
        b, h = self.fenster.get_size()
        e = self.bearbeitung
        if e is None:
            return
        farbe = prof.FARBEN[e["farbe"]]
        self.text("Neuer Spieler" if e["id"] is None else "Spieler bearbeiten", 0.045, TEXT, (b // 2, int(h * 0.12)), fett=True)
        mitte = (b // 2, int(h * 0.3))
        self.licht(mitte, int(h * 0.2), farbe, 45)
        spieler_avatar(self.fenster, e, (mitte[0], int(mitte[1] + math.sin(self.zeit * 2.4) * h * 0.006)), int(h * 0.1))
        feld = pygame.Rect(0, 0, int(h * 0.62), int(h * 0.075))
        feld.center = (b // 2, int(h * 0.47))
        self.karte(feld, KARTE_HELL, farbe, feld.height // 2, 2)
        if e["name"]:
            rect = self.text(e["name"], 0.036, TEXT, feld.center, fett=True)
        else:
            rect = self.text("Name eintippen", 0.03, GEDAEMPFT, feld.center)
            rect.width = 0
            rect.x = feld.centerx - self.textbild("Name eintippen", 0.03, GEDAEMPFT).get_width() // 2
        if int(self.zeit * 2) % 2 == 0:
            x = rect.right + 4 if e["name"] else rect.x - 4
            pygame.draw.line(self.fenster, farbe, (x, feld.centery - int(h * 0.02)), (x, feld.centery + int(h * 0.02)), 2)
        self.text(f"{len(e['name'])}/{prof.MAX_NAME}", 0.016, GEDAEMPFT, (feld.right - int(h * 0.025), feld.centery),
                  anker="midright")
        symbole, farben, speichern_, abbrechen = self.editorflaechen()
        self.text("Symbol  (← →)", 0.019, GEDAEMPFT, (b // 2, symbole[0].y - int(h * 0.025)))
        for art, rect in zip(prof.SYMBOLE, symbole):
            gewaehlt = art == e["symbol"]
            self.karte(rect, mischen(KARTE, farbe, 0.3) if gewaehlt else KARTE, farbe if gewaehlt else LINIE,
                       rect.height // 4, 2 if gewaehlt else 1)
            spielersymbol(self.fenster, art, rect.center, int(rect.height * 0.3), farbe if gewaehlt else GEDAEMPFT,
                          mischen(KARTE, farbe, 0.3) if gewaehlt else KARTE)
        self.text("Farbe  (↑ ↓)", 0.019, GEDAEMPFT, (b // 2, farben[0].y - int(h * 0.025)))
        for i, rect in enumerate(farben):
            if i == e["farbe"]:
                pygame.draw.aacircle(self.fenster, TEXT, rect.center, rect.width // 2 + 5, 2)
            pygame.draw.aacircle(self.fenster, prof.FARBEN[i], rect.center, rect.width // 2 - 2)
        for rect, titel, akzent in ((abbrechen, "Abbrechen  (Esc)", LINIE), (speichern_, "Speichern  (Enter)", farbe)):
            ueber = rect.collidepoint(pygame.mouse.get_pos())
            self.karte(rect, mischen(KARTE, akzent, 0.25 if ueber or akzent is farbe else 0.08), akzent, rect.height // 2, 2)
            self.text(titel, 0.022, TEXT, rect.center, fett=akzent is farbe)

    # Training -----------------------------------------------------------------------------
    ART_TEXT = {"halten": "Halten", "wechsel": "Wechsel", "nachfahren": "Nachfahren"}

    def training_oeffnen(self) -> None:
        self.zustand = "training_wahl"
        self.blende = 1.0

    def training_schritt(self, s: logik.Training, dt: float) -> None:
        vorher_phase = s.phase
        fertig_uebung = s.schritt(dt, *self.wert)
        if s.phase == "vorbereiten" and not fertig_uebung:
            zahl = math.ceil(s.rest)
            if zahl <= 3 and zahl != self.letzte_zahl:
                self.ton.spielen("countdown")
            self.letzte_zahl = zahl
        elif vorher_phase == "vorbereiten" and s.phase == "uebung":
            self.ton.spielen("los")
            self.letzte_zahl = 9
        if fertig_uebung:
            name, _, prozent = s.ergebnisse[-1]
            farbe = GUT if prozent >= 70 else (WARN if prozent >= 40 else BROCKEN)
            self.popup(f"{prozent} %", (0.0, -0.15), farbe, 1.4)
            self.funken_spruehen((0.0, 0.0), farbe, 40 if prozent >= 70 else 18, 1.3)
            self.blitz = (farbe, 0.12)
            self.ton.spielen("kombo" if prozent >= 85 else "erfolg" if prozent >= 50 else "klick")
            self.letzte_zahl = 9
        if s.fertig:
            self.beenden_spiel()
            return
        self.kugel_anzeige[0] = annaehern(self.kugel_anzeige[0], self.wert[0], dt, 30)
        self.kugel_anzeige[1] = annaehern(self.kugel_anzeige[1], self.wert[1], dt, 30)

    def haltungsflaechen(self) -> list[pygame.Rect]:
        b, h = self.fenster.get_size()
        abstand = int(h * 0.025)
        breite = min(int((b * 0.88 - 3 * abstand) / 4), int(h * 0.36))
        hoehe = int(h * 0.46)
        x0 = (b - 4 * breite - 3 * abstand) // 2
        return [pygame.Rect(x0 + i * (breite + abstand), int(h * 0.2), breite, hoehe) for i in range(4)]

    def zeichne_training_wahl(self) -> None:
        b, h = self.fenster.get_size()
        self.text("Training", 0.05, TEXT, (b // 2, int(h * 0.1)), fett=True)
        self.text("Wähle eine Haltung – sechs geführte Übungen mit Anleitung und Auswertung", 0.024, GEDAEMPFT,
                  (b // 2, int(h * 0.155)))
        werte = logik.STUFEN_WERTE["Training"][self.stufe]
        minuten = 6 * (werte["dauer_uebung"] + 8) / 60
        for i, (rect, (name, (info, uebungen))) in enumerate(zip(self.haltungsflaechen(), logik.HALTUNGEN.items())):
            t = self.haltung_hervor[i]
            r = rect.inflate(int(rect.width * 0.04 * t), int(rect.height * 0.04 * t))
            r.y -= int(h * 0.012 * t)
            if t > 0.02:
                self.licht(r.center, int(r.width * 0.8), AKZENT, int(36 * t))
            self.karte(r, mischen(KARTE, KARTE_HELL, t), mischen(LINIE, AKZENT, t), 22, 2)
            figur(self.fenster, uebungen[1].figur if t > 0.5 else uebungen[0].figur,
                  pygame.Rect(r.x + int(r.width * 0.1), r.y + int(r.height * 0.06), int(r.width * 0.8), int(r.height * 0.46)),
                  mischen(GEDAEMPFT, AKZENT, 0.4 + 0.6 * t), self.zeit * (0.4 + t))
            self.text(name, 0.034, TEXT, (r.centerx, r.y + int(r.height * 0.64)), fett=True)
            zeilen = umbrechen(self.schrift(0.018), info, r.width - int(h * 0.05))
            for k, zeile in enumerate(zeilen[:2]):
                self.text(zeile, 0.018, GEDAEMPFT, (r.centerx, r.y + int(r.height * (0.73 + 0.055 * k))))
            arten = [sum(1 for u in uebungen if u.art == a) for a in ("halten", "wechsel", "nachfahren")]
            self.text(f"{len(uebungen)} Übungen · ca. {minuten:.0f} min", 0.019, mischen(GEDAEMPFT, AKZENT, t),
                      (r.centerx, r.bottom - int(h * 0.05)), fett=True)
            self.text(f"{arten[0]} Halten · {arten[1]} Wechsel · {arten[2]} Nachfahren", 0.016, GEDAEMPFT,
                      (r.centerx, r.bottom - int(h * 0.024)))
            best = self.bestwerte.get((f"Training {name}", logik.STUFEN[self.stufe]))
            if best:
                self.text(f"{best} %", 0.02, STERN, (r.right - int(h * 0.02), r.y + int(h * 0.016)), anker="topright", fett=True)
        # Stufe
        flaechen = self.stufenflaechen()
        y = int(h * 0.75)
        for i, rect in enumerate(flaechen):
            rect = rect.copy()
            rect.centery = y
            gewaehlt = i == self.stufe
            farbe = STUFEN_FARBEN[i]
            self.karte(rect, mischen(KARTE, farbe, 0.3) if gewaehlt else KARTE, farbe if gewaehlt else LINIE, rect.height // 2,
                       2 if gewaehlt else 1)
            self.text(logik.STUFEN[i], 0.022, TEXT if gewaehlt else GEDAEMPFT, rect.center, fett=gewaehlt)
        sek = werte["dauer_uebung"]
        self.text(f"{sek:.0f} s je Übung · Zielkreis {'groß' if self.stufe == 0 else 'mittel' if self.stufe == 1 else 'klein'}",
                  0.02, GEDAEMPFT, (b // 2, y + int(h * 0.055)))
        puls = 0.5 + 0.5 * math.sin(self.zeit * 2.2)
        self.text(f"Enter oder Klick: {list(logik.HALTUNGEN)[self.haltung_wahl]} starten", 0.024,
                  mischen(GEDAEMPFT, TEXT, puls), (b // 2, int(h * 0.87)))

    def zeichne_training(self) -> None:
        f = self.fenster
        b, h = f.get_size()
        s: logik.Training = self.spiel
        u = s.uebung
        cx, cy, r = self.feld()
        # Kopf: Übung, Name, Anleitung
        self.text(f"Übung {s.index + 1} von {len(s.programm)}  ·  {s.haltung}  ·  {self.ART_TEXT[u.art]}", 0.02,
                  GEDAEMPFT, (b // 2, int(h * 0.045)))
        self.text(u.name, 0.048, TEXT, (b // 2, int(h * 0.1)), fett=True)
        for k, zeile in enumerate(umbrechen(self.schrift(0.027), u.anleitung, int(b * 0.62))[:2]):
            self.text(zeile, 0.027, mischen(GEDAEMPFT, TEXT, 0.6), (b // 2, int(h * (0.16 + 0.042 * k))))
        # Links: Figur
        karte = pygame.Rect(int(b * 0.04), int(h * 0.28), int(b * 0.22), int(h * 0.5))
        self.karte(karte, KARTE, LINIE, 22)
        figur(f, u.figur, karte.inflate(-int(h * 0.05), -int(h * 0.12)).move(0, -int(h * 0.02)), AKZENT,
              self.zeit if s.phase == "uebung" else self.zeit * 0.3)
        self.text(self.ART_TEXT[u.art], 0.02, GEDAEMPFT, (karte.centerx, karte.bottom - int(h * 0.04)))
        # Mitte: Spielfeld
        feldbild = self.spielfeld()
        self.licht((cx, cy), int(r * 1.2), AKZENT, 16)
        f.blit(feldbild, feldbild.get_rect(center=(cx, cy)))
        vorbereiten = s.phase == "vorbereiten"
        t_jetzt = max(0.0, s.phase_zeit - s.vorbereitung)
        # Bahn bzw. Wechselziele andeuten
        if u.art == "nachfahren":
            punkte = [self.punkt(*u.ziel_bei(k * u.takt / 80)) for k in range(81)]
            pygame.draw.aalines(f, mischen(KARTE, AKZENT, 0.45), False, punkte)
        elif u.art == "wechsel":
            for seite in (-1, 1):
                zx, zy = (seite * u.ziel[0], u.ziel[1]) if u.ziel[0] else (0.0, seite * u.ziel[1])
                pygame.draw.aacircle(f, mischen(KARTE, AKZENT, 0.35), self.punkt(zx, zy), int(s.radius * r), 2)
        zx, zy = s.ziel if not vorbereiten else u.ziel_bei(0.0)
        zp = self.punkt(zx, zy)
        innen = math.dist(self.wert, (zx, zy)) <= s.radius and not vorbereiten
        ring = GUT if innen else (AKZENT if vorbereiten else WARN)
        self.licht(zp, int(s.radius * r * 1.6), ring, 45 if innen else 22)
        pygame.draw.aacircle(f, ring, zp, int(s.radius * r), max(3, r // 60))
        if u.art != "halten":
            pygame.draw.aacircle(f, ring, zp, max(4, r // 45))
        self.kugel((int(cx + self.kugel_anzeige[0] * r), int(cy + self.kugel_anzeige[1] * r)), max(9, r // 16), TEXT)
        pygame.draw.aacircle(f, mischen(LINIE, AKZENT, 0.35), (cx, cy), r, 3)
        # Restzeit-Ring um das Feld
        anteil = s.rest / (s.vorbereitung if vorbereiten else s.dauer_uebung)
        bogen = pygame.Rect(0, 0, 2 * r + int(h * 0.05), 2 * r + int(h * 0.05))
        bogen.center = (cx, cy)
        pygame.draw.arc(f, KARTE_HELL, bogen, 0, 2 * math.pi, max(4, int(h * 0.008)))
        if anteil > 0:
            pygame.draw.arc(f, WARN if vorbereiten else AKZENT, bogen, math.pi / 2, math.pi / 2 + 2 * math.pi * anteil,
                            max(4, int(h * 0.008)))
        if vorbereiten:
            schleier = self.zwischengespeichert(f"trainingsschleier{r}", lambda: self._kreisschleier(r))
            f.blit(schleier, schleier.get_rect(center=(cx, cy)))
            if s.rest <= 3.0:
                zahl = math.ceil(s.rest)
                anteil_s = s.rest - (zahl - 1)
                self.text("Start in", 0.03, GEDAEMPFT, (cx, cy - int(r * 0.42)))
                bild = pygame.transform.smoothscale_by(self.textbild(str(zahl), 0.16, TEXT, True), 0.8 + 0.35 * anteil_s)
                f.blit(bild, bild.get_rect(center=(cx, cy + int(r * 0.05))))
            else:
                self.text("Bereit machen", 0.034, TEXT, (cx, cy - int(r * 0.12)), fett=True)
                self.text("Anleitung lesen, Haltung einnehmen", 0.021, GEDAEMPFT, (cx, cy + int(r * 0.1)))
        minuten, sekunden = divmod(int(math.ceil(s.rest if not vorbereiten else s.dauer_uebung)), 60)
        self.text(f"{minuten:02d}:{sekunden:02d}", 0.04, TEXT, (cx, cy + r + int(h * 0.075)), fett=True)
        if not vorbereiten and t_jetzt > 0.5:
            wert = s.prozent_jetzt
            self.text(f"{wert} % im Ziel", 0.022, GUT if wert >= 70 else WARN, (cx, cy + r + int(h * 0.115)))
        # Rechts: Übungsliste
        liste = pygame.Rect(int(b * 0.74), int(h * 0.28), int(b * 0.22), int(h * 0.5))
        self.karte(liste, KARTE, LINIE, 22)
        zeile_h = (liste.height - int(h * 0.04)) // len(s.programm)
        for i, ue in enumerate(s.programm):
            y = liste.y + int(h * 0.02) + i * zeile_h + zeile_h // 2
            aktiv = i == s.index
            if aktiv:
                band = pygame.Rect(liste.x + 6, y - zeile_h // 2 + 3, liste.width - 12, zeile_h - 6)
                pygame.draw.rect(f, mischen(KARTE, AKZENT, 0.18), band, border_radius=12)
            if i < len(s.ergebnisse):
                prozent = s.ergebnisse[i][2]
                farbe = GUT if prozent >= 70 else (WARN if prozent >= 40 else BROCKEN)
                haken(f, (liste.x + int(h * 0.03), y), int(h * 0.011), farbe)
                self.text(f"{prozent} %", 0.02, farbe, (liste.right - int(h * 0.02), y), anker="midright", fett=True)
            else:
                pygame.draw.aacircle(f, AKZENT if aktiv else LINIE, (liste.x + int(h * 0.03), y), int(h * 0.008),
                                     0 if aktiv else 2)
            self.text(ue.name, 0.019, TEXT if aktiv or i < len(s.ergebnisse) else GEDAEMPFT,
                      (liste.x + int(h * 0.055), y), anker="midleft", fett=aktiv)
        # Unten: Restzeit des ganzen Trainings
        balken = pygame.Rect(int(b * 0.04), int(h * 0.92), int(b * 0.92), max(6, int(h * 0.01)))
        pygame.draw.rect(f, KARTE_HELL, balken, border_radius=balken.height)
        voll = balken.copy()
        voll.width = int(balken.width * min(1.0, s.zeit / s.dauer))
        if voll.width > 0:
            pygame.draw.rect(f, AKZENT, voll, border_radius=balken.height)
        rest = max(0, int(s.dauer - s.zeit))
        self.text(f"Restzeit Training {rest // 60:02d}:{rest % 60:02d}", 0.018, GEDAEMPFT,
                  (b // 2, balken.y - int(h * 0.018)))

    def _kreisschleier(self, r: int) -> pygame.Surface:
        fl = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        pygame.draw.circle(fl, (8, 12, 22, 175), (r, r), r)
        return fl

    def auswertungspfeile(self) -> tuple[pygame.Rect, pygame.Rect]:
        b, h = self.fenster.get_size()
        groesse = int(h * 0.06)
        links = pygame.Rect(int(b * 0.05), int(h * 0.19), groesse, groesse)
        rechts = pygame.Rect(int(b * 0.58) - groesse, int(h * 0.19), groesse, groesse)
        return links, rechts

    def auswertungsknoepfe(self) -> tuple[pygame.Rect, pygame.Rect]:
        b, h = self.fenster.get_size()
        breite, hoehe = int(b * 0.165), int(h * 0.075)
        y = int(h * 0.8)
        return (pygame.Rect(int(b * 0.62), y, breite, hoehe), pygame.Rect(int(b * 0.795), y, breite, hoehe))

    def zeichne_auswertung(self) -> None:
        f = self.fenster
        b, h = f.get_size()
        s = self.auswertung
        seit = self.zeit - getattr(self, "ergebnis_seit", self.zeit - 10)
        self.text("Gut gemacht!" if s.wert() >= 60 else "Geschafft!", 0.05, TEXT, (b // 2, int(h * 0.075)), fett=True)
        self.text(f"Training {s.haltung} · {logik.STUFEN[self.stufe]}", 0.022, GEDAEMPFT, (b // 2, int(h * 0.13)))
        # Links: einzelne Übung
        links = pygame.Rect(int(b * 0.04), int(h * 0.18), int(b * 0.55), int(h * 0.72))
        self.karte(links, KARTE, mischen(LINIE, AKZENT, 0.4), 22, 2)
        i = self.ausw_index % max(1, len(s.ergebnisse))
        if s.ergebnisse:
            name, art, prozent = s.ergebnisse[i]
            u = s.programm[i]
            spur = s.spuren[i] if i < len(s.spuren) else []
            pfeil_l, pfeil_r = self.auswertungspfeile()
            for rect, richtung in ((pfeil_l, -1), (pfeil_r, 1)):
                ueber = rect.collidepoint(pygame.mouse.get_pos())
                mx, my = rect.center
                d = rect.height // 5
                pygame.draw.lines(f, AKZENT if ueber else TEXT, False,
                                  [(mx - richtung * d // 2, my - d), (mx + richtung * d // 2, my), (mx - richtung * d // 2, my + d)], 3)
            self.text(f"Übung {i + 1}", 0.024, TEXT, (links.centerx, pfeil_l.centery - int(h * 0.012)), fett=True)
            self.text(name, 0.02, GEDAEMPFT, (links.centerx, pfeil_l.centery + int(h * 0.02)))
            # Figur + Wert
            fk = pygame.Rect(links.x + int(h * 0.03), links.y + int(h * 0.1), int(links.width * 0.42), int(links.height * 0.56))
            pygame.draw.rect(f, (18, 27, 44), fk, border_radius=16)
            figur(f, u.figur, pygame.Rect(fk.x + 10, fk.y + 10, fk.width - 20, int(fk.height * 0.62)), AKZENT, self.zeit * 0.5)
            zaehl = int(prozent * min(1.0, seit / 1.0))
            rect = self.text(f"{zaehl} %", 0.05, GUT if prozent >= 70 else WARN,
                             (fk.x + int(h * 0.02), fk.bottom - int(h * 0.045)), anker="midleft", fett=True)
            self.text("Stabilität" if art != "nachfahren" else "Genauigkeit", 0.018, GEDAEMPFT,
                      (rect.right + int(h * 0.012), rect.centery + int(h * 0.006)), anker="midleft")
            # Spurbild im Kreis
            sk = pygame.Rect(fk.right + int(h * 0.02), fk.y, links.right - fk.right - int(h * 0.05), fk.height)
            pygame.draw.rect(f, (18, 27, 44), sk, border_radius=16)
            pr = int(min(sk.width, sk.height) * 0.42)
            pc = sk.center
            for k in (1.0, 0.66, 0.33):
                pygame.draw.aacircle(f, LINIE, pc, int(pr * k), 1)
            pygame.draw.line(f, LINIE, (pc[0] - pr, pc[1]), (pc[0] + pr, pc[1]))
            pygame.draw.line(f, LINIE, (pc[0], pc[1] - pr), (pc[0], pc[1] + pr))
            pygame.draw.circle(f, mischen((18, 27, 44), AKZENT, 0.25), pc, int(s.radius * pr))
            if u.art == "nachfahren":
                pygame.draw.aalines(f, mischen(KARTE, AKZENT, 0.7), False,
                                    [(pc[0] + u.ziel_bei(k * u.takt / 80)[0] * pr, pc[1] + u.ziel_bei(k * u.takt / 80)[1] * pr)
                                     for k in range(81)])
            if len(spur) > 1:
                n = max(2, int(len(spur) * min(1.0, seit / 1.5)))
                pygame.draw.aalines(f, TEXT, False, [(pc[0] + max(-1.2, min(1.2, p[1])) * pr,
                                                      pc[1] + max(-1.2, min(1.2, p[2])) * pr) for p in spur[:n]])
            # Anteile je Viertel
            if spur:
                viertel = [0, 0, 0, 0]
                for p in spur:
                    viertel[(0 if p[1] < 0 else 1) + (0 if p[2] < 0 else 2)] += 1
                for k, (ax, ay) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
                    self.text(f"{round(100 * viertel[k] / len(spur))} %", 0.016, GEDAEMPFT,
                              (pc[0] + ax * (pr + int(h * 0.025)), pc[1] + ay * (pr - int(h * 0.01))))
            # Verlauf unten: vor/zurück und links/rechts über die Zeit
            vk = pygame.Rect(links.x + int(h * 0.03), fk.bottom + int(h * 0.02), links.width - int(h * 0.06),
                             links.bottom - fk.bottom - int(h * 0.04))
            pygame.draw.rect(f, (18, 27, 44), vk, border_radius=12)
            mitte_y = vk.centery
            pygame.draw.line(f, LINIE, (vk.x + int(h * 0.09), mitte_y), (vk.right - 10, mitte_y))
            self.text("vorn / rechts", 0.014, GEDAEMPFT, (vk.x + 10, vk.y + int(h * 0.02)), anker="midleft")
            self.text("hinten / links", 0.014, GEDAEMPFT, (vk.x + 10, vk.bottom - int(h * 0.02)), anker="midleft")
            if len(spur) > 1:
                dauer = max(0.1, spur[-1][0])
                x0, breite = vk.x + int(h * 0.09), vk.right - 10 - vk.x - int(h * 0.09)
                amp = vk.height * 0.42
                for index, farbe in ((1, AKZENT), (2, ROSA)):
                    pygame.draw.aalines(f, farbe, False, [(x0 + p[0] / dauer * breite, mitte_y - max(-1, min(1, p[index])) * amp)
                                                          for p in spur])
                self.text("links/rechts", 0.014, AKZENT, (vk.right - 10, vk.y + int(h * 0.02)), anker="midright")
                self.text("vor/zurück", 0.014, ROSA, (vk.right - 10, vk.bottom - int(h * 0.02)), anker="midright")
        # Rechts: Gesamt
        rechts = pygame.Rect(int(b * 0.62), int(h * 0.18), int(b * 0.34), int(h * 0.58))
        self.karte(rechts, KARTE, mischen(LINIE, AKZENT, 0.4), 22, 2)
        self.text(f"Training {s.haltung}", 0.026, TEXT, (rechts.centerx, rechts.y + int(h * 0.04)), fett=True)
        self.text("Zusammenfassung", 0.018, GEDAEMPFT, (rechts.centerx, rechts.y + int(h * 0.075)))
        aktiv_s = len(s.ergebnisse) * s.dauer_uebung
        pause_s = len(s.ergebnisse) * s.vorbereitung
        zeilen = [
            (f"{max(1, round((aktiv_s + pause_s) / 60))}", "min Training",
             f"{int(aktiv_s // 60)}:{int(aktiv_s % 60):02d} aktiv", f"{int(pause_s // 60)}:{int(pause_s % 60):02d} Vorbereitung", "uhr"),
            (f"{len(s.ergebnisse)}", "Übungen", f"{s.anzahl('halten')} Halten, {s.anzahl('wechsel')} Wechsel",
             f"{s.anzahl('nachfahren')} Nachfahren", "liste"),
            (f"{int(s.wert() * min(1.0, seit / 1.2))}", "% Gesamt", f"{s.wert('halten', 'wechsel')} % Stabilität",
             f"{s.wert('nachfahren')} % Genauigkeit", "ziel"),
        ]
        hoehe = (rechts.height - int(h * 0.12)) // 3
        for k, (gross, einheit, info1, info2, symbol) in enumerate(zeilen):
            y = rechts.y + int(h * 0.11) + k * hoehe + hoehe // 2
            sx = rechts.x + int(h * 0.06)
            symbolbild(f, symbol, (sx, y), int(h * 0.028), AKZENT)
            rect = self.text(gross, 0.07, TEXT, (sx + int(h * 0.05), y), anker="midleft", fett=True)
            self.text(einheit, 0.019, GEDAEMPFT, (rect.right + int(h * 0.01), y + int(h * 0.012)), anker="midleft")
            self.text(info1, 0.018, TEXT, (rechts.right - int(h * 0.03), y - int(h * 0.016)), anker="midright")
            self.text(info2, 0.018, GEDAEMPFT, (rechts.right - int(h * 0.03), y + int(h * 0.016)), anker="midright")
        knopf_zurueck, knopf_mehr = self.auswertungsknoepfe()
        maus = pygame.mouse.get_pos()
        self.karte(knopf_zurueck, KARTE_HELL if knopf_zurueck.collidepoint(maus) else KARTE, AKZENT, 16, 2)
        self.text("Zurück  (Esc)", 0.023, AKZENT, knopf_zurueck.center, fett=True)
        puls = 0.5 + 0.5 * math.sin(self.zeit * 2.4)
        self.licht(knopf_mehr.center, knopf_mehr.width // 2, AKZENT, int(20 + 30 * puls))
        self.karte(knopf_mehr, mischen(KARTE, AKZENT, 0.35 if knopf_mehr.collidepoint(maus) else 0.22), AKZENT, 16, 2)
        self.text("Noch eine Runde  (Enter)", 0.021, TEXT, knopf_mehr.center, fett=True)
        if self.neuer_bestwert:
            self.text("Neuer Bestwert!", 0.022, STERN, (rechts.centerx, knopf_mehr.bottom + int(h * 0.04)), fett=True)


# ---- Hilfsfunktionen ------------------------------------------------------------------------
def umbrechen(schrift: pygame.font.Font, text: str, breite: int) -> list[str]:
    zeilen, zeile = [], ""
    for wort in text.split():
        probe = f"{zeile} {wort}".strip()
        if schrift.size(probe)[0] <= breite or not zeile:
            zeile = probe
        else:
            zeilen.append(zeile)
            zeile = wort
    if zeile:
        zeilen.append(zeile)
    return zeilen


def _weich(x: float) -> float:
    """0..1 → 0..1 mit sanftem Anfang und Ende."""
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def _pendel(t: float, takt: float) -> float:
    """Weiche Hin-und-her-Bewegung 0 → 1 → 0 mit kurzer Ruhe an den Enden."""
    phase = (t / takt) % 1.0
    return _weich(min(1.0, phase * 2.4)) if phase < 0.5 else _weich(min(1.0, (1.0 - phase) * 2.4))


def _glied(f, a, b, ra: float, rb: float, farbe, rand=None, randbreite: int = 0) -> None:
    """Sich verjüngendes Glied von a (Radius ra) nach b (Radius rb), geglättet, optional mit Rand."""
    if rand is not None:
        _glied(f, a, b, ra + randbreite, rb + randbreite, rand)
    dx, dy = b[0] - a[0], b[1] - a[1]
    laenge = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / laenge, dx / laenge
    punkte = [(a[0] + nx * ra, a[1] + ny * ra), (b[0] + nx * rb, b[1] + ny * rb),
              (b[0] - nx * rb, b[1] - ny * rb), (a[0] - nx * ra, a[1] - ny * ra)]
    pygame.draw.polygon(f, farbe, punkte)
    pygame.draw.aalines(f, farbe, True, punkte)
    for p, r in ((a, ra), (b, rb)):
        pygame.draw.aacircle(f, farbe, (int(p[0]), int(p[1])), max(1, int(r)))


def _haltung(name: str, t: float) -> dict:
    """Gelenkpunkte (Einheiten: x rechts, y oben, Boden y = 0) für Haltung und Zeitpunkt.
    _v = vorderes (näheres) Glied, _h = hinteres Glied."""
    atem = 0.035 * math.sin(t * 1.3)
    oben = 0.27
    if name == "stand":
        knick = 0.04 * math.sin(t * 0.9)                 # leichtes Ausbalancieren
        return dict(fuss_v=(0.22, oben), fuss_h=(-0.12, oben), knie_v=(0.32, oben + 1.0), knie_h=(0.0, oben + 1.0),
                    huefte=(0.08 + knick, oben + 1.95), schulter=(0.12 + knick * 1.6, oben + 3.25 + atem),
                    kopf=(0.2 + knick * 1.8, oben + 3.85 + atem), ellbogen_v=(0.45, oben + 2.55), hand_v=(0.62, oben + 1.95),
                    ellbogen_h=(-0.2, oben + 2.55), hand_h=(-0.12, oben + 1.95), blick=1)
    if name == "stand_seite":                            # von vorn: Gewicht links/rechts
        s = (_pendel(t, 7.0) - 0.5) * 2                  # -1 … 1
        x = 0.32 * s
        knie_l = (-0.38 + 0.12 * max(0, s), oben + 1.0 + 0.08 * max(0, s))
        knie_r = (0.38 + 0.12 * min(0, s), oben + 1.0 + 0.08 * max(0, -s))
        return dict(fuss_v=(0.45, oben), fuss_h=(-0.45, oben), knie_v=knie_r, knie_h=knie_l,
                    huefte=(x, oben + 1.95), schulter=(x * 1.25, oben + 3.25 + atem), kopf=(x * 1.35, oben + 3.85 + atem),
                    ellbogen_v=(x * 1.2 + 0.75, oben + 2.85), hand_v=(x * 1.2 + 1.3, oben + 2.95),
                    ellbogen_h=(x * 1.2 - 0.75, oben + 2.85), hand_h=(x * 1.2 - 1.3, oben + 2.95), blick=0, breit=True)
    if name in ("stuetz", "stuetz_knie"):
        bx = -1.0
        hebe = 0.05 * math.sin(t * 1.3)
        gelenke = dict(ellbogen_v=(bx - 0.05, oben + 0.02), hand_v=(bx + 0.55, oben + 0.05),
                       ellbogen_h=(bx + 0.1, oben + 0.02), hand_h=(bx + 0.7, oben + 0.05),
                       schulter=(bx - 0.05, oben + 1.05 + hebe), kopf=(bx - 0.62, oben + 1.25 + hebe),
                       huefte=(bx + 1.95, oben + 0.82 + hebe * 1.4), knie_h=(bx + 2.95, 0.5), fuss_h=(bx + 3.85, 0.12),
                       knie_v=(bx + 2.95, 0.5), fuss_v=(bx + 3.85, 0.12), blick=-1)
        if name == "stuetz_knie":
            z = _pendel(t, 3.0)
            gelenke["knie_v"] = (bx + 2.95 - 1.75 * z, 0.5 + 0.25 * z)
            gelenke["fuss_v"] = (bx + 3.85 - 1.3 * z, 0.12 + 0.35 * z)
            gelenke["huefte"] = (bx + 1.95, oben + 0.82 + 0.12 * z)
        return gelenke
    if name in ("boot", "boot_zug"):
        wiegen = 0.06 * math.sin(t * 1.1)
        z = _pendel(t, 3.5) if name == "boot_zug" else 0.0
        schulter = (-0.75 + wiegen, oben + 1.75 + atem)
        return dict(huefte=(0.0, oben + 0.3), knie_v=(0.95, oben + 1.4 + wiegen), fuss_v=(1.95, oben + 1.3 + wiegen),
                    knie_h=(0.85, oben + 1.35 + wiegen), fuss_h=(1.85, oben + 1.22 + wiegen),
                    schulter=schulter, kopf=(-0.98 + wiegen, oben + 2.32 + atem),
                    ellbogen_v=(0.0 - 0.9 * z, oben + 1.55 - 0.1 * z), hand_v=(0.75 - 1.45 * z, oben + 1.6),
                    ellbogen_h=(-0.1, oben + 1.5), hand_h=(0.65, oben + 1.55), blick=1)
    # Brücke
    bx = 0.9
    hoch = 0.06 * math.sin(t * 1.2)
    gelenke = dict(schulter=(-1.8, 0.24), kopf=(-2.35, 0.3), huefte=(-0.1, 1.3 + hoch),
                   knie_v=(0.6, 1.78), fuss_v=(bx + 0.15, oben), knie_h=(0.5, 1.72), fuss_h=(bx + 0.05, oben),
                   ellbogen_v=(-1.25, 0.12), hand_v=(-0.6, 0.12), ellbogen_h=(-1.3, 0.1), hand_h=(-0.7, 0.1), blick=0, liegend=True)
    if name == "bruecke_bein":
        z = _pendel(t, 4.0)
        gelenke["knie_v"] = (0.6 + 0.45 * z, 1.78 + 0.15 * z)
        gelenke["fuss_v"] = (bx + 0.15 + 1.25 * z, oben + 1.55 * z)
    return gelenke


FIGUR_RAHMEN = {"stand": (-1.0, 1.0, 0.0, 4.5), "stand_seite": (-1.7, 1.7, 0.0, 4.5),
                "stuetz": (-2.0, 3.0, 0.0, 2.0), "stuetz_knie": (-2.0, 3.0, 0.0, 2.0),
                "boot": (-1.4, 2.2, 0.0, 3.0), "boot_zug": (-1.4, 2.2, 0.0, 3.0),
                "bruecke": (-2.8, 2.7, 0.0, 2.3), "bruecke_bein": (-2.8, 2.7, 0.0, 2.3)}


HAUT = (238, 196, 168)
HAARE = (74, 52, 44)
HOSE = (46, 58, 96)
SCHUH = (236, 240, 248)
KONTUR = (10, 15, 26)


def figur(f, name: str, rahmen: pygame.Rect, farbe, t: float = 0.0) -> None:
    """Eigene Übungsfigur (Shirt in der Akzentfarbe, Hose, Schuhe, Haut, Haare) mit Board, weich animiert und in das
    Rechteck eingepasst. Gezeichnet in zwei Durchgängen: erst die Kontur, dann die Füllung."""
    x0, x1, y0, y1 = FIGUR_RAHMEN.get(name, (-2.0, 2.0, 0.0, 4.5))
    g = min(rahmen.width * 0.92 / (x1 - x0), rahmen.height * 0.92 / (y1 - y0))
    cx = rahmen.centerx - (x0 + x1) / 2 * g
    cy = rahmen.centery + (y0 + y1) / 2 * g
    P = lambda p: (cx + p[0] * g, cy - p[1] * g)  # noqa: E731
    j = _haltung(name, t)
    blick = j.get("blick", 1)
    # Boden, Schatten und Board
    board_x = {"stuetz": -1.0, "stuetz_knie": -1.0, "bruecke": 0.9, "bruecke_bein": 0.9}.get(name, 0.0)
    boden_y = int(P((0, 0))[1])
    schatten = pygame.Rect(0, 0, int(g * 2.8), max(4, int(g * 0.22)))
    schatten.center = (int(P((board_x, 0))[0]), boden_y)
    pygame.draw.ellipse(f, mischen(farbe, (0, 0, 0), 0.84), schatten)
    pygame.draw.line(f, mischen(farbe, (0, 0, 0), 0.68), P((x0, -0.01)), P((x1, -0.01)), 2)
    kuppel = pygame.Rect(0, 0, int(g * 1.3), int(g * 0.52))
    kuppel.midbottom = (int(P((board_x, 0))[0]), boden_y)
    pygame.draw.ellipse(f, (70, 84, 110), kuppel)
    pygame.draw.ellipse(f, (104, 120, 150), kuppel.inflate(-int(g * 0.5), -int(g * 0.22)).move(-int(g * 0.12), -int(g * 0.05)))
    deck = pygame.Rect(0, 0, int(g * 1.5), max(5, int(g * 0.13)))
    deck.midbottom = (kuppel.centerx, kuppel.centery + 2)
    pygame.draw.rect(f, mischen(farbe, (255, 255, 255), 0.25), deck, border_radius=deck.height // 2)

    def schatt(c, k):                                   # hintere Seite dunkler
        return mischen(c, (0, 0, 0), k)

    teile: list = []                                     # ("glied", a, b, ra, rb, farbe) | ("kreis", p, r, farbe)

    def glied(a, b, ra, rb, c):
        teile.append(("glied", P(a), P(b), max(1.5, ra * g), max(1.5, rb * g), c))

    def kreis(p, r, c):
        teile.append(("kreis", P(p), max(2.0, r * g), c))

    def zwischen(a, b, k):
        return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k

    shirt = farbe
    def arm(seite, dunkel):
        s, e, h = j["schulter"], j["ellbogen" + seite], j["hand" + seite]
        armel = zwischen(s, e, 0.55)
        glied(s, armel, 0.14, 0.125, schatt(shirt, dunkel))          # Ärmel
        glied(armel, e, 0.1, 0.085, schatt(HAUT, dunkel))
        glied(e, h, 0.085, 0.065, schatt(HAUT, dunkel))
        kreis(h, 0.095, schatt(HAUT, dunkel))

    def bein(seite, dunkel):
        hu, k, fu = j["huefte"], j["knie" + seite], j["fuss" + seite]
        glied(hu, k, 0.2, 0.13, schatt(HOSE, dunkel))
        glied(k, fu, 0.13, 0.09, schatt(HOSE, dunkel))
        richtung = 1 if blick >= 0 else -1
        if j.get("breit"):
            richtung = 1 if seite == "_v" else -1
        glied(fu, (fu[0] + richtung * 0.3, fu[1] - 0.02), 0.11, 0.08, schatt(SCHUH, dunkel * 0.8))

    # Reihenfolge: hinten → Rumpf → vorn → Kopf
    arm("_h", 0.35)
    bein("_h", 0.35)
    hu, sch = j["huefte"], j["schulter"]
    lang = math.dist(hu, sch) or 1.0
    nx, ny = -(sch[1] - hu[1]) / lang, (sch[0] - hu[0]) / lang     # Normale (zur Brust hin, wenn Blick rechts)
    vor = 1 if blick >= 0 else -1
    if j.get("breit") or j.get("liegend"):
        vor = 0.0 if j.get("breit") else 1
    taille = zwischen(hu, sch, 0.42)
    brust = zwischen(hu, sch, 0.75)
    brust = (brust[0] - nx * 0.05 * vor, brust[1] - ny * 0.05 * vor)
    glied(hu, taille, 0.25, 0.21, HOSE)                              # Hüfte in Hosenfarbe
    glied(zwischen(hu, sch, 0.18), taille, 0.22, 0.21, shirt)
    glied(taille, brust, 0.21, 0.29, shirt)
    glied(brust, sch, 0.29, 0.2, shirt)
    kreis(sch, 0.17, shirt)
    hals = zwischen(sch, j["kopf"], 0.5)
    glied(sch, hals, 0.09, 0.085, HAUT)
    bein("_v", 0.0)
    arm("_v", 0.0)

    # Zwei Durchgänge: Kontur, dann Füllung
    rand = max(1.5, g * 0.035)
    for durchgang in (0, 1):
        for teil in teile:
            if teil[0] == "glied":
                _, a, b, ra, rb, c = teil
                if durchgang == 0:
                    _glied(f, a, b, ra + rand, rb + rand, KONTUR)
                else:
                    _glied(f, a, b, ra, rb, c)
            else:
                _, p, r, c = teil
                pygame.draw.aacircle(f, KONTUR if durchgang == 0 else c, (int(p[0]), int(p[1])), int(r + (rand if durchgang == 0 else 0)))
    # Glanzkante am Rumpf (Licht von oben vorn)
    a, b = P(taille), P(brust)
    pygame.draw.line(f, mischen(shirt, (255, 255, 255), 0.45), (a[0] + vor * g * 0.1, a[1] - g * 0.02),
                     (b[0] + vor * g * 0.16, b[1] - g * 0.04), max(1, int(g * 0.04)))

    # Kopf mit Haaren und Gesicht
    kopf = P(j["kopf"])
    kr = g * 0.28
    kx, ky = kopf
    pygame.draw.aacircle(f, KONTUR, (int(kx), int(ky)), int(kr + rand))
    if blick:
        # Pferdeschwanz hinten, Haare oben/hinten, Gesicht vorn
        zopf = (kx - blick * kr * 1.05, ky + kr * 0.1)
        pygame.draw.aacircle(f, KONTUR, (int(zopf[0]), int(zopf[1])), int(kr * 0.42 + rand))
        pygame.draw.aacircle(f, HAARE, (int(zopf[0]), int(zopf[1])), int(kr * 0.42))
        pygame.draw.aacircle(f, HAARE, (int(kx), int(ky)), int(kr))
        gesicht = (kx + blick * kr * 0.22, ky + kr * 0.16)
        pygame.draw.aacircle(f, HAUT, (int(gesicht[0]), int(gesicht[1])), int(kr * 0.8))
        pygame.draw.aacircle(f, HAUT, (int(kx + blick * kr * 0.86), int(ky + kr * 0.2)), max(2, int(kr * 0.17)))   # Nase
        pygame.draw.aacircle(f, KONTUR, (int(kx + blick * kr * 0.48), int(ky - kr * 0.02)), max(1, int(kr * 0.1)))  # Auge
        pygame.draw.aacircle(f, mischen(HAUT, (230, 120, 110), 0.35), (int(kx + blick * kr * 0.3), int(ky + kr * 0.35)),
                             max(1, int(kr * 0.14)))                                                                 # Wange
    else:
        pygame.draw.aacircle(f, HAARE, (int(kx), int(ky)), int(kr))
        pygame.draw.aacircle(f, HAUT, (int(kx), int(ky + kr * 0.2)), int(kr * 0.8))
        for s in (-1, 1):
            pygame.draw.aacircle(f, KONTUR, (int(kx + s * kr * 0.32), int(ky + kr * 0.1)), max(1, int(kr * 0.09)))
        pygame.draw.arc(f, mischen(HAUT, (150, 70, 60), 0.6), pygame.Rect(kx - kr * 0.3, ky + kr * 0.2, kr * 0.6, kr * 0.4),
                        math.pi * 1.15, math.pi * 1.85, max(1, int(kr * 0.07)))


def hantel(f, mitte, r: int, farbe) -> None:
    cx, cy = mitte
    pygame.draw.line(f, farbe, (cx - r, cy), (cx + r, cy), max(2, r // 3))
    for s in (-1, 1):
        pygame.draw.rect(f, farbe, (cx + s * r - (r // 3 if s > 0 else 0), cy - r * 0.7, r // 3, r * 1.4), border_radius=2)
        pygame.draw.rect(f, farbe, (cx + s * int(r * 1.35) - (r // 4 if s > 0 else 0), cy - r * 0.45, r // 4, r * 0.9),
                         border_radius=2)


def haken(f, mitte, r: int, farbe) -> None:
    cx, cy = mitte
    pygame.draw.circle(f, farbe, (cx, cy), r)
    pygame.draw.lines(f, (10, 16, 28), False, [(cx - r * 0.5, cy), (cx - r * 0.1, cy + r * 0.4), (cx + r * 0.55, cy - r * 0.4)],
                      max(2, r // 4))


def symbolbild(f, art: str, mitte, r: int, farbe) -> None:
    cx, cy = mitte
    if art == "uhr":
        pygame.draw.circle(f, farbe, (cx, cy), r, max(2, r // 6))
        pygame.draw.line(f, farbe, (cx, cy), (cx, cy - r * 0.6), max(2, r // 6))
        pygame.draw.line(f, farbe, (cx, cy), (cx + r * 0.45, cy), max(2, r // 6))
    elif art == "liste":
        for k in (-1, 0, 1):
            pygame.draw.circle(f, farbe, (cx - r * 0.7, cy + k * r * 0.6), max(2, r // 6))
            pygame.draw.line(f, farbe, (cx - r * 0.35, cy + k * r * 0.6), (cx + r, cy + k * r * 0.6), max(2, r // 6))
    else:
        for k in (1.0, 0.62, 0.25):
            pygame.draw.circle(f, farbe, (cx, cy), max(2, int(r * k)), max(2, r // 7))


def zahnrad(f, mitte, r: int, farbe) -> None:
    cx, cy = mitte
    for k in range(8):
        w = k * math.pi / 4
        pygame.draw.line(f, farbe, (cx + math.cos(w) * r * 0.6, cy + math.sin(w) * r * 0.6),
                         (cx + math.cos(w) * r * 1.15, cy + math.sin(w) * r * 1.15), max(2, r // 3))
    pygame.draw.circle(f, farbe, (cx, cy), int(r * 0.8))
    pygame.draw.circle(f, KARTE, (cx, cy), int(r * 0.38))
def leuchten(radius: int, farbe, staerke: int = 90) -> pygame.Surface:
    """Weicher, runder Lichtfleck zum additiven Überblenden."""
    g = max(2, radius * 2)
    fl = pygame.Surface((g, g))
    schritt = max(1, radius // 48)
    for k in range(radius, 0, -schritt):
        t = (1 - k / radius) ** 2.2 * staerke / 255
        pygame.draw.circle(fl, tuple(min(255, int(c * t)) for c in farbe), (radius, radius), k)
    return fl


def kopfsymbol(g: int) -> pygame.Surface:
    """Kleines Programmsymbol für die Kopfzeile: gekipptes Board mit Kugel."""
    fl = pygame.Surface((g, g), pygame.SRCALPHA)
    pygame.draw.rect(fl, KARTE_HELL, (0, 0, g, g), border_radius=g // 4)
    pygame.draw.circle(fl, WAND, (g // 2, int(g * 0.78)), int(g * 0.17), draw_top_left=True, draw_top_right=True)
    punkte = [(g * 0.15, g * 0.66), (g * 0.85, g * 0.52), (g * 0.86, g * 0.58), (g * 0.16, g * 0.72)]
    pygame.draw.polygon(fl, TEXT, punkte)
    pygame.draw.aacircle(fl, AKZENT, (int(g * 0.3), int(g * 0.48)), max(3, g // 7))
    return fl


def stern(f, mitte, r: int, farbe, drehung: float = 0.0) -> None:
    cx, cy = mitte
    punkte = [(cx + math.cos(drehung + math.radians(-90 + k * 36)) * (r if k % 2 == 0 else r * 0.45),
               cy + math.sin(drehung + math.radians(-90 + k * 36)) * (r if k % 2 == 0 else r * 0.45))
              for k in range(10)]
    pygame.draw.polygon(f, farbe, punkte)
    pygame.draw.aalines(f, farbe, True, punkte)


def spieler_avatar(f, sp: dict, mitte, r: int) -> None:
    """Rundes Spielersymbol: farbiger Kreis mit Ring und Zeichen."""
    farbe = prof.FARBEN[sp["farbe"] % len(prof.FARBEN)]
    grund = mischen(KARTE, farbe, 0.28)
    pygame.draw.aacircle(f, grund, mitte, r)
    pygame.draw.aacircle(f, farbe, mitte, r, max(2, r // 12))
    spielersymbol(f, sp["symbol"], mitte, int(r * 0.55), farbe, grund)


def spielersymbol(f, art: str, mitte, r: int, farbe, grund) -> None:
    cx, cy = mitte
    dick = max(2, r // 4)
    if art == "stern":
        stern(f, (cx, cy + r * 0.06), int(r * 1.05), farbe)
    elif art == "herz":
        k = r * 0.5
        pygame.draw.aacircle(f, farbe, (int(cx - k), int(cy - r * 0.2)), int(k * 1.02))
        pygame.draw.aacircle(f, farbe, (int(cx + k), int(cy - r * 0.2)), int(k * 1.02))
        punkte = [(cx - r * 0.98, cy - r * 0.05), (cx + r * 0.98, cy - r * 0.05), (cx, cy + r * 0.95)]
        pygame.draw.polygon(f, farbe, punkte)
        pygame.draw.aalines(f, farbe, True, punkte)
    elif art == "blitz":
        punkte = [(cx + r * 0.25, cy - r), (cx - r * 0.55, cy + r * 0.12), (cx - r * 0.02, cy + r * 0.12),
                  (cx - r * 0.25, cy + r), (cx + r * 0.55, cy - r * 0.15), (cx + r * 0.02, cy - r * 0.15)]
        pygame.draw.polygon(f, farbe, punkte)
        pygame.draw.aalines(f, farbe, True, punkte)
    elif art == "krone":
        punkte = [(cx - r, cy + r * 0.6), (cx - r, cy - r * 0.55), (cx - r * 0.5, cy), (cx, cy - r * 0.8),
                  (cx + r * 0.5, cy), (cx + r, cy - r * 0.55), (cx + r, cy + r * 0.6)]
        pygame.draw.polygon(f, farbe, punkte)
        pygame.draw.aalines(f, farbe, True, punkte)
        for x, y in ((cx - r, cy - r * 0.62), (cx, cy - r * 0.88), (cx + r, cy - r * 0.62)):
            pygame.draw.aacircle(f, farbe, (int(x), int(y)), max(2, r // 6))
    elif art == "blatt":
        punkte = []
        for k in range(25):
            t = k / 24 * math.pi
            punkte.append((cx - r + 2 * r * k / 24, cy - math.sin(t) * r * 0.6 + (k / 24 - 0.5) * r * 0.5))
        for k in range(24, -1, -1):
            t = k / 24 * math.pi
            punkte.append((cx - r + 2 * r * k / 24, cy + math.sin(t) * r * 0.6 + (k / 24 - 0.5) * r * 0.5))
        pygame.draw.polygon(f, farbe, punkte)
        pygame.draw.aalines(f, farbe, True, punkte)
        pygame.draw.line(f, grund, (cx - r * 0.8, cy - r * 0.2), (cx + r * 0.85, cy + r * 0.22), max(1, dick // 2))
    elif art == "welle":
        for versatz in (-0.38, 0.38):
            punkte = [(cx - r + 2 * r * k / 20, cy + versatz * r + math.sin(k / 20 * math.tau) * r * 0.25) for k in range(21)]
            pygame.draw.lines(f, farbe, False, punkte, dick)
    elif art == "mond":
        pygame.draw.aacircle(f, farbe, (cx, cy), r)
        pygame.draw.aacircle(f, grund, (int(cx + r * 0.45), int(cy - r * 0.3)), int(r * 0.85))
    else:                                                       # diamant
        punkte = [(cx - r, cy - r * 0.3), (cx - r * 0.5, cy - r * 0.8), (cx + r * 0.5, cy - r * 0.8),
                  (cx + r, cy - r * 0.3), (cx, cy + r)]
        pygame.draw.polygon(f, farbe, punkte)
        pygame.draw.aalines(f, farbe, True, punkte)
        pygame.draw.line(f, grund, (cx - r * 0.85, cy - r * 0.3), (cx + r * 0.85, cy - r * 0.3), max(1, dick // 2))


def spurpunkt(s, versatz: float) -> tuple[float, float]:
    """Wo das Ziel des Spurfolgers zur Zeit (jetzt + versatz) ist – für die Leuchtspur."""
    t = (s.zeit + versatz) * s.tempo
    return 0.6 * math.sin(t * 0.9), 0.5 * math.sin(t * 1.3 + 0.8)


def ergebnisdatei() -> str:
    return os.path.join(WURZEL, "daten", "ergebnisse.json")


def strg_esc_gedrueckt() -> bool:
    """Fragt Strg+Esc direkt bei Windows ab (ohne Umschalt: Task-Manager, ohne Alt)."""
    try:
        import ctypes
        unten = lambda vk: bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)  # noqa: E731
        return unten(0x1B) and unten(0x11) and not unten(0x10) and not unten(0x12)
    except Exception:  # noqa: BLE001
        return False


def fenster_nach_vorn() -> None:
    """Tiltworks-Fenster nach dem 3D-Spiel wieder nach vorn holen (nur Windows)."""
    try:
        import ctypes
        hwnd = pygame.display.get_wm_info().get("window")
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 9)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
    except Exception:  # noqa: BLE001
        pass


def ergebnisse_laden() -> list:
    """Alle gespeicherten Ergebnisse (aller Spieler)."""
    try:
        with open(ergebnisdatei(), encoding="utf-8") as fh:
            alle = json.load(fh)
    except (OSError, ValueError):
        return []
    return [e for e in alle if isinstance(e, dict)] if isinstance(alle, list) else []


def speichern(ergebnis: dict) -> None:
    pfad = ergebnisdatei()
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    alle = []
    if os.path.exists(pfad):
        try:
            with open(pfad, encoding="utf-8") as fh:
                alle = json.load(fh)
        except ValueError:
            alle = []
    alle.append(ergebnis)
    with open(pfad, "w", encoding="utf-8") as fh:
        json.dump(alle, fh, ensure_ascii=False, indent=1)
