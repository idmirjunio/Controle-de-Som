#!/bin/bash
# Exercise the actual installer and rollback against an offline systemd tree.
set -euo pipefail
cd "$(dirname "$0")/.."
temp_home=$(mktemp -d /tmp/som31-service.XXXXXXXX)
trap 'rm -rf -- "$temp_home"' EXIT
export HOME="$temp_home" XDG_RUNTIME_DIR="$temp_home/run" DBUS_SESSION_BUS_ADDRESS="unix:path=$temp_home/bus"
unit=som31-controle.service
units="$HOME/etc/systemd/user"
plugin="$HOME/plugins/plasma/kcms/systemsettings/kcm_som31.so"
stage="$HOME/build/stage"
mkdir -p "$units" "$XDG_RUNTIME_DIR" "$HOME/.local/share/applications" "$HOME/etc/som31/mixer" \
    "$stage/usr/bin" "$(dirname "$plugin")" "$(dirname "$stage$plugin")"
ln -s etc "$HOME/.config"
cp -r packaging "$HOME/"
install -m 0644 packaging/"$unit" "$units/"
cp packaging/som31.desktop "$HOME/.local/share/applications/"
touch "$units/graphical-session.target" "$plugin" "$stage$plugin" "$HOME/etc/som31/perfis.json"
echo '{"active_profile":"teste"}' > "$HOME/etc/som31/mixer/config.json"
touch "$stage"/usr/bin/{som31-init,som31-filtro,som31.so,som31st.so,som31multi.so}
cat > "$stage/usr/bin/som31-ctrl" <<'EOF'
#!/bin/bash
test -f "$HOME/started" || exit 1
echo '{"nativo":true,"audio":true,"saida":"fone","bandeja":false}'
EOF
chmod +x "$stage"/usr/bin/som31-{init,ctrl}

qtpaths6(){ echo "$HOME/plugins"; }
pactl(){ echo fone; }
kbuildsycoca6(){ :; }
systemctl(){
    [[ "$1" == --user ]] || return 1
    shift
    case "$1" in
        is-enabled|disable) command systemctl --global --root="$HOME" --quiet "$@" ;;
        enable)
            [[ "$2" == --now ]] || return 1
            command systemctl --global --root="$HOME" --quiet enable "$3"
            touch "$HOME/started" ;;
        start) touch "$HOME/started" ;;
        stop) rm -f "$HOME/started" ;;
        daemon-reload) : ;;
        *) return 1 ;;
    esac
}
export -f systemctl qtpaths6 pactl kbuildsycoca6
cd "$HOME"
bash packaging/install.sh --audio-only >/dev/null
test -L "$units/graphical-session.target.wants/$unit"
systemctl --user is-enabled "$unit"
bash "$HOME"/.local/state/som31/backups/kcm-*/rollback.sh >/dev/null
test ! -L "$units/graphical-session.target.wants/$unit"
echo 'Início do controlador no login e reversão do estado anterior OK'
