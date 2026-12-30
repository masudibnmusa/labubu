import contextlib, io, json, math, os, subprocess, sys, tempfile
from pathlib import Path
from unittest.mock import patch
import labubu

assert labubu.remaining([25, 9999999999]) == '75%'
assert labubu.remaining([25, 1]) == '—'
assert labubu.remaining([None, None]) == '—'
for stride in (84, 96, 100):
    for step in range(61):
        phase = step / 100
        shift, lift = labubu.paw(phase, stride, .61)
        assert lift == 0 and math.isclose(phase * stride - shift, stride * .305)
surface = labubu.cairo.ImageSurface(labubu.cairo.FORMAT_ARGB32, 200, 208)
ctx = labubu.cairo.Context(surface)
for index in range(len(labubu.motion)):
    labubu.draw(None, ctx, transition=index)
    assert any(surface.get_data()[3::4].tobytes())
for pose in ('left', 'right', 'idle', 'sleep'):
    labubu.draw(None, ctx, pose=pose, distance=27)
    assert any(surface.get_data()[3::4].tobytes())
labubu.draw(None, ctx, t=1, pose='idle')
calm = bytes(surface.get_data())
labubu.draw(None, ctx, t=1, pose='idle', angry=1)
assert bytes(surface.get_data()) != calm

GiB = 2**30
with patch.object(labubu, 'WINDOWS', False), patch.object(labubu.Path, 'read_text', return_value='MemTotal: 8388608 kB\nMemAvailable: 2097152 kB'):
    assert labubu.ram_usage() == (6*GiB, 8*GiB)
used, total = labubu.ram_usage()
assert 0 < used < total
root = os.environ['SystemDrive'] + '\\' if labubu.WINDOWS else '/'
disk = labubu.shutil.disk_usage(root)
with patch.object(labubu.shutil, 'disk_usage', return_value=disk) as read_disk:
    assert labubu.disk_usage() == (disk.used, disk.total)
    read_disk.assert_called_once_with(root)
with patch.object(labubu.shutil, 'which', return_value='/usr/bin/nvidia-smi'):
    with patch.object(labubu.subprocess, 'check_output', return_value='1024, 8192\n'):
        assert labubu.vram_usage() == (GiB, 8*GiB)
    with patch.object(labubu.subprocess, 'check_output', return_value='N/A, N/A'):
        assert labubu.sample(labubu.vram_usage) is None
assert labubu.capacity((GiB, 8*GiB)) == '1.0 / 8.0 GiB'
with patch.object(labubu.time, 'time', return_value=0):
    assert [labubu.countdown(t) for t in (90061, 3720, 59, -5)] == ['1d 1h', '1h 02m', '0m', '0m']
assert labubu.sample(lambda: (0, 0)) is None
labubu.hardware[:] = [(6*GiB, 8*GiB), (100*GiB, 500*GiB), None]
panel = labubu.cairo.ImageSurface(labubu.cairo.FORMAT_ARGB32, 200, 348)
labubu.draw(None, labubu.cairo.Context(panel), expanded=True)
assert any(panel.get_data()[200*4*316+3::4])
for families in ([], [['Gemini Neon', 20, 9999999999], ['Claude Opus 5.5', 100, 1]]):
    labubu.models[:], labubu.current_model = families, 'Gemini Neon'
    labubu.draw(None, labubu.cairo.Context(panel), expanded=True, view='models')

# The status line speaks UTF-8 through real pipes, whatever the Windows code page.
with tempfile.TemporaryDirectory() as home:
    line = subprocess.run([sys.executable, 'labubu.py', '--claude'], cwd=Path(__file__).parent, capture_output=True,
                          env={**os.environ, 'HOME': home, 'USERPROFILE': home}, input='{"cwd": "C:/Себастьян/ラブブ"}'.encode())
    assert line.returncode == 0 and line.stdout.decode().strip() == 'Labubu  ·  5h — left  ·  7d — left'

# Codex: the newest codex token_count report wins; 300 min is 5h, 10080 min is 7d.
def report(used, limit_id='codex'):
    windows = [{'used_percent': used, 'window_minutes': 10080, 'resets_at': 2},
               {'used_percent': 10, 'window_minutes': 300, 'resets_at': 1}]
    return json.dumps({'payload': {'type': 'token_count', 'rate_limits':
        {'limit_id': limit_id, 'primary': windows[1], 'secondary': windows[0]}}})
with tempfile.TemporaryDirectory() as codex_home:
    log = Path(codex_home, 'sessions/2026/12/25/run.jsonl')
    log.parent.mkdir(parents=True)
    log.write_text('\n'.join([report(90), report(40), report(70, 'other'), '{"rate_limits": broken']))
    with patch.dict(os.environ, {'CODEX_HOME': codex_home}):
        assert labubu.codex() == [[10, 1], [40, 2]]
    with patch.dict(os.environ, {'CODEX_HOME': str(Path(codex_home, 'missing'))}):
        assert labubu.codex() == labubu.empty

# Antigravity: skip a stale daemon file, group variants into families, follow the selected model.
NEON, OPUS = '2026-12-25T22:59:15Z', '2026-12-25T20:00:00Z'
def model(model_id, enum, quota):
    return {'modelId': model_id, 'label': model_id, 'modelOrAlias': {'model': enum}, 'quotaInfo': quota}
