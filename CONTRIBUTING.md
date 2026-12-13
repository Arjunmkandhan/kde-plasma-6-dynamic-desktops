# Development and releases

## Build the package

Use Python 3.10+ and Node.js 18+ for local checks. The build needs only the Python standard library. To test the installed extension, use a Plasma 6 session with [the runtime dependencies](README.md#install-on-kubuntu-2604).

```bash
git clone https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops.git
cd kde-plasma-6-dynamic-desktops
python3 tools/check.py
package=$(python3 tools/build.py)
folder=$(dirname "$package")
package=$(basename "$package")
```

Use the [first installation commands](README.md#first-installation) in that terminal. For a published version, check its pinned digest from the clone with `(cd dist && sha256sum --check --strict ../releases/0.5.0/SHA256SUMS)`.

## Update from a clone

From a clean checkout of main, with the settings app closed, run the following and then sign out and back in.

```bash
git pull --ff-only &&
package=$(python3 tools/build.py) &&
kpackagetool6 --type KWin/Script --upgrade "$package" &&
python3 tools/launcher.py install
```

## Code map

| Change | Start here |
| --- | --- |
| Ordering, wrapping, eligibility and occupancy | [policy.js](src/policy.js) |
| Validating KWin snapshots and applying operations | [workspace.js](src/workspace.js) |
| Persistent action IDs and error containment | [shortcuts.js](src/shortcuts.js) |
| Signals, timers and temporary ownership | [dynamic.js](src/dynamic.js) |
| Settings and defaults | [KConfig schema](package/contents/config/main.xml) and [Qt form](package/contents/ui/config.ui) |
| Editor and KDE services | [editor.py](package/contents/settings/editor.py) and [kde.py](package/contents/settings/kde.py) |
| Packaging and menu integration | [build.py](tools/build.py) and [launcher.py](tools/launcher.py) |

Keep KWin callbacks bounded. Never hold a removed desktop object across events. Test new behavior with a failing case first. Preserve action IDs and the plugin ID across upgrades.

## Validation

- `python3 tools/check.py` compares two builds, inspects archive paths, checks KConfig form keys, compiles the bundled Python and runs all Node tests against the extracted entry point.
- [CI](.github/workflows/checks.yml) exercises the Qt JavaScript engine, a version matrix of isolated Wayland sessions, and X11 software compositing on Ubuntu. The [session harness](tests/kwin.sh) creates a private home and D-Bus session. Its GUI tests drive disposable windows and shortcuts. Run them only through the harness.
- Use the [hardware checklist](COMPATIBILITY.md#physical-verification-before-a-stable-release) for the remaining device checks. Record versions, desktop layout and failures with the test result.

## Cut a preview

1. Use a topic branch. Update the version in [metadata](package/metadata.json), behavior tests, release notes, compatibility table and changelog. Keep previous checksums intact.
2. Run the local checks and build the package. Store a reviewed digest from `(cd dist && sha256sum dynamicdesktops-X.Y.Z.kwinscript)` in `releases/X.Y.Z/SHA256SUMS` alongside `NOTES.md`. Use the actual version in place of X.Y.Z.
3. Review the diff, including changes to workflows, and run all CI jobs. Update the previous-version fixture when the rollback baseline changes.
4. A push to main whose commit subject is exactly `Release preview vX.Y.Z` publishes only after all required jobs pass and the version and checksum match. The release job downloads the assets again and verifies the published bytes. Other pushes and pull requests cannot publish.
5. Never overwrite a published tag or checksum. Correct problems in a new patch. Keep previews marked as prereleases pending physical validation.
