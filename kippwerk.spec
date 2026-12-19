# PyInstaller-Bauplan für Kippwerk (Ordner-Variante, startet schnell). Bauen: tools\build_installer.ps1
from PyInstaller.utils.hooks import collect_all, collect_submodules

daten, binaer, versteckt = [], [], collect_submodules("bleak")
for paket in ("winrt",):
    d, b, h = collect_all(paket)
    daten += d; binaer += b; versteckt += h

a = Analysis(
    ["packaging/kippwerk_start.py"],
    pathex=["."],
    binaries=binaer,
    datas=daten + [("kippwerk.beispiel.json", "."), ("packaging/kippwerk.png", "."), ("kippwerk/klaenge", "kippwerk/klaenge"),
                   ("kippwerk/web3d", "kippwerk/web3d")],
    hiddenimports=versteckt,
    excludes=["pytest", "tkinter", "PIL"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Kippwerk", icon="packaging/kippwerk.ico",
          console=False, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name="Kippwerk", upx=False)
