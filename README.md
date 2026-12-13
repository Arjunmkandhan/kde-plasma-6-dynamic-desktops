# Dynamic Desktops for KDE Plasma 6

[![Plasma desktop checks](https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/actions/workflows/checks.yml/badge.svg)](https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/actions/workflows/checks.yml)

**0.4.0 preview · Tasks 1–4 of 5.** Create a virtual desktop and jump straight into it. Remove the current desktop and return to its predecessor in KWin's list.

| Default keys | Action in KDE Shortcuts | Result |
| --- | --- | --- |
| Meta + Ctrl + Insert | Dynamic Desktops: Create and Enter | Append a desktop with KWin's default name and enter it. |
| Meta + Ctrl + Shift + Delete | Dynamic Desktops: Remove Current | Remove the current desktop and go to the one before it. On the first desktop, go to the next survivor. |
| Meta + Ctrl + Alt + Left | Dynamic Desktops: Previous Desktop | Previous desktop in list order. |
| Meta + Ctrl + Alt + Right | Dynamic Desktops: Next Desktop | Next desktop in list order. |

Open **Dynamic Desktops** in the application launcher to record shortcuts, reset defaults, or change wrapping. Save applies the changes. Cancel leaves KDE untouched. Keep your current Overview binding (normally Meta + W) or assign another. **Desktop Grid** (normally Meta + G) shows all desktops. Drag a window onto its destination desktop in the grid. Both actions belong to the KDE Overview effect. Enable that effect in Desktop Effects if the editor reports them unavailable.

In **System Settings → Window Management → KWin Scripts**, open the configuration button for **Dynamic Desktops** to enable wrap-around. By default both actions stop at the ends. List order works across rows and leaves KDE's other navigation actions unchanged.

Meta is the Windows key on most keyboards. **Reassign any shortcut** in **System Settings → Keyboard → Shortcuts**. Search for **Dynamic Desktops** under KWin, select a custom combination and apply. Check for conflicts if an action does not respond.

The final desktop stays in place. KWin manages windows from removed desktops. This script never asks an app to close. If you need a particular window on a specific desktop, move it before deleting the desktop. Tap the removal shortcut once per desktop.

## Automatic workspaces

Manual mode is the default. In **Dynamic Desktops** or the KWin script's settings, enable **Keep one empty desktop at the end of the list**. Choose a minimum count (1–25) and a cleanup delay (1–60 seconds, default 3). The count is a floor while automatic mode is active, so deleting a desktop below the minimum will trigger a replacement.

- Open an application on the last desktop to get a fresh desktop at the end without leaving your current one. Sticky windows and panels do not fill a workspace. Minimized apps count.
- Closing or moving the last window starts a delay. Only an empty, inactive desktop created automatically in the current session can be removed. A spare stays at the end. Manual desktops and workspaces from past logins stay in place.
- Rename an automatic desktop to keep it. Turning automatic mode off cancels cleanup and keeps the existing layout. The script does not save a list of window titles or desktop IDs to disk.

## Install on Kubuntu 26.04

Use a terminal in your Plasma 6 session. Install any missing prerequisites with APT. Only the APT command needs administrator access.

```bash
sudo apt install git python3 kpackagetool6 libkf6config-bin libglib2.0-bin python3-pyqt6 pyqt6-dev-tools python3-dbus
```

```bash
git clone https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops.git &&
cd kde-plasma-6-dynamic-desktops &&
package=$(python3 tools/build.py) &&
kpackagetool6 --type KWin/Script --install "$package" &&
python3 tools/launcher.py install &&
kwriteconfig6 --file kwinrc --group Plugins --key dynamicdesktopsEnabled true &&
gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
```

Try the create shortcut, then the remove shortcut on the new empty desktop. If the shortcuts are missing, open **System Settings → Window Management → KWin Scripts**, enable **Dynamic Desktops**, and click **Apply**. Reopen Shortcuts or sign out and back in if needed. Never restart KWin in a running Wayland session to reload the script.

