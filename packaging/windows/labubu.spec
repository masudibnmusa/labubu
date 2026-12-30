# Run from the project folder: pyinstaller packaging/windows/labubu.spec
from pathlib import Path
root = Path(SPECPATH).parents[1]
a = Analysis([str(root/'labubu.py')], pathex=[str(root)], hiddenimports=['labubu_win'], excludes=['gi', 'tkinter'],
             datas=[(str(root/name), '.') for name in ('walk.png', 'motion.png')])
pyz = PYZ(a.pure)
icon = str(root/'labubu.ico')
# Claude Code runs the status line in a shell and reads its output, so that copy needs to be a console program.
app = EXE(pyz, a.scripts, exclude_binaries=True, name='Labubu', console=False, icon=icon)
status = EXE(pyz, a.scripts, exclude_binaries=True, name='labubu-claude', console=True, icon=icon)
COLLECT(app, status, a.binaries, a.datas, name='Labubu')
