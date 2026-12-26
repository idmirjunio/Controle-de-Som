#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
bash ferramentas/nativo/compilar.sh
/usr/bin/python3 -B tests/test_audio.py
/usr/bin/python3 -B tests/test_tones.py
