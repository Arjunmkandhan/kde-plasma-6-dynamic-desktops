"""Read-only desktop diagnostics. Do not enumerate application windows or report serials."""
import json
import os
import subprocess
from pathlib import Path


def run(*args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=5, check=True)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def report():
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    metadata = data / "kwin/scripts/dynamicdesktops/metadata.json"
    try:
        package = json.loads(metadata.read_text())["KPlugin"]["Version"]
    except (OSError, ValueError, KeyError, TypeError):
        package = "missing or invalid"
    print("Dynamic Desktops", package)
    print(run("plasmashell", "--version") or "Plasma version unavailable")
    session = os.environ.get("XDG_SESSION_TYPE", "unknown")
    print("Session", session)
    if session in ("x11", "wayland"):
        print(run("kwin_" + session, "--version") or "KWin version unavailable")
    print("Enabled", run("kreadconfig6", "--file", "kwinrc", "--group", "Plugins",
                         "--key", "dynamicdesktopsEnabled", "--default", "false") or "unknown")
    drivers = {p.resolve().name for p in Path("/sys/class/drm").glob("card[0-9]*/device/driver")
               if p.is_symlink()}
    print("Kernel graphics drivers", ", ".join(sorted(drivers)) or "unavailable")
    try:
        screens = json.loads(run("kscreen-doctor", "-j"))["outputs"]
        enabled = [o.get("scale", "?") for o in screens if o["enabled"]]
        print("Active outputs", len(enabled), "scales", enabled)
    except (ValueError, KeyError, TypeError, AttributeError):
        print("Output configuration unavailable")
    print("Runtime dependencies")
    for module in ("PyQt6.QtWidgets", "PyQt6.uic", "dbus"):
        try:
            __import__(module)
            result = "available"
        except (ImportError, OSError):
            result = "missing"
        print(f"  {module}  {result}")


if __name__ == "__main__":
    report()
