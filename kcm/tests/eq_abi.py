"""Compare C++ DSP pages to the frozen v1 reference, with rounding tolerance.

eq_reference.bin.gz holds the 16 little-endian pages produced once by the v1
Python implementation. Order is cases() x (3.1, verde, rosa, duplo). Each page
was initially zeroed and received one update with the corresponding settings.
"""
import gzip
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from dsp_profiles import PAGE_SIZE, STEREO, cases


def compare(actual, reference, case, route):
    where = (case, route)
    n = 116 if route else 232
    assert len(actual) == len(reference) == PAGE_SIZE, where
    assert actual[:64] == reference[:64], where
    assert actual[4088:] == reference[4088:], where
    coefficients = struct.Struct(f'={n}d')
    expected = struct.unpack_from(f'<{n}d', reference, 64)
    for i, (a, b) in enumerate(zip(coefficients.unpack_from(actual, 64), expected)):
        if route == 0 and i == 0:
            b = 0.0  # The former Cinema flag is now reserved.
        assert math.isclose(a, b, abs_tol=2e-10), (where, i, a, b)
    for slot in range(24):
        offset = 64 + coefficients.size + 88 * slot
        values = struct.unpack_from('=2f10d', actual, offset)
        expected = struct.unpack_from('<2f10d', reference, offset)
        for j, (a, b) in enumerate(zip(values, expected)):
            assert math.isclose(a, b, abs_tol=1e-12), (where, slot, j, a, b)


def exercise(init):
    ref = gzip.decompress(Path(__file__).with_name('eq_reference.bin.gz').read_bytes())
    offset = 0
    with tempfile.TemporaryDirectory(prefix='eq-abi.') as tmp:
        for case, data in enumerate(cases()):
            cfg = Path(tmp, str(case))
            cfg.mkdir()
            env = dict(os.environ, SOM31_PANEL=str(cfg / 'painel.bin'), SOM31_CONFIG=str(cfg))
            if data is not None:
                (cfg / 'perfis.json').write_text(json.dumps(data))
            subprocess.run([init], env=env, check=True)
            for route, suffix in enumerate(('', *('.' + k for k in STEREO))):
                page = (cfg / ('painel.bin' + suffix)).read_bytes()
                compare(page, ref[offset:offset + PAGE_SIZE], case, route)
                offset += PAGE_SIZE
    assert offset == len(ref) == 16 * PAGE_SIZE
    print('16 DSP pages match 3.1 and stereo references, all tones and channel mappings.')


if __name__ == '__main__':
    exercise(sys.argv[1])
