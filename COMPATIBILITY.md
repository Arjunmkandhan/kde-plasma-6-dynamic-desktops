# Plasma 6 compatibility

The 0.5.0 preview targets Plasma 6. On 13 December 2026 the [package and compositor tests](https://github.com/Arjunmkandhan/kde-plasma-6-dynamic-desktops/actions/runs/49098528835) passed on the builds below. The test logs record the KWin version independently of the distribution label. Rolling repositories can change between runs.

| Environment | KWin | Verified behavior |
| --- | --- | --- |
| Debian 13, Wayland | 6.3.6 | Two virtual outputs, navigation, wrapping, Qt editor, dynamic workspaces, upgrade, downgrade and removal |
| Ubuntu 26.04, Wayland | 6.6.7 | Two virtual outputs, scaling at 100% and 150%, disable and re-enable the second output, focus preservation, navigation, wrapping, editor and automatic cleanup |
| Ubuntu 26.04, X11 under Xvfb | 6.6.4 | Saved binding across logins, changing and restoring Overview and Grid shortcuts, dragging a real Qt window between desktops, removal |
| Arch Linux, Wayland | 6.8.4 | Two virtual outputs, navigation, wrapping, Qt editor, dynamic workspaces, upgrade, downgrade and removal |

Wayland tests use a temporary home and a private session bus. They open a native Qt client, verify a spare appears, then close the client and verify cleanup. The virtual Wayland sessions lack hardware rendering for Overview. The X11 test uses software OpenGL, locates a colored client thumbnail and checks the window's desktop after a pointer drag. These checks do not measure GPU performance or animation smoothness.

The offline suite also tests API failures, single-desktop behavior, stale IDs, concurrent changes, minimum counts, multi-desktop windows, disabled automation, delayed moves, gestures and renamed desktops. No runtime compatibility claim is made for unlisted versions. The [Plasma 6.0 source](https://github.com/KDE/kwin/blob/v6.0.0/src/scripting/workspace_wrapper.h) has the basic APIs, but 6.0–6.2 still need live runs.

## Physical verification before a stable release

Use empty test desktops and save work before testing sleep or docking. Record the distribution, KWin version, session, display scales and GPU drivers. With a clone, run `/usr/bin/python3 tools/doctor.py` before and after. It reports local configuration without window titles or monitor serial numbers. Review the output before posting it.

| Check | Procedure and acceptance criteria | Status |
| --- | --- | --- |
| Intel integrated graphics | Create, navigate and remove desktops on the laptop panel. Confirm expected focus and intact windows. | Pending |
| NVIDIA hybrid graphics | Run an offloaded app alongside an integrated GPU app. Switch desktops and drag both clients through Grid. Check for black frames, lost windows or a compositor restart. | Pending |
| Dock and cable hotplug | With windows on both displays, detach and reconnect the external panel. Verify visibility and preserved desktop order. | Pending |
| Physical mixed DPI | Use 100% and 150% displays. Drag in both directions and confirm hit targets match the pointer. | Pending |
| Suspend and resume | Sleep with a pending cleanup and a minimized window. Resume, verify focus and confirm that occupied desktops remain. | Pending |
| Wayland Grid | With the Overview effect enabled, rebind both effects, drag a window across desktops and sign in again. Verify placement and persistence. | Pending |

All monitors share a session-wide desktop list. KWin handles monitor geometry and graphics hardware. No driver changes are required by this package. Avoid running two automatic desktop managers simultaneously.
