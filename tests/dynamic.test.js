"use strict";

const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { test } = require("node:test");
const vm = require("node:vm");
const script = new vm.Script(readFileSync(process.argv[2], "utf8"));

function signal() {
    const callbacks = [];
    return {
        connect(fn) { callbacks.push(fn); },
        emit(...args) { callbacks.slice().forEach(fn => fn(...args)); }
    };
}

function setup(config = { DynamicMode: true }, existing = [{ id: "manual" }]) {
    const timers = new Set();
    let now = 0;
    let serial = 0;
    class Timer {
        constructor() { this.timeout = signal(); }
        start() { this.at = now + this.interval; timers.add(this); }
        stop() { timers.delete(this); }
    }
    function advance(ms = 250) {
        const end = now + ms;
        let iterations = 0;
        while (timers.size) {
            if (++iterations > 100) throw Error("Timer loop");
            const next = [...timers].sort((a, b) => a.at - b.at)[0];
            if (next.at > end) break;
            now = next.at;
            next.stop();
            next.timeout.emit();
        }
        now = end;
    }
    const windows = [];
    const warnings = [];
    const options = { configChanged: signal() };
    const workspace = {
        desktops: existing,
        currentDesktop: existing[0],
        currentDesktopChanged: signal(), desktopsChanged: signal(),
        windowAdded: signal(), windowRemoved: signal(),
        windowList() { return windows; },
        createDesktop(position) {
            const id = "auto" + (++serial);
            this.desktops.splice(position, 0, { id, name: id });
            this.desktopsChanged.emit();
        },
        removeDesktop(item) {
            assert.ok(item && item !== this.currentDesktop);
            this.desktops.splice(this.desktops.indexOf(item), 1);
            this.desktopsChanged.emit();
        },
    };
    function add(index, fields = {}) {
        const win = { desktops: [workspace.desktops[index]], desktopsChanged: signal(),
            onAllDesktops: false, ...fields };
        windows.push(win);
        workspace.windowAdded.emit(win);
        return win;
    }
    function move(win, index) {
        win.desktops = [workspace.desktops[index]];
        win.desktopsChanged.emit();
    }
    function close(win) {
        windows.splice(windows.indexOf(win), 1);
        workspace.windowRemoved.emit(win);
    }
    script.runInNewContext({
        workspace, options, QTimer: Timer, registerShortcut() { return true; },
        readConfig(name, fallback) { return config[name] ?? fallback; },
        console: { warn(text) { warnings.push(text); } },
    });
    return { workspace, warnings, timers, add, move, close, advance,
        configure(values) { Object.assign(config, values); options.configChanged.emit(); },
        ids() { return workspace.desktops.map(d => d.id); },
        visit(index) {
            workspace.currentDesktop = workspace.desktops[index];
            workspace.currentDesktopChanged.emit();
        },
    };
}

test("manual mode is idle until enabled, sticky and shell windows do not fill a desktop", () => {
    const s = setup({});
    s.add(0, { dock: true });
    s.add(0, { desktopWindow: true });
    s.add(0, { onAllDesktops: true, desktops: [] });
    s.advance();
    assert.equal(s.timers.size, 0);
    s.configure({ DynamicMode: true });
    s.advance();
    assert.deepEqual(s.ids(), ["manual"]);
    s.add(0, { minimized: true });
    s.add(0);
    s.advance();
    assert.deepEqual(s.ids(), ["manual", "auto1"]);
    assert.equal(s.workspace.currentDesktop.id, "manual");
    assert.equal(s.warnings.length, 0);
});

test("a delayed move into a cleanup candidate cancels its removal", () => {
    const s = setup();
    const w = s.add(0);
    s.advance();
    s.move(w, 1);
    s.advance();
    assert.deepEqual(s.ids(), ["manual", "auto1", "auto2"]);
    s.move(w, 0);
    s.advance(900);
    assert.equal(s.ids().length, 3);
    s.move(w, 1);
    s.advance(6000);
    assert.deepEqual(s.ids(), ["manual", "auto1", "auto2"]);
    s.close(w);
    s.advance(10000);
    assert.deepEqual(s.ids(), ["manual"]);
    assert.equal(s.warnings.length, 0);
});

