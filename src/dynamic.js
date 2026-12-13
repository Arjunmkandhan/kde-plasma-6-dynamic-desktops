// Automatic ownership is deliberately session-local. An unknown desktop is manual.
function startDynamicMode() {
    const owned = new Map();
    const settle = new QTimer();
    const cleanup = new QTimer();
    settle.singleShot = cleanup.singleShot = true;
    settle.interval = 120;
    let pending = null;
    let watching = false;

    function schedule() {
        cleanup.stop();
        pending = null;
        if (flag("DynamicMode")) {
            settle.start();
        } else {
            settle.stop();
        }
    }

    function watch(win) {
        if (win && win.desktopsChanged) {
            win.desktopsChanged.connect(schedule);
        }
    }

    function configure() {
        if (!flag("DynamicMode")) {
            owned.clear();
        } else if (!watching) {
            const list = workspace.windowList();
            for (let i = 0; i < list.length; ++i) {
                watch(list[i]);
            }
            workspace.windowAdded.connect(function (win) {
                watch(win);
                schedule();
            });
            workspace.windowRemoved.connect(schedule);
            workspace.desktopsChanged.connect(schedule);
            workspace.currentDesktopChanged.connect(schedule);
            watching = true;
        }
        schedule();
    }

    function reconcile(due) {
        if (!flag("DynamicMode")) {
            return;
        }
        const state = snapshot();
        const windows = workspace.windowList();
        const used = occupiedDesktops(state.ids, windows);
        const minimum = settingNumber("MinimumDesktops", 1, 1, 25);
        const last = state.ids.length - 1;
        // Renaming an automatic desktop promotes it to a manual one.
        owned.forEach(function (name, id) {
            const index = state.ids.indexOf(id);
            if (index < 0 || state.handles[index].name !== name) {
                owned.delete(id);
            }
        });
        if (state.ids.length < minimum || used.has(state.ids[last])) {
            const next = appendDesktop(state);
            const added = next.handles[last + 1];
            owned.set(added.id, added.name);
            schedule();
            return;
        }
        const index = cleanupIndex(state, owned, used, minimum);
        if (index < 0) {
            return;
        }
        const id = state.ids[index];
        // Keep drop targets stable throughout a drag, even if the timer has expired.
        if (due !== id || placementInProgress(windows)) {
            pending = id;
            cleanup.interval = settingNumber("CleanupDelay", 3, 1, 60) * 1000;
            cleanup.start();
            return;
        }
        // The timeout recomputed eligibility from live objects. Never switch focus here.
        workspace.removeDesktop(state.handles[index]);
        if (snapshot().ids.indexOf(id) !== -1) {
            throw Error("KWin refused automatic removal");
        }
        owned.delete(id);
        schedule();
    }

    function update(due) {
        try {
            reconcile(due);
        } catch (error) {
            warn("Dynamic workspaces", error);
        }
    }

    settle.timeout.connect(function () { update(null); });
    cleanup.timeout.connect(function () {
        const id = pending;
        pending = null;
        if (id !== null) {
            update(id);
        }
    });
    options.configChanged.connect(function () {
        try {
            configure();
        } catch (error) {
            warn("Dynamic settings", error);
        }
    });
    configure();
}

if (typeof QTimer === "function" && typeof options !== "undefined" && options.configChanged) {
    try {
        startDynamicMode();
    } catch (error) {
        warn("Dynamic startup", error);
    }
}
