#!/usr/bin/env bash
# Give the compositor its own home, runtime directory and D-Bus session.
set -euo pipefail
archive=$(realpath "${1:?Pass a .kwinscript package}")
previous=$(realpath "${3:-$archive}")
home=$(mktemp -d)
image=${2:-ubuntu:26.04}
trap 'rm -rf -- "$home"' EXIT
mkdir -m 700 "$home/runtime"
env -i LANG=C.UTF-8 PATH="$PATH" HOME="$home" XDG_RUNTIME_DIR="$home/runtime" \
    XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE LIBGL_ALWAYS_SOFTWARE=1 \
    dbus-run-session -- bash -eu -o pipefail -s -- "$archive" "$image" "$previous" <<'SESSION'
kwin_wayland --version
kwriteconfig6 --file kwinrc --group Desktops --key Rows 1
kpackagetool6 --type KWin/Script --install "$3"
kpackagetool6 --type KWin/Script --upgrade "$1"
kwriteconfig6 --file kwinrc --group Plugins --key dynamicdesktopsEnabled true
kwin_wayland --virtual --output-count 2 --no-lockscreen --no-kactivities >"$HOME/kwin.log" 2>&1 &
pid=$!
cleanup() {
    kill "$pid" 2>/dev/null || true
    wait "$pid" || true
    tail -n 75 "$HOME/kwin.log"
}
trap cleanup EXIT

property() {
    gdbus call --session --dest org.kde.KWin --object-path /VirtualDesktopManager \
        --method org.freedesktop.DBus.Properties.Get org.kde.KWin.VirtualDesktopManager "$1"
}
invoke() {
    gdbus call --session --dest org.kde.kglobalaccel --object-path /component/kwin \
        --method org.kde.kglobalaccel.Component.invokeShortcut "$1"
}
expect_count() {
    local actual
    for i in {1..40}; do
        actual=$(property count)
        if [[ "$actual" == "(<uint32 $1>,)" ]]; then return; fi
        sleep 0.1
    done
    echo "Expected $1 desktops, got $actual" >&2
    return 1
}

gdbus wait --session --timeout 20 org.kde.KWin
gdbus wait --session --timeout 15 org.kde.kglobalaccel
for i in {1..60}; do
    if grep -qs DynamicDesktopsCreate "$HOME/.config/kglobalshortcutsrc"; then break; fi
    sleep 0.1
done
expect_count 1
first=$(property current)
invoke DynamicDesktopsCreate
expect_count 2
second=$(property current)
[[ "$first" != "$second" ]]
invoke DynamicDesktopsNext
[[ "$(property current)" == "$second" ]]
invoke DynamicDesktopsPrevious
[[ "$(property current)" == "$first" ]]
kwriteconfig6 --file kwinrc --group Script-dynamicdesktops --key WrapAround true
gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
sleep 0.5
invoke DynamicDesktopsPrevious
[[ "$(property current)" == "$second" ]]
invoke DynamicDesktopsNext
[[ "$(property current)" == "$first" ]]
invoke DynamicDesktopsNext
[[ "$(property current)" == "$second" ]]
invoke DynamicDesktopsCreate
expect_count 3
[[ "$(property current)" != "$second" ]]
invoke DynamicDesktopsRemove
expect_count 2
[[ "$(property current)" == "$second" ]]
invoke DynamicDesktopsRemove
expect_count 1
invoke DynamicDesktopsRemove
expect_count 1
[[ "$(property current)" == "$first" ]]
export DYNAMIC_DESKTOPS_TEST_HOME="$HOME" QT_QPA_PLATFORM=offscreen
if [[ "$2" == "ubuntu:26.04" ]]; then
    QT_QPA_PLATFORM=wayland WAYLAND_DISPLAY=wayland-0 python3 tests/displays.py
    expect_count 1
    [[ "$(property current)" == "$first" ]]
fi
python3 "$HOME/.local/share/kwin/scripts/dynamicdesktops/contents/settings/launcher.py" install
python3 tests/editor_smoke.py
python3 tools/launcher.py remove

configure() {
    kwriteconfig6 --file kwinrc --group Script-dynamicdesktops --key "$1" "$2"
    gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
    sleep 0.4
}
configure CleanupDelay 1
configure MinimumDesktops 2
configure DynamicMode true
expect_count 2
[[ "$(property current)" == "$first" ]]
invoke DynamicDesktopsNext
configure MinimumDesktops 1
sleep 1.5
expect_count 2
invoke DynamicDesktopsPrevious
expect_count 1
[[ "$(property current)" == "$first" ]]

# Exercise windowAdded/windowRemoved on a native Wayland client.
QT_QPA_PLATFORM=wayland WAYLAND_DISPLAY=wayland-0 python3 -c '
from PyQt6.QtWidgets import QApplication, QWidget
from PyQt6.QtCore import QTimer
app = QApplication([])
window = QWidget()
window.show()
QTimer.singleShot(15000, app.quit)
app.exec()' &
client=$!
expect_count 2
[[ "$(property current)" == "$first" ]]
kill "$client"
wait "$client" || true
expect_count 1
configure DynamicMode false
invoke DynamicDesktopsCreate
invoke DynamicDesktopsPrevious
sleep 1.5
expect_count 2
echo "Live dynamic mode, protected focus, Wayland client and cleanup passed"

# Allow KGlobalAccel's deferred settings write to finish before logout.
if [[ "$2" != "ubuntu:26.04" ]]; then
    kwriteconfig6 --file kwinrc --group Plugins --key dynamicdesktopsEnabled false
    gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
    kpackagetool6 --type KWin/Script --upgrade "$3"
    kpackagetool6 --type KWin/Script --remove dynamicdesktops
    exit 0
fi
python3 tests/editor_smoke.py prepare-restart
sleep 1
SESSION

[[ "$image" == "ubuntu:26.04" ]] || exit 0

# A second login uses the same disposable home. X11 supports software OpenGL
# under Xvfb without a physical DRM render node, so the real Overview can load.
env -i LANG=C.UTF-8 PATH="$PATH" HOME="$home" XDG_RUNTIME_DIR="$home/runtime" \
    XDG_SESSION_TYPE=x11 XDG_CURRENT_DESKTOP=KDE LIBGL_ALWAYS_SOFTWARE=1 \
    DYNAMIC_DESKTOPS_TEST_HOME="$home" KWIN_COMPOSE=O2 \
    xvfb-run -a dbus-run-session -- bash -eu -o pipefail -s <<'SESSION'
kwin_x11 --version
accelerator=$(dpkg-query -L kglobalacceld | grep -E '^/usr/lib.*/kglobalacceld$')
"$accelerator" &
gdbus wait --session --timeout 15 org.kde.kglobalaccel
kwin_x11 >"$HOME/kwin-x11.log" 2>&1 &
pid=$!
cleanup() {
    kill "$pid" 2>/dev/null || true
    wait "$pid" || true
    tail -n 60 "$HOME/kwin-x11.log"
}
trap cleanup EXIT
gdbus wait --session --timeout 20 org.kde.KWin
gdbus wait --session --timeout 15 org.kde.kglobalaccel
sleep 2
gdbus call --session --dest org.kde.KWin --object-path /Effects --method org.kde.kwin.Effects.isEffectLoaded overview
python3 tests/editor_smoke.py verify-restart
python3 tests/grid_drag.py

kwriteconfig6 --file kwinrc --group Plugins --key dynamicdesktopsEnabled false
gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
kpackagetool6 --type KWin/Script --remove dynamicdesktops
echo "KWin install, update, shortcuts, focus and uninstall passed"
SESSION
