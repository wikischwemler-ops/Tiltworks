"""Tests für Decoder, Aufbereitung, Spiele und Mitschnitt-Analyse. Start: py -m pytest -q"""
import csv
import struct

from tiltworks import config, logik, mitschnitt
from tiltworks.sensor import Decoder


def test_decoder_int16_und_praefix():
    d = Decoder(format="<h", x_offset=1, y_offset=3, skala=1000, praefix="a1")
    paket = bytes([0xA1]) + struct.pack("<hh", 500, -2000)
    assert d.lesen(paket) == (0.5, -1.0)            # begrenzt auf -1
    assert d.lesen(bytes([0xB2]) + paket[1:]) is None  # falsches Kennbyte
    assert d.lesen(b"\xa1\x00") is None               # zu kurz


def test_decoder_float_umkehren():
    d = Decoder(format="<f", x_offset=0, y_offset=4, skala=2.0, y_umkehren=True)
    assert d.lesen(struct.pack("<ff", 1.0, 1.0)) == (0.5, -0.5)


def test_aufbereitung_nullpunkt_und_totzone():
    a = logik.Aufbereitung(glaettung=0.0, totzone=0.1)
    a.kalibrieren(0.2, -0.1)
    assert a(0.2, -0.1) == (0.0, 0.0)
    assert a(0.25, -0.1) == (0.0, 0.0)               # innerhalb der Totzone
    x, y = a(0.8, -0.1)
    assert 0.5 < x < 0.6 and y == 0.0   # (0.6 - 0.1) / 0.9


def test_ruhepunkt_zaehlt_zeit_im_kreis():
    s = logik.Ruhepunkt(dauer=10)
    for _ in range(50):
        s.schritt(0.1, 0.0, 0.0)                      # 5 s mittig
    for _ in range(50):
        s.schritt(0.1, 0.9, 0.0)                      # 5 s weit draußen
    assert s.fertig
    assert abs(s.zeit_innen - 5.0) < 1e-6 and abs(s.beste_serie - 5.0) < 1e-6
    assert s.radius < s.radius_start
    st = s.statistik.als_dict()
    assert st["rechts_s"] == 5.0 and st["links_s"] == 0.0 and 0 < st["ruhe"] < 100


def test_sternfaenger_sammelt():
    s = logik.Sternfaenger(dauer=30, seed=1)
    for _ in range(3000):
        if s.fertig:
            break
        dx, dy = s.stern[0] - s.kugel[0], s.stern[1] - s.kugel[1]
        n = max(1e-9, (dx * dx + dy * dy) ** 0.5)
        s.schritt(0.01, dx / n, dy / n)               # immer Richtung Stern kippen
    assert s.gefangen >= 5 and s.punkte == s.gefangen * 10


def test_analyse_findet_achsen(tmp_path):
    pfad = tmp_path / "m.csv"
    with open(pfad, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["sekunden", "laenge", "hex"])
        for i in range(200):
            x = int(3000 * (i % 40 - 20) / 20)
            w.writerow([i / 50, 8, (b"\xa1\x00" + struct.pack("<hhh", x, 7, 0)).hex()])
    beste = mitschnitt.analyse(str(pfad))
    assert beste[0][0] == 2 and beste[0][1] == "int16 LE"


def test_beispiel_konfiguration():
    cfg = config.laden(pfad="gibt-es-nicht.json")
    assert cfg["adresse"] is None and "_hilfe" not in cfg
    d = config.decoder(cfg)
    assert (d.format, d.x_offset, d.y_offset, d.praefix) == ("b", 2, 8, "41")   # GoBalance-Board
    assert d.lesen(bytes.fromhex("4100f400f400f4000600060006001e001e001e42")) == (-1.0, 0.5)


def test_sternfaenger_bleibt_im_kreis():
    s = logik.Sternfaenger(dauer=20, seed=3)
    for _ in range(400):
        s.schritt(0.05, 1.0, 1.0)                     # dauerhaft schräg in die Ecke kippen
        assert (s.kugel[0] ** 2 + s.kugel[1] ** 2) ** 0.5 <= 0.95 + 1e-9
    for _ in range(50):
        s.neuer_stern()
        assert (s.stern[0] ** 2 + s.stern[1] ** 2) ** 0.5 <= 0.85


