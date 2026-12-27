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
[[ -x "$app/som31-perfis" && -f "$unit/som31.service" && -f "$unit/som31-controle.service" && -f "$desktop" ]]
[[ -x "$stage/bin/som31-ctrl" && -x "$stage/bin/som31-init" ]]
if ! cmp -s "$plugin" "$PWD/build/stage$plugin"; then
    echo 'Instale o plugin compilado antes de atualizar o controlador.' >&2; exit 1
fi
grep -Fqx 'ExecStartPre=%h/.local/lib/som31/nativo/som31-init' "$unit/som31.service"
grep -Fqx 'ExecStart=%h/.local/lib/som31/nativo/som31-ctrl --serve' "$unit/som31-controle.service"
backup=$(mktemp -d "$state/backups/kcm-XXXXXXXX")
echo "Backup: $backup"
cp -p "$unit/som31.service" "$unit/som31-controle.service" "$desktop" "$backup/"
cp -p packaging/rollback.sh "$backup/"
cp -a "$app/nativo" "$backup/"
out=$(pactl get-default-sink)
engine=$(systemctl --user show -p MainPID --value som31.service)
[[ "$engine" != 0 ]]
old=$(jq -r '.active_profile' "$HOME/.config/som31/mixer/config.json")
oldRoute=$(od -An -tu1 -j4095 -N1 "$XDG_RUNTIME_DIR/som31/painel.bin" | xargs)
lib="sdk/usr/lib/$(gcc -print-multiarch)/libQt6WebSockets.so.6"
for f in som31-init som31-ctrl; do install -m 0700 "$stage/bin/$f" "$app/nativo/$f.new"; done
if [[ -e "$lib" ]];then install -m 0600 "$lib" "$app/nativo/libQt6WebSockets.so.6.new"; fi
failed(){
    trap - ERR INT TERM
    echo 'Falha na troca. Restaurando a versão anterior.' >&2
    bash "$backup/rollback.sh"
    exit 1
}
trap failed ERR INT TERM
systemctl --user stop som31-controle.service
tar --exclude='youtube-local.json' -C "$HOME/.config/som31" -czf "$backup/ajustes.tar.gz" perfis.json mixer
for f in som31-init som31-ctrl libQt6WebSockets.so.6; do
    if [[ -f "$app/nativo/$f.new" ]]; then mv -f "$app/nativo/$f.new" "$app/nativo/$f"; fi
done
# The engine's native unit is already installed. Keep local overrides and its PID.
install -m 0644 packaging/som31-controle.service "$unit/"
install -m 0600 packaging/som31.desktop "$desktop"
systemctl --user daemon-reload
systemctl --user enable --now som31-controle.service
for attempt in {1..45}; do
    if "$app/nativo/som31-ctrl" estado 2>/dev/null | jq -e '.nativo and .audio and .filtro' >/dev/null; then break; fi
    sleep .25
done
sleep 1.5
"$app/nativo/som31-ctrl" estado | jq -e --argjson r "$oldRoute" 'select(.nativo and .audio and .filtro and (.perfil==$r) and (.bandeja==false))'
[[ "$(systemctl --user show -p MainPID --value som31.service)" == "$engine" ]]
[[ "$(pactl get-default-sink)" == "$out" ]]
[[ "$(jq -r '.active_profile' "$HOME/.config/som31/mixer/config.json")" == "$old" ]]
trap - ERR INT TERM
kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
echo "Instalação conferida. Motor $engine, saída $out, perfil $oldRoute. Backup em $backup"
