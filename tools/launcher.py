"""Add or remove only the user-level application menu entry."""

import argparse
import os
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("command", choices=("install", "remove"))
args = parser.parse_args()
data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
entry = data / "applications/io.github.Arjunmkandhan.DynamicDesktops.desktop"
script = data / "kwin/scripts/dynamicdesktops/contents/settings/editor.py"
if args.command == "remove":
    entry.unlink(missing_ok=True)
else:
    if not script.is_file():
        raise SystemExit("Install the current KWin package first.")
    path = str(script)
    if any(c in path for c in '\n\r%"$\x60\\'):
        raise SystemExit("Unsupported application path. Run editor.py directly instead.")
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(f"""[Desktop Entry]
Type=Application
Name=Dynamic Desktops
Comment=Configure workspace behavior and global shortcuts
Icon=preferences-desktop-virtual
Exec=/usr/bin/python3 -B "{path}"
Terminal=false
Categories=Qt;KDE;Settings;DesktopSettings;
""", encoding="utf-8")
print(entry)