def test_messkanaele_gobalance_und_uart():
    from types import SimpleNamespace as NS
    from tiltworks.sensor import GOBALANCE_KANAL, messkanaele
    uart = NS(uuid="6e400001-b5a3-f393-e0a9-e50e24dcca9e", characteristics=[
        NS(uuid="6e400002-b5a3-f393-e0a9-e50e24dcca9e"), NS(uuid="6e400003-b5a3-f393-e0a9-e50e24dcca9e")])
    eigen = NS(uuid="856b152a-734a-5546-bf2b-ed4898184e12", characteristics=[NS(uuid=GOBALANCE_KANAL)])
    abos, schreiben = messkanaele([uart, eigen])
    assert abos == ["6e400003-b5a3-f393-e0a9-e50e24dcca9e", GOBALANCE_KANAL]
    assert schreiben == "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
    assert messkanaele([uart, eigen], GOBALANCE_KANAL.upper())[0] == [GOBALANCE_KANAL]
    assert messkanaele([uart])[0] == ["6e400003-b5a3-f393-e0a9-e50e24dcca9e"]


def test_aufbereitung_richtung_und_zeitglaettung():
    a = logik.Aufbereitung(glaettung=0.0, totzone=0.0, x_umkehren=True, tauschen=True)
    assert a(0.5, 0.2) == (-0.2, 0.5)
    b = logik.Aufbereitung(totzone=0.0, zeitkonstante=0.1)
    x1, _ = b(1.0, 0.0, dt=1 / 60)
    assert 0.1 < x1 < 0.2          # gleitet statt zu springen
    for _ in range(60):
        x, _ = b(1.0, 0.0, dt=1 / 60)
    assert x > 0.99                 # nach 1 s angekommen


def test_config_speichern_behaelt_andere_werte(tmp_path):
    import json
    from tiltworks import config
    p = tmp_path / "k.json"
    p.write_text(json.dumps({"adresse": "AA", "aufbereitung": {"totzone": 0.05}}), encoding="utf-8")
    config.speichern("aufbereitung", {"x_umkehren": True}, str(p))
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d == {"adresse": "AA", "aufbereitung": {"totzone": 0.05, "x_umkehren": True}}


def test_ausweichen_treffer_beenden_spiel():
    s = logik.Ausweichen(dauer=60, seed=1)
    s.brocken = [[0.0, 0.5, 0.1, 0.0]]          # liegt genau auf der Kugel
    assert s.schritt(0.01, 0, 0) is True and s.treffer == 1
    s.brocken = [[0.0, 0.5, 0.1, 0.0]]
    assert s.schritt(0.01, 0, 0) is False       # Schutzzeit nach Treffer
    s.treffer = 3
    assert s.fertig


def test_ausweichen_zaehlt_ausgewichene():
    s = logik.Ausweichen(dauer=60, seed=2)
    s.brocken = [[-0.8, 0.99, 0.05, 1.0]]
    s.schritt(0.1, 0, 0)
    assert s.ausgewichen == 1 and s.treffer == 0


def test_labyrinth_ist_zusammenhaengend_und_wand_haelt():
    import random as rnd
    w = logik.labyrinth_bauen(5, rnd.Random(3))
    g = len(w)
    frei = {(z, s) for z in range(g) for s in range(g) if not w[z][s]}
    weg, offen = {(1, 1)}, [(1, 1)]
    while offen:
        z, s = offen.pop()
        for dz, ds in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (z + dz, s + ds)
            if n in frei and n not in weg:
                weg.add(n)
                offen.append(n)
    assert weg == frei and (g - 2, g - 2) in weg
    lab = logik.Labyrinth(seed=4)
    for _ in range(300):                        # lange gegen die Außenwand kippen
        lab.schritt(1 / 60, -1.0, -1.0)
    links = -lab.groesse / 2
    assert lab.kugel[0] - lab.kugel_radius >= links + lab.block - 1e-9