## Update

Run this inside the cloned repository. When upgrading from 0.1 or 0.2, install the editor prerequisites with the APT command above first. Keep the previous archive in `dist/` for rollback. Sign out and back in after upgrading so KWin loads the new code.

```bash
git pull --ff-only &&
package=$(python3 tools/build.py) &&
kpackagetool6 --type KWin/Script --upgrade "$package" &&
python3 tools/launcher.py install
```

To roll back to the original 0.1.0 package if you kept its archive, run the following from the same clone, then sign out and back in.

```bash
kpackagetool6 --type KWin/Script --upgrade "$PWD/dist/dynamicdesktops-0.1.0.kwinscript" &&
python3 tools/launcher.py remove
```

## Disable or uninstall

Run from the clone. The first two commands disable the script, then the last two remove the menu entry and installed package. These commands preserve the repository, other KWin settings and existing virtual desktops.

```bash
kwriteconfig6 --file kwinrc --group Plugins --key dynamicdesktopsEnabled false
gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
python3 tools/launcher.py remove
kpackagetool6 --type KWin/Script --remove dynamicdesktops
```

If Plasma cannot start, run the first and last commands from a text console as your own user. The D-Bus call requires a running session.

## Compatibility and scope

- Primary target is Kubuntu 26.04.1 with Plasma 6.6.7 on Wayland. See the [plan](PLAN.md) for source checks and the hardware test matrix. Physical NVIDIA/Intel hybrid graphics, docking, suspend/resume and other Plasma versions need live verification.
- Virtual desktops follow KWin across all displays. The package leaves graphics drivers, monitor layout, scaling and rendering to KDE. It does not install a background service.
- [KWin 6.6.7](https://github.com/KDE/kwin/blob/v6.6.7/src/virtualdesktops.h) allows up to 25 desktops. The script checks what KWin actually created before switching. A refusal at the limit leaves your selection alone.
- Only the optional Qt editor uses Python at runtime. It edits primary bindings via KGlobalAccel and preserves secondary bindings. To swap two shortcuts, clear one and save first.
- For diagnostics, check `kpackagetool6 --type KWin/Script --list` and `journalctl --user -b | grep -F '[Dynamic Desktops]'`. Disable other workspace scripts temporarily if desktop order changes unexpectedly.

## Development

Python 3 builds the archive. Node.js 18+ runs the offline behavior tests. The KWin core runs independently of the optional settings application.

```bash
python3 tools/check.py
```

The check builds twice, compares the bytes, inspects metadata and runs tests on the JavaScript extracted from the archive. CI also runs [a Qt engine check](tests/qt_smoke.py) and [disposable KWin sessions](tests/kwin.sh). See [the workflow](.github/workflows/checks.yml) for dependencies.

| File | Responsibility |
| --- | --- |
| [policy.js](src/policy.js) | Decide which ID to focus and which order to expect. |
| [workspace.js](src/workspace.js) | Validate desktop snapshots and perform KWin operations. |
| [dynamic.js](src/dynamic.js) | React to window and desktop signals, maintain a spare and recheck delayed cleanup. |
| [shortcuts.js](src/shortcuts.js) | Register persistent action IDs, guard against nested calls and report failures. |
| [metadata.json](package/metadata.json) | Maintain the package ID and version. |
| [editor.py](package/contents/settings/editor.py) and [kde.py](package/contents/settings/kde.py) | Qt dialog and KDE integration. |
| [build.py](tools/build.py) | Bundle the modules into KWin's single JavaScript entry point. |

For a live check, start with two empty desktops, create a third and verify it becomes active. Switch to the middle one, remove it and verify the first becomes active. Remove the first, then try removing the sole survivor. Check that changing both shortcuts survives a fresh login. Open Desktop Grid, drag a window to a neighboring desktop, and check its location. In automatic mode open a window on the last desktop, then close it and wait for the spare to be removed. Record the KWin version, display configuration and session type with the results.
