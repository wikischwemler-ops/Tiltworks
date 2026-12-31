# Tiltworks

Full manual. Short version: [README.md](../README.md)

Balance training on a Windows PC with the **GoBalance board**: twelve games (five of them in 3D) in three levels, guided training and separate profiles for several players, in full screen on the monitor or over HDMI on the TV. Tiltworks finds the switched-on board by itself and connects over Bluetooth LE – without pairing in Windows, without setup. Without a board, everything can be played with the mouse or the arrow keys.

![Menu](images/menue.png)

## Installation
1. Download `Tiltworks-Setup-<version>.exe` from the [releases](https://github.com/wikischwemler-ops/Tiltworks/releases) and run it – no administrator rights needed, Python is not required.
2. Switch the board on and **switch Bluetooth on the phone off** (the board holds only one connection at a time).
3. Start Tiltworks – the display at the top right shows "suche Board …" (searching) and then, in green, "Board verbunden" (connected).

The installer offers a choice of folder, Start menu folder, desktop symbol and autostart. The Start menu also has "Tiltworks (im Fenster)" (in a window) and "Tiltworks (ohne Board, mit Maus)" (without a board, with the mouse). Settings and results are in `%APPDATA%\Tiltworks` and are kept during updates.

**Formerly Kippwerk:** Up to version 1.5 the program was called Kippwerk. The Tiltworks setup replaces an existing Kippwerk installation; on the first start Tiltworks takes over players, results and settings from `%APPDATA%\Kippwerk` (copied, the old folder stays unchanged).

**Updates:** At the start, Tiltworks asks GitHub for a newer release. If there is one, the menu shows "Neue Version … verfügbar" (new version available); `U` downloads the installer and starts it. (Works as soon as the repository is public and has releases with the installer attached.)

## Games
| Game | Goal |
|---|---|
| **Ruhepunkt** (still point) | Keep the dot in the target circle – the circle gets smaller over time. Points for time in the circle and the longest streak. |
| **Sternfänger** (star catcher) | Move the ball by tilting and collect as many stars as possible. |
| **Ausweichen** (dodge) | Dodge falling rocks; they become more and faster over time. Lives depend on the level. |
| **Labyrinth** (maze) | Tilt the ball through a maze to the green goal; then a larger one follows. |
| **Zielscheibe** (target) | The dot follows the tilt. Hold it in the disc until the ring is full; fast hits give a bonus. |
| **Slalom** | Gates with a gap come from above – steer the ball through, the bar costs a life. |
| **Spurfolger** (track follower) | A glowing dot moves along calm paths; keep your own dot as close to it as possible. |
| **Schluchtflug** (canyon flight, 3D) | Low flight through a desert canyon: fly through the glowing stone arches, avoid rock needles and walls. Tilting left/right steers, forward/back changes the height. |
| **Abfahrt** (downhill, 3D) | A snowy slope in the evening light: go through the gates, avoid trees and rocks. Tilting forward accelerates, back brakes. |
| **Tunnelflug** (tunnel flight, 3D) | A glowing tunnel: through the holes in the walls and past turning bars, collect golden rings. Lives depend on the level. |
| **Wolkenbahn** (cloud track, 3D) | The ball rolls over floating platforms high above the clouds: go around gaps, collect crystals. Tilting forward accelerates. |
| **Wellenreiten** (surfing, 3D) | On the board across the sea at sunset: avoid buoys, collect stars above the waves. |

### 3D games
The 3D games run in their own full-screen window with light, shadows and glow effects (three.js). For this, Tiltworks opens Microsoft Edge or Google Chrome in app mode, without an address bar; if neither is installed, the default browser opens. The connection to the board, music, sounds, time and scoring stay in Tiltworks: the 3D window receives the tilt over a connection on this PC only (127.0.0.1, with a random password) and reports points and hits back. In the 3D window, Space (pause), Esc (pause, again: back to the menu) and C (zero point) apply. At the end it closes and Tiltworks shows the result.

| Schluchtflug | Abfahrt | Tunnelflug |
|---|---|---|
| ![Canyon flight](images/schluchtflug.png) | ![Downhill](images/abfahrt.png) | ![Tunnel flight](images/tunnelflug.png) |
| **Wolkenbahn** | **Wellenreiten** | |
| ![Cloud track](images/wolkenbahn.png) | ![Surfing](images/wellenreiten.png) | |

Every game comes in the levels **Leicht** (easy), **Mittel** (medium) and **Schwer** (hard), with larger or smaller targets and more or less speed and lives. Best scores are remembered per player, game and level. After every game, the result page shows the calmness value (0–100), the largest swing and where you tilted to (left/right, front/back).

| Slalom | Labyrinth | Spurfolger |
|---|---|---|
| ![Slalom](images/slalom.png) | ![Maze](images/labyrinth.png) | ![Track follower](images/spurfolger.png) |
| **Ausweichen** | **Zielscheibe** | **Sternfänger** |
| ![Dodge](images/ausweichen.png) | ![Target](images/zielscheibe.png) | ![Star catcher](images/sternfaenger.png) |
| **Ruhepunkt** | **Result** | **Settings** |
| ![Still point](images/ruhepunkt.png) | ![Result](images/ergebnis.png) | ![Settings](images/einstellungen.png) |

## Players
Several people can use Tiltworks: every player has a name, a symbol and a colour and gets separate best scores and rounds. The pill at the top left shows who is playing; a click on it or `S` opens "Wer spielt?" (who is playing?). If there are several players, Tiltworks first asks at the start who is playing. Results from the time before the profiles belong to the first player.

| Who is playing? | New player |
|---|---|
| ![Who is playing?](images/spieler.png) | ![New player](images/spieler_neu.png) |

On "Wer spielt?", `Enter` chooses the player, `B` edits them, `Del` (twice) deletes them; the card "Neuer Spieler" (new player) creates one (up to eight). In the editor you type the name, `←` `→` chooses the symbol, `↑` `↓` the colour.

## Training
`P` or the **Training** button at the bottom right of the menu leads to the guided training. There are four stances with six exercises each:

| Stance | What it is about |
|---|---|
| **Gleichgewicht** (balance) | Standing on the board: stand still, shift weight, balls/heels of the feet, hip circle, lying eight, squat |
| **Stütz** (plank) | Forearms or hands on the board: forearm plank, knee to elbow, rocker, circle, high plank, forward and back |
| **Boot** (boat) | Sitting, legs raised: hold the boat, rowing, rocker, circle, eight, low boat |
| **Brücke** (bridge) | Back on the floor, feet on the board: hold the bridge, alternate legs, rocker, heels/balls, circle, high bridge |

Every exercise starts with its name, instructions, a figure showing the stance and "Start in 3". Then, depending on the type, you hold a dot (**Halten**), alternate between two sides in time (**Wechsel**) or follow a glowing dot along a path (**Nachfahren**: circle, eight, rocker). The share of time in the target circle is scored in percent; when alternating, the short time for changing sides does not count. On the right is the list of exercises with ticks and values, at the bottom the remaining time of the whole training. `Space` pauses.

The evaluation shows for every exercise (browse with `←` `→`) the figure, the value, the track in the circle with the shares per quarter and the course left/right and forward/back over time. On the right are the training time, the number of exercises by type and the total value with stability (hold and alternate) and accuracy (follow). `Enter` starts **another round** of the same stance in a new order. The level determines the time per exercise (20, 30 or 40 s) and the size of the target circle.

| Choose a stance | Exercise | Evaluation |
|---|---|---|
| ![Choose a stance](images/training_wahl.png) | ![Exercise](images/training_uebung.png) | ![Evaluation](images/training_auswertung.png) |

### Suspense, music and sounds
- **Combos:** Successes in quick succession (within 3 s) build up a combo and give bonus points. A hit resets it, the picture shakes.
- **Streaks:** In Ruhepunkt and Spurfolger there is a bonus for every 5 s of an unbroken streak.
- **Music:** Calm music plays in the menu. In the game, two layers in the same beat join in: a calm base and a driving layer with a beat that gets louder with progress and combo.
- **Sounds** for countdown, start, success, combo, hit, end of game and best score.
- All sounds are our own, generated by a program (`tools/klaenge_erzeugen.py`), without recordings by others.

### Settings
`E` or the button at the bottom left opens the settings page. There you can reverse left/right and forward/back, swap the axes, set sensitivity and game time, switch music and sounds and set the zero point. On the right, a live display shows where the dot moves when you tilt, so you see at once whether a direction has to be reversed. Everything is saved.

## Controls
| Key | Effect |
|---|---|
| `←` `→` or `1`–`0` | choose a game (also with the mouse; 11 and 12 with arrows or mouse) |
| `↑` `↓` | choose the level |
| `Enter` / click | start the game – the current posture on the board becomes the zero point |
| `C` | set the zero point again |
| `X` / `Y` | reverse left/right or forward/back (saved) |
| `T` | swap the axes (saved) |
| `S` | change, create, edit players |
| `P` | training (choose a stance, guided exercises) |
| `Space` | in a game or training: pause |
| `E` | settings (axes, sensitivity, game time, music, sounds) |
| `N` / `L` | music / sounds on or off (saved) |
| `M` | switch between board and mouse/arrow keys |
| `U` | install an offered update |
| `F11` | toggle full screen; the window is then always entirely on the screen (13 to 27 inches) |
| `Esc` | in a game or training: pause, again: leave the game; otherwise back. Esc alone never closes Tiltworks |
| `Ctrl`+`Esc` or `Ctrl`+`Q` | close Tiltworks (`Ctrl`+`Esc` may also open the Windows Start menu) |

## If the board does not connect
- Switch the board off and on or stand on it briefly so that it wakes up; Bluetooth on the phone off.
- Put the PC as close to the board as possible – the board's radio is weak. Tiltworks reconnects by itself after a break.
- `Tiltworks.exe --selbsttest` writes to `%APPDATA%\Tiltworks\selbsttest.txt` whether Bluetooth works and the board can be seen. Connection events are in `%APPDATA%\Tiltworks\verbindung.log`.

## Development
```
py -m pip install -r requirements.txt
py -m tiltworks                   (full screen, with the board)
py -m tiltworks --maus --fenster  (without a board, in a window)
py -m pytest -q                  (tests)
py tools/screenshots.py          (screenshots for the README with demo input)
powershell -ExecutionPolicy Bypass -File tools\build_installer.ps1   (EXE + installer, needs PyInstaller, Pillow, Inno Setup 6)
```
When started from source, `tiltworks.json` and `daten/` are in the repo folder (not committed). The version is in `tiltworks/__init__.py`; a release gets the tag `v<version>` and the installer attached.

### The GoBalance board
Bluetooth name `GoBalance …`, its own measurement channel `856b152b-734a-5546-bf2b-ed4898184e12` (sends without a start command). About 10 packets per second, 20 bytes `41 … 42`, three acceleration values as signed bytes (each three times); level is x ≈ 0, y ≈ 0, z ≈ 30. The defaults in `tiltworks.beispiel.json` match; swing and smoothing can be adjusted in `tiltworks.json` (`decoder.skala`, `aufbereitung.empfindlichkeit`, `aufbereitung.zeitkonstante`).

### Other sensors
Sensors with a UART service (`6e400001-…`) can be set up: `--suchen` (address), `--mitschnitt <ADDRESS>` (tilt for 60 s), `--analyse daten/mitschnitt-….csv` (byte positions), then enter `adresse`, `start_hex` if needed, and `decoder` in `tiltworks.json`.

## Files
| File | Purpose |
|---|---|
| `tiltworks/sensor.py` | Bluetooth LE: find and connect the board, decoder, background thread with reconnection and log |
| `tiltworks/logik.py` | zero point, smoothing, statistics, the games and their levels (without graphics, tested) |
| `tiltworks/oberflaeche.py` | interface with pygame: menu, games, result, animations |
| `tiltworks/fensterlage.py` | size and position of the window without full screen, also after a change of screen (tested) |
| `tiltworks/ton.py`, `tiltworks/klaenge/` | music in layers and sounds (pygame.mixer), keeps running silently without an audio device |
| `tiltworks/fenster3d.py`, `tiltworks/web3d/` | 3D games: web server on 127.0.0.1 only, browser window in app mode, page with three.js |
| `tiltworks/profile.py` | player profiles (name, symbol, colour) and best scores per player, stored in `daten/spieler.json` |
| `tiltworks/update.py` | update check through GitHub releases |
| `tiltworks/mitschnitt.py` | find devices, record packets, evaluate the packet format |
| `tiltworks.spec`, `packaging/` | EXE build plan, installer (`tiltworks.iss`), symbol and wizard graphics (`make_graphics.py`) |
| `tools/` | build the installer, screenshots (`screenshots.py`, 3D: `screenshot_3d.py`), generate sounds (`klaenge_erzeugen.py`, needs numpy), Git hook setup |
| `tests/` | `py -m pytest -q` |

## Branch names
New branches have exactly two levels, `xxx/yyy`, in lower case: `xxx` = prefix (`feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `ci` or your Windows user name), `yyy` = functional name, e.g. `feat/sensor-anbindung`. Flat names (`feat-sensor`) and deeper ones (`feat/a/b`) are rejected on push.
- **Rules:** `.githooks/branch-rules.json`
- **Set up:** run `tools\git_hooks_einrichten.bat` once per clone (or `git config core.hooksPath .githooks`).
- Check a single name: `py .githooks/branch_check.py --name feat/sensor-anbindung`

## License
MIT – see [LICENSE](../LICENSE).

Contains [three.js](https://threejs.org) 0.170 (MIT license, © three.js authors), see `tiltworks/web3d/lib/LICENSE.txt`.
