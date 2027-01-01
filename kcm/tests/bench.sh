#!/bin/bash
# Test the production plugin, runtime and PipeWire filters without touching the session.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ${1:-} != --inside ]]; then
    export ORIGINAL="$HOME/.config/som31" SOM31_TEST=1
    engine="${SOM31_ENGINE_DIR:-}"
    if [[ -z "$engine" ]]; then
        for dir in "$PWD/../ferramentas/nativo/build" "$HOME/.local/lib/som31/nativo"; do
            if [[ -x "$dir/som31-filtro" && -f "$dir/som31.so" && -f "$dir/som31st.so" && -f "$dir/som31multi.so" ]]; then
                engine="$dir"
                break
            fi
        done
    fi
    if [[ ${1:-} != quick && -z "$engine" ]]; then
        echo 'Indique a pasta do motor Som31 compilado em SOM31_ENGINE_DIR.' >&2
        exit 1
    fi
    export LADSPA_PATH="$engine" SOM31_ENGINE_DIR="$engine"
    temp_home=$(mktemp -d /tmp/som31-native.XXXXXXXX)
    export HOME="$temp_home"
    export SHOTS="$PWD/build/shots${PREVIEW_WIDTH:-}" XDG_RUNTIME_DIR="$HOME/run" XDG_CONFIG_HOME="$HOME/config" XDG_STATE_HOME="$HOME/state" XDG_DATA_HOME="$HOME/share" XDG_CACHE_HOME="$HOME/cache"
    mkdir -m 700 -p "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME" "$XDG_STATE_HOME/wireplumber" "$XDG_DATA_HOME" "$XDG_CACHE_HOME" "$SHOTS"
    unset PIPEWIRE_REMOTE DBUS_SESSION_BUS_ADDRESS WAYLAND_DISPLAY DISPLAY PIPEWIRE_CONFIG_DIR PIPEWIRE_CONFIG_NAME
    export PIPEWIRE_RUNTIME_DIR=$XDG_RUNTIME_DIR PULSE_SERVER=unix:$XDG_RUNTIME_DIR/pulse/native
    export SOM31_PANEL=$XDG_RUNTIME_DIR/som31/painel.bin SOM31_CONFIG=$HOME/config/som31 LC_ALL=C.UTF-8
    export QT_PLUGIN_PATH="$PWD/build/bin" QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software QT_QUICK_CONTROLS_STYLE=org.kde.desktop
    export XDG_DATA_DIRS="$PWD/build/stage/usr/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
    echo "$HOME"
    if dbus-run-session -- bash tests/bench.sh --inside "$@"; then
        # KWallet and the portals finish writing after the private bus exits.
        for delay in .25 .5 1; do
            sleep "$delay"
            if rm -rf -- "$temp_home" 2>/dev/null; then exit 0; fi
        done
        echo "Não foi possível limpar a pasta temporária $temp_home" >&2
        exit 1
    else
        echo "Registros da bancada em $temp_home" >&2
        exit 1
    fi
fi
shift
[[ "$HOME" == /tmp/som31-native.* && "$SOM31_CONFIG" == "$HOME/config/som31" && "$PULSE_SERVER" == "unix:$HOME/run/pulse/native" ]] || exit 2
mkdir -p "$SOM31_CONFIG/mixer/profiles"
if test -f "$ORIGINAL/mixer/config.json"; then
    cp "$ORIGINAL/perfis.json" "$SOM31_CONFIG/"
    cp "$ORIGINAL"/mixer/{config,controle}.json "$SOM31_CONFIG/mixer/"
    cp "$ORIGINAL"/mixer/profiles/profile-*.json "$SOM31_CONFIG/mixer/profiles/"
fi
build/bin/som31-init
cleanup(){
    for id in ${ctrl:-} ${pulse:-} ${wp:-} ${pw:-}; do kill "$id" 2>/dev/null || true; done
    wait || true
}
trap cleanup EXIT
build/bin/som31-ctrl --serve & ctrl=$!
wait_state(){
    for attempt in {1..60}; do
        if build/bin/som31-ctrl estado 2>/dev/null | jq -e "$1" >/dev/null; then return; fi
        sleep .1
    done
    build/bin/som31-ctrl estado >&2
    return 1
}
# No login o controlador pode chegar antes do servidor Pulse e da placa.
wait_state '.audio == false'
if [[ "${1:-}" != quick ]];then
    pipewire >"$HOME/pw.log" 2>&1 & pw=$!
    sleep .4
    wireplumber -p policy >"$HOME/wp.log" 2>&1 & wp=$!
    pipewire-pulse >"$HOME/pulse.log" 2>&1 & pulse=$!
    wait_state '.audio and .saida == "" and (.filtro | not)'
    pw-cli create-node adapter '{ factory.name=support.null-audio-sink node.name=fone node.description=Fone media.class=Audio/Sink audio.position=[ FL FR ] object.linger=true priority.session=800 }'
    wait_state '.saida == "fone" and .filtro'
    python3 -B tests/chrome.py
    pw-cli create-node adapter '{ factory.name=support.null-audio-sink node.name=virtual node.description=Virtual media.class=Audio/Sink audio.position=[ FL FR FC LFE ] object.linger=true }'
    sleep .8
    pactl set-default-sink virtual
    wait_state '.saida == "virtual" and .filtro'
fi
build/bin/som31-ctrl estado
kcmshell6 --list 2>/dev/null | grep kcm_som31
if [[ "${1:-}" != audio ]];then
    timeout 14 build/bin/preview
    # Use the real KDE host on the sandbox's own D-Bus, never the user's window.
    if [[ "${1:-}" = full ]]; then
        timeout 12 systemsettings kcm_som31 --args eq >"$HOME/settings.log" 2>&1 &
        host=$!
        for x in {1..42}; do sleep .2; if build/bin/som31-ctrl estado | grep -q '"visivel":true'; then break; fi; done
        build/bin/som31-ctrl estado > "$HOME/host.json"
        kill "$host" 2>/dev/null || true
        wait "$host" || true
        cat "$HOME/settings.log" | grep -Ei 'som31|error|warning' || true
        python3 -c 'import json,sys;s=json.load(open(sys.argv[1]));assert s["aba"]==1 and s["visivel"],s; print("System Settings embedded KCM OK")' "$HOME/host.json"
    fi
fi
if [[ "${1:-}" != quick ]];then
    if [[ "${1:-}" == full ]]; then export SOM31_PREVIEW_AUX=1; fi
    python3 -B tests/session.py
fi
build/bin/som31-ctrl sair
wait "$ctrl"
ctrl=""
