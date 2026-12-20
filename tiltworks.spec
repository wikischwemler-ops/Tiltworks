# PyInstaller-Bauplan für Tiltworks (Ordner-Variante, startet schnell). Bauen: tools\build_installer.ps1
from PyInstaller.utils.hooks import collect_all, collect_submodules

daten, binaer, versteckt = [], [], collect_submodules("bleak")
for paket in ("winrt",):
    d, b, h = collect_all(paket)
    daten += d; binaer += b; versteckt += h

a = Analysis(
    ["packaging/tiltworks_start.py"],
    pathex=["."],
    binaries=binaer,
    datas=daten + [("tiltworks.beispiel.json", "."), ("packaging/tiltworks.png", "."), ("tiltworks/klaenge", "tiltworks/klaenge"),
                   ("tiltworks/web3d", "tiltworks/web3d")],
    hiddenimports=versteckt,
    excludes=["pytest", "tkinter", "PIL"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Tiltworks", icon="packaging/tiltworks.ico",
          console=False, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name="Tiltworks", upx=False)
