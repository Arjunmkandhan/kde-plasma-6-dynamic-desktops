# Troubleshooting and recovery

Run these commands as the desktop user. Only package dependencies installed by APT need administrator access.

## Disable first

If the desktop behaves unexpectedly, disable the script. This keeps your windows and desktop list.

```bash
kwriteconfig6 --file kwinrc --group Plugins --key dynamicdesktopsEnabled false
gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
```

If Plasma cannot start, open a text console with Ctrl + Alt + F3, sign in and run only the first command. Return to the graphical login. Never kill or replace the compositor inside your Wayland session. Do not delete kwinrc or kglobalshortcutsrc.

## Restore the previous package

If you kept the original 0.4.0 archive, verify it against the checksum below. The default location here assumes you built it in a clone at home. Change the directory if needed.

```bash
cd "$HOME/kde-plasma-6-dynamic-desktops/dist" &&
echo '8326a6ab07c049adf3134a96d0920b5a906eef2412b81f478ba836e7b0c06875  dynamicdesktops-0.4.0.kwinscript' | sha256sum --check --strict - &&
kpackagetool6 --type KWin/Script --upgrade "$PWD/dynamicdesktops-0.4.0.kwinscript"
```

To recreate a missing 0.4.0 archive from a clone without changing your working tree, run the following inside the clone. Then use the verification and upgrade commands above from the clone's dist directory.

```bash
previous=$(mktemp -d) &&
git archive 29bc452e62dbc5157c2556265aea8fb8d3f07c1f | tar -x -C "$previous" &&
mkdir -p dist &&
cp "$(python3 "$previous/tools/build.py")" dist/
```

Re-enable **Dynamic Desktops** in KWin Scripts when ready, then sign out and back in. Rollback preserves preferences. It cannot reconstruct the previous order or window assignments of desktops you removed.

## Common problems

| Symptom | What to check |
| --- | --- |
| Shortcut does nothing | Look under **Keyboard → Shortcuts → KWin** for conflicts. Enable the script, then reopen Shortcuts. At the desktop limit a new desktop cannot be created. |
| No launcher entry | Run the menu installer below and reopen the launcher. |
| Editor fails to open | Install the [Kubuntu dependencies](README.md#install-on-kubuntu-2604) and use the system Python. Run the editor directly to see the error. |
| Overview or Grid says unavailable | Enable Overview in Desktop Effects and reopen the editor. A session without effect support can still use the four desktop controls. |
| Desktops keep returning | Check the configured minimum and automatic spare option. Disable competing workspace scripts. |
| An empty desktop remains | Manual, renamed, active and previous-session desktops are retained. Check for minimized apps. Close Overview, finish any drag and let the timer expire. |
| Package is already installed | Use the [update procedure](README.md#update). Sign out and back in to load the new code. |

### Repair the menu or run the editor

```bash
settings="${XDG_DATA_HOME:-$HOME/.local/share}/kwin/scripts/dynamicdesktops/contents/settings"
/usr/bin/python3 "$settings/launcher.py" install
/usr/bin/python3 -B "$settings/editor.py"
```

### Inspect the installation

```bash
kpackagetool6 --type KWin/Script --list
journalctl --user -b | grep -F '[Dynamic Desktops]'
```

From a clone, run `/usr/bin/python3 tools/doctor.py`. Report your steps, expected and observed behavior, and the relevant environment details in [Issues](https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/issues). Remove private details from logs before sharing.
