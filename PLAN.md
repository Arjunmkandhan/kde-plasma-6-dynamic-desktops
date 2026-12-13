# Dynamic Desktops for Plasma 6

Start with keyboard control of KWin virtual desktops on Kubuntu 26.04.1, Plasma 6.6.7 and Wayland. Target the Plasma 6 family. Record tested versions separately from source compatibility.

## Design decision

Use a per-user KWin JavaScript package. KWin already owns virtual desktops, global shortcuts, window placement, transitions and output handling. The script needs no compositor fork, private C++ ABI, GPU access, root daemon or polling loop. All screens follow the session's virtual desktop. Independent workspaces per monitor are out of scope. Keep rendering and drag-and-drop in Plasma.

KWin runs the script inside the compositor. Keep each callback short and bounded, re-read desktop IDs on every action, validate state before writes, and contain exceptions. Never cache a removed QObject. An API mismatch should leave the action unavailable or stop it with a diagnostic. Native compositor defects remain possible. Do not collect window titles or send telemetry.

The repository started empty. [KWin 6.0](https://github.com/KDE/kwin/blob/v6.0.0/src/scripting/workspace_wrapper.h) and [6.6.7](https://github.com/KDE/kwin/blob/v6.6.7/src/scripting/workspace_wrapper.h) expose desktops, currentDesktop, createDesktop and removeDesktop. [6.6.7 limits the count to 25](https://github.com/KDE/kwin/blob/v6.6.7/src/virtualdesktops.h). Respect the running compositor's limit. Do not hard-code it.

## Five tasks in delivery order

### 1. Installable desktop lifecycle

- Establish Git history and a check workflow. Build a versioned KWin package from separate policy, workspace adapter and shortcut modules in src/. Add tests, package metadata and README commands for install, upgrade, rollback and removal.
- Register two configurable actions in KDE Shortcuts. Append a desktop and enter it. When deleting, select the previous desktop in list order, or the next survivor for the first desktop. Preserve the sole desktop. Leave window relocation to KWin.
- Verify with packaged-script tests for normal actions, refusal, changing lists, missing APIs and re-entry. Check package structure and reproducibility. Document a live Plasma smoke test.

### 2. Navigation and wrap preference

- Extend Task 1 policy and actions with previous and next in list order, including multi-row layouts. Add KConfig schema and a KWin script settings page for wrapping. Default to stopping at either end. Leave global KWin navigation preferences untouched.
- Test both directions at each boundary with wrapping on and off, a single desktop, reordered desktops and persisted settings.

### 3. Native shortcut editor and Overview

- Build a small Qt 6 / KDE Frameworks settings app alongside the script. Discover the existing KWin Overview action and Task 1–2 actions. Edit bindings through KDE global shortcut services with conflict checks, cancel and reset. Preserve Meta+W until the user changes it.
- Use Plasma Overview / Desktop Grid for showing all desktops and dragging windows. Verify dragging between desktops, shortcut persistence after login and graceful handling of a disabled effect or unavailable action. Keep the keyboard core usable without the editor.

### 4. Optional dynamic workspaces

- Add an opt-in event-driven policy and settings for one empty trailing desktop, a minimum count and delayed cleanup. Track automatic desktop IDs for this session only. Exclude sticky windows, panels and desktop backgrounds from occupancy. Recheck after every move before removing an empty, inactive, automatically created desktop.
- Test rapid launches, delayed window moves, pinned windows, manual desktops, re-login, the compositor limit and disabling the feature mid-cleanup. Default to manual mode and retain ambiguous desktops.

### 5. Compatibility and release validation

- Expand CI and the manual matrix to cover an early Plasma 6, 6.6.7 and the latest available Plasma 6, Wayland and supported X11 sessions. Record exact versions and failures. Include Intel, NVIDIA hybrid offload, external monitor hotplug, mixed scaling, suspend/resume, updates and removal.
- Publish a tested support table, changelog, recovery steps and versioned package checksums before a stable release. Require evidence for each compatibility claim. A new minor version starts unverified.

## Change workflow

Bootstrap on main. For later work use one topic branch per task, run checks locally and on pull requests, and review the diff before merge. Keep action and package IDs stable across upgrades. Update tests and documentation with each behavior change. Use major.minor.patch versions, with 0.x for previews. Mark releases only after live checks. Revert a faulty change with a new commit. Disable the script first if necessary and reinstall the last known good package. Removing the extension leaves the user's desktop layout in place.
