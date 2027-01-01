#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
sdk="${SOM31_INCLUDE:-/usr/include}"
if [[ -z ${SOM31_INCLUDE:-} && -d ../../.sdk ]]; then sdk=../../.sdk; fi
ladspa="$sdk"
mkdir -p build
gcc -std=gnu11 -O2 -g3 -Wall -Wextra -fstack-protector-strong -D_FORTIFY_SOURCE=2 \
    -isystem "$sdk/pipewire-0.3" -isystem "$sdk/spa-0.2" filtro.c -o build/som31-filtro -l:libpipewire-0.3.so.0
gcc -std=gnu11 -O2 -g3 -Wall -Wextra -fPIC -shared -I"$ladspa" som31.c -o build/som31.so -lm
gcc -std=gnu11 -O2 -g3 -Wall -Wextra -fPIC -shared -I"$ladspa" estereo.c -o build/som31st.so -lm
gcc -std=gnu11 -O2 -g3 -Wall -Wextra -fPIC -shared -I"$ladspa" multi.c -o build/som31multi.so -lm
file build/som31-filtro build/som31.so build/som31st.so build/som31multi.so
