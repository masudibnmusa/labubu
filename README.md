<h1 align="center">Labubu</h1>

<p align="center">
  <img src="docs/limits.gif" width="900" alt="Labubu shows remaining Codex, Claude Code and Antigravity limits with reset countdowns above RAM, disk and VRAM bars. As RAM passes 90% its bar turns red and Labubu gets angry.">
</p>

<p align="center">
  <strong>An open-source Linux and Windows desktop kitten who tracks coding limits and PC usage.</strong>
</p>

<p align="center">
  <a href="https://github.com/masudibnmusa/labubu/releases/download/v1.1.0/labubu_1.1.0-1_all.deb"><img src="docs/download-deb.svg" width="326" alt="Download Labubu for Linux (.deb)"></a>
  <a href="https://github.com/masudibnmusa/labubu/releases/download/v1.2.0/Labubu-Setup-1.2.0.exe"><img src="docs/download-exe.svg" width="326" alt="Download Labubu for Windows (.exe)"></a><br>
  Linux: <a href="https://github.com/masudibnmusa/labubu/releases/tag/v1.1.0">v1.1.0 release notes</a> · <a href="https://github.com/masudibnmusa/labubu/releases/download/v1.1.0/SHA256SUMS">SHA-256 checksum</a><br>
  Windows: <a href="https://github.com/masudibnmusa/labubu/releases/tag/v1.2.0">v1.2.0 release notes</a> · <a href="https://github.com/masudibnmusa/labubu/releases/download/v1.2.0/SHA256SUMS">SHA-256 checksum</a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#usage-limits">Usage limits</a> ·
  <a href="#pc-usage">PC usage</a> ·
  <a href="#controls">Controls</a> ·
  <a href="#development">Development</a> ·
  <a href="#contributing">Contributing</a> ·
  <a href="#license">License</a>
</p>

Drag Labubu to a spot on your desktop and she’ll walk back and forth at that height. She turns around, takes naps, and stays put while you check your usage. If your RAM runs low, she gets angry. Her animations target 60 FPS.

<table align="center">
  <tr>
    <td width="33%" align="center"><img src="docs/walking.gif" alt="Labubu walking from right to left" width="300"><br><strong>Walking</strong></td>
    <td width="33%" align="center"><img src="docs/turning.gif" alt="Labubu turning through a front-facing pose" width="300"><br><strong>Turning around</strong></td>
    <td width="33%" align="center"><img src="docs/sleeping.gif" alt="Labubu curling up for a nap and waking up" width="300"><br><strong>Taking a nap</strong></td>
  </tr>
</table>

## Quick start

### Install the .deb package on Linux

