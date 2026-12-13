// Convert the Qt list to ordinary JS values before KWin can invalidate a handle.
function snapshot() {
    const list = workspace.desktops;
    const active = workspace.currentDesktop;
    if (!list || !Number.isInteger(list.length) || list.length < 1 || !active) {
        throw Error("Desktop list or selection unavailable");
    }
    const ids = [];
    const handles = [];
    for (let i = 0; i < list.length; ++i) {
        const desktop = list[i];
        const id = desktop && desktop.id;
        if (typeof id !== "string" || !id || ids.indexOf(id) !== -1) {
            throw Error("Missing or duplicate desktop ID");
        }
        ids.push(id);
        handles.push(desktop);
    }
    const current = ids.indexOf(active.id);
    if (current === -1) {
        throw Error("Current desktop is absent from the list");
    }
    return { ids: ids, handles: handles, current: current };
}

function selectDesktop(state, id) {
    const index = state.ids.indexOf(id);
    if (index === -1) {
        throw Error("Target desktop is unavailable");
    }
    if (index !== state.current) {
        workspace.currentDesktop = state.handles[index];
        if (!workspace.currentDesktop || workspace.currentDesktop.id !== id) {
            throw Error("KWin did not activate the requested desktop");
        }
    }
}

function appendDesktop(before) {
    const position = before.ids.length;
    workspace.createDesktop(position, "");
    // createDesktop returns void, including when KWin rejects the request.
    const after = snapshot();
    if (after.ids.length !== position + 1 ||
            !sameOrder(after.ids.slice(0, position), before.ids)) {
        throw Error("No confirmed append. Check the desktop limit or other scripts");
    }
    return after;
}

function createAndEnter() {
    const after = appendDesktop(snapshot());
    selectDesktop(after, after.ids[after.ids.length - 1]);
}

function removeAndReturn() {
    const before = snapshot();
    const plan = removalPlan(before.ids, before.current);
    if (!plan) {
        return;
    }
    workspace.removeDesktop(before.handles[before.current]);
    const after = snapshot();
    if (!sameOrder(after.ids, plan.remaining)) {
        throw Error("KWin refused removal or the desktop order changed");
    }
    selectDesktop(after, plan.focus);
}

function flag(key) {
    const value = typeof readConfig === "function" && readConfig(key, false);
    return value === true || value === "true" || value === 1;
}

function navigate(step) {
    const state = snapshot();
    selectDesktop(state, neighbor(state.ids, state.current, step, flag("WrapAround")));
}

function settingNumber(key, fallback, min, max) {
    const value = Number(readConfig(key, fallback));
    return Number.isInteger(value) && value >= min && value <= max ? value : fallback;
}

function placementInProgress(windows) {
    if (typeof workspace.isEffectActive === "function" && workspace.isEffectActive("overview")) {
        return true;
    }
    for (let i = 0; i < windows.length; ++i) {
        if (windows[i].move || windows[i].resize) {
            return true;
        }
    }
    return false;
}
