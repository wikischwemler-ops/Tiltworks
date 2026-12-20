"""Bluetooth-LE-Anbindung des Neigungssensors.

Tiltworks abonniert jeden bekannten Messkanal, den das Gerät anbietet:
- die TX-Eigenschaft eines UART-Dienstes (Nordic-UART-Schema, zwei UUID-Varianten),
- den eigenen Messkanal des GoBalance-Boards (``856b152b-…``, 20-Byte-Pakete ``41 … 42``).
Wie ein Paket aufgebaut ist, legt ``Decoder`` fest; die Werte dafür werden per
``python -m tiltworks --mitschnitt`` ermittelt und in ``tiltworks.json`` eingetragen.
"""
from __future__ import annotations

import asyncio
import os
import struct
import threading
import time
from dataclasses import dataclass, field

UART_VARIANTEN = ("b5a3", "d5a3")
SERVICE_UUIDS = [f"6e400001-{v}-f393-e0a9-e50e24dcca9e" for v in UART_VARIANTEN]
# Eigener Messkanal des GoBalance-Boards (Hersteller "Particula"); sendet ohne Startbefehl.
GOBALANCE_KANAL = "856b152b-734a-5546-bf2b-ed4898184e12"
GERAETE_NAMEN = ("GoBalance",)


def char_uuid(nummer: int, variante: str) -> str:
    """nummer 2 = RX (schreiben), 3 = TX (Benachrichtigungen)."""
    return f"6e40000{nummer}-{variante}-f393-e0a9-e50e24dcca9e"


@dataclass
class Decoder:
    """Liest zwei Neigungsachsen aus einem Paket.

    format: struct-Zeichen je Wert, z. B. "<h" (int16, little endian), "<f" (float).
    x_offset / y_offset: Byte-Position im Paket. skala: Wert, der dem vollen Ausschlag entspricht.
    praefix: optional erstes Byte (hex), das Messpakete kennzeichnet; andere Pakete werden ignoriert.
    """
    format: str = "<h"
    x_offset: int = 0
    y_offset: int = 2
    skala: float = 4096.0
    x_umkehren: bool = False
    y_umkehren: bool = False
    praefix: str | None = None

    def lesen(self, paket: bytes) -> tuple[float, float] | None:
        if self.praefix is not None:
            if not paket or paket[0] != int(self.praefix, 16):
                return None
        groesse = struct.calcsize(self.format)
        if len(paket) < max(self.x_offset, self.y_offset) + groesse:
            return None
        x = struct.unpack_from(self.format, paket, self.x_offset)[0] / self.skala
        y = struct.unpack_from(self.format, paket, self.y_offset)[0] / self.skala
        if self.x_umkehren:
            x = -x
        if self.y_umkehren:
            y = -y
        return begrenzen(x), begrenzen(y)


def begrenzen(v: float) -> float:
    return max(-1.0, min(1.0, v))


@dataclass
class Neigung:
    """Gemeinsamer Zustand zwischen Bluetooth-Thread und Spiel."""
    x: float = 0.0
    y: float = 0.0
    verbunden: bool = False
    status: str = "nicht verbunden"
    zeit: float = 0.0
    lock: threading.Lock = field(default_factory=threading.Lock)

    def setzen(self, x: float, y: float) -> None:
        with self.lock:
            self.x, self.y, self.zeit = x, y, time.monotonic()


async def suchen(dauer: float = 8.0):
    """Liefert (Gerät, Werbedaten, Kennung) für alle Geräte in Reichweite.

    Kennung: UART-Variante, "GoBalance" bei bekanntem Gerätenamen (das Board kündigt seine
    Dienste nicht an), sonst None."""
    from bleak import BleakScanner
    funde = await BleakScanner.discover(timeout=dauer, return_adv=True)
    ergebnis = []
    for geraet, adv in funde.values():
        uuids = [u.lower() for u in (adv.service_uuids or [])]
        variante = next((v for v in UART_VARIANTEN if any(v in u and u.startswith("6e400001") for u in uuids)), None)
        name = adv.local_name or geraet.name or ""
        if variante is None and name.startswith(GERAETE_NAMEN):
            variante = "GoBalance"
        ergebnis.append((geraet, adv, variante))
    ergebnis.sort(key=lambda e: (e[2] is None, -(e[1].rssi or -999)))
    return ergebnis


