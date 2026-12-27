"""Drive the real LADSPA filters using private pages written by som31-init."""
import ctypes as C
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'kcm/tests'))
from dsp_profiles import SAMPLE_RATE, STEREO, defaults

BUILD = Path(os.environ.get('SOM31_ENGINE_DIR', ROOT / 'ferramentas/nativo/build'))
INIT = Path(os.environ.get('SOM31_INIT', ROOT / 'kcm/build/bin/som31-init'))
ptr = C.c_void_p


class Descriptor(C.Structure):
    _fields_ = [
        ('id', C.c_ulong), ('label', C.c_char_p), ('props', C.c_int),
        ('name', C.c_char_p), ('maker', C.c_char_p), ('license', C.c_char_p),
        ('count', C.c_ulong), ('ports', ptr), ('names', ptr), ('ranges', ptr),
        ('impl', ptr), ('create', C.CFUNCTYPE(ptr, ptr, C.c_ulong)),
        ('connect', C.CFUNCTYPE(None, ptr, C.c_ulong, ptr)),
        ('reset', C.CFUNCTYPE(None, ptr)), ('run', C.CFUNCTYPE(None, ptr, C.c_ulong)),
        ('adding', ptr), ('gain', ptr), ('deactivate', ptr),
        ('cleanup', C.CFUNCTYPE(None, ptr))
    ]


class Bench:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='som31-dsp-')
        self.cfg = Path(self.tmp.name)
        self.page = self.cfg / 'painel.bin'
        # LADSPA reads SOM31_PANEL in this test process at instantiate time.
        os.environ['SOM31_PANEL'] = str(self.page)
        self.libs = [C.CDLL(str(BUILD / name)) for name in ('som31.so', 'som31st.so')]
        for lib in self.libs:
            lib.ladspa_descriptor.restype = C.POINTER(Descriptor)
        self.descriptors = [self.libs[0].ladspa_descriptor(0).contents]
        self.descriptors.extend(self.libs[1].ladspa_descriptor(i).contents for i in range(3))
        assert [d.label.decode() for d in self.descriptors] == ['som31', *STEREO]
        self.apply(defaults())

    def apply(self, state):
        (self.cfg / 'perfis.json').write_text(json.dumps(state, allow_nan=False))
        env = dict(os.environ, SOM31_CONFIG=str(self.cfg), SOM31_PANEL=str(self.page))
        result = subprocess.run([INIT], env=env, stderr=subprocess.PIPE, check=True)
        # The initializer can fall back to defaults for malformed settings.
        if result.stderr:
            raise RuntimeError(result.stderr.decode())

    def data(self, route=0):
        path = self.page if not route else self.cfg / ('painel.bin.' + STEREO[route - 1])
        data = path.read_bytes()
        assert len(data) == 4096
        return data
