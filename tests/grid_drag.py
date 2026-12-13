"""Drag a real X11 client between two desktops in an isolated KDE Grid."""
import os
import subprocess
import time

if not os.environ.get("DYNAMIC_DESKTOPS_TEST_HOME") == os.environ["HOME"]:
    raise SystemExit("Run via tests/kwin.sh in a temporary profile")

import dbus
from PyQt6.QtWidgets import QApplication, QWidget


def mouse(*args):
    return subprocess.check_output(["xdotool", *map(str, args)], text=True).strip()


def settle(seconds):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        app.processEvents()
        time.sleep(0.015)


def locate():
    # Find the colored client in the real grid regardless of theme and margins.
    screen = app.primaryScreen().grabWindow(0).toImage()
    points = []
    for x in range(0, screen.width(), 6):
        for y in range(0, screen.height(), 6):
            c = screen.pixelColor(x, y)
            if c.red() > 150 and c.green() < 40 and c.blue() < 40:
                points.append((x, y))
    if len(points) < 100:
        raise RuntimeError(f"Client not visible in Desktop Grid ({len(points)} samples)")
    xs, ys = zip(*points)
    return (min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2


app = QApplication([])
window = QWidget()
window.setStyleSheet("background-color: #ff0000")
window.resize(640, 420)
window.show()
settle(1)
wid = int(window.winId())
assert int(mouse("get_num_desktops")) == 2
source = int(mouse("get_desktop_for_window", wid))
bus = dbus.SessionBus()
kwin = bus.get_object("org.kde.kglobalaccel", "/component/kwin")
kwin.invokeShortcut("Grid View", dbus_interface="org.kde.kglobalaccel.Component")
settle(1.4)
x, y = locate()
target = app.primaryScreen().size().width() * (3 if source == 0 else 1) // 4
print(f"Desktop Grid drag from {source} at ({x}, {y}) to x={target}", flush=True)
mouse("mousemove", x, y)
settle(0.2)
mouse("mousedown", 1)
try:
    for i in range(1, 31):
        mouse("mousemove", x + (target - x) * i // 30, y)
        settle(0.035)
finally:
    mouse("mouseup", 1)
settle(1)
actual = int(mouse("get_desktop_for_window", wid))
assert actual == 1 - source, f"Window remained on desktop {actual}"
print("KDE Desktop Grid drag-and-drop passed")