def messkanaele(dienste, kanal: str | None = None) -> tuple[list[str], str | None]:
    """Wählt die zu abonnierenden Eigenschaften und die Eigenschaft für den Startbefehl.

    kanal: feste UUID aus tiltworks.json; sonst alle bekannten Messkanäle, die das Gerät hat.
    """
    vorhanden = {ch.uuid.lower() for d in dienste for ch in d.characteristics}
    abos: list[str] = []
    schreiben = None
    for d in dienste:
        for v in UART_VARIANTEN:
            if d.uuid.lower() == f"6e400001-{v}-f393-e0a9-e50e24dcca9e":
                abos.append(char_uuid(3, v))
                schreiben = char_uuid(2, v)
    if GOBALANCE_KANAL in vorhanden:
        abos.append(GOBALANCE_KANAL)
    if kanal:
        abos = [kanal.lower()] if kanal.lower() in vorhanden else []
    return abos, schreiben


async def board_finden(adresse: str | None, dauer: float = 20.0):
    """Sucht das Board: über die Adresse, oder ohne Adresse über den Gerätenamen (GoBalance …)."""
    from bleak import BleakScanner
    if adresse:
        return await BleakScanner.find_device_by_address(adresse, timeout=dauer)
    return await BleakScanner.find_device_by_filter(
        lambda g, adv: (adv.local_name or g.name or "").startswith(GERAETE_NAMEN), timeout=dauer)


async def verbinden(adresse: str | None, beim_paket, start_bytes: bytes | None = None, stop: asyncio.Event | None = None,
                    kanal: str | None = None):
    """Verbindet, abonniert die Messkanäle und ruft beim_paket(bytes) für jedes Paket auf."""
    from bleak import BleakClient
    # Windows findet das Board über die bloße Adresse oft nicht; erst suchen, dann verbinden.
    geraet = await board_finden(adresse)
    if geraet is None:
        raise RuntimeError("Board nicht gefunden – einschalten, Handy-Bluetooth aus")
    async with BleakClient(geraet, timeout=20) as client:
        abos, schreiben = messkanaele(client.services, kanal)
        if not abos:
            raise RuntimeError("Gerät hat keinen bekannten Messkanal (UART oder GoBalance)")
        for uuid in abos:
            await client.start_notify(uuid, lambda _c, daten: beim_paket(bytes(daten)))
        if start_bytes and schreiben:
            await client.write_gatt_char(schreiben, start_bytes, response=False)
        stop = stop or asyncio.Event()
        while client.is_connected and not stop.is_set():
            await asyncio.sleep(0.2)


class SensorThread(threading.Thread):
    """Hält die Verbindung im Hintergrund und verbindet bei Abbruch neu."""

    def __init__(self, adresse: str | None, decoder: Decoder, neigung: Neigung, start_bytes: bytes | None = None,
                 kanal: str | None = None, protokoll: str | None = None):
        super().__init__(daemon=True)
        self.adresse, self.decoder, self.neigung, self.start_bytes = adresse, decoder, neigung, start_bytes
        self.kanal = kanal
        self.protokoll = protokoll          # Datei für Verbindungsereignisse (Fehlersuche)

    def notieren(self, text: str) -> None:
        if not self.protokoll:
            return
        try:
            if os.path.exists(self.protokoll) and os.path.getsize(self.protokoll) > 200_000:
                os.replace(self.protokoll, self.protokoll + ".alt")
            with open(self.protokoll, "a", encoding="utf-8") as fh:
                fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {text}\n")
        except OSError:
            pass

    def _paket(self, paket: bytes) -> None:
        wert = self.decoder.lesen(paket)
        if wert is not None:
            self.neigung.setzen(*wert)
            if not self.neigung.verbunden:
                self.notieren("verbunden, Messwerte kommen an")
            self.neigung.verbunden = True
            self.neigung.status = "Sensor verbunden"

    def run(self) -> None:
        while True:
            try:
                self.neigung.status = "suche Board …"
                asyncio.run(verbinden(self.adresse, self._paket, self.start_bytes, kanal=self.kanal))
            except Exception as exc:  # noqa: BLE001 - Verbindung soll nie das Spiel beenden
                self.neigung.status = str(exc)[:70] or type(exc).__name__
                self.notieren(f"{type(exc).__name__}: {exc}")
            if self.neigung.verbunden:
                self.notieren("Verbindung getrennt")
            self.neigung.verbunden = False
            time.sleep(3)