For Debian, Ubuntu, Zorin OS and compatible Linux desktops. On Fedora, Arch, openSUSE and other distros, [run from source](#run-from-source-on-linux). Labubu needs X11 or a Wayland session with XWayland enabled.

1. [Download Labubu 1.1.0 for Linux](https://github.com/masudibnmusa/labubu/releases/download/v1.1.0/labubu_1.1.0-1_all.deb).
2. Open a terminal in the folder where you saved the file and run the command below. APT will install the required dependencies.

   ```sh
   sudo apt install ./labubu_1.1.0-1_all.deb
   ```

3. Open **Labubu** from the applications menu or run `/usr/bin/labubu`. Click the kitten to see your usage.

To upgrade from an earlier version, install the new package the same way, then close Labubu and open her again.

> If you previously installed Labubu from source, your per-user launcher may still open that copy. Run `/usr/bin/labubu` to launch the packaged version.

<details>
<summary><strong>Verify the download or uninstall Labubu</strong></summary>

Save [SHA256SUMS](https://github.com/masudibnmusa/labubu/releases/download/v1.1.0/SHA256SUMS) beside the installer. From that folder, run the following command and check that it prints `OK` before installing.

```sh
sha256sum -c SHA256SUMS
```

To uninstall, right-click Labubu to close her, then run `sudo apt remove labubu`. If you enabled the Claude Code status line, remove the Labubu entry from your settings too.

</details>

### Install on Windows

For 64-bit Windows 10 (version 1803 or newer) and Windows 11.

1. [Download Labubu 1.2.0 for Windows](https://github.com/masudibnmusa/labubu/releases/download/v1.2.0/Labubu-Setup-1.2.0.exe).
2. Run it. Labubu installs for your user account only, so it needs no administrator password. The installer isn't code-signed, so Windows SmartScreen may warn you: choose **More info**, then **Run anyway**.
3. Open **Labubu** from the Start menu. Click the kitten to see your usage.

To upgrade later, run the newer installer. It closes Labubu if she's running.

To verify the download, run `Get-FileHash Labubu-Setup-1.2.0.exe` in PowerShell from the folder where you saved it, and compare the result with [SHA256SUMS](https://github.com/masudibnmusa/labubu/releases/download/v1.2.0/SHA256SUMS).

To uninstall, right-click Labubu to close her, then remove **Labubu** in **Settings > Apps**. If you enabled the Claude Code status line, remove the Labubu entry from your settings too.

### Run from source on Windows

Install [Git](https://git-scm.com/download/win) and 64-bit [Python 3.13 or newer](https://www.python.org/downloads/windows/), then run:

```powershell
git clone https://github.com/masudibnmusa/labubu.git
cd labubu
py -m pip install pycairo
py labubu.py
```

To add Labubu to the Start menu, right-click her to close the preview, then run `py install.py`. It copies the app to `%LOCALAPPDATA%\Labubu\app`.

### Run from source on Linux

If you prefer to edit the code, or you use a distro without `.deb` support, install the desktop dependencies for your distro.

```sh
# Debian, Ubuntu, Zorin OS
sudo apt install git python3-gi python3-cairo python3-gi-cairo gir1.2-gtk-3.0
# Fedora
sudo dnf install git python3-gobject python3-cairo gtk3
# Arch, Manjaro
sudo pacman -S git python-gobject python-cairo gtk3
# openSUSE
sudo zypper install git python3-gobject python3-gobject-cairo python3-cairo typelib-1_0-Gtk-3_0
```

Then clone the repository and start Labubu.

```sh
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

**Click Labubu** to see how much Codex, Claude Code and Antigravity usage you have left. **5H** is the five-hour window and **7D** is the seven-day window. For example, the demo above shows **76%** of the five-hour Codex allowance remaining. The demo uses sample values for coding limits and hardware usage, and raises RAM past 90% to show Labubu getting angry.

Under each percentage, Labubu shows how long until that window resets. Hover over the open panel to see the exact reset times. A limit turns red when less than 15% is left. Coding limits refresh when you open it and every 30 seconds while it stays open. A dash means the latest report is missing or expired.

### Codex

Labubu reads recent session logs in `$CODEX_HOME/sessions`, which defaults to `~/.codex/sessions`. No extra setup is needed when your local sessions include usage reports.

### Claude Code

**Installed the .deb?** Follow the instructions in `/usr/share/doc/labubu/README.Debian` to set up the optional `/usr/bin/labubu --claude` status line.

**Running from source?** Run the installer from your project folder with the optional status line integration.

```sh
/usr/bin/python3 install.py --claude
```

On Windows, run `py install.py --claude` instead.

**Used the Windows installer?** Add this to `%USERPROFILE%\.claude\settings.json`, with your Windows user name in the path:

```json
"statusLine": {
  "type": "command",
  "command": "C:/Users/YOU/AppData/Local/Programs/Labubu/labubu-claude.exe --claude"
}
```

Start a new interactive Claude Code session and send a prompt. When Claude reports limits, the status line saves the percentages and reset times to `~/.cache/labubu-claude.json`.

The source installer backs up an existing `~/.claude/settings.json` as `settings.before-labubu.json` before editing it. If you already use a different status line, the installer stops and leaves it unchanged.

### Antigravity

Labubu reads Antigravity's quota while the Antigravity app is open. No setup is needed. The Antigravity row shows the quota of the model you last selected in Antigravity, with the model's name underneath and the time until it resets under **5H**. If no model is selected yet, it shows the model with the least left. Antigravity has no seven-day window, so **7D** shows a dash.

**Click the Antigravity row** to see every model family's quota: Gemini, Orchestrator and Claude models. Your selected model is highlighted. Click again to go back.

Labubu asks the local Antigravity server on `127.0.0.1` the same question Antigravity's own tools ask, using the port and token Antigravity saves in `~/.gemini/antigravity/daemon`. Nothing leaves your computer. This uses an undocumented interface, so an Antigravity update can stop it working. The row then shows a dash until Labubu is updated.

## PC usage

Click Labubu to see **RAM, disk and VRAM** below your coding limits. The bars show how much capacity is **in use**. For example, the first frame of the demo shows 2 GiB of 8 GiB of VRAM in use, or 25%.

| Meter | What Labubu measures |
| --- | --- |
| RAM | Total system memory minus the memory the system reports as available |
| Disk | Used space on the filesystem mounted at `/`, or on the Windows system drive |
| VRAM | Memory used on the first GPU reported by `nvidia-smi` |

A bar turns red at 90% use. When RAM reaches 90%, Labubu gets angry: she frowns, shakes and stays put until memory use falls below 88%. She gets redder and shakes harder as RAM climbs toward 95%. Labubu checks RAM every **two seconds**, even when the panel is closed, so she knows when to get angry. She checks disk and VRAM every two seconds only while the panel is open. If `nvidia-smi` is absent, Labubu reads the largest VRAM pool exposed by the Linux DRM driver, or the dedicated memory of the largest GPU on Windows. A dash means the reading is unavailable.

## Controls

| Gesture | What happens |
| --- | --- |
| Click | Show or hide coding limits and PC usage |
| Click the Antigravity row | Show the quota of each Antigravity model; click again to go back |
| Hover over the open panel | See reset times |
| Drag | Set Labubu’s position and walking height |
| Scroll over Labubu | Resize from 50% to 250% in 10% steps, subject to screen size |
| Right-click | Close Labubu |

Labubu remembers her size in `~/.config/labubu/size` or under your XDG config directory. On Windows, the file is `%LOCALAPPDATA%\labubu\size`, and she starts out scaled to match your display.

## Development

[labubu.py](labubu.py) contains the desktop app, walking animation and usage readers. [labubu_win.py](labubu_win.py) stands in for GTK on Windows. [install.py](install.py) creates the launcher and optional Claude integration.

Run the checks for rendering, paw placement and usage calculations without opening a desktop window.

```sh
/usr/bin/python3 test_labubu.py
```

On Windows, run `py test_labubu.py`.

<details>
<summary><strong>Build the Windows installer</strong></summary>

On Windows, install [Inno Setup](https://jrsoftware.org/isinfo.php), then run these from the project folder. The installer appears in `dist`. Set its version in [labubu.iss](packaging/windows/labubu.iss).

```powershell
py -m pip install pycairo pyinstaller
py -m PyInstaller --noconfirm packaging/windows/labubu.spec
iscc packaging\windows\labubu.iss
```

</details>

<details>
<summary><strong>Rebuild the animation artwork</strong></summary>

The ready-to-use animation sheet is included. Rebuild it only after changing the artwork or animation. [build_motion.py](build_motion.py) overwrites `motion.png` in the project folder.

| File | Purpose |
| --- | --- |
| `labubu.png`, `labubu.ico` | Launcher icons for Linux and Windows |
| `walk.png`, `motion.png` | Runtime artwork |
| `kitten.png`, `turn.png`, `settle.png` | Additional poses for the animation builder |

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
