"""Test the C++ tone settings through the four LADSPA routes."""
import ctypes as C
import copy
import struct

import numpy as np
from dsp import Bench, SAMPLE_RATE, STEREO, defaults

bench = Bench()


def selected(state, route):
    if route:
        return state['stereo'][STEREO[route - 1]]
    return state['profiles'][state['mode']]


def render(state, route, freq, amp, input_index):
    bench.apply(state)
    desc = bench.descriptors[route]
    handle = desc.create(C.byref(desc), SAMPLE_RATE)
    assert handle
    try:
        n = 72000
        inputs = 2 if route else 6
        samples = np.zeros((desc.count, n), np.float32)
        samples[input_index] = amp * np.sin(2 * np.pi * freq * np.arange(n) / SAMPLE_RATE)
        if route:
            samples[1 - input_index] = samples[input_index]
        for i in range(desc.count):
            desc.connect(handle, i, samples[i].ctypes.data)
        desc.reset(handle)
        desc.run(handle, n)
        return samples[inputs:, n // 2:].copy()
    finally:
        desc.cleanup(handle)


def rms(a):
    return np.sqrt(np.mean(a.astype(np.float64)**2, axis=1))


def layer(category, speaker, gain, adaptive, exact=None):
    return dict(category=category, outputs=[speaker], gain=gain, adaptive=adaptive,
                auto=exact is None, freq=exact or (85., 1000., 6000.)[category], q=.7)


def exercise(route, speaker, idx, category):
    freq = (85 if speaker == 3 else 150, 1000, 6000)[category]
    limit = 1. if category == 0 and speaker != 3 else 3.
    input_index = 0 if route else speaker
    fixed = defaults()
    if not route and speaker == 2:
        fixed['mode'] = 1
    selected(fixed, route)['tone_knobs'] = [layer(category, speaker, limit, False)]
    dyn = copy.deepcopy(fixed)
    selected(dyn, route)['tone_knobs'][0]['adaptive'] = True
    f0 = rms(render(fixed, route, freq, .020, input_index))
    a0 = rms(render(dyn, route, freq, .020, input_index))
    f1 = rms(render(fixed, route, freq, .65, input_index))
    a1 = rms(render(dyn, route, freq, .65, input_index))
    assert f0[idx] > .0001, (route, speaker, category, f0)
    assert .98 < a0[idx] / f0[idx] < 1.02, (route, speaker, category, a0, f0)
    assert a1[idx] < f1[idx] * (.99 if limit == 1. else .96), (route, speaker, category, a1, f1)
    assert np.array_equal(np.delete(f1, idx), np.delete(a1, idx))
    for state in (fixed, dyn):
        selected(state, route)['tone_knobs'][0]['gain'] = -6.
    assert np.array_equal(render(dyn, route, freq, .20, input_index),
                          render(fixed, route, freq, .20, input_index))


# Physical IDs in the page, with default inversion and swaps.
for route, speakers in enumerate(([0, 1, 2, 3], [3, 2], [1, 0], [3, 2, 1, 0])):
    assert list(bench.data(route)[4088:4092]) == speakers + [255] * (4 - len(speakers))
    for i, speaker in enumerate(speakers):
        # The 3.1 subwoofer only receives the bass range.
        for category in range(1 if not route and speaker == 3 else 3):
            exercise(route, speaker, i if route else 3 - speaker, category)
    print('OK rota', route, 'saídas físicas', speakers)

# Two simultaneous bass boosts share the subwoofer's 3 dB limit.
state = defaults()
state['profiles'][0]['tone_knobs'] = [layer(0, 3, 3., True), layer(0, 3, 3., False, 95)]
bench.apply(state)
tone = struct.Struct('=2f10d')
offset = 64 + 232 * 8
assert tone.size * 24 == 2112 and offset + 2112 < 4088
gains = [tone.unpack_from(bench.data(), offset + i * tone.size)[0] for i in range(24)]
assert gains == [0.] * 18 + [1.5, 1.5] + [0.] * 4
print('OK bandas simultâneas, limite e parâmetros na memória compartilhada')
