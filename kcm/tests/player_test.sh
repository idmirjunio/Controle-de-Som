#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
moc=/usr/lib/qt6/libexec/moc
"$moc" player.h -o "$build/moc_player.cpp"
"$moc" tests/player_test.cpp -o "$build/player_test.moc"
arch=$(gcc -print-multiarch)
sdk="$PWD/sdk/usr"
inc="$sdk/include/$arch/qt6"
if [[ ! -f "$inc/QtWebSockets/QWebSocketServer" ]]; then
    inc="$(qtpaths6 --query QT_INSTALL_HEADERS)"
fi
lib="$sdk/lib/$arch"
g++ -std=c++20 -Wall -Wextra -fPIC tests/player_test.cpp "$build/moc_player.cpp" \
  -I"$build" -I"$inc" -I"$inc/QtWebSockets" -L"$lib" -Wl,-rpath,"$lib" \
  -o "$build/test_player" $(pkg-config --cflags --libs Qt6Core Qt6DBus Qt6Network) -lQt6WebSockets
mkdir -m 700 "$build/run"
export XDG_RUNTIME_DIR="$build/run" HOME="$build" SOM31_PLAYER_FAKE_SESSION=1
dbus-run-session -- "$build/test_player"
/usr/lib/qt6/bin/qmllint ui/Player*.qml ui/Wheels.qml ui/Youtube.qml
