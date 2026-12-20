"""Screenshot des 3D-Spiels für die README (Chrome oder Edge ohne Fenster, Software-Grafik).

Aufruf: py tools/screenshot_3d.py
"""
import os
import subprocess
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tiltworks import fenster3d  # noqa: E402

ZIEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "images")


class Leise(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main() -> None:
    exe = fenster3d.browser_finden()
    if not exe:
        sys.exit("Kein Edge oder Chrome gefunden")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Leise, directory=fenster3d.ORDNER))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as profil:
        for spiel, datei in (("schlucht", "schluchtflug.png"), ("abfahrt", "abfahrt.png"), ("tunnel", "tunnelflug.png"),
                              ("wolken", "wolkenbahn.png"), ("wellen", "wellenreiten.png")):
            subprocess.run([exe, "--headless=new", f"--user-data-dir={profil}", "--window-size=1280,720", "--hide-scrollbars",
                            "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--virtual-time-budget=9000",
                            f"--screenshot={os.path.join(ZIEL, datei)}",
                            f"http://127.0.0.1:{server.server_address[1]}/index.html?spiel={spiel}"],
                           check=True, capture_output=True)
    server.shutdown()
    print("gespeichert in", ZIEL)


if __name__ == "__main__":
    main()