def test_labyrinth_ziel_gibt_neues():
    lab = logik.Labyrinth(seed=5)
    lab.kugel = list(lab.ziel)
    assert lab.schritt(1 / 60, 0, 0) is True
    assert lab.geschafft == 1 and lab.raster == 2 * 5 + 1


def test_zielscheibe_treffer_nach_halten():
    s = logik.Zielscheibe(seed=6, halten=1.0)
    ziel = list(s.ziel)
    treffer = [s.schritt(0.1, *ziel) for _ in range(11)]
    assert treffer.count(True) == 1 and treffer.index(True) >= 9   # erst nach ~1 s gehalten
    assert s.treffer == 1 and s.ziel != ziel
    assert s.punkte >= 10


def test_slalom_durch_luecke_und_stange():
    s = logik.Slalom(seed=1)
    s._bis_neu = 99
    s.kugel = [0.0, 0.5]
    s.tore = [[0.49, 0.0, None], [0.49, 0.7, None]]
    s.schritt(0.05, 0, 0)
    assert s.durch == 1 and s.treffer == 1 and s.serie == 0


def test_spurfolger_zaehlt_nahe_zeit():
    s = logik.Spurfolger()
    for _ in range(60):
        s.schritt(1 / 60, *s.ziel)
    assert s.zeit_nah > 0.9 and s.punkte >= 9


def test_stufen_aendern_werte():
    leicht = logik.spiel_erzeugen(logik.Ausweichen, 0, 30)
    schwer = logik.spiel_erzeugen(logik.Ausweichen, 2, 30)
    assert leicht.dauer == 30 and leicht.leben > schwer.leben and leicht.faktor < schwer.faktor
    for k in (logik.Ruhepunkt, logik.Sternfaenger, logik.Ausweichen, logik.Labyrinth, logik.Zielscheibe,
              logik.Slalom, logik.Spurfolger):
        for st in range(3):
            logik.spiel_erzeugen(k, st).schritt(0.1, 0.2, -0.1)


def test_update_auswerten():
    from tiltworks import update
    rel = {"tag_name": "v1.2.0", "assets": [{"name": "Tiltworks-Setup-1.2.0.exe",
                                             "browser_download_url": "https://x/Tiltworks-Setup-1.2.0.exe"}]}
    assert update.auswerten(rel, "1.0.0") == ("1.2.0", "https://x/Tiltworks-Setup-1.2.0.exe")
    assert update.auswerten(rel, "1.2.0") is None
    assert update.auswerten({**rel, "prerelease": True}, "1.0.0") is None
    assert update.auswerten({"tag_name": "v2.0.0", "assets": []}, "1.0.0") is None
    assert update.version_tupel("v1.10.0") > update.version_tupel("1.9.3")


def test_oberflaeche_einstellungen_und_kombo(monkeypatch):
    import os
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from tiltworks import config, oberflaeche
    monkeypatch.setattr(config, "speichern", lambda *a, **k: None)
    app = oberflaeche.App({"vollbild": False, "aufbereitung": {}}, None)
    app.fenster = pygame.display.set_mode((640, 360))
    # Einstellungen: Achse umdrehen per Enter, Esc führt zurück ins Menü statt zu beenden
    assert app.taste(pygame.K_e) and app.zustand == "einstellungen"
    app.taste(pygame.K_RETURN)
    assert app.auf.x_umkehren is True
    app.taste(pygame.K_DOWN); app.taste(pygame.K_DOWN); app.taste(pygame.K_RETURN)
    assert app.auf.tauschen is True
    assert app.taste(pygame.K_ESCAPE) is True and app.zustand == "menue"
    app.zeichnen()
    # Kombo: zwei Erfolge kurz hintereinander geben Bonus, ein Treffer setzt zurück
    app.wahl = 1
    app.starten()
    s = app.spiel
    s.gefangen = 1
    app.ereignis(s, False)
    app.zeit += 1.0
    app.spielpunkte_vorher = s.punkte
    s.gefangen = 2
    app.ereignis(s, False)
    assert app.kombo == 2 and app.bonus == 2 and app.popups[-2][0] == f"+{s.punkte - app.spielpunkte_vorher + 2}"
    app.ereignis(s, True)
    assert app.kombo == 0 and app.wackeln > 0
    app.zeichnen()
    pygame.quit()


