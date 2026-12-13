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
replacement = codes(QKeySequence("Meta+Ctrl+Shift+F9"))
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
