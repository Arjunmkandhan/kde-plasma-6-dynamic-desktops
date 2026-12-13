# Dynamic Desktops for KDE Plasma 6

[![Plasma desktop checks](https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/actions/workflows/checks.yml/badge.svg)](https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/actions/workflows/checks.yml)

**0.2.0 preview · Tasks 1–2 of 5.** Create a virtual desktop and jump straight into it. Remove the current desktop and return to its predecessor in KWin's list.

| Default keys | Action in KDE Shortcuts | Result |
| --- | --- | --- |
| Meta + Ctrl + Insert | Dynamic Desktops: Create and Enter | Append a desktop with KWin's default name and enter it. |
| Meta + Ctrl + Shift + Delete | Dynamic Desktops: Remove Current | Remove the current desktop and go to the one before it. On the first desktop, go to the next survivor. |

| Meta + Ctrl + Alt + Left | Dynamic Desktops: Previous Desktop | Previous desktop in list order. |
| Meta + Ctrl + Alt + Right | Dynamic Desktops: Next Desktop | Next desktop in list order. |

In **System Settings → Window Management → KWin Scripts**, open the configuration button for **Dynamic Desktops** to enable wrap-around. By default both actions stop at the ends. List order works across rows and leaves KDE's other navigation actions unchanged.

Meta is the Windows key on most keyboards. **Reassign any shortcut** in **System Settings → Keyboard → Shortcuts**. Search for **Dynamic Desktops** under KWin, select a custom combination and apply. Check for conflicts if an action does not respond.

The final desktop stays in place. KWin manages windows from removed desktops. This script never asks an app to close. If you need a particular window on a specific desktop, move it before deleting the desktop. Tap the removal shortcut once per desktop.

## Install on Kubuntu 26.04

Use a terminal in your Plasma 6 session. Install any missing prerequisites with APT. Only the APT command needs administrator access.

```bash
sudo apt install git python3 kpackagetool6 libkf6config-bin libglib2.0-bin
```

```bash
git clone https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops.git &&
cd kde-plasma-6-dynamic-desktops &&
package=$(python3 tools/build.py) &&
kpackagetool6 --type KWin/Script --install "$package" &&
kwriteconfig6 --file kwinrc --group Plugins --key dynamicdesktopsEnabled true &&
gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
```

Try the create shortcut, then the remove shortcut on the new empty desktop. If the shortcuts are missing, open **System Settings → Window Management → KWin Scripts**, enable **Dynamic Desktops**, and click **Apply**. Reopen Shortcuts or sign out and back in if needed. Never restart KWin in a running Wayland session to reload the script.

## Update

Run this inside the cloned repository. Keep the previous archive in `dist/` for rollback. Sign out and back in after upgrading so KWin loads the new code.

```bash
git pull --ff-only &&
package=$(python3 tools/build.py) &&
kpackagetool6 --type KWin/Script --upgrade "$package"
```

To roll back a later release to this preview, run the following from the same clone, then sign out and back in.

```bash
kpackagetool6 --type KWin/Script --upgrade "$PWD/dist/dynamicdesktops-0.1.0.kwinscript"
```

## Disable or uninstall

Disable the script with the first two commands. The last command removes the installed package. These commands preserve the repository, other KWin settings and existing virtual desktops.

```bash
kwriteconfig6 --file kwinrc --group Plugins --key dynamicdesktopsEnabled false
gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
kpackagetool6 --type KWin/Script --remove dynamicdesktops
```

If Plasma cannot start, run the first and last commands from a text console as your own user. The D-Bus call requires a running session.

## Compatibility and scope

- Primary target is Kubuntu 26.04.1 with Plasma 6.6.7 on Wayland. See the [plan](PLAN.md) for source checks and the hardware test matrix. Physical NVIDIA/Intel hybrid graphics, docking, suspend/resume and other Plasma versions need live verification.
- Virtual desktops follow KWin across all displays. The package leaves graphics drivers, monitor layout, scaling and rendering to KDE. It does not install a background service.
- [KWin 6.6.7](https://github.com/KDE/kwin/blob/v6.6.7/src/virtualdesktops.h) allows up to 25 desktops. The script checks what KWin actually created before switching. A refusal at the limit leaves your selection alone.
- Use Plasma's own Overview (usually Meta + W) or Desktop Grid for drag-and-drop today. The in-app shortcut editor and automatic empty desktops are scheduled in [Tasks 3–4](PLAN.md).
- For diagnostics, check `kpackagetool6 --type KWin/Script --list` and `journalctl --user -b | grep -F '[Dynamic Desktops]'`. Disable other workspace scripts temporarily if desktop order changes unexpectedly.

## Development

Python 3 builds the archive. Node.js 18+ runs the offline behavior tests. Neither is required by the installed script.

```bash
python3 tools/check.py
```

The check builds twice, compares the bytes, inspects metadata and runs tests on the JavaScript extracted from the archive. CI also runs [a Qt engine check](tests/qt_smoke.py) and [a disposable KWin session](tests/kwin.sh). See [the workflow](.github/workflows/checks.yml) for dependencies.

| File | Responsibility |
| --- | --- |
| [policy.js](src/policy.js) | Decide which ID to focus and which order to expect. |
| [workspace.js](src/workspace.js) | Validate desktop snapshots and perform KWin operations. |
| [shortcuts.js](src/shortcuts.js) | Register persistent action IDs, guard against nested calls and report failures. |
| [metadata.json](package/metadata.json) | Maintain the package ID and version. |
| [build.py](tools/build.py) | Bundle the modules into KWin's single JavaScript entry point. |

For a live check, start with two empty desktops, create a third and verify it becomes active. Switch to the middle one, remove it and verify the first becomes active. Remove the first, then try removing the sole survivor. Check that changing both shortcuts survives a fresh login. Record the KWin version, display configuration and session type with the results.
