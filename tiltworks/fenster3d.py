"""Brücke zu den 3D-Spielen.

Die 3D-Spiele (three.js, Ordner web3d) laufen in einem Browserfenster im App-Modus ohne Adressleiste.
Tiltworks behält die Verbindung zum Board, die Töne und die Wertung:

* Ein kleiner Webserver nur auf 127.0.0.1 liefert die Seite aus.
* ``GET /zustand`` sendet etwa 60-mal pro Sekunde Neigung, Countdown, Pause und Restzeit (Server-Sent Events).
* ``POST /ereignis`` meldet Punkte, Treffer und Tasten aus dem 3D-Fenster zurück.

Jede Sitzung hat ein Zufallskennwort, damit keine andere Seite mitreden kann.
"""
from __future__ import annotations

import json
import os
import queue
import secrets
import shutil
import subprocess
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

from . import config

ORDNER = os.path.join(config.PROGRAMM, "tiltworks", "web3d")
if not os.path.isdir(ORDNER):                     # beim Start aus dem Quellcode
    ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web3d")

ARTEN = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css",
         ".png": "image/png", ".txt": "text/plain; charset=utf-8"}


def browser_finden() -> str | None:
    """Edge oder Chrome (oder Brave) suchen: Sie können ein Fenster im App-Modus ohne Adressleiste öffnen."""
    orte = []
    for basis in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        if basis:
            orte += [os.path.join(basis, "Microsoft", "Edge", "Application", "msedge.exe"),
                     os.path.join(basis, "Google", "Chrome", "Application", "chrome.exe"),
                     os.path.join(basis, "BraveSoftware", "Brave-Browser", "Application", "brave.exe")]
    for pfad in orte:
        if os.path.isfile(pfad):
            return pfad
    for name in ("msedge", "chrome"):
        gefunden = shutil.which(name)
        if gefunden:
            return gefunden
    return None


class _Handler(BaseHTTPRequestHandler):
    bruecke: "Bruecke"

    def log_message(self, *args) -> None:          # keine Konsolenausgabe
        pass

    def _erlaubt(self, abfrage: dict) -> bool:
        return abfrage.get("k", [""])[0] == self.bruecke.kennwort

    def do_GET(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        abfrage = parse_qs(url.query)
        if url.path == "/zustand":
            if not self._erlaubt(abfrage):
                self.send_error(403)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            b = self.bruecke
            b.verbunden = True
            try:
                while not b.geschlossen:
                    with b.lock:
                        daten = json.dumps(b.zustand)
                    self.wfile.write(f"data: {daten}\n\n".encode())
                    self.wfile.flush()
                    time.sleep(1 / 60)
            except (ConnectionError, OSError):
                pass
            b.verbunden = False
            return
        pfad = os.path.normpath(os.path.join(ORDNER, url.path.lstrip("/") or "index.html"))
        if not pfad.startswith(os.path.normpath(ORDNER)) or not os.path.isfile(pfad):
            self.send_error(404)
            return
        with open(pfad, "rb") as fh:
            inhalt = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", ARTEN.get(os.path.splitext(pfad)[1], "application/octet-stream"))
        self.send_header("Content-Length", str(len(inhalt)))
        self.end_headers()
        self.wfile.write(inhalt)

    def do_POST(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        if url.path != "/ereignis" or not self._erlaubt(parse_qs(url.query)):
            self.send_error(403)
            return
        laenge = min(int(self.headers.get("Content-Length") or 0), 10_000)
        try:
            daten = json.loads(self.rfile.read(laenge) or b"{}")
        except ValueError:
            daten = None
        if isinstance(daten, dict):
            self.bruecke.ereignisse.put(daten)
        self.send_response(204)
        self.end_headers()


class Bruecke:
    """Webserver und Browserfenster für ein 3D-Spiel."""

    def __init__(self) -> None:
        self.kennwort = secrets.token_urlsafe(16)
        self.lock = threading.Lock()
        self.zustand: dict = {"x": 0.0, "y": 0.0, "board": False, "countdown": 0.0, "pause": False, "rest": 0.0,
                              "ende": False}
        self.ereignisse: queue.Queue = queue.Queue()
        self.geschlossen = False
        self.verbunden = False
        self.prozess: subprocess.Popen | None = None
        handler = type("Handler", (_Handler,), {"bruecke": self})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    @property
    def port(self) -> int:
        return self.server.server_address[1]

    def adresse(self, **werte) -> str:
        return f"http://127.0.0.1:{self.port}/index.html?" + urlencode({"k": self.kennwort, **werte})

    def oeffnen(self, **werte) -> str:
        """Browserfenster öffnen. Rückgabe: 'app' (eigenes Fenster), 'browser' (normaler Tab) oder 'fehlt'."""
        url = self.adresse(**werte)
        exe = browser_finden()
        if exe:
            profil = os.path.join(config.WURZEL, "3d-fenster")
            try:
                self.prozess = subprocess.Popen(
                    [exe, f"--app={url}", f"--user-data-dir={profil}", "--start-fullscreen", "--no-first-run",
                     "--no-default-browser-check", "--disable-features=Translate", "--disable-sync",
                     "--autoplay-policy=no-user-gesture-required"],
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                return "app"
            except OSError:
                self.prozess = None
        return "browser" if webbrowser.open(url) else "fehlt"

    def setzen(self, **werte) -> None:
        with self.lock:
            self.zustand.update(werte)

    def abholen(self) -> list[dict]:
        liste = []
        while True:
            try:
                liste.append(self.ereignisse.get_nowait())
            except queue.Empty:
                return liste

    def schliessen(self, verzoegerung: float = 0.0) -> None:
        """Fenster und Server beenden (optional nach kurzer Zeit, damit das Fenster „Fertig“ zeigen kann)."""
        def zu():
            if verzoegerung:
                time.sleep(verzoegerung)
            self.geschlossen = True
            if self.prozess and self.prozess.poll() is None:
                self.prozess.terminate()
            self.server.shutdown()
            self.server.server_close()
        if verzoegerung:
            threading.Thread(target=zu, daemon=True).start()
        else:
            zu()

    @property
    def fenster_offen(self) -> bool:
        return self.prozess is not None and self.prozess.poll() is None
