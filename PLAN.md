# Dynamic Desktops for Plasma 6

The extension runs as a per-user KWin script. KWin owns the virtual desktop list, transitions, window placement and output handling. The optional Qt 6 editor uses KDE configuration and global shortcut services. All displays share one desktop list. No polling service, private compositor ABI, telemetry or driver configuration is required.

## Delivery status

| Task | Outcome | Evidence |
| --- | --- | --- |
| 1. Desktop lifecycle | Create and enter, remove and return, preserve the sole desktop | [Lifecycle tests](tests/lifecycle.test.js) |
| 2. Navigation | Previous and next in list order, opt-in wrapping, live KConfig changes | [Session checks](tests/kwin.sh) |
| 3. Settings and Overview | Editable shortcuts, conflict checks, login persistence, native desktop grid | [Editor](tests/editor_smoke.py) and [drag test](tests/grid_drag.py) |
| 4. Dynamic workspaces | Optional empty spare, minimum count and delayed cleanup | [Dynamic tests](tests/dynamic.test.js) |
| 5. Compatibility and packaging | Preview validation, install and rollback, checksums and release workflow | [Results and remaining physical checks](COMPATIBILITY.md) |

## Decisions and boundaries

- Re-read KWin's desktop IDs on each action. Confirm the new layout before following a creation or removal with a focus change. The running compositor enforces its own limit. [KWin 6.6.7](https://github.com/KDE/kwin/blob/v6.6.7/src/virtualdesktops.h) allows 25.
- Keep automatic ownership in memory. If window assignments cannot be determined, leave the layout alone. Automatic mode is off by default.
- Share the configuration form between System Settings and the editor. Keep the keyboard core usable when a KDE effect or the optional editor is unavailable.
- New Plasma versions start unverified. Physical Intel and NVIDIA graphics, docking, Wayland drag gestures and suspend/resume require [device evidence](COMPATIBILITY.md) before a stable release.

See the [code map and change workflow](CONTRIBUTING.md), [changelog](CHANGELOG.md) and [recovery guide](RECOVERY.md).
