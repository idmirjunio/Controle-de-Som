#!/bin/bash
# Run as a normal user. Only the shared KDE plugin needs elevated permissions.
set -euo pipefail
cd -- "$(dirname -- "$0")"
case ${1:-build} in
    build|test|install) ;;
    *) echo 'Uso: bash build.sh [build|test|install]' >&2; exit 2 ;;
esac
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo \
    -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DCMAKE_INSTALL_PREFIX=/usr
cmake --build build --parallel "${CMAKE_BUILD_PARALLEL_LEVEL:-3}" --target all preview test-eq
DESTDIR="$PWD/build/stage" cmake --install build --strip
case ${1:-build} in
    test)
        build/bin/test-eq
        python3 -B tests/eq_abi.py build/bin/som31-init
        bash tests/midi_test.sh
        bash tests/login.sh
        bash tests/bench.sh full
        ;;
    install)
        [[ $EUID -ne 0 ]] || { echo 'Execute na sessão do usuário.' >&2; exit 1; }
        app="$HOME/.local/lib/som31"
        if [[ ! -x "$app/som31-perfis" || ! -x "$app/nativo/som31-init" || ! -x "$app/nativo/som31-ctrl" ]]; then
            echo 'Esta atualização requer o motor e o controlador nativo do Som31.' >&2; exit 1;
        fi
        plugin="$(qtpaths6 --plugin-dir)/plasma/kcms/systemsettings/kcm_som31.so"
        [[ -s "$PWD/build/stage$plugin" ]]
        if ! cmp -s "$PWD/build/stage$plugin" "$plugin"; then
            pkexec /usr/bin/install -m 0644 "$PWD/build/stage$plugin" "$plugin"
        fi
        bash packaging/install.sh
        bash packaging/login.sh
        ;;
esac