def test_training_ablauf_und_wertung():
    from tiltworks import logik
    for haltung in logik.HALTUNGEN:
        t = logik.spiel_erzeugen(logik.Training, 1, haltung=haltung)
        assert len(t.programm) == 6 and t.dauer == 6 * (8 + 30)
        assert t.phase == "vorbereiten"
        fertige = 0
        while not t.fertig:
            zx, zy = t.ziel
            fertige += t.schritt(1 / 30, zx, zy)          # genau auf dem Ziel
        assert fertige == 6 and len(t.spuren) == 6
        assert t.wert() >= 95, t.ergebnisse
    # daneben bleiben ergibt 0 %
    t = logik.spiel_erzeugen(logik.Training, 1, haltung="Stütz")
    while not t.fertig:
        t.schritt(1 / 30, 0.9, 0.9)
    assert t.wert() == 0
    # Wechselübung: Ziel springt zwischen beiden Seiten
    u = logik.HALTUNGEN["Gleichgewicht"][1][1]
    assert u.art == "wechsel" and u.ziel_bei(0.5)[0] < 0 < u.ziel_bei(u.takt / 2 + 0.5)[0]
    # weitere Runde mischt die Reihenfolge, beginnt aber mit derselben Grundübung
    a = logik.spiel_erzeugen(logik.Training, 1, haltung="Boot", runde=0)
    b = logik.spiel_erzeugen(logik.Training, 1, haltung="Boot", runde=3)
    assert a.programm[0] is b.programm[0] and sorted(u.name for u in a.programm) == sorted(u.name for u in b.programm)


def test_3d_spiele_logik():
    from tiltworks import logik
    for klasse in (logik.Schluchtflug, logik.Abfahrt, logik.Tunnelflug, logik.Wolkenbahn, logik.Wellenreiten):
        s = logik.spiel_erzeugen(klasse, 2, 10)
        assert s.web and s.werte["tempo"] > logik.spiel_erzeugen(klasse, 0, 10).werte["tempo"]
        assert s.melden({"art": "erfolg", "punkte": 40, "serie": 3, "x": 2, "y": -0.5}) == "erfolg"
        assert s.punkte == 40 and s.beste_serie == 3 and s.lage == (1.0, -0.5)
        while not s.fertig:
            s.schritt(0.5, 0, 0)
        assert s.statistik.zeit >= 10
    t = logik.spiel_erzeugen(logik.Tunnelflug, 1, 60)
    t.melden({"art": "aus"})
    assert t.fertig and t.zeit == 0


def test_oberflaeche_training(monkeypatch):
    import os
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from tiltworks import config, logik, oberflaeche
    monkeypatch.setattr(config, "speichern", lambda *a, **k: None)
    monkeypatch.setattr(oberflaeche, "speichern", lambda e: None)
    app = oberflaeche.App({"vollbild": False, "aufbereitung": {}}, None)
    app.fenster = pygame.display.set_mode((640, 360))
    assert app.taste(pygame.K_p) and app.zustand == "training_wahl"
    app.taste(pygame.K_RIGHT)
    app.zeichnen()
    app.taste(pygame.K_RETURN)
    assert app.zustand == "spiel" and isinstance(app.spiel, logik.Training) and app.spiel.haltung == "Stütz"
    app.taste(pygame.K_SPACE)
    assert app.pausiert
    app.schritt(1.0)
    assert app.spiel.zeit == 0
    app.taste(pygame.K_SPACE)
    app.zeichnen()
    app.spiel.zeit = app.spiel.dauer - 0.01
    app.schritt(0.05)
    assert app.zustand == "ergebnis" and app.auswertung is not None
    app.zeichnen()
    app.taste(pygame.K_RIGHT)
    app.zeichnen()
    app.taste(pygame.K_RETURN)                           # noch eine Runde
    assert app.zustand == "spiel" and app.spiel.runde == 1
    app.taste(pygame.K_ESCAPE)
    assert app.zustand == "spiel" and app.pausiert       # erst Pause
    app.taste(pygame.K_ESCAPE)
    assert app.zustand == "training_wahl"
    pygame.quit()


