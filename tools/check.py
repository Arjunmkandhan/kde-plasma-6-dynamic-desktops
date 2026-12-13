"""Check the exact payload that KWin will load."""

import json
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from build import ROOT, RESOURCES, build


def check():
    archive = build()
    original = archive.read_bytes()
    if build().read_bytes() != original:
        raise RuntimeError("Non-reproducible package")
    with zipfile.ZipFile(archive) as package:
        if package.namelist() != ["metadata.json", "contents/code/main.js",
                                 "contents/settings/launcher.py", *RESOURCES]:
            raise RuntimeError("Unexpected KWin package layout")
        schema, form = (ElementTree.fromstring(package.read(path)) for path in RESOURCES[:2])
        keys = {entry.attrib["name"] for entry in schema.findall(".//{*}entry")}
        widgets = {w.get("name")[5:] for w in form.iter("widget") if w.get("name").startswith("kcfg_")}
        if not keys or keys != widgets:
            raise RuntimeError("KConfig schema and settings page disagree")
        for name in package.namelist():
            if name.endswith(".py"):
                compile(package.read(name), name, "exec")
        info = json.loads(package.read("metadata.json"))
        if (info["KPackageStructure"] != "KWin/Script"
                or info["KPlugin"]["Id"] != "dynamicdesktops"
                or info["KPlugin"]["EnabledByDefault"] is not False
                or info["X-Plasma-API"] != "javascript"
                or info["X-Plasma-MainScript"] != "code/main.js"):
            raise RuntimeError("Unexpected KWin metadata")
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "main.js"
            script.write_bytes(package.read("contents/code/main.js"))
            subprocess.run(["node", "--check", script], check=True)
            for test in sorted((ROOT / "tests").glob("*.test.js")):
                subprocess.run(["node", test, script], check=True)
    print(f"Package checks passed for {archive.name}")


if __name__ == "__main__":
    check()
