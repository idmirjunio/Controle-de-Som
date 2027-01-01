#!/bin/bash
# Run as a normal user. Only the shared KDE plugin and category need elevated permissions.
set -euo pipefail
cd -- "$(dirname -- "$0")"
case ${1:-build} in
    build|test|install) ;;
    *) echo 'Uso: bash build.sh [build|test|install]' >&2; exit 2 ;;
esac
if [[ -z ${SOM31_ENGINE_DIR:-} ]]; then
    bash ../ferramentas/nativo/compilar.sh
    export SOM31_ENGINE_DIR="$PWD/../ferramentas/nativo/build"
fi
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo \
    -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DCMAKE_INSTALL_PREFIX=/usr
cmake --build build --parallel "${CMAKE_BUILD_PARALLEL_LEVEL:-3}" --target all preview test-eq
DESTDIR="$PWD/build/stage" cmake --install build --strip
install -m 0755 "$SOM31_ENGINE_DIR/som31-filtro" build/stage/usr/bin/
install -m 0644 "$SOM31_ENGINE_DIR"/{som31,som31st,som31multi}.so build/stage/usr/bin/
case ${1:-build} in
    test)
        bash tests/category.sh
        build/bin/test-eq
        python3 -B tests/eq_abi.py build/bin/som31-init
        bash tests/midi_test.sh
        bash tests/login.sh
        bash tests/service.sh
        bash tests/bench.sh full
        ;;
    install)
        [[ $EUID -ne 0 ]] || { echo 'Execute na sessão do usuário.' >&2; exit 1; }
        app="$HOME/.local/lib/som31"
        if [[ ! -x "$app/nativo/som31-init" || ! -x "$app/nativo/som31-ctrl" ]]; then
            echo 'Esta atualização requer o controlador nativo do Som31.' >&2; exit 1;
        fi
        plugin="$(qtpaths6 --plugin-dir)/plasma/kcms/systemsettings/kcm_som31.so"
        category=/usr/share/systemsettings/categories/settings-som20.desktop
        [[ -s "$PWD/build/stage$plugin" && -s "$PWD/build/stage$category" ]]
        if ! cmp -s "$PWD/build/stage$plugin" "$plugin" || ! cmp -s "$PWD/build/stage$category" "$category"; then
            pkexec /usr/bin/cmake --install "$PWD/build" --component Som31Kcm --strip
            cmp "$PWD/build/stage$category" "$category"
        fi
        bash packaging/install.sh
        bash packaging/login.sh
        ;;
esac