def test_fenster3d_bruecke():
    import json
    import urllib.error
    import urllib.request
    from tiltworks import fenster3d
    b = fenster3d.Bruecke()
    try:
        basis = f"http://127.0.0.1:{b.port}"
        assert b"three" in urllib.request.urlopen(basis + "/index.html").read()
        try:
            urllib.request.urlopen(basis + "/zustand?k=falsch")
            assert False, "fremder Zugriff muss abgelehnt werden"
        except urllib.error.HTTPError as fehler:
            assert fehler.code == 403
        b.setzen(x=0.5, countdown=2.0)
        with urllib.request.urlopen(basis + "/zustand?k=" + b.kennwort, timeout=5) as antwort:
            zeile = antwort.readline().decode()
        assert json.loads(zeile[len("data: "):])["x"] == 0.5
        anfrage = urllib.request.Request(basis + "/ereignis?k=" + b.kennwort, method="POST",
                                         data=json.dumps({"art": "erfolg", "punkte": 25}).encode())
        urllib.request.urlopen(anfrage)
        assert b.abholen() == [{"art": "erfolg", "punkte": 25}]
        assert "k=" + b.kennwort in b.adresse(spiel="schlucht")
    finally:
        b.schliessen()


def test_oberflaeche_3d_spiel(monkeypatch):
    import os
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from tiltworks import config, fenster3d, logik, oberflaeche
    monkeypatch.setattr(config, "speichern", lambda *a, **k: None)
    monkeypatch.setattr(oberflaeche, "speichern", lambda *a, **k: None)
    monkeypatch.setattr(fenster3d.Bruecke, "oeffnen", lambda self, **w: "browser")
    app = oberflaeche.App({"vollbild": False, "aufbereitung": {}}, None)
    app.fenster = pygame.display.set_mode((640, 360))
    app.wahl = [s[0] for s in oberflaeche.SPIELE].index("Schluchtflug")
    app.dauer = 5
    app.starten()
    s = app.spiel
    assert isinstance(s, logik.Schluchtflug) and app.bruecke is not None
    app.zeichnen()
    b = app.bruecke
    b.ereignisse.put({"art": "erfolg", "punkte": 30, "serie": 1, "x": 0.2, "y": 0.0})
    b.ereignisse.put({"art": "pause"})
    app.schritt(0.1)
    assert s.punkte == 30 and s.erfolge == 1 and app.pausiert
    b.ereignisse.put({"art": "pause"})
    for _ in range(100):
        app.schritt(0.1)
    assert app.zustand == "ergebnis" and app.ergebnis["punkte"] == 30 and app.bruecke is None
    app.zeichnen()
    # Esc im 3D-Fenster: erst Pause, beim zweiten Mal zurück ins Menü
    app.starten()
    app.bruecke.ereignisse.put({"art": "esc"})
    app.schritt(0.1)
    assert app.pausiert
    app.bruecke.ereignisse.put({"art": "esc"})
    app.schritt(0.1)
    assert app.zustand == "menue" and app.bruecke is None
    pygame.quit()


