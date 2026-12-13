"""Run inside the disposable KWin session. Never modify the developer's shortcuts."""

import os
import sys
from pathlib import Path

if os.environ.get("DYNAMIC_DESKTOPS_TEST_HOME") != str(Path.home()):
    raise SystemExit("Run this through tests/kwin.sh only")
sys.path.insert(0, str(Path.home() / ".local/share/kwin/scripts/dynamicdesktops/contents/settings"))
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import QApplication
from editor import Editor, codes
from kde import DesktopSettings

app = QApplication([])
backend = DesktopSettings()
before = backend.snapshot()
window = Editor(backend)
previous = "DynamicDesktopsPrevious"
following = "DynamicDesktopsNext"
assert len(window.editors) >= 4
assert before[0][previous] and before[0][following]
replacement = codes(QKeySequence("Meta+Ctrl+Shift+F9"))
if sys.argv[1:] == ["prepare-restart"]:
    backend.apply(before, {previous: replacement}, {})
    sys.exit(0)
if sys.argv[1:] == ["verify-restart"]:
    assert window.values()[0][previous] == replacement, "Binding did not survive KWin restart"
    assert window.values()[1]["WrapAround"] == "true"
    print("Actions after restart:", sorted(window.editors))
    for action, chord in [("Overview", "Meta+Ctrl+Shift+F10"),
                          ("Grid View", "Meta+Ctrl+Shift+F11")]:
        assert action in window.editors, f"{action} effect unavailable"
        window.editors[action].setKeySequence(QKeySequence(chord))
        backend.apply(before, *window.values())
        saved = Editor(DesktopSettings())
        assert saved.values()[0][action] == codes(QKeySequence(chord))
        backend.apply(saved.original, {action: before[0][action][0]}, {})
        assert backend.snapshot() == before
        window = Editor(backend)
    print("Restart persistence and both KDE effect bindings passed")
    sys.exit(0)
invalid = dict(before[1], CleanupDelay="bad", MinimumDesktops="999")
window.populate(before[0], invalid)
assert window.values()[1]["CleanupDelay"] == "3"
assert window.values()[1]["MinimumDesktops"] == "1"
window.restore()
window.reject()
assert backend.snapshot() == before
edits, prefs = Editor(backend).values()
assert prefs["WrapAround"] == "true"
edits[previous] = edits[following]
try:
    backend.apply(before, edits, prefs)
except ValueError:
    pass
else:
    raise AssertionError("Accepted another action's shortcut")
assert backend.snapshot() == before
edits[previous] = replacement
prefs["WrapAround"] = "false"
prefs["CleanupDelay"] = "5"
backend.apply(before, edits, prefs)
reopened = Editor(DesktopSettings())
assert reopened.values()[0][previous] == replacement
assert reopened.values()[1]["WrapAround"] == "false"
assert reopened.values()[1]["CleanupDelay"] == "5"
backend.apply(reopened.original, {previous: before[0][previous][0]}, before[1])
assert backend.snapshot() == before
print("Qt editor passed with actions:", sorted(window.editors))
