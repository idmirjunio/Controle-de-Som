#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
/usr/lib/qt6/libexec/moc midi.h -o "$build/moc_midi.cpp"
g++ -std=c++20 -Wall -Wextra -fPIC tests/midi_test.cpp "$build/moc_midi.cpp" -o "$build/test_midi" $(pkg-config --cflags --libs Qt6Core Qt6DBus alsa) -lutil
"$build/test_midi"
/usr/lib/qt6/bin/qmllint ui/Midi*.qml
