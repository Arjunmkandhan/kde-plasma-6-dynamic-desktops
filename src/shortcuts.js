// KGlobalAccel persists user bindings under these action IDs. Keep IDs stable.
let busy = false;

function warn(action, error) {
    console.warn("[Dynamic Desktops] " + action + ": " + String(error));
}

function bind(id, label, shortcut, operation) {
    function run() {
        if (busy) {
            return;
        }
        busy = true;
        try {
            operation();
        } catch (error) {
            warn(label, error);
        } finally {
            busy = false;
        }
    }

    try {
        if (registerShortcut(id, label, shortcut, run) === false) {
            warn(label, "Shortcut registration failed");
        }
    } catch (error) {
        warn(label, error);
    }
}

bind("DynamicDesktopsCreate", "Dynamic Desktops: Create and Enter",
    "Meta+Ctrl+Insert", createAndEnter);
bind("DynamicDesktopsRemove", "Dynamic Desktops: Remove Current",
    "Meta+Ctrl+Shift+Delete", removeAndReturn);
bind("DynamicDesktopsPrevious", "Dynamic Desktops: Previous Desktop",
    "Meta+Ctrl+Alt+Left", function () { navigate(-1); });
bind("DynamicDesktopsNext", "Dynamic Desktops: Next Desktop",
    "Meta+Ctrl+Alt+Right", function () { navigate(1); });
