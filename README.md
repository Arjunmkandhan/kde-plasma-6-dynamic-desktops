# Dynamic Desktops for KDE Plasma 6

[![Plasma desktop checks](https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/actions/workflows/checks.yml)

**[Download 0.5.0 preview](https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/releases/download/v0.5.0/dynamicdesktops-0.5.0.kwinscript)** · [SHA256SUMS](https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/releases/download/v0.5.0/SHA256SUMS) · [All versions](https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/releases) · [Tested configurations](COMPATIBILITY.md) · [Changelog](CHANGELOG.md)

Create a virtual desktop and jump straight into it. Remove it to return to the preceding desktop. Choose your own shortcuts in the **Dynamic Desktops** app, or let KWin keep a spare desktop ready for the next window.

The per-user KWin script runs inside Plasma. The Qt 6 settings app runs only when you open it. All monitors follow the same desktop. KDE handles animations, the grid, window placement and graphics drivers.

## Keyboard controls

| Default keys | Action |
| --- | --- |
| Meta + Ctrl + Insert | Append a desktop and enter it |
| Meta + Ctrl + Shift + Delete | Remove the current desktop and return to its predecessor |
| Meta + Ctrl + Alt + ← | Previous desktop in list order |
| Meta + Ctrl + Alt + → | Next desktop in list order |
| Meta + W | KDE Overview |
| Meta + G | KDE Desktop Grid |

Meta is usually the Windows key. Overview and Desktop Grid keep your existing KDE bindings. To move a window, open Desktop Grid and drag its thumbnail onto another desktop. If the grid is unavailable, enable **Overview** under **Desktop Effects**.

Deleting the first desktop selects the next survivor. The sole desktop cannot be removed. KWin relocates windows from a removed desktop. Move a window first if you need a specific destination. KWin 6.6.7 allows up to 25 desktops. The script checks each creation before switching.

## Install on Kubuntu 26.04

Use a terminal in your Plasma 6 session. Only the dependency installation requires administrator access.

```bash
sudo apt install curl python3 kpackagetool6 libkf6config-bin libglib2.0-bin python3-pyqt6 pyqt6-dev-tools python3-dbus
```

### Download and verify

Use this block for both fresh installs and updates. It keeps a copy of the package for later recovery.

```bash
version=0.5.0
base="https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/releases/download/v$version"
package="dynamicdesktops-$version.kwinscript"
folder="$HOME/Downloads/dynamicdesktops-$version"
mkdir -p "$folder" &&
cd "$folder" &&
curl -fL "$base/$package" -o "$package" &&
curl -fL "$base/SHA256SUMS" -o SHA256SUMS &&
sha256sum --check --strict SHA256SUMS
```

Continue only if the result says `OK`. You can also [build from source](CONTRIBUTING.md#build-the-package).

### First installation

Run in the same terminal after verification. If you already installed an older version, use [Update](#update) instead.

```bash
kpackagetool6 --type KWin/Script --install "$folder/$package" &&
python3 "${XDG_DATA_HOME:-$HOME/.local/share}/kwin/scripts/dynamicdesktops/contents/settings/launcher.py" install &&
kwriteconfig6 --file kwinrc --group Plugins --key dynamicdesktopsEnabled true &&
gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
```

Search for **Dynamic Desktops** in the application launcher. Try creating a desktop and removing the new empty desktop. On a laptop without a dedicated Insert key, assign an easier shortcut first.

## Update

Install the dependencies above if upgrading from a version without the editor. Close the settings app, repeat [Download and verify](#download-and-verify), and run the following in that terminal.

```bash
kpackagetool6 --type KWin/Script --upgrade "$folder/$package" &&
python3 "${XDG_DATA_HOME:-$HOME/.local/share}/kwin/scripts/dynamicdesktops/contents/settings/launcher.py" install
```

Save your work, sign out and sign back in to load the new script. Existing settings and action IDs are retained. If you installed from Git, see [Update from a clone](CONTRIBUTING.md#update-from-a-clone).

## Configure the desktop manager

In **Dynamic Desktops**, click a shortcut field, press a combination and choose **Save**. The editor checks global conflicts and preserves secondary bindings. To exchange two shortcuts, first clear one and save. **Restore Defaults** stages changes until you save. **Cancel** discards edits.

You can also use **System Settings → Keyboard → Shortcuts → KWin**. The configuration button under **Window Management → KWin Scripts → Dynamic Desktops** opens the workspace settings without the optional editor.

| Setting | Default | Behavior |
| --- | --- | --- |
| Wrap between first and last | Off | Navigate across either end of the list, including multi-row layouts. Other KDE actions keep their own preferences. |
| Keep an empty desktop at the end | Off | Opening a window on the last desktop adds a spare without moving focus. |
| Minimum desktops | 1 | Choose 1–25. In automatic mode, deleting below the minimum triggers a replacement. |
| Cleanup delay | 3 seconds | Choose 1–60 seconds. The script checks occupancy again before removing an unused automatic desktop. |

Only inactive, empty desktops created automatically during this session are eligible for cleanup. Manually created and renamed desktops are protected. Minimized windows count as occupied. Sticky windows and panels do not. Cleanup waits during Overview, moves and resizes. Turning automation off cancels pending cleanup and keeps the layout. The next login treats existing desktops as manual.

## Disable or uninstall

Disable the script first. This leaves existing desktops and saved settings intact.

```bash
kwriteconfig6 --file kwinrc --group Plugins --key dynamicdesktopsEnabled false
gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
```

For complete package removal, remove its menu entry before uninstalling the script.

```bash
python3 "${XDG_DATA_HOME:-$HOME/.local/share}/kwin/scripts/dynamicdesktops/contents/settings/launcher.py" remove
kpackagetool6 --type KWin/Script --remove dynamicdesktops
```

KDE may retain shortcut preferences. If you changed Overview or Grid, use KDE Shortcuts to restore the bindings you want. For rollback, missing menu entries or login problems, see [Recovery](RECOVERY.md).

## Project documentation

- [Compatibility and physical test checklist](COMPATIBILITY.md)
- [Changelog](CHANGELOG.md) and [0.5.0 release notes](releases/0.5.0/NOTES.md)
- [Architecture and project status](PLAN.md)
- [Development, tests and release process](CONTRIBUTING.md)
