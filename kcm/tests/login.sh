#!/bin/bash
set -euo pipefail
cd -- "$(dirname "$0")/.."
temp_home=$(mktemp -d /tmp/som31-login.XXXXXXXX)
trap 'rm -rf -- "$temp_home"' EXIT
export HOME="$temp_home"
cfg="$HOME/.var/app/com.github.th_ch.youtube_music/config/YouTube Music/config.json"
launcher="$HOME/.local/lib/som31/iniciar-youtube"
mkdir -p "$(dirname "$cfg")" "$(dirname "$launcher")"
printf '%s\n' '#!/bin/bash' 'printf "%s" "$1" > "$HOME/args"' >"$launcher"
chmod 700 "$launcher"
echo '{"plugins":{"api-server":{"test":[1,2,"abc"]},"precise-volume":{"enabled":false,"savedVolume":86,"step":2}},"another":"valor"}' > "$cfg"
chmod 600 "$cfg"
build/bin/som31-yt-login 'https://music.youtube.com/'
jq -e '.plugins["precise-volume"]=={"enabled":true,"savedVolume":30,"step":2} and .plugins["api-server"].test==[1,2,"abc"] and .another=="valor"' "$cfg"
test "$(stat -c %a "$cfg")" = 600
test "$(cat "$HOME/args")" = 'https://music.youtube.com/'
echo 'Início com volume 30 e encaminhamento ao lançador Wheels OK'
