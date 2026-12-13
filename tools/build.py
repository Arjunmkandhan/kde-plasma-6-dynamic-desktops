"""Bundle the KWin script without npm or a runtime dependency on Python."""

import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
RESOURCES = ("contents/config/main.xml", "contents/ui/config.ui",
             "contents/settings/editor.py", "contents/settings/kde.py")
MODULES = ("policy", "workspace", "shortcuts", "dynamic")


def build():
    metadata = (ROOT / "package/metadata.json").read_bytes()
    info = json.loads(metadata)
    version = info["KPlugin"]["Version"]
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Expected a major.minor.patch version")
    sources = [(ROOT / "src" / f"{module}.js").read_text(encoding="utf-8")
               for module in MODULES]
    script = '(function () {\n"use strict";\n\n' + "\n".join(sources) + "\n})();\n"
    DIST.mkdir(exist_ok=True)
    archive = DIST / f"dynamicdesktops-{version}.kwinscript"
    # Fixed timestamps and uncompressed entries keep identical builds byte-for-byte stable.
    with zipfile.ZipFile(archive, "w") as package:
        package.writestr(zipfile.ZipInfo("metadata.json"), metadata)
        package.writestr(zipfile.ZipInfo("contents/code/main.js"), script)
        package.writestr(zipfile.ZipInfo("contents/settings/launcher.py"),
                         (ROOT / "tools/launcher.py").read_bytes())
        for path in RESOURCES:
            package.writestr(zipfile.ZipInfo(path), (ROOT / "package" / path).read_bytes())
    return archive


if __name__ == "__main__":
    print(build())
