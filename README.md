<h1 align="center">Labubu</h1>

<p align="center">
  <img src="docs/limits.gif" width="900" alt="Labubu shows remaining Codex and Claude Code limits above live RAM, disk and VRAM usage bars.">
</p>

<p align="center">
  <strong>An open-source Linux desktop kitten who tracks coding limits and PC usage.</strong><br>
  <a href="#quick-start">Quick start</a> ·
  <a href="#usage-limits">Usage limits</a> ·
  <a href="#pc-usage">PC usage</a> ·
  <a href="#controls">Controls</a> ·
  <a href="#development">Development</a> ·
  <a href="#contributing">Contributing</a> ·
  <a href="#license">License</a>
</p>

Drag Labubu to a spot on your desktop and she’ll walk back and forth at that height. She turns around, takes naps, and stays put while you check your usage. Her animations target 60 FPS.

<table align="center">
  <tr>
    <td width="33%" align="center"><img src="docs/walking.gif" alt="Labubu walking from right to left" width="300"><br><strong>Walking</strong></td>
    <td width="33%" align="center"><img src="docs/turning.gif" alt="Labubu turning through a front-facing pose" width="300"><br><strong>Turning around</strong></td>
    <td width="33%" align="center"><img src="docs/sleeping.gif" alt="Labubu curling up for a nap and waking up" width="300"><br><strong>Taking a nap</strong></td>
  </tr>
</table>

## Quick start

Labubu runs on Linux with Python 3, GTK 3, PyGObject, Pycairo and an X11 or XWayland session. On Ubuntu or Zorin OS, install the desktop dependencies and try her out.

```sh
sudo apt install git python3-gi python3-cairo python3-gi-cairo gir1.2-gtk-3.0
git clone https://github.com/masudibnmusa/labubu.git
cd labubu
/usr/bin/python3 labubu.py
```

**Want an app launcher?** Right-click Labubu to close the preview, then run the installer from the project folder.

```sh
/usr/bin/python3 install.py
```

Open **Labubu** from your applications menu. The installer copies the app to `~/.local/share/labubu`. To update an existing installation, rerun the installer and reopen Labubu.

## Usage limits

**Click Labubu** to see how much usage you have left. **5H** is the five-hour window and **7D** is the seven-day window. For example, the demo above shows **76%** of the five-hour Codex allowance remaining. The demo uses sample values for both coding limits and hardware usage.

Hover over the open panel to see reset times. Coding limits refresh when you open it and every 30 seconds while it stays open. A dash means the latest report is missing or expired.

### Codex

Labubu reads recent session logs in `$CODEX_HOME/sessions`, which defaults to `~/.codex/sessions`. No extra setup is needed when your local sessions include usage reports.

### Claude Code

To enable Claude Code reporting, install with the optional status line integration.

```sh
/usr/bin/python3 install.py --claude
```

Start a new interactive Claude Code session and send a prompt. When Claude reports limits, the status line saves the percentages and reset times to `~/.cache/labubu-claude.json`.

The installer backs up an existing `~/.claude/settings.json` as `settings.before-labubu.json` before editing it. If you already use a different status line, the installer stops and leaves it unchanged.

## PC usage

Click Labubu to see **RAM, disk and VRAM** below your coding limits. The bars show how much capacity is **in use**. For example, the first frame of the demo shows 2 GiB of 8 GiB of VRAM in use, or 25%.

| Meter | What Labubu measures |
| --- | --- |
| RAM | Total system memory minus the memory Linux reports as available |
| Disk | Used space on the filesystem mounted at `/` |
| VRAM | Memory used on the first GPU reported by `nvidia-smi` |

Labubu checks these local counters every **two seconds** while the panel is open. Close it to stop polling. If `nvidia-smi` is absent, Labubu reads the largest VRAM pool exposed by the Linux DRM driver. A dash means the reading is unavailable.

## Controls

| Gesture | What happens |
| --- | --- |
| Click | Show or hide coding limits and PC usage |
| Hover over the open panel | See reset times |
| Drag | Set Labubu’s position and walking height |
| Scroll over Labubu | Resize from 50% to 250% in 10% steps, subject to screen size |
| Right-click | Close Labubu |

Labubu remembers her size in `~/.config/labubu/size` or under your XDG config directory.

## Development

[labubu.py](labubu.py) contains the desktop app, walking animation and usage readers. [install.py](install.py) creates the launcher and optional Claude integration.

Run the checks for rendering, paw placement and usage calculations without opening a desktop window.

```sh
/usr/bin/python3 test_labubu.py
```

<details>
<summary><strong>Rebuild the animation artwork</strong></summary>

The ready-to-use animation sheet is included. Rebuild it only after changing the artwork or animation. [build_motion.py](build_motion.py) overwrites `motion.png` in the project folder.

| File | Purpose |
| --- | --- |
| `labubu.png` | Launcher icon |
| `kitten.png`, `walk.png`, `motion.png` | Runtime artwork |
| `turn.png`, `settle.png` | Additional poses for the animation builder |

The builder uses NumPy and OpenCV. Install the pinned versions in a virtual environment with access to the system GTK packages.

```sh
/usr/bin/python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements-build.txt
.venv/bin/python build_motion.py
```

</details>

## Contributing

Have an idea for a new animation, a bug fix, or a clearer setup guide? Contributions are welcome.

1. [Fork Labubu](https://github.com/masudibnmusa/labubu/fork) and create a branch in your fork.
2. Make your changes. For code changes, run `/usr/bin/python3 test_labubu.py`.
3. Push your branch and [open a pull request](https://github.com/masudibnmusa/labubu/compare) against `main`. Describe what changed and how you tested it.

For visual changes, a short GIF or screenshot helps reviewers see the difference.

## License

Labubu is open source under the [MIT License](LICENSE). Anyone can use, modify, and share it for free, including in commercial projects. Keep the copyright and permission notices in copies or substantial portions of the project.