def status(*configs):
    return io.BytesIO(json.dumps({'userStatus': {'cascadeModelConfigData': {
        'clientModelConfigs': list(configs) + [{'label': 'no quota'}],
        'groupedModels': {'gemini-4-neon': {'displayName': 'Gemini Neon'},
                          'claude-opus-5-5': {'displayName': 'Claude Opus 5.5'}}}}}).encode())
def answer(request, timeout):
    if ':1/' in request.full_url: raise OSError('closed')
    assert request.get_header('X-codeium-csrf-token') == 't'
    return status(model('gemini-4-neon-high', 'M1', {'remainingFraction': .8, 'resetTime': NEON}),
                  model('gemini-4-neon-low', 'M2', {'remainingFraction': .9, 'resetTime': NEON}),
                  model('claude-opus-5-5-high', 'M3', {'remainingFraction': .3, 'resetTime': OPUS}),
                  model('gemini-pro-orchestrator', 'M4', {'remainingFraction': 1, 'resetTime': NEON}))
with tempfile.TemporaryDirectory() as ag_home, patch.object(labubu, 'home', Path(ag_home)):
    assert labubu.antigravity() == (labubu.empty, [], None)
    daemon = Path(ag_home, '.gemini/antigravity/daemon')
    daemon.mkdir(parents=True)
    for port in (1, 2):
        (daemon / f'hub_{port}.json').write_text(json.dumps({'httpPort': port, 'csrfToken': 't'}))
    with patch.object(labubu.local, 'open', side_effect=answer):
        # No saved selection: show the family with the least left.
        row, families, current = labubu.antigravity()
        assert current is None and math.isclose(row[0][0], 70) and row[0][1] == 1798228800 and row[1] == [None, None]
        assert [f[0] for f in families] == ['Gemini Neon', 'Claude Opus 5.5', 'gemini-pro-orchestrator']
        assert math.isclose(families[0][1], 20)  # the tighter of the two Neon variants
        # The selected model's family wins, whichever variant is selected.
        Path(ag_home, '.gemini/antigravity/antigravity_state.pbtxt').write_text('x: 1\nlast_selected_agent_model:  M2\n')
        row, families, current = labubu.antigravity()
        assert current == 'Gemini Neon' and math.isclose(row[0][0], 20)
    with patch.object(labubu.local, 'open', side_effect=lambda r, timeout: status(model('a-b', 'M9', {'resetTime': OPUS}))):
        assert labubu.antigravity()[0][0][0] == 100  # protobuf omits a zero fraction
assert labubu.on_antigravity(122, 192) and not labubu.on_antigravity(122, 156) and not labubu.on_antigravity(122, 255)

# Claude: the status line caches both windows and the panel reads them back.
with tempfile.TemporaryDirectory() as cache_dir, patch.object(labubu, 'cache', Path(cache_dir, 'claude.json')):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        labubu.claude({'rate_limits': {'five_hour': {'used_percentage': 30, 'resets_at': 9999999999},
                                       'seven_day': {'used_percentage': 80, 'resets_at': 1}}})
    assert out.getvalue() == 'Labubu  ·  5h 70% left  ·  7d — left\n'
    labubu.refresh()
    assert labubu.rows[1] == [[30, 9999999999], [80, 1]]

# The installer edits ~/.claude/settings.json: keep other keys, back up once, rerun safely.
with tempfile.TemporaryDirectory() as home:
    settings = Path(home, '.claude/settings.json')
    settings.parent.mkdir()
    settings.write_text('{"model": "x"}')
    def install():
        return subprocess.run([sys.executable, 'install.py', '--claude'], cwd=Path(__file__).parent,
                              env={**os.environ, 'HOME': home, 'USERPROFILE': home, 'APPDATA': home,
                                   'LOCALAPPDATA': home}, capture_output=True, text=True)
    assert install().returncode == 0
    data = json.loads(settings.read_text())
    if labubu.WINDOWS: assert Path(home, 'Microsoft/Windows/Start Menu/Programs/Labubu.lnk').exists()
    assert data['model'] == 'x' and data['statusLine']['command'].endswith('labubu.py --claude')
    assert settings.with_name('settings.before-labubu.json').read_text() == '{"model": "x"}'
    settings.write_text('{"model": "y"}')
    assert install().returncode == 0 and json.loads(settings.read_text())['model'] == 'y'
    other = '{"statusLine": {"type": "command", "command": "mine"}}'
    settings.write_text(other)
    assert install().returncode != 0 and settings.read_text() == other
    assert settings.with_name('settings.before-labubu.json').read_text() == '{"model": "x"}'
    # A symlinked settings file stays a link, and the real file gets the status line.
    real = Path(home, 'dotfiles.json')
    real.write_text('{}')
    settings.unlink()
    try: settings.symlink_to(real)
    except OSError: print('Skipped the symlink check: Windows needs Developer Mode for symlinks')
    else: assert install().returncode == 0 and settings.is_symlink() and 'statusLine' in json.loads(real.read_text())

print('Labubu checks passed')
