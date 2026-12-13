"""Load the package in Qt's JS engine with a small stand-in for KWin."""

import sys
import zipfile

from PyQt6.QtCore import QCoreApplication, qVersion
from PyQt6.QtQml import QJSEngine

app = QCoreApplication([])
engine = QJSEngine()


def evaluate(source, filename):
    result = engine.evaluate(source, filename)
    if result.isError():
        raise RuntimeError(f"{filename}:{result.property('lineNumber').toInt()} {result.toString()}")


with zipfile.ZipFile(sys.argv[1]) as archive:
    script = archive.read("contents/code/main.js").decode("utf-8")

evaluate("""
var actions = {};
var console = { warn: function (text) { throw new Error(text); } };
function registerShortcut(id, text, keys, callback) {
    actions[id] = callback;
    return true;
}
var first = { id: "a" };
var workspace = {
    desktops: [first],
    currentDesktop: first,
    createDesktop: function (index, name) {
        this.desktops.splice(index, 0, { id: "b" });
    },
    removeDesktop: function (desktop) {
        this.desktops.splice(this.desktops.indexOf(desktop), 1);
        this.currentDesktop = first;
    }
};
""", "setup.js")
evaluate(script, "main.js")
evaluate("""
actions.DynamicDesktopsCreate();
if (workspace.currentDesktop.id !== "b") throw Error("Create failed");
actions.DynamicDesktopsRemove();
actions.DynamicDesktopsRemove();
if (workspace.desktops.length !== 1 || workspace.currentDesktop !== first)
    throw Error("Remove failed");
""", "smoke.js")
print(f"Qt {qVersion()} desktop lifecycle passed")
