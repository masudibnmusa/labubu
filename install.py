import sys, json, shutil, pathlib, shlex, os, subprocess
WINDOWS = sys.platform == 'win32'
home = pathlib.Path.home()
src = pathlib.Path(__file__).resolve().parent
dest = pathlib.Path(os.environ['LOCALAPPDATA'])/'Labubu/app' if WINDOWS else home/'.local/share/labubu'
settings = home/'.claude/settings.json'
if sys.argv[1:] not in ([], ['--claude']):
    raise SystemExit('Usage: python3 install.py [--claude]')
if WINDOWS:
    try: import cairo
    except ImportError: raise SystemExit(f'Install pycairo first: "{sys.executable}" -m pip install pycairo')
configure = '--claude' in sys.argv
data = json.loads(settings.read_text(encoding='utf-8')) if configure and settings.exists() else {}
command = shlex.quote((dest/'labubu.py').as_posix())+' --claude'
# Windows has no shebang lines. Forward slashes suit both Git Bash and PowerShell, which Claude Code may use.
if WINDOWS: command = shlex.quote(pathlib.Path(sys.executable).as_posix())+' '+command
if 'statusLine' in data and data['statusLine'].get('command') != command:
    raise SystemExit('Existing Claude status line left untouched')
dest.mkdir(parents=True,exist_ok=True)
for name in ('labubu.py','labubu.png','walk.png','motion.png')+(('labubu_win.py','labubu.ico') if WINDOWS else ()):
    shutil.copy2(src/name,dest/name)
if WINDOWS:
    menu = pathlib.Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs'
    menu.mkdir(parents=True,exist_ok=True)
    # Pass the paths in the environment: no quoting trouble with names like O'Brien.
    subprocess.run(['powershell','-NoProfile','-Command','''$ErrorActionPreference = 'Stop'
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:LABUBU_LINK)
$s.TargetPath = $env:LABUBU_PYTHON
$s.Arguments = '"' + $env:LABUBU_DIR + '\\labubu.py"'
$s.WorkingDirectory = $env:LABUBU_DIR
$s.IconLocation = $env:LABUBU_DIR + '\\labubu.ico'
$s.Description = 'Codex, Claude Code and Antigravity limits'
$s.Save()'''],check=True,env={**os.environ,'LABUBU_LINK':str(menu/'Labubu.lnk'),'LABUBU_DIR':str(dest),
                                 'LABUBU_PYTHON':str(pathlib.Path(sys.executable).with_name('pythonw.exe'))})
else:
    (dest/'labubu.py').chmod(0o755)
    apps = dest.parent/'applications'
    apps.mkdir(exist_ok=True)
    (apps/'labubu.desktop').write_text(f"""[Desktop Entry]
Type=Application
Name=Labubu
Comment=Codex, Claude Code and Antigravity limits
Exec="{dest}/labubu.py"
Icon={dest}/labubu.png
Terminal=false
""")
if configure and 'statusLine' not in data:
    settings.parent.mkdir(parents=True,exist_ok=True)
    backup=settings.with_suffix('.before-labubu.json')
    # Keep the oldest backup: it is the user's original settings.
    if settings.exists() and not backup.exists():
        with backup.open('xb') as f:
            os.fchmod(f.fileno(),0o600)
            f.write(settings.read_bytes())
    data['statusLine']={'type':'command','command':command}
    # Write through a symlink (e.g. dotfiles) instead of replacing the link with a file.
    target=settings.resolve()
    temp=target.with_suffix('.labubu.tmp')
    with temp.open('w',encoding='utf-8') as f:
        os.fchmod(f.fileno(),0o600)
        json.dump(data,f,indent=2)
    temp.replace(target)

print('Labubu installed. Open Labubu from the '+('Start menu.' if WINDOWS else 'applications menu.'))
