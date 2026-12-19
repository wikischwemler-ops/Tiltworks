"""Erzeugt Tiltworks' eigene Musik und Töne (synthetisch, keine fremden Aufnahmen).

    py tools/klaenge_erzeugen.py      (braucht numpy)  ->  tiltworks/klaenge/*.wav

Musik:
  menue.wav        ruhiger Klangteppich für Menü und Ergebnis (Am7 – Fmaj7 – Cmaj7 – G6, 72 bpm)
  spiel_basis.wav  Spiel-Grundschicht: Flächen und Bass (Dm9 – Bbmaj7 – Fadd9 – C, 100 bpm)
  spiel_antrieb.wav  zweite Schicht, gleich lang: Beat, Hi-Hats, Arpeggio – wird im Spiel
                   mit der Zeit lauter, so steigt die Spannung
Töne: klick, countdown, los, erfolg, kombo, fehler, bestwert, ende
Alle Musikstücke sind nahtlos schleifbar (der Nachhall am Ende wird an den Anfang gelegt).
"""
from __future__ import annotations

import os
import wave

import numpy as np

RATE = 32000
ZIEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tiltworks", "klaenge")
RNG = np.random.default_rng(7)


def hz(note: str) -> float:
    namen = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7,
             "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
    name, oktave = note[:-1], int(note[-1])
    return 440.0 * 2 ** ((namen[name] + 12 * (oktave + 1) - 69) / 12)


def zeit(sek: float) -> np.ndarray:
    return np.arange(int(sek * RATE)) / RATE


def huelle(n: int, a: float, r: float) -> np.ndarray:
    """Anstieg a und Ausklang r in Sekunden, dazwischen gehalten."""
    e = np.ones(n)
    na, nr = min(n, int(a * RATE)), min(n, int(r * RATE))
    if na:
        e[:na] = np.linspace(0, 1, na) ** 2
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e


def flaeche(f: float, sek: float, hell: float = 0.35) -> np.ndarray:
    """Weiche Fläche: drei leicht verstimmte Stimmen mit wenigen Obertönen."""
    t = zeit(sek)
    s = np.zeros_like(t)
    for verstimmung in (-0.18, 0.0, 0.21):
        ff = f * 2 ** (verstimmung / 12)
        phase = RNG.uniform(0, 2 * np.pi)
        for k, amp in ((1, 1.0), (2, hell), (3, hell * 0.4), (4, hell * 0.15)):
            s += amp * np.sin(2 * np.pi * ff * k * t + phase * k)
    zittern = 1 + 0.08 * np.sin(2 * np.pi * 0.23 * t + RNG.uniform(0, 6))
    return s * zittern / 6


def glocke(f: float, sek: float = 1.6, abkling: float = 3.0) -> np.ndarray:
    t = zeit(sek)
    s = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t * 4)
         + 0.12 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 7))
    return s * np.exp(-t * abkling) * huelle(len(t), 0.004, 0.05)


def zupf(f: float, sek: float = 0.35) -> np.ndarray:
    t = zeit(sek)
    s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 12)
    return s * np.exp(-t * 9) * huelle(len(t), 0.003, 0.03)


def bass(f: float, sek: float) -> np.ndarray:
    t = zeit(sek)
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 2 * t)
    return s * huelle(len(t), 0.02, 0.25)


def kick(sek: float = 0.45) -> np.ndarray:
    t = zeit(sek)
    f = 45 + 95 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-t * 9) * huelle(len(t), 0.002, 0.05)


def hihat(sek: float = 0.07) -> np.ndarray:
    n = int(sek * RATE)
    rausch = RNG.standard_normal(n)
    rausch = np.diff(np.concatenate([[0], rausch]))           # Höhen betonen
    return rausch * np.exp(-np.arange(n) / RATE * 60) * 0.5


def klatsch(sek: float = 0.25) -> np.ndarray:
    n = int(sek * RATE)
    t = np.arange(n) / RATE
    return RNG.standard_normal(n) * np.exp(-t * 22) * 0.6


