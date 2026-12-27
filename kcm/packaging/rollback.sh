#!/bin/bash
# Restore executable and unit versions. User profiles stay current.
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
app="$HOME/.local/lib/som31"
units="$HOME/.config/systemd/user"
[[ -f ./som31.service && -f ./som31-controle.service && -f ./som31.desktop ]] || exit 1
systemctl --user stop som31-controle.service
install -m 0644 ./som31.service ./som31-controle.service "$units"
install -m 0600 ./som31.desktop "$HOME/.local/share/applications/som31.desktop"
if [[ -d ./nativo ]]; then
    cp -a ./nativo/. "$app/nativo/"
fi
systemctl --user daemon-reload
systemctl --user start som31-controle.service
kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
echo 'Serviços e menu restaurados. O motor de áudio permaneceu ativo.'
