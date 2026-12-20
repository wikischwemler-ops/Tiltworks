"""Gemeinsame Vorbereitung: Spieler und Ergebnisse der Tests landen im Testordner, nicht in daten/."""
import os

import pytest


@pytest.fixture(autouse=True)
def eigene_daten(tmp_path, monkeypatch):
    from tiltworks import oberflaeche, profile
    monkeypatch.setattr(profile, "datei", lambda: os.path.join(tmp_path, "spieler.json"))
    monkeypatch.setattr(oberflaeche, "ergebnisdatei", lambda: os.path.join(tmp_path, "ergebnisse.json"))