def test_profile_speichern_und_bestwerte(tmp_path):
    from tiltworks import profile as prof
    pfad = str(tmp_path / "spieler.json")
    p = prof.Profile.laden(pfad)
    assert [s["name"] for s in p.spieler] == ["Spieler 1"] and p.aktiv == "1"
    lea = p.neu("  Lea\tMaus  ", "herz", 2)
    assert lea["name"] == "LeaMaus" and lea["id"] == "2"
    assert p.neu("Ein sehr langer Spielername", "gibtsnicht", 99)["name"] == "Ein sehr langer"[:prof.MAX_NAME]
    p.aktiv = "2"
    p.aendern("1", "Papa", "krone", 4)
    p.speichern()
    q = prof.Profile.laden(pfad)
    assert q.aktiv == "2" and q.finden("1")["name"] == "Papa" and q.finden("1")["symbol"] == "krone"
    assert q.finden("3")["symbol"] == "stern" and q.finden("3")["farbe"] == 99 % len(prof.FARBEN)
    ergebnisse = [{"spiel": "Slalom", "stufe": "Mittel", "punkte": 40},              # alt, ohne Spieler
                  {"spiel": "Slalom", "stufe": "Mittel", "punkte": 70, "spieler": "2"},
                  {"spiel": "Slalom", "stufe": "Mittel", "punkte": 55, "spieler": "1"}]
    assert prof.bestwerte(ergebnisse, q, "1") == {("Slalom", "Mittel"): 55}
    assert prof.bestwerte(ergebnisse, q, "2") == {("Slalom", "Mittel"): 70}
    assert prof.runden(ergebnisse, q, "1") == 2 and prof.runden(ergebnisse, q, "3") == 0
    # Löschen: nicht den letzten, aktiver wechselt, alte Ergebnisse wandern nicht weiter
    assert q.loeschen("2") and q.aktiv == "1"
    assert q.loeschen("1") and q.erster == "3" and prof.runden(ergebnisse, q, "3") == 0
    assert not q.loeschen("3")
    for _ in range(prof.MAX_SPIELER):
        q.neu("x", "stern", 0)
    assert len(q.spieler) == prof.MAX_SPIELER and q.neu("zu viel", "stern", 0) is None
    (tmp_path / "kaputt.json").write_text("{kaputt", encoding="utf-8")
    assert len(prof.Profile.laden(str(tmp_path / "kaputt.json")).spieler) == 1


def test_oberflaeche_spieler(monkeypatch):
    import os
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from tiltworks import config, oberflaeche
    from tiltworks import profile as prof
    monkeypatch.setattr(config, "speichern", lambda *a, **k: None)
    app = oberflaeche.App({"vollbild": False, "aufbereitung": {}}, None)
    app.fenster = pygame.display.set_mode((960, 540))
    assert app.zustand == "menue" and app.profile.aktueller["name"] == "Spieler 1"
    app.zeichnen()
    app.taste(pygame.K_s)
    assert app.zustand == "spieler"
    app.taste(pygame.K_RIGHT)                       # Karte „Neuer Spieler“
    app.taste(pygame.K_RETURN)
    assert app.zustand == "spieler_name"
    for t in "Mia":
        app.spieler_text(t)
    app.taste(pygame.K_n)                           # Buchstaben lösen keine Kürzel aus (Musik bleibt)
    assert app.ton.musik_an == oberflaeche.App({"vollbild": False, "aufbereitung": {}}, None).ton.musik_an
    app.taste(pygame.K_RIGHT)
    app.taste(pygame.K_DOWN)
    app.zeichnen()
    app.taste(pygame.K_RETURN)
    assert app.zustand == "spieler" and app.profile.spieler[-1]["name"] == "Mia"
    app.zeichnen()
    app.taste(pygame.K_RETURN)                      # Mia spielt
    assert app.zustand == "menue" and app.profile.aktueller["name"] == "Mia"
    app.zeichnen()
    # Ergebnis gehört Mia, Bestwert nur für Mia
    app.wahl = 0
    app.dauer = 1
    app.starten()
    app.bonus = 12
    app.beenden_spiel()
    assert app.ergebnis["spieler"] == app.profile.aktiv and app.bestwerte
    app.zeichnen()
    neu = prof.Profile.laden()
    assert neu.aktueller["name"] == "Mia" and len(neu.spieler) == 2
    # Mit zwei Spielern fragt Tiltworks beim Start zuerst, wer spielt; Spieler 1 hat keine Bestwerte von Mia
    app2 = oberflaeche.App({"vollbild": False, "aufbereitung": {}}, None)
    assert app2.zustand == "spieler"
    app2.spieler_wahl = 0
    app2.taste(pygame.K_RETURN)
    assert app2.profile.aktueller["name"] == "Spieler 1" and not app2.bestwerte
    # Löschen braucht zweimal Entf
    app2.taste(pygame.K_s)
    app2.spieler_wahl = 1
    app2.taste(pygame.K_DELETE)
    assert len(app2.profile.spieler) == 2
    app2.taste(pygame.K_DELETE)
    assert len(app2.profile.spieler) == 1
    pygame.quit()


