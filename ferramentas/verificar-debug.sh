#!/bin/bash
# Test the real host against the local plugin with a private bus and runtime.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
bash ferramentas/depurar.sh
home=$(mktemp -d /tmp/som31-gdb.XXXXXXXX)
cleanup() {
    # Private D-Bus helpers can still be writing as the bus exits.
    for delay in .25 .5 1; do
        sleep "$delay"
        if rm -rf -- "$home" 2>/dev/null; then return; fi
    done
    echo "Restou uma pasta de teste em $home" >&2
}
trap cleanup EXIT
export HOME="$home" XDG_RUNTIME_DIR="$home/run" XDG_CONFIG_HOME="$home/config"
export XDG_DATA_HOME="$home/share" XDG_CACHE_HOME="$home/cache" XDG_STATE_HOME="$home/state"
mkdir -m 700 -p "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME"
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software SOM31_TEST=1 DEBUGINFOD_URLS=
export QT_PLUGIN_PATH="$PWD/kcm/build-debug/bin"
unset DISPLAY WAYLAND_DISPLAY
log="$home/gdb.log"
timeout 40 ferramentas/kcm-gdb -nx -batch \
    -ex 'set confirm off' -ex 'set breakpoint pending on' -ex 'set print thread-events off' \
    -ex 'break SomModule::open' -ex run -ex 'frame' -ex 'info sharedlibrary kcm_som31' \
    -ex 'kill' --args /usr/bin/systemsettings kcm_som31 --args mixer >"$log" 2>&1 || {
    tail -35 "$log"
    exit 1
}
grep -E 'SomModule::open|kcm_som31.so|kcm.cpp:' "$log"
grep -Eq 'Breakpoint [[:digit:]]+, SomModule::open .*kcm.cpp:' "$log"
grep -Fq "$QT_PLUGIN_PATH/plasma/kcms/systemsettings/kcm_som31.so" "$log"
echo 'GDB parou no código do KCM local nas Configurações do Sistema.'
