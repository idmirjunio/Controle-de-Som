"""Run deterministic 3.1 audio through the C filter and C++ equalizer."""
import ctypes as C
import struct

import numpy as np
from dsp import Bench, SAMPLE_RATE, defaults

bench = Bench()
desc = bench.descriptors[0]
handle = desc.create(C.byref(desc), SAMPLE_RATE)
assert handle


def process(samples):
    for i in range(desc.count):
        desc.connect(handle, i, samples[i].ctypes.data)
    desc.run(handle, samples.shape[1])
    return samples[6:]


def render(state, freq, inputs=(0,)):
    bench.apply(state)
    desc.reset(handle)
    n = SAMPLE_RATE // 2
    signal = .03 * np.sin(2 * np.pi * freq * np.arange(n) / SAMPLE_RATE)
    samples = np.zeros((10, n), np.float32)
    for i in inputs:
        samples[i] = signal
    return process(samples)


def peak(a):
    return abs(a[:, a.shape[1] // 2:]).max(axis=1)


def routing():
    state = dict(defaults(), swap=False, reverse=False, inverted=False)
    for i in range(6):
        levels = peak(render(state, 1000, [i]))
        assert np.argmax(levels) == [0, 1, 2, 3, 0, 1][i]
    bass = peak(render(state, 50))
    assert bass[3] > bass[0] * 5
    assert .48 < peak(render(state, 120))[0] / (.82 * .03) < .52
    high = peak(render(state, 1000))
    assert high[3] < high[0] * .001
    state['mode'] = 1
    assert peak(render(state, 900, [0, 1]))[2] > .01
    assert .024 < peak(render(state, 900, [0, 1, 2]))[2] < .025
    state.update(swap=True, mode=0)
    assert np.argmax(peak(render(state, 1000, [2]))) == 3
    for i in range(4):
        levels = peak(render(defaults(), 75 if i == 3 else 1000, [i]))
        assert np.argmax(levels) == 3 - i


def equalization():
    state = dict(defaults(), swap=False, reverse=False, inverted=False)
    for i, channel in enumerate(state['profiles'][0]['channels']):
        for band in channel['bands']:
            freq = band['freq']
            before = render(state, freq, range(4))
            band['gain'] = -6
            after = render(state, freq, range(4))
            assert np.array_equal(np.delete(before, i, axis=0), np.delete(after, i, axis=0))
            ratio = peak(after)[i] / peak(before)[i]
            assert .48 < ratio < .53, (i, freq, ratio)
            for kind in (1, 2):
                band['kind'] = kind
                assert np.isfinite(render(state, freq, range(4))).all()
            band.update(kind=0, gain=0)
        channel['mute'] = True
        assert not render(state, 120, range(4))[i].any()
        channel['mute'] = False
        print('EQ isolado validado', i, len(channel['bands']), 'bandas')
    state['profiles'][1]['channels'][0]['bands'][2]['gain'] = 4.5
    assert state['profiles'][0]['channels'][0]['bands'][2]['gain'] == 0
    original = render(state, 500)[0]
    channel = state['profiles'][0]['channels'][0]
    channel['invert'] = True
    assert np.array_equal(render(state, 500)[0], -original)
    channel['delay'] = 10
    assert np.allclose(render(state, 500)[0, 480:], -original[:-480])
    assert np.max(abs(render(state, 120, range(6)))) < 1


def limiter():
    state = defaults()
    bench.apply(state)
    desc.reset(handle)
    a = np.zeros((10, SAMPLE_RATE), np.float32)
    assert not process(a).any()
    a[:6] = np.sin(2 * np.pi * 60 * np.arange(SAMPLE_RATE) / SAMPLE_RATE)
    assert np.max(abs(process(a))) < .981 and struct.unpack_from('=I', bench.data(), 12)[0]
    for i in range(4):
        state['mode'] = 1 - i % 2
        for channel in state['profiles'][state['mode']]['channels']:
            for band in channel['bands']:
                band.update(gain=6, kind=i % 3, q=1.4)
        bench.apply(state)
        result = process(a)
        assert np.max(abs(result)) < .981 and np.isfinite(result).all()


try:
    routing()
    equalization()
    limiter()
finally:
    desc.cleanup(handle)
print('Filtros, perfis, polaridade, atraso, silêncio, limitador, transições, canais e crossover OK')
