#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
bash ferramentas/nativo/compilar.sh
export SOM31_ENGINE_DIR="$PWD/ferramentas/nativo/build"
export SOM31_INIT="$PWD/kcm/build/bin/som31-init"
bash kcm/build.sh test
/usr/bin/python3 -B tests/test_audio.py
/usr/bin/python3 -B tests/test_tones.py
