"""Check the exact payload that KWin will load."""

import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

from build import ROOT, build


def check():
    archive = build()
    original = archive.read_bytes()
    if build().read_bytes() != original:
        raise RuntimeError("Non-reproducible package")
    with zipfile.ZipFile(archive) as package:
        if package.namelist() != ["metadata.json", "contents/code/main.js"]:
            raise RuntimeError("Unexpected KWin package layout")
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
            subprocess.run(["node", ROOT / "tests/lifecycle.test.js", script], check=True)
    print(f"Package checks passed for {archive.name}")


if __name__ == "__main__":
    check()
