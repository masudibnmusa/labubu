import math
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
print('Labubu checks passed')
