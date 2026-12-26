"""Größe und Lage des Fensters (ohne Vollbild): immer ganz auf dem Bildschirm, im Seitenverhältnis 16:9.

Rechtecke sind (x, y, breite, hoehe); "frei" ist der Bildschirm ohne Taskleiste. Gezeichnet wird im Verhältnis
zur Fensterhöhe, deshalb wächst und schrumpft der Inhalt von selbst mit.
"""
from __future__ import annotations

import sys

ENTWURF = (1280, 720)
ANTEIL = 0.94                # so viel der freien Fläche belegt das Fenster höchstens: rundum bleibt ein Rand
GROESSTER = 1.4


def start(frei, rahmen=(16, 39)) -> tuple[int, int, int, int]:
    """Startrechteck samt Rahmen: mittig, Innenfläche 16:9. rahmen = Breite und Höhe von Rand und Titelleiste."""
    m = min((frei[2] * ANTEIL - rahmen[0]) / ENTWURF[0], (frei[3] * ANTEIL - rahmen[1]) / ENTWURF[1])
    if m > 1:                # große Bildschirme wachsen nur halb so schnell mit
        m = min(GROESSTER, 1 + (m - 1) / 2)
    b, h = int(ENTWURF[0] * m) + rahmen[0], int(ENTWURF[1] * m) + rahmen[1]
    return frei[0] + (frei[2] - b) // 2, frei[1] + (frei[3] - h) // 2, b, h


def hinein(fenster, frei) -> tuple[int, int, int, int]:
    """Verkleinert und verschiebt ein Fenster nur so weit, dass es ganz in der freien Fläche liegt."""
    b, h = min(fenster[2], frei[2]), min(fenster[3], frei[3])
    return (max(frei[0], min(fenster[0], frei[0] + frei[2] - b)),
            max(frei[1], min(fenster[1], frei[1] + frei[3] - h)), b, h)


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class _Schirm(ctypes.Structure):
        _fields_ = [("groesse", wintypes.DWORD), ("ganz", wintypes.RECT), ("frei", wintypes.RECT),
                    ("art", wintypes.DWORD)]

    # Eigene Instanz, damit die Typangaben nicht für andere Nutzer von ctypes.windll gelten
    _user32 = ctypes.WinDLL("user32")
    _user32.MonitorFromWindow.restype = wintypes.HMONITOR
    _user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    _user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.c_void_p]
    _user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.c_void_p]
    _user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.c_void_p]
    _user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
    _user32.IsZoomed.argtypes = _user32.IsIconic.argtypes = [wintypes.HWND]


class Fensterlage:
    """Merkt sich den Bildschirm unter dem Fenster und greift nur ein, wenn er sich ändert."""

    def __init__(self) -> None:
        self.frei = None
        self.naechste = 0.0

    def oeffnen(self) -> None:
        """Nach dem Umschalten in den Fenstermodus aufrufen."""
        hwnd = _handle()
        self.frei = _frei(hwnd)
        if self.frei:
            aussen, innen = _rechteck(hwnd), wintypes.RECT()
            _user32.GetClientRect(hwnd, ctypes.byref(innen))
            _setzen(hwnd, start(self.frei, (aussen[2] - innen.right, aussen[3] - innen.bottom)))

    def pruefen(self, zeit: float) -> None:
        """In jedem Bild aufrufen; sieht einmal je Sekunde nach, ob der Bildschirm noch derselbe ist."""
        if zeit < self.naechste:
            return
        self.naechste = zeit + 1.0
        hwnd = _handle()
        if not hwnd or _user32.IsIconic(hwnd) or _user32.GetAsyncKeyState(1) & 0x8000:
            return
        frei = _frei(hwnd)
        if frei is None or frei == self.frei:
            return
        self.frei = frei
        ist = _rechteck(hwnd)
        soll = hinein(ist, frei)
        if soll != ist and not _user32.IsZoomed(hwnd):
            _setzen(hwnd, soll)


def _handle():
    """Fenster unter Windows, sonst None (z. B. Tests ohne Bildschirm)."""
    import pygame
    if sys.platform != "win32" or pygame.display.get_driver() != "windows":
        return None
    return pygame.display.get_wm_info().get("window")


def _frei(hwnd):
    if not hwnd:
        return None
    info = _Schirm(groesse=ctypes.sizeof(_Schirm))
    if not _user32.GetMonitorInfoW(_user32.MonitorFromWindow(hwnd, 2), ctypes.byref(info)):
        return None
    f = info.frei
    return f.left, f.top, f.right - f.left, f.bottom - f.top


def _rechteck(hwnd):
    r = wintypes.RECT()
    _user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right - r.left, r.bottom - r.top


def _setzen(hwnd, r) -> None:
    _user32.SetWindowPos(hwnd, None, *r, 0x0014)     # Reihenfolge der Fenster und Fokus bleiben