def legen(spur: np.ndarray, klang: np.ndarray, start: float, laut: float = 1.0) -> None:
    """Klang ab Sekunde start in die (zu lange angelegte) Spur addieren."""
    i = int(start * RATE)
    spur[i:i + len(klang)] += klang[: max(0, len(spur) - i)] * laut


def hall(s: np.ndarray, menge: float = 0.35) -> np.ndarray:
    """Einfacher Raumhall aus mehreren rückgekoppelten Verzögerungen."""
    aus = s.copy()
    for ms, rueck in ((97, 0.5), (131, 0.45), (173, 0.42), (229, 0.38)):
        d = int(ms / 1000 * RATE)
        y = np.zeros(len(s) + d * 12)
        y[:len(s)] = s
        for k in range(1, 12):
            y[d * k:d * k + len(s)] += s * (rueck ** k)
        aus += y[:len(s)] * menge / 4
    return aus


def schleife(spur: np.ndarray, laenge: float) -> np.ndarray:
    """Spur auf Schleifenlänge kürzen, Überhang an den Anfang legen (nahtloser Übergang)."""
    n = int(laenge * RATE)
    aus = spur[:n].copy()
    rest = spur[n:]
    aus[:min(n, len(rest))] += rest[:n]
    return aus


def normal(s: np.ndarray, spitze: float = 0.8) -> np.ndarray:
    return s / (np.max(np.abs(s)) + 1e-9) * spitze


