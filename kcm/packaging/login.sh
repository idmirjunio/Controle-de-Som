#!/bin/bash
# Upgrade only Som31's existing YouTube Music autostart. Don't create a new login entry.
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")/.."
entry="$HOME/.config/autostart/com.github.th_ch.youtube_music.desktop"
app="$HOME/.local/lib/som31"
bin="$app/nativo/som31-yt-login"
test -f "$entry" || exit 0
test -x "$app/iniciar-youtube"
if ! grep -Fq "Exec=$HOME/.local/bin/youtube-music-login run " "$entry" && ! grep -Fq "Exec=$bin " "$entry"; then
    echo "Entrada de login personalizada mantida."
    exit 0
fi
backup=$(mktemp -d "$HOME/.local/state/som31/backups/login-XXXXXXXX")
cp -p "$entry" "$backup/"
if [[ -f "$bin" ]]; then cp -p "$bin" "$backup/"; fi
install -m 0700 build/stage/usr/bin/som31-yt-login "$bin.new"
mv -f "$bin.new" "$bin"
sed "s|^Exec=.*|Exec=$bin %U|" "$entry" > "$backup/login.desktop"
desktop-file-validate "$backup/login.desktop"
install -m 0600 "$backup/login.desktop" "$entry"
echo "Início automático com Wheels configurado. Backup em $backup"
