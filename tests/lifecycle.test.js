"use strict";

const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { test } = require("node:test");
const vm = require("node:vm");
const script = new vm.Script(readFileSync(process.argv[2], "utf8"));
const CREATE = "DynamicDesktopsCreate";
const REMOVE = "DynamicDesktopsRemove";

const PREVIOUS = "DynamicDesktopsPrevious";
const NEXT = "DynamicDesktopsNext";

function session(ids = ["a", "b", "c"], active = 1, overrides = {}, config = {}) {
    const desktops = ids.map(id => ({ id }));
    const warnings = [];
    const actions = new Map();
    const workspace = {
        desktops,
        currentDesktop: desktops[active],
        createDesktop(index, name) {
            this.desktops.splice(index, 0, { id: "new", name });
        },
        removeDesktop(desktop) {
            const index = this.desktops.indexOf(desktop);
            this.desktops.splice(index, 1);
            this.currentDesktop = this.desktops[Math.min(index, this.desktops.length - 1)];
            // A removed QObject must never be queried again.
            Object.defineProperty(desktop, "id", { get() { throw Error("stale handle"); } });
        },
        ...overrides,
    };
    script.runInNewContext({
        workspace,
        readConfig(key, fallback) { return config[key] ?? fallback; },
        console: { warn: message => warnings.push(message) },
        registerShortcut(id, label, keys, callback) {
            actions.set(id, { label, keys, callback });
            return true;
        },
    });
    return {
        workspace, warnings, actions,
        press(id) { actions.get(id).callback(); },
        ids() { return workspace.desktops.map(d => d.id); },
    };
}

test("loading registers four actions without changing the session", () => {
    const s = session();
    assert.deepEqual([...s.actions.keys()], [CREATE, REMOVE, PREVIOUS, NEXT]);
    assert.deepEqual(s.ids(), ["a", "b", "c"]);
    assert.equal(s.workspace.currentDesktop.id, "b");
    assert.equal(s.warnings.length, 0);
});

test("create appends using the system name and focuses the actual new desktop", () => {
    const s = session();
    s.press(CREATE);
    assert.deepEqual(s.ids(), ["a", "b", "c", "new"]);
    assert.equal(s.workspace.currentDesktop, s.workspace.desktops[3]);
    assert.equal(s.workspace.currentDesktop.name, "");
    assert.equal(s.warnings.length, 0);
});

for (const [active, remaining, focus] of [
    [0, ["b", "c"], "b"],
    [1, ["a", "c"], "a"],
    [2, ["a", "b"], "b"],
]) {
    test("remove at index " + active + " focuses " + focus, () => {
        const s = session(undefined, active);
        s.press(REMOVE);
        assert.deepEqual(s.ids(), remaining);
        assert.equal(s.workspace.currentDesktop.id, focus);
        assert.equal(s.warnings.length, 0);
    });
}

test("repeat removal cannot delete the only remaining desktop", () => {
    const s = session(["a", "b"], 1);
    s.press(REMOVE);
    s.press(REMOVE);
    assert.deepEqual(s.ids(), ["a"]);
    assert.equal(s.workspace.currentDesktop.id, "a");
    assert.equal(s.warnings.length, 0);
});

test("external reordering and fresh wrappers are resolved by desktop ID", () => {
    const s = session();
    s.workspace.desktops.reverse();
    s.workspace.currentDesktop = { id: "b" };
    s.press(REMOVE);
    assert.deepEqual(s.ids(), ["c", "a"]);
    assert.equal(s.workspace.currentDesktop.id, "c");
    assert.equal(s.warnings.length, 0);
});

test("a refused create or remove never causes a speculative focus change", () => {
    const s = session(undefined, 0, { createDesktop() {}, removeDesktop() {} });
    s.press(CREATE);
    s.press(REMOVE);
    assert.equal(s.workspace.currentDesktop.id, "a");
    assert.equal(s.warnings.length, 2);
});

test("an unexpected concurrent layout change cancels follow-up focus", () => {
    const s = session(undefined, 0, {
        createDesktop() { this.desktops.unshift({ id: "elsewhere" }); },
    });
    s.press(CREATE);
    assert.equal(s.workspace.currentDesktop.id, "a");
    assert.equal(s.warnings.length, 1);
});

test("inconsistent desktop data blocks writes", () => {
    for (const ids of [[], ["a", "a"], ["a", ""], ["a", "b"]]) {
        const s = session(ids, 0, { currentDesktop: { id: "missing" } });
        s.press(REMOVE);
        s.press(CREATE);
        assert.deepEqual(s.ids(), ids);
        assert.equal(s.warnings.length, 2);
    }
});

test("malformed IDs are rejected even when the current ID exists", () => {
    for (const ids of [["a", "a"], ["a", ""], ["a", null]]) {
        const s = session(ids, 0);
        s.press(REMOVE);
        assert.deepEqual(s.ids(), ids);
        assert.equal(s.warnings.length, 1);
    }
});

test("missing method and thrown errors stay local to the failed action", () => {
    for (const createDesktop of [undefined, () => { throw Error("API failed"); }]) {
        const s = session(undefined, 1, { createDesktop });
        s.press(CREATE);
        assert.equal(s.warnings.length, 1);
        s.press(REMOVE);
        assert.deepEqual(s.ids(), ["a", "c"]);
    }
});

test("a nested shortcut cannot modify an operation in progress", () => {
    const s = session(undefined, 1, {
        createDesktop() {
            s.press(REMOVE);
            this.desktops.push({ id: "new" });
        },
    });
    s.press(CREATE);
    assert.deepEqual(s.ids(), ["a", "b", "c", "new"]);
    assert.equal(s.workspace.currentDesktop.id, "new");
});

test("missing shortcut support is reported without throwing at startup", () => {
    const warnings = [];
    script.runInNewContext({ console: { warn: message => warnings.push(message) } });
    assert.ok(warnings.length > 0);
});

test("navigation follows the current list, including after reordering", () => {
    const s = session();
    s.press(NEXT);
    assert.equal(s.workspace.currentDesktop.id, "c");
    s.workspace.desktops = [s.workspace.desktops[1], s.workspace.desktops[0], s.workspace.desktops[2]];
    s.press(PREVIOUS);
    assert.equal(s.workspace.currentDesktop.id, "a");
});

test("boundaries stop by default and honor live wrap changes in both directions", () => {
    const config = {};
    const s = session(["a", "b"], 0, {}, config);
    s.press(PREVIOUS);
    assert.equal(s.workspace.currentDesktop.id, "a");
    config.WrapAround = true;
    s.press(PREVIOUS);
    assert.equal(s.workspace.currentDesktop.id, "b");
    config.WrapAround = "false";
    s.press(NEXT);
    assert.equal(s.workspace.currentDesktop.id, "b");
    config.WrapAround = "true";
    s.press(NEXT);
    assert.equal(s.workspace.currentDesktop.id, "a");
    assert.equal(s.warnings.length, 0);
});

test("one desktop is stable even with wrapping enabled", () => {
    const s = session(["a"], 0, {}, { WrapAround: true });
    s.press(PREVIOUS);
    s.press(NEXT);
    assert.equal(s.workspace.currentDesktop.id, "a");
    assert.equal(s.warnings.length, 0);
});