def test_alte_kippwerk_daten_uebernehmen(tmp_path):
    from tiltworks import config
    alt, neu = tmp_path / "Kippwerk", tmp_path / "Tiltworks"
    (alt / "daten").mkdir(parents=True)
    (alt / "kippwerk.json").write_text('{"adresse": "X"}', encoding="utf-8")
    (alt / "daten" / "spieler.json").write_text("[]", encoding="utf-8")
    (alt / "3d-fenster").mkdir()
    (alt / "3d-fenster" / "Local State").write_text("{}", encoding="utf-8")
    assert config.alte_daten_uebernehmen(str(alt), str(neu))
    assert (neu / "tiltworks.json").read_text(encoding="utf-8") == '{"adresse": "X"}'
    assert (neu / "daten" / "spieler.json").exists()
    assert not (neu / "3d-fenster").exists()                    # Browser-Zwischenspeicher bleibt weg
    assert (alt / "kippwerk.json").exists()                     # alter Ordner bleibt
    # zweiter Start: vorhandene Tiltworks-Daten werden nicht überschrieben
    (neu / "tiltworks.json").write_text("{}", encoding="utf-8")
    assert not config.alte_daten_uebernehmen(str(alt), str(neu))
    assert (neu / "tiltworks.json").read_text(encoding="utf-8") == "{}"
    # ohne alten Ordner passiert nichts
    assert not config.alte_daten_uebernehmen(str(tmp_path / "fehlt"), str(tmp_path / "leer"))


def test_esc_beendet_nie_direkt(monkeypatch):
    import os
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from tiltworks import config, oberflaeche
    monkeypatch.setattr(config, "speichern", lambda *a, **k: None)
    app = oberflaeche.App({"vollbild": False, "aufbereitung": {}}, None)
    app.fenster = pygame.display.set_mode((640, 360))
    app.wahl = 1
    app.starten()
    assert app.taste(pygame.K_ESCAPE) and app.zustand == "spiel" and app.pausiert      # erst Pause
    app.zeichnen()
    assert app.taste(pygame.K_ESCAPE) and app.zustand == "menue" and not app.pausiert  # dann Menü
    for _ in range(5):
        assert app.taste(pygame.K_ESCAPE) and app.zustand == "menue"                   # zu oft Esc: bleibt offen
    assert "Strg+Esc" in app.hinweis[0]
    app.zeichnen()
    assert app.taste(pygame.K_q)                                                       # ohne Strg passiert nichts
    assert app.taste(pygame.K_q, pygame.KMOD_LCTRL | pygame.KMOD_RALT)                 # AltGr+Q (@) beendet nicht
    assert app.taste(pygame.K_ESCAPE, pygame.KMOD_LCTRL) is False
    assert app.taste(pygame.K_q, pygame.KMOD_RCTRL) is False
    pygame.quit()


# Freie Fläche üblicher Bildschirme (Punkte geteilt durch die Windows-Skalierung)
SCHIRME = [(1280, 672), (1280, 752), (1366, 720), (1097, 569), (1706, 1018), (1280, 976), (1920, 1032), (2560, 1392),
           (1024, 552), (1080, 1872)]


def test_fenster_liegt_auf_jedem_schirm_ganz_sichtbar():
    from tiltworks import fensterlage
    for groesse in SCHIRME:
        for ecke in ((0, 0), (-2560, -200)):         # der zweite Bildschirm liegt links oberhalb
            frei = (*ecke, *groesse)
            x, y, b, h = fensterlage.start(frei)
            assert x > frei[0] and y > frei[1] and x + b < frei[0] + frei[2] and y + h < frei[1] + frei[3], groesse
            assert abs((b - 16) / (h - 39) - 16 / 9) < 0.01
    laptop, gross = fensterlage.start((0, 0, 1280, 672)), fensterlage.start((0, 0, 2560, 1392))
    assert laptop[2] < 1280 < gross[2]


def test_fenster_kommt_nach_bildschirmwechsel_zurueck():
    from tiltworks import fensterlage
    frei = (0, 0, 1280, 672)
    assert fensterlage.hinein((2100, -300, 2400, 1300), frei) == frei
    assert fensterlage.hinein((1100, 500, 800, 600), frei) == (480, 72, 800, 600)
    assert fensterlage.hinein((100, 50, 800, 600), frei) == (100, 50, 800, 600)
