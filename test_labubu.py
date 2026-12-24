import math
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

GiB = 2**30
with patch.object(labubu.Path, 'read_text', return_value='MemTotal: 8388608 kB\nMemAvailable: 2097152 kB'):
    assert labubu.ram_usage() == (6*GiB, 8*GiB)
disk = labubu.shutil.disk_usage('/')
with patch.object(labubu.shutil, 'disk_usage', return_value=disk) as read_disk:
    assert labubu.disk_usage() == (disk.used, disk.total)
    read_disk.assert_called_once_with('/')
with patch.object(labubu.shutil, 'which', return_value='/usr/bin/nvidia-smi'):
    with patch.object(labubu.subprocess, 'check_output', return_value='1024, 8192\n'):
        assert labubu.vram_usage() == (GiB, 8*GiB)
    with patch.object(labubu.subprocess, 'check_output', return_value='N/A, N/A'):
        assert labubu.sample(labubu.vram_usage) is None
assert labubu.capacity((GiB, 8*GiB)) == '1.0 / 8.0 GiB'
assert labubu.sample(lambda: (0, 0)) is None
labubu.hardware[:] = [(6*GiB, 8*GiB), (100*GiB, 500*GiB), None]
panel = labubu.cairo.ImageSurface(labubu.cairo.FORMAT_ARGB32, 200, 312)
labubu.draw(None, labubu.cairo.Context(panel), expanded=True)
assert any(panel.get_data()[200*4*280+3::4])
print('Labubu checks passed')
