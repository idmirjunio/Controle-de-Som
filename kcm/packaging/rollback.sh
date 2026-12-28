#!/bin/bash
# Restore executable and unit versions. User profiles stay current.
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
app="$HOME/.local/lib/som31"
units="$HOME/.config/systemd/user"
[[ -f ./som31-controle.service && -f ./som31.desktop ]] || exit 1
systemctl --user stop som31-controle.service
if [[ -f ./wheels.asar ]]; then
    wheels="$app/yt-wheels/files/lib/com.github.th_ch.youtube_music/resources/app.asar"
    install -m 0600 ./wheels.asar "$wheels.new"
    mv -f "$wheels.new" "$wheels"
fi
if [[ -f ./som31.service ]]; then
    if [[ -f ./som31-perfis ]]; then install -m 0700 ./som31-perfis "$app/"; fi
    install -m 0644 ./som31.service "$units/"
fi
install -m 0644 ./som31-controle.service "$units/"
install -m 0600 ./som31.desktop "$HOME/.local/share/applications/som31.desktop"
if [[ -d ./nativo ]]; then
    cp -a ./nativo/. "$app/nativo/"
fi
systemctl --user daemon-reload
if [[ -f ./controller-disabled ]]; then systemctl --user disable som31-controle.service; fi
if [[ -f ./engine-enabled ]]; then systemctl --user enable som31.service; fi
systemctl --user start som31-controle.service
kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
echo 'Serviços e menu restaurados.'
