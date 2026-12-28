#!/bin/bash
# Validate the same shared component installed by pkexec, before touching /usr.
set -euo pipefail
cd "$(dirname "$0")/.."
stage=$(mktemp -d /tmp/som31-category.XXXXXXXX)
trap 'rm -rf -- "$stage"' EXIT
DESTDIR="$stage" cmake --install build --component Som31Kcm --strip
category="$stage/usr/share/systemsettings/categories/settings-som20.desktop"
plugin="$stage$(qtpaths6 --plugin-dir)/plasma/kcms/systemsettings/kcm_som31.so"
[[ -s "$plugin" && -s "$category" && ! -d "$stage/usr/bin" ]]
grep -Fxq 'Name=Som 2.0' "$category"
grep -Fxq 'X-KDE-System-Settings-Parent-Category=input-devices' "$category"
id=$(sed -n 's/^X-KDE-System-Settings-Category=//p' "$category")
[[ "$id" == som20 ]]
qtplugininfo6 --full-json "$plugin" |
    jq -e --arg id "$id" '.MetaData["X-KDE-System-Settings-Parent-Category"] == $id' >/dev/null
echo 'Entrada e saída → Som 2.0 → Controle de Som 3.1 OK'
