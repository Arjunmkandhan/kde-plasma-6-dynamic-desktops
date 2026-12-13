"""Change only the isolated Wayland compositor's two virtual outputs."""
import json
import os
import subprocess

if os.environ.get("DYNAMIC_DESKTOPS_TEST_HOME") != os.environ["HOME"]:
    raise SystemExit("Run through tests/kwin.sh only")


def outputs():
    data = json.loads(subprocess.check_output(["kscreen-doctor", "-j"]))
    return {item["name"]: item for item in data["outputs"]}


def change(name, operation):
    subprocess.run(["kscreen-doctor", f"output.{name}.{operation}"], check=True, timeout=10)


initial = outputs()
assert len(initial) == 2, list(initial)
first, second = sorted(initial)
print("Testing isolated outputs", first, second, flush=True)
change(second, "scale.1.5")
scaled = outputs()
assert scaled[first]["scale"] == 1 and scaled[second]["scale"] == 1.5
change(second, "disable")
assert not outputs()[second]["enabled"]
change(second, "enable")
assert outputs()[second]["enabled"]
change(second, "scale.1")
assert outputs()[second]["scale"] == 1
print("Mixed scaling and virtual output disable/enable passed")
