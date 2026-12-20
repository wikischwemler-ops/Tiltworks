"""Spiel-Logik ohne Grafik – damit sie sich testen lässt."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field


@dataclass
class Aufbereitung:
    """Kalibrierung (Nullpunkt), Glättung, Totzone und Empfindlichkeit für die Rohneigung."""
    glaettung: float = 0.25       # 0 = keine, 0.9 = sehr träge
    totzone: float = 0.03         # kleine Wackler um den Nullpunkt ignorieren
    empfindlichkeit: float = 1.0  # >1: weniger Kippen nötig
    zeitkonstante: float = 0.0    # Sekunden; >0: Glättung über die Zeit statt je Bild (gleitet zwischen Messwerten)
    x_umkehren: bool = False      # links/rechts spiegeln
    y_umkehren: bool = False      # vor/zurück spiegeln
    tauschen: bool = False        # Achsen tauschen
    null_x: float = 0.0
    null_y: float = 0.0
    _x: float = 0.0
    _y: float = 0.0

    def kalibrieren(self, roh_x: float, roh_y: float) -> None:
        self.null_x, self.null_y = roh_x, roh_y
        self._x = self._y = 0.0

    def __call__(self, roh_x: float, roh_y: float, dt: float | None = None) -> tuple[float, float]:
        x = (roh_x - self.null_x) * self.empfindlichkeit
        y = (roh_y - self.null_y) * self.empfindlichkeit
        if self.tauschen:
            x, y = y, x
        if self.x_umkehren:
            x = -x
        if self.y_umkehren:
            y = -y
        if self.zeitkonstante > 0 and dt is not None:
            a = math.exp(-max(0.0, dt) / self.zeitkonstante)
        else:
            a = self.glaettung
        self._x = a * self._x + (1 - a) * x
        self._y = a * self._y + (1 - a) * y
        return _totzone(self._x, self.totzone), _totzone(self._y, self.totzone)


def _totzone(v: float, t: float) -> float:
    if abs(v) <= t:
        return 0.0
    v = (abs(v) - t) / (1 - t) * math.copysign(1, v)
    return max(-1.0, min(1.0, v))


@dataclass
class Statistik:
    """Wie ruhig und wie mittig wurde gestanden?"""
    zeit: float = 0.0
    summe_abstand: float = 0.0
    zeit_links: float = 0.0
    zeit_rechts: float = 0.0
    zeit_vorne: float = 0.0
    zeit_hinten: float = 0.0
    max_abstand: float = 0.0

    def erfassen(self, dt: float, x: float, y: float) -> None:
        d = math.hypot(x, y)
        self.zeit += dt
        self.summe_abstand += d * dt
        self.max_abstand = max(self.max_abstand, d)
        if x < -0.05:
            self.zeit_links += dt
        elif x > 0.05:
            self.zeit_rechts += dt
        if y < -0.05:
            self.zeit_vorne += dt
        elif y > 0.05:
            self.zeit_hinten += dt

    @property
    def ruhe(self) -> int:
        """0–100: 100 = immer exakt mittig."""
        if self.zeit <= 0:
            return 0
        return round(max(0.0, 1 - self.summe_abstand / self.zeit) * 100)

    def als_dict(self) -> dict:
        return {"sekunden": round(self.zeit, 1), "ruhe": self.ruhe, "max_ausschlag": round(self.max_abstand, 2),
                "links_s": round(self.zeit_links, 1), "rechts_s": round(self.zeit_rechts, 1),
                "vorne_s": round(self.zeit_vorne, 1), "hinten_s": round(self.zeit_hinten, 1)}


@dataclass
class Ruhepunkt:
    """Den Punkt im Zielkreis halten. Der Kreis wird mit der Zeit kleiner."""
    dauer: float = 60.0
    radius_start: float = 0.35
    radius_ende: float = 0.12
    zeit: float = 0.0
    zeit_innen: float = 0.0
    serie: float = 0.0
    beste_serie: float = 0.0
    statistik: Statistik = field(default_factory=Statistik)

    @property
    def radius(self) -> float:
        anteil = min(1.0, self.zeit / self.dauer)
        return self.radius_start + (self.radius_ende - self.radius_start) * anteil

    @property
    def fertig(self) -> bool:
        return self.zeit >= self.dauer - 1e-6

    def schritt(self, dt: float, x: float, y: float) -> bool:
        if self.fertig:
            return False
        self.zeit += dt
        self.statistik.erfassen(dt, x, y)
        innen = math.hypot(x, y) <= self.radius
        if innen:
            self.zeit_innen += dt
            self.serie += dt
            self.beste_serie = max(self.beste_serie, self.serie)
        else:
            self.serie = 0.0
        return innen

    @property
    def punkte(self) -> int:
        return round(self.zeit_innen * 10 + self.beste_serie * 5)


@dataclass
class Sternfaenger:
    """Kugel durch Kippen bewegen und Sterne einsammeln. Feld: x, y in [-1, 1]."""
    dauer: float = 60.0
    tempo: float = 1.4          # Feldbreiten pro Sekunde bei vollem Ausschlag
    fang_radius: float = 0.1
    seed: int | None = None
    zeit: float = 0.0
    kugel: list = field(default_factory=lambda: [0.0, 0.0])
    stern: list = field(default_factory=lambda: [0.5, 0.0])
    gefangen: int = 0
    statistik: Statistik = field(default_factory=Statistik)

    def __post_init__(self) -> None:
        self._zufall = random.Random(self.seed)
        self.neuer_stern()

    @property
    def fertig(self) -> bool:
        return self.zeit >= self.dauer - 1e-6

    def neuer_stern(self) -> None:
        while True:
            s = [self._zufall.uniform(-0.85, 0.85), self._zufall.uniform(-0.85, 0.85)]
            if math.hypot(*s) <= 0.85 and math.dist(s, self.kugel) > 0.5:   # im runden Feld
                self.stern = s
                return

    def schritt(self, dt: float, x: float, y: float) -> bool:
        if self.fertig:
            return False
        self.zeit += dt
        self.statistik.erfassen(dt, x, y)
        kx = self.kugel[0] + x * self.tempo * dt
        ky = self.kugel[1] + y * self.tempo * dt
        d = math.hypot(kx, ky)
        if d > 0.95:                       # am Rand des runden Felds halten
            kx, ky = kx / d * 0.95, ky / d * 0.95
        self.kugel[0], self.kugel[1] = kx, ky
        if math.dist(self.kugel, self.stern) <= self.fang_radius:
            self.gefangen += 1
            self.neuer_stern()
            return True
        return False

    @property
    def punkte(self) -> int:
        return self.gefangen * 10


def _im_feld(kx: float, ky: float, grenze: float = 0.95) -> tuple[float, float]:
    d = math.hypot(kx, ky)
    if d > grenze:
        return kx / d * grenze, ky / d * grenze
    return kx, ky


@dataclass
class Ausweichen:
    """Kugel steuern und herabfallenden Brocken ausweichen. Drei Treffer beenden das Spiel."""
    dauer: float = 60.0
    tempo: float = 1.4
    kugel_radius: float = 0.06
    leben: int = 3
    faktor: float = 1.0                              # Schwierigkeit: mehr und schnellere Brocken
    seed: int | None = None
    zeit: float = 0.0
    kugel: list = field(default_factory=lambda: [0.0, 0.5])
    brocken: list = field(default_factory=list)     # je [x, y, radius, geschwindigkeit]
    treffer: int = 0
    ausgewichen: int = 0
    schutz: float = 0.0                              # Sekunden unverwundbar nach einem Treffer
    statistik: Statistik = field(default_factory=Statistik)

    def __post_init__(self) -> None:
        self._zufall = random.Random(self.seed)
        self._bis_neu = 0.5

    @property
    def fertig(self) -> bool:
        return self.zeit >= self.dauer - 1e-6 or self.treffer >= self.leben

    @property
    def stufe(self) -> float:
        """0 am Anfang, 1 am Ende: mehr und schnellere Brocken."""
        return min(1.0, self.zeit / self.dauer)

    def schritt(self, dt: float, x: float, y: float) -> bool:
        if self.fertig:
            return False
        self.zeit += dt
        self.statistik.erfassen(dt, x, y)
        self.schutz = max(0.0, self.schutz - dt)
        self.kugel[0], self.kugel[1] = _im_feld(self.kugel[0] + x * self.tempo * dt,
                                                self.kugel[1] + y * self.tempo * dt)
        self._bis_neu -= dt
        if self._bis_neu <= 0:
            self._bis_neu = (1.1 - 0.7 * self.stufe) / self.faktor
            r = self._zufall.uniform(0.05, 0.11)
            self.brocken.append([self._zufall.uniform(-0.85, 0.85), -1.1, r,
                                 (self._zufall.uniform(0.35, 0.55) + 0.5 * self.stufe) * self.faktor])
        getroffen = False
        bleiben = []
        for b in self.brocken:
            b[1] += b[3] * dt
            if b[1] - b[2] > 1.0:
                self.ausgewichen += 1
                continue
            if self.schutz <= 0 and math.dist(self.kugel, b[:2]) <= b[2] + self.kugel_radius:
                self.treffer += 1
                self.schutz = 1.0
                getroffen = True
                continue
            bleiben.append(b)
        self.brocken = bleiben
        return getroffen

    @property
    def punkte(self) -> int:
        return round(self.zeit * 5 + self.ausgewichen * 3)


def labyrinth_bauen(n: int, zufall: random.Random) -> list[list[bool]]:
    """Irrgarten aus n×n Zellen als (2n+1)×(2n+1)-Raster; True = Wand. Start oben links, Ziel unten rechts."""
    g = 2 * n + 1
    wand = [[True] * g for _ in range(g)]
    stapel = [(0, 0)]
    besucht = {(0, 0)}
    wand[1][1] = False
    while stapel:
        cx, cy = stapel[-1]
        nachbarn = [(cx + dx, cy + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if 0 <= cx + dx < n and 0 <= cy + dy < n and (cx + dx, cy + dy) not in besucht]
        if not nachbarn:
            stapel.pop()
            continue
        nx, ny = zufall.choice(nachbarn)
        wand[2 * ny + 1][2 * nx + 1] = False
        wand[cy + ny + 1][cx + nx + 1] = False
        besucht.add((nx, ny))
        stapel.append((nx, ny))
    return wand


@dataclass
class Labyrinth:
    """Kugel durch einen Irrgarten ins Ziel kippen. Jedes geschaffte Labyrinth gibt ein neues, größeres."""
    dauer: float = 60.0
    tempo: float = 0.9
    groesse: float = 1.36          # Kantenlänge des quadratischen Labyrinths im Feld [-1, 1]
    zellen: int = 4
    seed: int | None = None
    zeit: float = 0.0
    geschafft: int = 0
    statistik: Statistik = field(default_factory=Statistik)

    def __post_init__(self) -> None:
        self._zufall = random.Random(self.seed)
        self.neues()

    def neues(self) -> None:
        n = min(9, self.zellen + self.geschafft)
        self.wand = labyrinth_bauen(n, self._zufall)
        self.raster = len(self.wand)
        self.block = self.groesse / self.raster
        self.kugel_radius = self.block * 0.32
        self.kugel = list(self.mitte(1, 1))
        self.ziel = self.mitte(self.raster - 2, self.raster - 2)

    def mitte(self, spalte: int, zeile: int) -> tuple[float, float]:
        links = -self.groesse / 2
        return links + (spalte + 0.5) * self.block, links + (zeile + 0.5) * self.block

    def _stoesst(self, kx: float, ky: float) -> bool:
        links = -self.groesse / 2
        r = self.kugel_radius
        s0, s1 = int((kx - r - links) // self.block), int((kx + r - links) // self.block)
        z0, z1 = int((ky - r - links) // self.block), int((ky + r - links) // self.block)
        for z in range(z0, z1 + 1):
            for s in range(s0, s1 + 1):
                if not (0 <= z < self.raster and 0 <= s < self.raster) or not self.wand[z][s]:
                    continue
                bx0, by0 = links + s * self.block, links + z * self.block
                nx = min(max(kx, bx0), bx0 + self.block)
                ny = min(max(ky, by0), by0 + self.block)
                if math.hypot(kx - nx, ky - ny) < r:
                    return True
        return False

    @property
    def fertig(self) -> bool:
        return self.zeit >= self.dauer - 1e-6

    def schritt(self, dt: float, x: float, y: float) -> bool:
        if self.fertig:
            return False
        self.zeit += dt
        self.statistik.erfassen(dt, x, y)
        # in kleinen Teilschritten bewegen, damit die Kugel nicht durch dünne Wände springt
        weg = math.hypot(x, y) * self.tempo * dt
        teile = max(1, math.ceil(weg / (self.kugel_radius * 0.5)))
        for _ in range(teile):
            nx = self.kugel[0] + x * self.tempo * dt / teile
            if not self._stoesst(nx, self.kugel[1]):
                self.kugel[0] = nx
            ny = self.kugel[1] + y * self.tempo * dt / teile
            if not self._stoesst(self.kugel[0], ny):
                self.kugel[1] = ny
        if math.dist(self.kugel, self.ziel) <= self.block * 0.5:
            self.geschafft += 1
            self.neues()
            return True
        return False

    @property
    def punkte(self) -> int:
        return self.geschafft * 25


@dataclass
class Zielscheibe:
    """Der Punkt folgt der Neigung. Ihn in der Zielscheibe halten, bis sie voll ist – dann springt sie weiter."""
    dauer: float = 60.0
    halten: float = 1.5            # Sekunden in der Scheibe für einen Treffer
    radius_start: float = 0.18
    radius_ende: float = 0.09
    seed: int | None = None
    zeit: float = 0.0
    ziel: list = field(default_factory=lambda: [0.4, 0.0])
    fortschritt: float = 0.0       # 0..1 Füllstand der aktuellen Scheibe
    treffer: int = 0
    seit_neu: float = 0.0
    zeitbonus: int = 0
    statistik: Statistik = field(default_factory=Statistik)

    def __post_init__(self) -> None:
        self._zufall = random.Random(self.seed)
        self.neues_ziel()

    @property
    def radius(self) -> float:
        return self.radius_start + (self.radius_ende - self.radius_start) * min(1.0, self.zeit / self.dauer)

    @property
    def fertig(self) -> bool:
        return self.zeit >= self.dauer - 1e-6

    def neues_ziel(self) -> None:
        alt = list(self.ziel)
        while True:
            w = self._zufall.uniform(0, 2 * math.pi)
            d = self._zufall.uniform(0.25, 0.7)
            z = [math.cos(w) * d, math.sin(w) * d]
            if math.dist(z, alt) > 0.4:
                self.ziel = z
                break
        self.fortschritt = 0.0
        self.seit_neu = 0.0

    def schritt(self, dt: float, x: float, y: float) -> bool:
        if self.fertig:
            return False
        self.zeit += dt
        self.seit_neu += dt
        self.statistik.erfassen(dt, x, y)
        if math.dist((x, y), self.ziel) <= self.radius:
            self.fortschritt += dt / self.halten
        else:
            self.fortschritt = max(0.0, self.fortschritt - dt / self.halten * 0.5)
        if self.fortschritt >= 1.0:
            self.treffer += 1
            self.zeitbonus += max(0, round(10 - 2 * self.seit_neu))
            self.neues_ziel()
            return True
        return False

    @property
    def punkte(self) -> int:
        return self.treffer * 10 + self.zeitbonus


@dataclass
class Slalom:
    """Tore mit einer Lücke kommen von oben. Die Kugel durch die Lücke steuern; die Stange kostet ein Leben."""
    dauer: float = 60.0
    tempo: float = 1.4
    kugel_radius: float = 0.055
    luecke: float = 0.42           # Breite der Lücke
    fall: float = 0.5              # Feldhöhen pro Sekunde
    abstand: float = 1.6           # Sekunden zwischen zwei Toren
    leben: int = 3
    seed: int | None = None
    zeit: float = 0.0
    kugel: list = field(default_factory=lambda: [0.0, 0.55])
    tore: list = field(default_factory=list)          # je [y, mitte_der_luecke, durch_oder_getroffen]
    durch: int = 0
    treffer: int = 0
    serie: int = 0
    beste_serie: int = 0
    statistik: Statistik = field(default_factory=Statistik)

    def __post_init__(self) -> None:
        self._zufall = random.Random(self.seed)
        self._bis_neu = 0.3

    @property
    def fertig(self) -> bool:
        return self.zeit >= self.dauer - 1e-6 or self.treffer >= self.leben

    def schritt(self, dt: float, x: float, y: float) -> bool:
        if self.fertig:
            return False
        self.zeit += dt
        self.statistik.erfassen(dt, x, y)
        self.kugel[0], self.kugel[1] = _im_feld(self.kugel[0] + x * self.tempo * dt,
                                                self.kugel[1] + y * self.tempo * dt)
        tempo = self.fall * (1 + 0.5 * min(1.0, self.zeit / self.dauer))
        self._bis_neu -= dt
        if self._bis_neu <= 0:
            self._bis_neu = self.abstand
            rand = 0.8 - self.luecke / 2
            self.tore.append([-1.05, self._zufall.uniform(-rand, rand), None])
        ereignis = False
        for t in self.tore:
            vorher = t[0]
            t[0] += tempo * dt
            if t[2] is None and vorher < self.kugel[1] <= t[0]:
                if abs(self.kugel[0] - t[1]) <= self.luecke / 2 - self.kugel_radius * 0.5:
                    t[2] = "durch"
                    self.durch += 1
                    self.serie += 1
                    self.beste_serie = max(self.beste_serie, self.serie)
                else:
                    t[2] = "treffer"
                    self.treffer += 1
                    self.serie = 0
                ereignis = True
        self.tore = [t for t in self.tore if t[0] < 1.1]
        return ereignis

    @property
    def punkte(self) -> int:
        return self.durch * 10 + self.beste_serie * 5


@dataclass
class Spurfolger:
    """Ein Leuchtpunkt zieht ruhige Bahnen. Den eigenen Punkt (folgt der Neigung) möglichst nah dran halten."""
    dauer: float = 60.0
    tempo: float = 0.8
    radius: float = 0.15
    zeit: float = 0.0
    zeit_nah: float = 0.0
    serie: float = 0.0
    beste_serie: float = 0.0
    statistik: Statistik = field(default_factory=Statistik)

    @property
    def ziel(self) -> tuple[float, float]:
        t = self.zeit * self.tempo
        return 0.6 * math.sin(t * 0.9), 0.5 * math.sin(t * 1.3 + 0.8)

    @property
    def fertig(self) -> bool:
        return self.zeit >= self.dauer - 1e-6

    def schritt(self, dt: float, x: float, y: float) -> bool:
        if self.fertig:
            return False
        self.zeit += dt
        self.statistik.erfassen(dt, x, y)
        nah = math.dist((x, y), self.ziel) <= self.radius
        if nah:
            self.zeit_nah += dt
            self.serie += dt
            self.beste_serie = max(self.beste_serie, self.serie)
        else:
            self.serie = 0.0
        return nah

    @property
    def punkte(self) -> int:
        return round(self.zeit_nah * 10 + self.beste_serie * 3)


# ---- 3D-Spiele (laufen im 3D-Fenster, siehe fenster3d.py) -------------------------------------
class Extern3D:
    """Ein Spiel, das in einem 3D-Fenster läuft (siehe fenster3d.py). Tiltworks zählt die Zeit, das 3D-Fenster meldet
    Punkte und Ereignisse zurück. ``web`` ist der Name des Spiels auf der 3D-Seite."""
    web = ""

    def __init__(self, dauer: float = 60.0, **werte) -> None:
        self.dauer = dauer
        self.werte = werte
        self.zeit = 0.0
        self.fertig = False
        self.statistik = Statistik()
        self.web_punkte = 0
        self.erfolge = 0
        self.treffer = 0
        self.beste_serie = 0
        self.lage = (0.0, 0.0)          # zuletzt gemeldete Neigung aus dem 3D-Fenster

    @property
    def punkte(self) -> int:
        return int(self.web_punkte)

    def melden(self, e: dict) -> str | None:
        """Ereignis aus dem 3D-Fenster übernehmen. Rückgabe: Art für den Ton (erfolg, treffer) oder None."""
        if isinstance(e.get("punkte"), (int, float)):
            self.web_punkte = max(0, int(e["punkte"]))
        if isinstance(e.get("x"), (int, float)) and isinstance(e.get("y"), (int, float)):
            self.lage = (max(-1.0, min(1.0, float(e["x"]))), max(-1.0, min(1.0, float(e["y"]))))
        if isinstance(e.get("serie"), int):
            self.beste_serie = max(self.beste_serie, e["serie"])
        art = e.get("art")
        if art == "erfolg":
            self.erfolge += 1
        elif art == "treffer":
            self.treffer += 1
        return art if art in ("erfolg", "treffer") else None

    def schritt(self, dt: float, x: float, y: float) -> bool:
        self.zeit += dt
        self.statistik.erfassen(dt, *self.lage)
        if self.zeit >= self.dauer:
            self.fertig = True
        return False


class Schluchtflug(Extern3D):
    """3D: Tiefflug durch eine Wüstenschlucht, durch Steinbögen fliegen, Felsnadeln und Wänden ausweichen."""
    web = "schlucht"


class Abfahrt(Extern3D):
    """3D: Abfahrt auf einem verschneiten Hang, durch die Tore fahren, Bäumen und Felsen ausweichen."""
    web = "abfahrt"


class Wolkenbahn(Extern3D):
    """3D: Kugel rollt über schwebende Plattformen über den Wolken, Lücken umfahren, Kristalle sammeln."""
    web = "wolken"


class Wellenreiten(Extern3D):
    """3D: Auf dem Brett über das Meer bei Sonnenuntergang, Bojen ausweichen, Sterne sammeln."""
    web = "wellen"


class Tunnelflug(Extern3D):
    """3D: Flug durch einen Leuchttunnel, durch Löcher in Wänden und an drehenden Balken vorbei. Leben je Stufe."""
    web = "tunnel"

    def melden(self, e: dict) -> str | None:
        art = super().melden(e)
        if e.get("art") == "aus":                 # alle Leben verbraucht
            self.fertig = True
        return art


# ---- Training ---------------------------------------------------------------------------------
@dataclass
class Uebung:
    """Eine Trainingsübung. art: halten (Punkt im Ziel halten), wechsel (Ziel springt im Takt zwischen zwei Seiten)
    oder nachfahren (Ziel zieht eine Bahn). figur: Name der Haltungsfigur für die Anzeige."""
    name: str
    anleitung: str
    art: str
    figur: str
    ziel: tuple = (0.0, 0.0)
    bahn: str = ""                   # nachfahren: kreis, acht, wippe, vorzurueck
    takt: float = 6.0                # Sekunden für einen ganzen Wechsel bzw. eine Runde

    def ziel_bei(self, t: float) -> tuple[float, float]:
        w = t * math.tau / self.takt
        if self.art == "wechsel":
            seite = -1.0 if (t % self.takt) < self.takt / 2 else 1.0
            return (seite * self.ziel[0], self.ziel[1]) if self.ziel[0] else (0.0, seite * self.ziel[1])
        if self.bahn == "kreis":
            return 0.42 * math.sin(w), -0.42 * math.cos(w)
        if self.bahn == "acht":                        # liegende Acht
            return 0.55 * math.sin(w), 0.3 * math.sin(2 * w)
        if self.bahn == "wippe":
            return 0.42 * math.sin(w), 0.0
        if self.bahn == "vorzurueck":
            return 0.0, 0.38 * math.sin(w)
        return self.ziel


def _u(name, anleitung, art, figur, ziel=(0.0, 0.0), bahn="", takt=6.0):
    return Uebung(name, anleitung, art, figur, ziel, bahn, takt)


# Eigene Übungsfolgen je Haltung. Figur-Namen: stand, stand_seite, stuetz, stuetz_knie, boot, boot_zug, bruecke, bruecke_bein
HALTUNGEN = {
    "Gleichgewicht": ("Stehend auf dem Board – Grundlage für alles", (
        _u("Ruhig stehen", "Füße hüftbreit auf das Board, Knie locker. Den Punkt ruhig in der Mitte halten.", "halten", "stand"),
        _u("Gewicht wechseln", "Gewicht im Takt auf das linke und das rechte Bein verlagern. Langsam und kontrolliert.",
           "wechsel", "stand_seite", (0.38, 0.0), takt=7.0),
        _u("Ballen und Fersen", "Sanft nach vorn auf die Ballen und zurück auf die Fersen wippen.", "nachfahren", "stand",
           bahn="vorzurueck", takt=6.0),
        _u("Hüftkreis", "Mit der Hüfte einen gleichmäßigen Kreis fahren und dem Leuchtpunkt folgen.", "nachfahren", "stand",
           bahn="kreis", takt=9.0),
        _u("Liegende Acht", "Dem Leuchtpunkt auf der liegenden Acht folgen – fließend, ohne Ruck.", "nachfahren", "stand",
           bahn="acht", takt=11.0),
        _u("Kniebeuge halten", "In eine halbe Kniebeuge gehen, Rücken gerade, Arme nach vorn. Mitte halten.", "halten", "stand"),
    )),
    "Stütz": ("Unterarme oder Hände auf dem Board – Rumpf und Schultern", (
        _u("Unterarmstütz", "Unterarme auf das Board, Körper gerade wie ein Brett, Bauch fest. Mitte halten.", "halten", "stuetz"),
        _u("Knie zum Ellbogen", "Im Stütz abwechselnd das linke und rechte Knie zum Ellbogen ziehen und zurück.", "wechsel",
           "stuetz_knie", (0.32, 0.0), takt=4.0),
        _u("Stütz-Wippe", "Im Stütz das Gewicht langsam von links nach rechts schieben.", "nachfahren", "stuetz",
           bahn="wippe", takt=7.0),
        _u("Stütz-Kreis", "Im Stütz mit den Schultern einen kleinen Kreis fahren.", "nachfahren", "stuetz", bahn="kreis",
           takt=10.0),
        _u("Hoher Stütz", "Hände auf das Board, Arme gestreckt, Körper gerade. Ruhig in der Mitte bleiben.", "halten", "stuetz"),
        _u("Stütz vor und zurück", "Im Stütz den Körper ein Stück nach vorn und wieder zurück schieben.", "nachfahren",
           "stuetz", bahn="vorzurueck", takt=6.0),
    )),
    "Boot": ("Sitzend auf dem Board, Beine angehoben – Bauch und Gleichgewicht", (
        _u("Boot halten", "Auf das Board setzen, Beine anheben, Oberkörper leicht zurück. Mitte halten.", "halten", "boot"),
        _u("Rudern", "Im Boot die Arme abwechselnd links und rechts nach hinten ziehen, als würdest du rudern.", "wechsel",
           "boot_zug", (0.3, 0.0), takt=5.0),
        _u("Boot-Wippe", "Im Boot langsam nach links und rechts neigen.", "nachfahren", "boot", bahn="wippe", takt=7.0),
        _u("Boot-Kreis", "Im Boot mit dem Oberkörper einen ruhigen Kreis fahren.", "nachfahren", "boot", bahn="kreis",
           takt=10.0),
        _u("Boot-Acht", "Im Boot dem Leuchtpunkt auf der liegenden Acht folgen.", "nachfahren", "boot", bahn="acht", takt=12.0),
        _u("Boot tief", "Beine gestreckt anheben und den Oberkörper tiefer nehmen. Mitte halten.", "halten", "boot"),
    )),
    "Brücke": ("Rücken auf dem Boden, Füße auf dem Board – Po und hintere Beine", (
        _u("Brücke halten", "Auf den Rücken legen, Füße auf das Board, Hüfte heben. Mitte halten.", "halten", "bruecke"),
        _u("Bein im Wechsel", "In der Brücke abwechselnd ein Bein strecken und wieder abstellen.", "wechsel",
           "bruecke_bein", (0.32, 0.0), takt=6.0),
        _u("Brücken-Wippe", "In der Brücke das Gewicht langsam von einem Fuß auf den anderen schieben.", "nachfahren",
           "bruecke", bahn="wippe", takt=7.0),
        _u("Fersen und Ballen", "In der Brücke abwechselnd über die Fersen und die Ballen drücken.", "nachfahren", "bruecke",
           bahn="vorzurueck", takt=6.0),
        _u("Brücken-Kreis", "In der Brücke mit den Füßen einen kleinen Kreis auf dem Board fahren.", "nachfahren",
           "bruecke", bahn="kreis", takt=10.0),
        _u("Hohe Brücke", "Hüfte so hoch wie möglich, Bauch fest. Ruhig in der Mitte halten.", "halten", "bruecke"),
    )),
}


@dataclass
class Training:
    """Geführtes Programm einer Haltung: je Übung Vorbereitung (Anleitung, „Start in 3“), dann die Übung.
    Wert je Übung = Anteil der Zeit im Zielkreis in Prozent. Spuren werden für die Auswertung aufgezeichnet."""
    haltung: str = "Gleichgewicht"
    dauer_uebung: float = 30.0
    vorbereitung: float = 8.0
    radius: float = 0.16
    runde: int = 0                   # weitere Runden („5 Minuten mehr“) mischen die Reihenfolge anders
    dauer: float = 0.0               # wird berechnet
    zeit: float = 0.0
    ergebnisse: list = field(default_factory=list)   # [(name, art, prozent)]
    spuren: list = field(default_factory=list)       # je Übung: [(t, x, y, zx, zy)]
    statistik: Statistik = field(default_factory=Statistik)

    def __post_init__(self) -> None:
        folge = list(HALTUNGEN[self.haltung][1])
        if self.runde:
            erste = folge[0]
            rest = folge[1:]
            random.Random(self.runde).shuffle(rest)
            folge = [erste] + rest
        self.programm = folge
        self.dauer = len(folge) * (self.vorbereitung + self.dauer_uebung)
        self._innen = 0.0
        self._frei = 0.0                 # Umstiegszeit bei Wechselübungen, zählt nicht
        self._spur: list = []
        self._abtasten = 0.0

    @property
    def fertig(self) -> bool:
        return self.zeit >= self.dauer - 1e-6

    @property
    def abschnitt(self) -> float:
        return self.vorbereitung + self.dauer_uebung

    @property
    def index(self) -> int:
        return min(len(self.programm) - 1, int(self.zeit // self.abschnitt))

    @property
    def uebung(self) -> Uebung:
        return self.programm[self.index]

    @property
    def phase_zeit(self) -> float:
        return self.zeit - self.index * self.abschnitt

    @property
    def phase(self) -> str:
        if self.fertig:
            return "fertig"
        return "vorbereiten" if self.phase_zeit < self.vorbereitung else "uebung"

    @property
    def rest(self) -> float:
        """Restzeit der aktuellen Phase in Sekunden."""
        if self.phase == "vorbereiten":
            return self.vorbereitung - self.phase_zeit
        return max(0.0, self.abschnitt - self.phase_zeit)

    @property
    def ziel(self) -> tuple[float, float]:
        return self.uebung.ziel_bei(max(0.0, self.phase_zeit - self.vorbereitung))

    @property
    def prozent_jetzt(self) -> int:
        t = self.phase_zeit - self.vorbereitung - self._frei
        return min(100, round(100 * self._innen / t)) if t > 0.3 else 0

    def schritt(self, dt: float, x: float, y: float) -> bool:
        """True, wenn gerade eine Übung abgeschlossen wurde."""
        if self.fertig:
            return False
        index = self.index
        self.zeit += dt
        if self.index == index and not self.fertig and self.phase == "uebung":
            zx, zy = self.ziel
            self.statistik.erfassen(dt, x, y)
            u = self.uebung
            t = self.phase_zeit - self.vorbereitung
            if u.art == "wechsel" and t % (u.takt / 2) < 0.8:
                self._frei += dt
            elif math.dist((x, y), (zx, zy)) <= self.radius:
                self._innen += dt
            self._abtasten -= dt
            if self._abtasten <= 0:
                self._spur.append((round(self.phase_zeit - self.vorbereitung, 2), round(x, 3), round(y, 3),
                                   round(zx, 3), round(zy, 3)))
                self._abtasten = 0.05
        if self.index != index or self.fertig:
            u = self.programm[index]
            wertbar = max(1.0, self.dauer_uebung - self._frei)
            self.ergebnisse.append((u.name, u.art, min(100, round(100 * self._innen / wertbar))))
            self.spuren.append(self._spur)
            self._innen, self._frei, self._spur, self._abtasten = 0.0, 0.0, [], 0.0
            return True
        return False

    def wert(self, *arten: str) -> int:
        werte = [p for _, a, p in self.ergebnisse if not arten or a in arten]
        return round(sum(werte) / len(werte)) if werte else 0

    def anzahl(self, art: str) -> int:
        return sum(1 for u in self.programm if u.art == art)

    @property
    def punkte(self) -> int:
        return self.wert()


STUFEN = ("Leicht", "Mittel", "Schwer")

# Einstellungen je Spiel und Stufe (Leicht, Mittel, Schwer)
STUFEN_WERTE = {
    "Ruhepunkt": ({"radius_start": 0.45, "radius_ende": 0.2}, {}, {"radius_start": 0.28, "radius_ende": 0.08}),
    "Sternfaenger": ({"tempo": 1.1, "fang_radius": 0.13}, {}, {"tempo": 1.8, "fang_radius": 0.075}),
    "Ausweichen": ({"leben": 5, "faktor": 0.75}, {}, {"leben": 2, "faktor": 1.35}),
    "Labyrinth": ({"zellen": 3, "tempo": 0.8}, {}, {"zellen": 6, "tempo": 1.0}),
    "Zielscheibe": ({"halten": 1.0, "radius_start": 0.22, "radius_ende": 0.12}, {},
                    {"halten": 2.0, "radius_start": 0.14, "radius_ende": 0.06}),
    "Slalom": ({"luecke": 0.55, "fall": 0.35, "leben": 5}, {}, {"luecke": 0.32, "fall": 0.7, "leben": 2}),
    "Spurfolger": ({"tempo": 0.55, "radius": 0.2}, {}, {"tempo": 1.1, "radius": 0.1}),
    "Abfahrt": ({"tempo": 22.0, "tor": 3.2, "hindernisse": 0.35}, {"tempo": 26.0, "tor": 2.5, "hindernisse": 0.55},
                {"tempo": 32.0, "tor": 1.9, "hindernisse": 0.8}),
    "Tunnelflug": ({"tempo": 45.0, "loch": 3.4, "leben": 5}, {"tempo": 55.0, "loch": 2.9, "leben": 3},
                   {"tempo": 68.0, "loch": 2.4, "leben": 2}),
    "Schluchtflug": ({"tempo": 40.0, "bogen": 6.8, "nadeln": 0.25}, {"tempo": 48.0, "bogen": 5.8, "nadeln": 0.38},
                     {"tempo": 60.0, "bogen": 4.6, "nadeln": 0.5}),
    "Wolkenbahn": ({"tempo": 9.0, "luecken": 0.3}, {"tempo": 11.0, "luecken": 0.45}, {"tempo": 14.0, "luecken": 0.6}),
    "Wellenreiten": ({"tempo": 16.0, "bojen": 0.3}, {"tempo": 20.0, "bojen": 0.5}, {"tempo": 26.0, "bojen": 0.75}),
    "Training": ({"dauer_uebung": 20.0, "radius": 0.21}, {"dauer_uebung": 30.0, "radius": 0.16},
                 {"dauer_uebung": 40.0, "radius": 0.11}),
}


def spiel_erzeugen(klasse, stufe: int = 1, dauer: float = 60.0, **weitere):
    """Spiel mit den Werten der Stufe (0 Leicht, 1 Mittel, 2 Schwer) anlegen."""
    werte = dict(STUFEN_WERTE.get(klasse.__name__, ({}, {}, {}))[max(0, min(2, stufe))])
    werte.update(weitere)
    if klasse is Training:                      # Dauer ergibt sich aus dem Programm
        return klasse(**werte)
    return klasse(dauer=dauer, **werte)
