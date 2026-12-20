"""Werkzeuge, um den Sensor zu finden und sein Paketformat zu ermitteln.

    python -m tiltworks --suchen                 Geräte in Reichweite anzeigen
    python -m tiltworks --mitschnitt ADRESSE     Pakete roh mitschreiben (daten/mitschnitt-*.csv)
    python -m tiltworks --analyse DATEI          Mitschnitt auswerten: welche Bytes ändern sich beim Kippen?
"""
from __future__ import annotations

import asyncio
import csv
import os
import struct
import time
from statistics import pstdev

from . import sensor

DATEN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "daten")


def suchen() -> None:
    print("Suche 8 Sekunden nach Bluetooth-LE-Geräten …")
    for geraet, adv, variante in asyncio.run(sensor.suchen()):
        marke = "GoBalance-Board" if variante == "GoBalance" else (f"UART ({variante})" if variante else "")
        print(f"{geraet.address}  {adv.rssi:>4} dBm  {(adv.local_name or geraet.name or '-'):<28} {marke}")
    print("\nGeräte mit 'GoBalance-Board' oder 'UART' sind Kandidaten für den Balance-Sensor.")


def mitschnitt(adresse: str, sekunden: float = 60.0, start_hex: str | None = None) -> str:
    os.makedirs(DATEN, exist_ok=True)
    pfad = os.path.join(DATEN, f"mitschnitt-{time.strftime('%Y%m%d-%H%M%S')}.csv")
    start = time.monotonic()
    anzahl = 0
    with open(pfad, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["sekunden", "laenge", "hex"])

        def paket(daten: bytes) -> None:
            nonlocal anzahl
            anzahl += 1
            w.writerow([f"{time.monotonic() - start:.3f}", len(daten), daten.hex()])
            if anzahl % 10 == 1:
                print(f"{time.monotonic() - start:6.1f}s  {len(daten):3d} B  {daten.hex(' ')}")

        async def lauf() -> None:
            stop = asyncio.Event()
            asyncio.get_running_loop().call_later(sekunden, stop.set)
            await sensor.verbinden(adresse, paket, bytes.fromhex(start_hex) if start_hex else None, stop)

        print(f"Verbinde mit {adresse} – {sekunden:.0f} s mitschneiden. Board langsam nach links/rechts,"
              " dann vor/zurück kippen.")
        asyncio.run(lauf())
    print(f"{anzahl} Pakete gespeichert: {pfad}")
    return pfad


def analyse(pfad: str) -> list[tuple[int, str, float]]:
    """Sucht Byte-Positionen, deren Werte (int16/float) stark schwanken – das sind die Achsen."""
    pakete = []
    with open(pfad, encoding="utf-8") as fh:
        for zeile in csv.DictReader(fh):
            pakete.append(bytes.fromhex(zeile["hex"]))
    if not pakete:
        print("Keine Pakete im Mitschnitt.")
        return []
    laengen = {}
    for p in pakete:
        laengen[len(p)] = laengen.get(len(p), 0) + 1
    haeufig = max(laengen, key=laengen.get)
    gleich = [p for p in pakete if len(p) == haeufig]
    print(f"{len(pakete)} Pakete, häufigste Länge {haeufig} Bytes ({len(gleich)}×). Erste Bytes: "
          f"{sorted({p[0] for p in gleich})[:8]}")
    kandidaten = []
    for fmt, name in (("<h", "int16 LE"), (">h", "int16 BE"), ("<f", "float LE")):
        g = struct.calcsize(fmt)
        for off in range(0, haeufig - g + 1):
            werte = [struct.unpack_from(fmt, p, off)[0] for p in gleich]
            if fmt.endswith("f") and (any(abs(v) > 1e6 or v != v for v in werte)
                                      or max(abs(v) for v in werte) < 1e-3):
                continue   # kein sinnvoller Float (NaN, riesig oder nur Winzlinge aus Nullbytes)
            sd = pstdev(werte)
            if sd <= 0:
                continue
            # Echte Neigungswerte ändern sich von Paket zu Paket wenig (glatt); falsch gelesene
            # Bytes (falsche Position/Byte-Reihenfolge) springen. Kleiner = glatter = wahrscheinlicher.
            sprung = sum(abs(b - a) for a, b in zip(werte, werte[1:])) / max(1, len(werte) - 1) / sd
            kandidaten.append((off, name, sd, sprung, min(werte), max(werte)))
    # Positionen, die nur halb in einem Wert liegen, schwanken kaum: je Typ nur die mit
    # mindestens 1 % der größten Streuung behalten.
    groesste = {}
    for k in kandidaten:
        groesste[k[1]] = max(groesste.get(k[1], 0.0), k[2])
    kandidaten = [k for k in kandidaten if k[2] >= 0.01 * groesste[k[1]]]
    kandidaten.sort(key=lambda k: k[3])
    print("\nPosition  Typ        Streuung   Sprunghaft   Min .. Max")
    for off, name, sd, sprung, lo, hi in kandidaten[:12]:
        print(f"{off:>8}  {name:<9} {sd:>9.1f}   {sprung:>9.2f}   {lo:.1f} .. {hi:.1f}")
    print("\nDie zwei Positionen mit großer Streuung, die beim Kippen links/rechts bzw. vor/zurück reagieren,"
          " in tiltworks.json unter 'decoder' eintragen.")
    return [(k[0], k[1], k[2]) for k in kandidaten]
