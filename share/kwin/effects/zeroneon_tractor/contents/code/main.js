"use strict";

function eligible(w) {
    return w.managed && (w.normalWindow || w.dialog) && !w.popupWindow &&
        !w.lockScreen && !w.outline && !w.specialWindow &&
        !/plasmashell|ksmserver|ksplashqml|kscreenlocker|zero-fx\b/i.test(w.windowClass);
}

function clearMotion(w) {
    if (w.zeroMotion) {
        cancel(w.zeroMotion);
        delete w.zeroMotion;
    }
}

function beam(w) {
    if (effects.hasActiveFullScreenEffect || !eligible(w) || w.deleted) return;
    clearMotion(w);
    const g = w.geometry;
    const cx = g.x + g.width / 2, cy = g.y + g.height / 2;
    // The same aperture is drawn by the overlay (logical pixels).
    const tx = Math.max(154, Math.min(displayWidth() - 154, cx));
    const ty = Math.max(110, Math.min(185, g.y + g.height * 0.11));
    const up = w.minimized;
    function path(type, a, b, curve) {
        return {type: type, from: up ? a : b, to: up ? b : a, curve: curve};
    }
    w.zeroMotion = animate({
        window: w, duration: animationTime(up ? 680 : 390), keepAlive: false,
        animations: [
            path(Effect.Size, {value1:g.width, value2:g.height}, {value1:14, value2:7},
                up ? QEasingCurve.InOutCubic : QEasingCurve.OutCubic),
            path(Effect.Translation, {value1:0, value2:0}, {value1:tx-cx, value2:ty-cy},
                up ? QEasingCurve.InOutQuad : QEasingCurve.OutCubic),
            path(Effect.Brightness, 1, 1.65, QEasingCurve.InOutQuad),
            path(Effect.Opacity, 1, 0, up ? QEasingCurve.InQuart : QEasingCurve.OutQuart)
        ]
    });
}

function watch(w) {
    w.minimizedChanged.connect(() => beam(w));
}
effects.windowAdded.connect(w => {
    watch(w);
    if (!eligible(w) || !w.visible || effects.hasActiveFullScreenEffect ||
        effect.isGrabbed(w, Effect.WindowAddedGrabRole)) return;
    w.zeroMotion = animate({
        window: w, duration: animationTime(195), curve: QEasingCurve.OutCubic,
        animations: [{type:Effect.Scale, from:0.93, to:1}, {type:Effect.Opacity, from:0, to:1}]
    });
});
effects.windowClosed.connect(w => {
    if (!eligible(w) || !w.visible || w.minimized || w.skipsCloseAnimation ||
        effects.hasActiveFullScreenEffect || !effect.grab(w, Effect.WindowClosedGrabRole)) return;
    clearMotion(w);
    animate({
        window: w, keepAlive: true, duration: animationTime(245), curve: QEasingCurve.InCubic,
        animations: [
            {type:Effect.Scale, from:1, to:0.045},
            {type:Effect.Brightness, from:1, to:1.85},
            {type:Effect.Opacity, from:1, to:0}
        ]
    });
});
for (const w of effects.stackingOrder) watch(w);