def speichern(name: str, s: np.ndarray) -> None:
    s = np.clip(s, -1, 1)
    daten = (s * 32767).astype("<i2").tobytes()
    with wave.open(os.path.join(ZIEL, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(daten)
    print(f"{name}.wav  {len(s) / RATE:5.1f} s")


# ---- Musik ---------------------------------------------------------------------------------
def menue_musik() -> np.ndarray:
    takt = 60 / 72 * 4
    akkorde = [("A2", ["A3", "C4", "E4", "G4"]), ("F2", ["F3", "A3", "C4", "E4"]),
               ("C3", ["G3", "C4", "E4", "B4"]), ("G2", ["G3", "B3", "D4", "E4"])]
    laenge = takt * 2 * len(akkorde)
    spur = np.zeros(int((laenge + 6) * RATE))
    for i, (grund, toene) in enumerate(akkorde):
        start = i * takt * 2
        for n in toene:
            legen(spur, flaeche(hz(n), takt * 2 + 1.5) * huelle(int((takt * 2 + 1.5) * RATE), 1.2, 1.6), start, 0.22)
        legen(spur, bass(hz(grund), takt * 2 + 0.5), start, 0.35)
        # sanfte Glocken: aufsteigende Töne aus dem Akkord, eine Oktave höher
        muster = [0, 2, 1, 3, 2, 1, 3, 0]
        for k, idx in enumerate(muster):
            if (i + k) % 3 == 2:
                continue                                    # Lücken lassen – ruhiger
            f = hz(toene[idx]) * 2
            legen(spur, glocke(f, 2.2, 2.2), start + k * takt / 4, 0.16)
    return normal(schleife(hall(spur, 0.6), laenge), 0.7)


SPIEL_TAKT = 60 / 100 * 4
SPIEL_AKKORDE = [("D2", ["D3", "F3", "A3", "C4", "E4"]), ("Bb1", ["Bb2", "D3", "F3", "A3", "C4"]),
                 ("F2", ["F3", "A3", "C4", "G4", "A4"]), ("C2", ["C3", "E3", "G3", "D4", "E4"])]


def spiel_basis() -> np.ndarray:
    laenge = SPIEL_TAKT * 2 * len(SPIEL_AKKORDE)
    spur = np.zeros(int((laenge + 6) * RATE))
    for i, (grund, toene) in enumerate(SPIEL_AKKORDE):
        start = i * SPIEL_TAKT * 2
        for n in toene[:4]:
            d = SPIEL_TAKT * 2 + 1.0
            legen(spur, flaeche(hz(n), d, 0.5) * huelle(int(d * RATE), 0.6, 1.0), start, 0.18)
        for k in range(8):                                    # Bass auf jedem Viertel, synkopisch betont
            laut = 0.5 if k % 2 == 0 else 0.3
            legen(spur, bass(hz(grund), SPIEL_TAKT / 4 * 0.9), start + k * SPIEL_TAKT / 4, laut)
    return normal(schleife(hall(spur, 0.4), laenge), 0.7)


def spiel_antrieb() -> np.ndarray:
    laenge = SPIEL_TAKT * 2 * len(SPIEL_AKKORDE)
    spur = np.zeros(int((laenge + 6) * RATE))
    sech = SPIEL_TAKT / 16
    for i, (_, toene) in enumerate(SPIEL_AKKORDE):
        start = i * SPIEL_TAKT * 2
        for schlag in range(8):                               # Beat: Kick auf 1 und 3, Klatschen auf 2 und 4
            t = start + schlag * SPIEL_TAKT / 4
            legen(spur, kick(), t, 0.9 if schlag % 2 == 0 else 0.0)
            if schlag % 2 == 1:
                legen(spur, klatsch(), t, 0.35)
            legen(spur, hihat(), t + SPIEL_TAKT / 8, 0.25)
        arp = [0, 2, 4, 3, 1, 2, 4, 2]                         # Sechzehntel-Arpeggio
        for k in range(32):
            n = toene[arp[k % len(arp)]]
            legen(spur, zupf(hz(n) * 2, 0.3), start + k * sech, 0.22 if k % 4 == 0 else 0.14)
    return normal(schleife(hall(spur, 0.25), laenge), 0.75)


# ---- Töne -----------------------------------------------------------------------------------
def toene() -> dict[str, np.ndarray]:
    t = {}
    t["klick"] = normal(glocke(hz("E6"), 0.12, 30), 0.35)
    t["countdown"] = normal(glocke(hz("A5"), 0.35, 10), 0.5)
    t["los"] = normal(glocke(hz("A6"), 0.9, 5) + glocke(hz("E6"), 0.9, 5) * 0.6, 0.6)
    s = np.zeros(int(0.8 * RATE))
    legen(s, glocke(hz("E6"), 0.6, 7), 0.0, 1.0)
    legen(s, glocke(hz("B6"), 0.6, 7), 0.07, 0.8)
    t["erfolg"] = normal(hall(s, 0.4), 0.55)
    s = np.zeros(int(1.0 * RATE))
    for k, n in enumerate(("C6", "E6", "G6", "C7")):
        legen(s, glocke(hz(n), 0.6, 6), k * 0.05, 0.8)
    t["kombo"] = normal(hall(s, 0.5), 0.6)
    d = zeit(0.45)
    f = 220 * np.exp(-d * 4)
    s = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-d * 8) + kick(0.45) * 0.8
    t["fehler"] = normal(s, 0.6)
    s = np.zeros(int(2.4 * RATE))
    for k, n in enumerate(("C5", "E5", "G5", "C6", "E6", "G6", "C7")):
        legen(s, glocke(hz(n), 1.4, 3), k * 0.09, 0.8)
    legen(s, flaeche(hz("C4"), 2.0) * huelle(int(2.0 * RATE), 0.05, 1.2), 0.0, 0.5)
    t["bestwert"] = normal(hall(s, 0.6), 0.75)
    s = np.zeros(int(2.0 * RATE))
    for k, n in enumerate(("G4", "C5", "E5")):
        legen(s, glocke(hz(n), 1.6, 2.5), k * 0.12, 0.8)
    t["ende"] = normal(hall(s, 0.5), 0.6)
    return t


def main() -> None:
    os.makedirs(ZIEL, exist_ok=True)
    speichern("menue", menue_musik())
    speichern("spiel_basis", spiel_basis())
    speichern("spiel_antrieb", spiel_antrieb())
    for name, s in toene().items():
        speichern(name, s)


if __name__ == "__main__":
    main()
