#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
out="$PWD/kcm/build-debug"
cmake -S kcm -B "$out" -G Ninja -DCMAKE_BUILD_TYPE=Debug \
    -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DCMAKE_INSTALL_PREFIX=/usr
cmake --build "$out" --parallel "${CMAKE_BUILD_PARALLEL_LEVEL:-3}" --target kcm_som31 som31_qml_debug
plugin="$out/bin/plasma/kcms/systemsettings/kcm_som31.so"
test -s "$plugin"
printf 'KCM local pronto em %s\n' "$plugin"
