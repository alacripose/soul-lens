// Soul Lens host: runs inside the stock shop item details tooltip.
//
// This script changes nothing visually in the main tooltip. It marks the card as
// the Soul Lens host, reads the hovered item name from the card, and shows/hides
// the separate Soul Lens secondary tooltip through Deadlock's own custom-layout
// tooltip overlay (`UIShowCustomLayoutTooltip` / `UIHideCustomLayoutTooltip`).
// The overlay layout is `panorama/layout/tooltips/soul_lens_overlay.xml`; it is
// placed by the game's tooltip manager beside this card, right if it fits else
// left. The stock card stays short.
(function () {
    "use strict";

    var OVERLAY_ID = "SoulLensOverlay";
    var OVERLAY_LAYOUT = "file://{resources}/layout/tooltips/soul_lens_overlay.xml";

    function log(text) {
        try { $.Msg("[soul-lens host] ", text); } catch (e) {}
    }

    function byId(root, id) {
        try { return root.FindChildTraverse(id); } catch (e) { return null; }
    }

    function text(panel) {
        try { return panel && panel.text ? String(panel.text) : ""; } catch (e) { return ""; }
    }

    function hasClass(panel, needle) {
        try { if (panel.HasClass && panel.HasClass(needle)) return true; } catch (e) {}
        try {
            var cls = panel.GetAttributeString ? (panel.GetAttributeString("class", "") || "") : "";
            return cls.toLowerCase().indexOf(String(needle).toLowerCase()) !== -1;
        } catch (e) { return false; }
    }

    function visible(node) {
        var panel = node;
        var up = 0;
        while (panel && up < 8) {
            if (hasClass(panel, "TooltipVisible")) return true;
            panel = panel.GetParent ? panel.GetParent() : null;
            up += 1;
        }
        return false;
    }

    function cardName(root) {
        var node = byId(root, "ModName");
        if (node) return text(node);
        var queue = [root];
        var seen = 0;
        while (queue.length && seen < 500) {
            var panel = queue.shift();
            seen += 1;
            if (hasClass(panel, "modname")) return text(panel);
            var children = 0;
            try { children = panel.GetChildCount ? panel.GetChildCount() : 0; } catch (e) { children = 0; }
            for (var c = 0; c < children; c += 1) {
                var kid = null;
                try { kid = panel.GetChild(c); } catch (e) { kid = null; }
                if (kid) queue.push(kid);
            }
        }
        return "";
    }

    var root = null;
    try { root = $.GetContextPanel(); } catch (e) { root = null; }
    if (!root) {
        log("no context panel; main tooltip untouched");
        return;
    }
    try { root.SetHasClass("SoulLensHost", true); } catch (e) {}

    var shown = false;

    function hide() {
        if (!shown) return;
        shown = false;
        try {
            $.DispatchEvent("UIHideCustomLayoutTooltip", root, OVERLAY_ID);
        } catch (e) {
            log("hide refused: " + String(e));
        }
    }

    function tick() {
        try {
            var name = cardName(root);
            if (visible(root) && name) {
                try { root.SetAttributeString("soullens-item", name); } catch (e) {}
                if (!shown) {
                    $.DispatchEvent("UIShowCustomLayoutTooltip", root, OVERLAY_ID, OVERLAY_LAYOUT);
                    shown = true;
                }
            } else {
                hide();
            }
            $.Schedule(0.1, tick);
        } catch (e) {
            log("tick refused: " + String(e));
            try { $.Schedule(0.1, tick); } catch (e2) {}
        }
    }

    try {
        $.Schedule(0.01, tick);
    } catch (e) {
        log("REFUSED: " + String(e) + "; main tooltip untouched");
    }
})();
