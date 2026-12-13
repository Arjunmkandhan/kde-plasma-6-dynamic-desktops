// Keep decisions independent of KWin objects and display geometry.
function removalPlan(ids, currentIndex) {
    if (ids.length <= 1) {
        return null;
    }
    const focus = ids[currentIndex === 0 ? 1 : currentIndex - 1];
    const remaining = ids.slice();
    remaining.splice(currentIndex, 1);
    return { focus: focus, remaining: remaining };
}

function sameOrder(actual, expected) {
    return actual.length === expected.length &&
        expected.every(function (id, index) { return actual[index] === id; });
}

function neighbor(ids, index, step, wrap) {
    const next = index + step;
    if (next >= 0 && next < ids.length) {
        return ids[next];
    }
    return wrap ? ids[(next + ids.length) % ids.length] : ids[index];
}

function occupiedDesktops(ids, windows) {
    const used = new Set();
    if (!windows || !Number.isInteger(windows.length)) {
        throw Error("No trustworthy window list");
    }
    for (let i = 0; i < windows.length; ++i) {
        const win = windows[i];
        if (win && (win.dock || win.desktopWindow || win.onAllDesktops ||
                win.notification || win.criticalNotification || win.tooltip || win.deleted)) {
            continue;
        }
        const assigned = win && win.desktops;
        if (!assigned || !Number.isInteger(assigned.length) || !assigned.length) {
            throw Error("Window assignment is incomplete");
        }
        for (let j = 0; j < assigned.length; ++j) {
            const id = assigned[j].id;
            if (ids.indexOf(id) === -1) {
                throw Error("Window refers to an unknown desktop");
            }
            used.add(id);
        }
    }
    return used;
}

function cleanupIndex(state, owned, used, minimum) {
    const ids = state.ids;
    if (ids.length <= minimum) {
        return -1;
    }
    for (let i = ids.length - 1; i >= 0; --i) {
        if (i === state.current || !owned.has(ids[i]) || used.has(ids[i])) {
            continue;
        }
        // Removing the final spare is safe only when its predecessor is empty.
        if (i < ids.length - 1 || !used.has(ids[i - 1])) {
            return i;
        }
    }
    return -1;
}
