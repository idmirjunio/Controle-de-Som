#!/bin/bash
# Install the native session components. Run as the logged-in user.
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")/.."
stage="$PWD/build/stage/usr"
app="$HOME/.local/lib/som31"
unit="$HOME/.config/systemd/user"
desktop="$HOME/.local/share/applications/som31.desktop"
state="$HOME/.local/state/som31"
plugin="$(qtpaths6 --plugin-dir)/plasma/kcms/systemsettings/kcm_som31.so"
mkdir -p "$state/backups" "$app/nativo"
exec 7>"$state/instalar.lock"
flock -n 7
[[ -f "$unit/som31-controle.service" && -f "$desktop" ]]
[[ -x "$stage/bin/som31-ctrl" && -x "$stage/bin/som31-init" ]]
if ! cmp -s "$plugin" "$PWD/build/stage$plugin"; then
    echo 'Instale o plugin compilado antes de atualizar o controlador.' >&2; exit 1
fi
if [[ -f "$unit/som31.service" ]]; then
    grep -Fqx 'ExecStart=%h/.local/lib/som31/som31-perfis' "$unit/som31.service"
fi
grep -Fqx 'ExecStart=%h/.local/lib/som31/nativo/som31-ctrl --serve' "$unit/som31-controle.service"
backup=$(mktemp -d "$state/backups/kcm-XXXXXXXX")
echo "Backup: $backup"
cp -p "$unit/som31-controle.service" "$desktop" "$backup/"
if ! systemctl --user is-enabled --quiet som31-controle.service; then
    touch "$backup/controller-disabled"
fi
if [[ -f "$unit/som31.service" ]]; then
    cp -p "$unit/som31.service" "$backup/"
    systemctl --user is-enabled --quiet som31.service && touch "$backup/engine-enabled"
fi
cp -p packaging/rollback.sh "$backup/"
cp -a "$app/nativo" "$backup/"
wheels="$app/yt-wheels/files/lib/com.github.th_ch.youtube_music/resources/app.asar"
if [[ ${1:-} != --audio-only && -f "$wheels" ]]; then
    python3 packaging/pitch.py "$wheels" "$backup/wheels-new.asar"
fi
out=$(pactl get-default-sink)
old=$(jq -r '.active_profile' "$HOME/.config/som31/mixer/config.json")
lib="sdk/usr/lib/$(gcc -print-multiarch)/libQt6WebSockets.so.6"
for f in som31-init som31-ctrl som31-filtro som31.so som31st.so som31multi.so; do install -m 0700 "$stage/bin/$f" "$app/nativo/$f.new"; done
if [[ -e "$lib" ]];then install -m 0600 "$lib" "$app/nativo/libQt6WebSockets.so.6.new"; fi
failed(){
    trap - ERR INT TERM
    echo 'Falha na troca. Restaurando a versão anterior.' >&2
    bash "$backup/rollback.sh"
    exit 1
}
trap failed ERR INT TERM
if [[ -f "$backup/wheels-new.asar" ]]; then
    cp -p "$wheels" "$backup/wheels.asar"
    install -m 0600 "$backup/wheels-new.asar" "$wheels.new"
    mv -f "$wheels.new" "$wheels"
    rm -f "$backup/wheels-new.asar"
fi
systemctl --user stop som31-controle.service
tar --exclude='youtube-local.json' -C "$HOME/.config/som31" -czf "$backup/ajustes.tar.gz" perfis.json mixer
if [[ -f "$backup/som31.service" ]]; then
    systemctl --user disable --now som31.service
    mv "$unit/som31.service" "$backup/retired.service"
    if [[ -f "$app/som31-perfis" ]]; then mv "$app/som31-perfis" "$backup/"; fi
fi
for f in som31-init som31-ctrl som31-filtro som31.so som31st.so som31multi.so libQt6WebSockets.so.6; do
    if [[ -f "$app/nativo/$f.new" ]]; then mv -f "$app/nativo/$f.new" "$app/nativo/$f"; fi
done
install -m 0644 packaging/som31-controle.service "$unit/"
if [[ ${1:-} != --audio-only ]]; then install -m 0600 packaging/som31.desktop "$desktop"; fi
# O serviço mantém a detecção e o EQ mesmo quando os controles estão em pausa.
systemctl --user enable --now som31-controle.service
systemctl --user is-enabled --quiet som31-controle.service
check_controller(){
    local expected="$1"
    if [[ "$expected" == auto_null ]]; then expected=""; fi
    "$app/nativo/som31-ctrl" estado | jq -e --arg out "$expected" 'select(.nativo and .audio and .saida==$out and .bandeja==false)'
}
for attempt in {1..45}; do
    if check_controller "$(pactl get-default-sink)" >/dev/null 2>&1; then break; fi
    sleep .25
done
current=$(pactl get-default-sink)
check_controller "$current"
[[ "$out" == som31.caixas || "$out" == auto_null || "$current" == "$out" ]]
[[ "$current" != som31.caixas && "$current" != som31.eq ]]
[[ "$(jq -r '.active_profile' "$HOME/.config/som31/mixer/config.json")" == "$old" ]]
trap - ERR INT TERM
kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
echo "Instalação conferida. Saída $current. Backup em $backup"
