"use strict";

function send(data) {
    callDBus("org.zeroneon.FX", "/FX", "org.zeroneon.FX", "Event", JSON.stringify(data));
}

// Coalesce high-rate mouse devices, including the last point before a stop.
const cursorTimer = new QTimer();
cursorTimer.interval = 15;
cursorTimer.singleShot = true;
cursorTimer.timeout.connect(() => {
    const p = workspace.cursorPos;
    send(["cursor", p.x, p.y]);
});
workspace.cursorPosChanged.connect(() => {
    if (!cursorTimer.active) cursorTimer.start();
});
workspace.currentDesktopChanged.connect((previous, current) => {
    const d = current || workspace.currentDesktop;
    send(["channel", workspace.desktops.indexOf(d) + 1, d.name]);
});
function windowEvent(w, kind) {
    if (!(w.normalWindow || w.dialog) || w.specialWindow || w.popupWindow ||
        /plasmashell|ksmserver|ksplashqml|kscreenlocker|zero-fx\b/i.test(w.resourceClass)) return;
    if (w.desktops.length && !w.desktops.includes(workspace.currentDesktop)) return;
    if (w.activities.length && !w.activities.includes(workspace.currentActivity)) return;
    if (w.width < 32 || w.height < 32) return;
    send([kind, w.x, w.y, w.width, w.height]);
}
function watch(w) {
    w.minimizedChanged.connect(() => {
        if (!w.deleted) windowEvent(w, w.minimized ? "beam" : "return");
    });
    w.closed.connect(() => {
        if (!w.minimized && !w.skipsCloseAnimation) windowEvent(w, "blast");
    });
}
workspace.windowAdded.connect(watch);
for (const w of workspace.windowList()) watch(w);