test("minimum and active desktop survive cleanup, disabling cancels timers", () => {
    const s = setup({ DynamicMode: true, MinimumDesktops: 3, CleanupDelay: 1 });
    s.advance(1000);
    assert.equal(s.ids().length, 3);
    s.visit(1);
    s.configure({ MinimumDesktops: 1 });
    s.advance(4000);
    assert.deepEqual(s.ids(), ["manual", "auto1"]);
    s.visit(0);
    s.advance(250);
    s.configure({ DynamicMode: false });
    s.advance(5000);
    assert.equal(s.ids().length, 2);
    assert.equal(s.timers.size, 0);
});

test("manual, renamed and previous-session desktops stay untouched", () => {
    const s = setup({ DynamicMode: true, MinimumDesktops: 3 });
    s.advance(1000);
    s.workspace.desktops[1].name = "Keep me";
    s.workspace.desktops.push({ id: "manual2" });
    s.configure({ MinimumDesktops: 1 });
    s.advance(10000);
    assert.deepEqual(s.ids(), ["manual", "auto1", "manual2"]);
    const restart = setup({ DynamicMode: true }, s.workspace.desktops);
    restart.advance(10000);
    assert.deepEqual(restart.ids(), s.ids());
});

test("cleanup checks fresh occupancy even without a move signal", () => {
    const s = setup({ DynamicMode: true, MinimumDesktops: 2 });
    s.advance();
    const win = s.add(0, { onAllDesktops: true });
    s.configure({ MinimumDesktops: 1 });
    s.advance();
    // A missed move signal must never cause a now-occupied desktop to disappear.
    win.onAllDesktops = false;
    win.desktops = [s.workspace.desktops[1]];
    s.advance(7000);
    assert.ok(s.ids().includes("auto1"));
});

test("a compositor refusal does not create a retry loop", () => {
    const s = setup();
    let calls = 0;
    s.workspace.createDesktop = () => { calls++; };
    s.add(0);
    s.advance(5000);
    assert.equal(calls, 1);
    assert.equal(s.timers.size, 0);
    assert.equal(s.warnings.length, 1);
});

test("a window shared between desktops protects each placement", () => {
    const s = setup({ DynamicMode: true, MinimumDesktops: 2 });
    s.advance();
    s.add(0, { desktops: s.workspace.desktops.slice() });
    s.configure({ MinimumDesktops: 1 });
    s.advance(5000);
    assert.deepEqual(s.ids(), ["manual", "auto1", "auto2"]);
});

test("uncertain layout data defers cleanup until a trustworthy signal", () => {
    const s = setup({ DynamicMode: true, MinimumDesktops: 2 });
    s.advance();
    const w = s.add(0, { desktops: [{ id: "stale" }] });
    s.configure({ MinimumDesktops: 1 });
    s.advance(5000);
    assert.deepEqual(s.ids(), ["manual", "auto1"]);
    assert.ok(s.warnings.length > 0);
    s.close(w);
    s.advance(5000);
    assert.deepEqual(s.ids(), ["manual"]);
});

test("a grid gesture or an interactive move defers pending removal", () => {
    for (const mode of ["overview", "move"]) {
        const s = setup({ DynamicMode: true, MinimumDesktops: 2, CleanupDelay: 1 });
        s.advance();
        let active = true;
        s.workspace.isEffectActive = id => id === mode && active;
        const win = s.add(0, { onAllDesktops: true, move: mode === "move" });
        s.configure({ MinimumDesktops: 1 });
        s.advance(2500);
        assert.deepEqual(s.ids(), ["manual", "auto1"]);
        active = win.move = false;
        s.advance(3000);
        assert.deepEqual(s.ids(), ["manual"]);
    }
});

test("invalid settings cannot cause bulk creation or immediate removal", () => {
    const s = setup({ DynamicMode: true, MinimumDesktops: "50000", CleanupDelay: -1 });
    s.advance();
    assert.equal(s.ids().length, 1);
    s.configure({ MinimumDesktops: 2 });
    s.advance();
    s.configure({ MinimumDesktops: 0 });
    s.advance(2000);
    assert.equal(s.ids().length, 2);
    s.advance(2000);
    assert.equal(s.ids().length, 1);
});

test("newly enabled automation leaves a previous session's empty desktops intact", () => {
    const s = setup({ DynamicMode: true, MinimumDesktops: 2 });
    s.advance();
    s.configure({ DynamicMode: false });
    s.configure({ DynamicMode: true, MinimumDesktops: 1 });
    s.advance(10000);
    assert.deepEqual(s.ids(), ["manual", "auto1"]);
});
