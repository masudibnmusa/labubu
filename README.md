# Labubu

![Labubu](labubu.png)

Labubu is a resizable Linux desktop kitten. She walks horizontally at the height you choose, turns, sits and naps. Click her to see the last reported Codex and Claude Code limits. Animation playback targets 60 FPS.

## Run from this folder

On Zorin OS or Ubuntu, use the system Python with GTK 3, PyGObject, Pycairo and an X11 or XWayland session. If the Python packages are missing, install them with `sudo apt install python3-gi python3-cairo python3-gi-cairo gir1.2-gtk-3.0`.

Open a terminal in the project folder and run the following command. Close an existing Labubu first if you only want one pet.

```sh
/usr/bin/python3 labubu.py
```

## Install for your user

Run `/usr/bin/python3 install.py` to copy the app into `~/.local/share/labubu` and add Labubu to the applications menu. The installer updates an existing copy. Reopen Labubu to load changes.

To also enable Claude Code reporting, run `/usr/bin/python3 install.py --claude`. This adds a status line command to `~/.claude/settings.json`. The installer backs up an existing settings file as `settings.before-labubu.json` before editing and stops if another status line is configured. Start a new interactive Claude Code session and send a prompt to refresh the values.

## Controls

| Action | Result |
| --- | --- |
| Click | Show or hide usage |
| Hover with usage open | See reset times |
| Drag | Choose a new position and walking height |
| Scroll over Labubu | Resize from 50% to 250% in 10% steps, subject to screen size |
| Right-click | Close |

The size is saved in `~/.config/labubu/size` or under your XDG config directory. Labubu reads recent local Codex session logs from `$CODEX_HOME/sessions` or `~/.codex/sessions`. Claude reports usage and reset times to `~/.cache/labubu-claude.json`. Labubu refreshes when you open the panel and every 30 seconds while it is open. A dash means a report is missing or expired. No account credentials are bundled.

## Source and artwork

- `labubu.py` contains the GTK app, walking animation and usage readers.
- `install.py` creates the per-user launcher and optional Claude integration.
- `labubu.png` is the launcher icon. `kitten.png`, `walk.png` and `motion.png` are runtime artwork.
- `turn.png` and `settle.png` supply additional poses for `build_motion.py`. The prebuilt motion sheet is included.

Only rebuild after editing the artwork or animation. The command overwrites motion.png in this folder. The builder also needs NumPy and OpenCV. Tested with NumPy 2.5.5 and opencv-python-headless 5.1.0.95.

```sh
/usr/bin/python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements-build.txt
.venv/bin/python build_motion.py
```

Run `/usr/bin/python3 test_labubu.py` to check animation rendering, paw placement and limit calculations without starting a desktop window.
