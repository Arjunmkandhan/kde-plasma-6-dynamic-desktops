"""KWin settings and KGlobalAccel D-Bus adapter for the optional Qt editor."""

import subprocess
from pathlib import Path
from xml.etree import ElementTree

import dbus

ROOT = Path(__file__).resolve().parents[1]
GROUP = "Script-dynamicdesktops"
ACTIONS = {
    "DynamicDesktopsCreate": ("Create and enter", "Meta+Ctrl+Ins"),
    "DynamicDesktopsRemove": ("Remove current", "Meta+Ctrl+Shift+Del"),
    "DynamicDesktopsPrevious": ("Previous desktop", "Meta+Ctrl+Alt+Left"),
    "DynamicDesktopsNext": ("Next desktop", "Meta+Ctrl+Alt+Right"),
    "Overview": ("Overview", "Meta+W"),
    "Grid View": ("Desktop Grid", "Meta+G"),
}
EFFECT_ACTIONS = {"Overview", "Grid View"}


def defaults():
    schema = ElementTree.parse(ROOT / "config/main.xml")
    return {entry.get("name"): entry.findtext("{*}default")
            for entry in schema.findall(".//{*}entry")}


def config(tool, name, value):
    args = ["--default", value] if tool == "kreadconfig6" else [value]
    return subprocess.run([tool, "--file", "kwinrc", "--group", GROUP, "--key", name, *args],
                          check=True, capture_output=True, text=True, timeout=3).stdout.strip()


def wire(sequence):
    # KDE represents one QKeySequence as a struct with four signed Qt key codes.
    keys = list(sequence) + [0] * (4 - len(sequence))
    return dbus.Struct((dbus.Array(keys, signature="i"),), signature="ai")


class DesktopSettings:
    def __init__(self):
        bus = dbus.SessionBus()
        self.kwin = dbus.Interface(bus.get_object("org.kde.KWin", "/KWin"), "org.kde.KWin")
        scripting = dbus.Interface(bus.get_object("org.kde.KWin", "/Scripting"),
                                   "org.kde.kwin.Scripting")
        if not scripting.isScriptLoaded("dynamicdesktops"):
            raise RuntimeError("Enable Dynamic Desktops in KWin Scripts and reopen settings.")
        self.accel = dbus.Interface(bus.get_object("org.kde.kglobalaccel", "/kglobalaccel"),
                                    "org.kde.KGlobalAccel")
        actions = self.accel.allActionsForComponent(["kwin", "", "", ""])
        self.ids = {str(row[1]): list(row) for row in actions if row[1] in ACTIONS}
        try:
            effects = dbus.Interface(bus.get_object("org.kde.KWin", "/Effects", introspect=False),
                                     "org.kde.kwin.Effects")
            available = effects.isEffectLoaded("overview")
        except dbus.DBusException:
            available = False
        if not available:
            for name in EFFECT_ACTIONS:
                self.ids.pop(name, None)

    def read(self, name):
        values = self.accel.shortcutKeys(self.ids[name])
        return [tuple(int(k) for k in item[0] if k) for item in values if any(item[0])]

    def write(self, name, sequences):
        values = dbus.Array([wire(s) for s in sequences], signature="(ai)")
        self.accel.setForeignShortcutKeys(self.ids[name], values)
        if self.read(name) != sequences:
            raise RuntimeError(f"KDE rejected the change to {ACTIONS[name][0]}.")

    def snapshot(self):
        return ({name: self.read(name) for name in self.ids},
                {name: config("kreadconfig6", name, value) for name, value in defaults().items()})

    def apply(self, original, edits, preferences):
        if original != self.snapshot():
            raise RuntimeError("Settings changed elsewhere. Reopen this window before editing.")
        old_keys, old_config = original
        changes = {}
        claimed = set()
        for name, primary in edits.items():
            previous = old_keys[name]
            if primary == next(iter(previous), ()):
                continue
            if primary:
                if primary in claimed or not self.accel.globalShortcutAvailable(wire(primary), ""):
                    raise ValueError(f"{ACTIONS[name][0]} conflicts with another global shortcut. "
                                     "Choose a free combination or clear the other binding first.")
                claimed.add(primary)
            # Preserve any additional bindings configured in System Settings.
            changes[name] = ([primary] if primary else []) + previous[1:]

        written = []
        configured = []
        try:
            for name, sequences in changes.items():
                written.append(name)
                self.write(name, sequences)
            for name, value in preferences.items():
                if value != old_config[name]:
                    configured.append(name)
                    config("kwriteconfig6", name, value)
            if configured:
                self.kwin.reconfigure()
        except Exception as error:
            failed = []
            for name in reversed(written):
                try:
                    self.write(name, old_keys[name])
                except Exception:
                    failed.append(name)
            for name in reversed(configured):
                try:
                    config("kwriteconfig6", name, old_config[name])
                except Exception:
                    failed.append(name)
            if configured:
                try:
                    self.kwin.reconfigure()
                except dbus.DBusException:
                    failed.append("KWin reload")
            if failed:
                raise RuntimeError("Check these settings after an incomplete rollback: "
                                   + ", ".join(failed)) from error
            raise
