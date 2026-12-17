// Soul Lens: fill the separate secondary tooltip shown beside the stock item card.
//
// This file is included by panorama/layout/tooltips/soul_lens_overlay.xml, loaded
// through Deadlock's own custom-layout tooltip overlay. It never changes the stock
// card: it finds the visible host card (`SoulLensHost`, marked by soul_lens_host.js)
// and renders the Soul Lens sections in its own overlay panel beside it.
//
// What it reads, in order:
//   1. the card itself (`#ModView`) - item name and price, live values
//   2. the SoulLensData global, baked by tools/ingest.py - weapon terms, per-hero
//      measured WPA and purchase times, and Statlocker's per-hero ranking
//   3. the open shop, when it can be found - the hero the header names, and the
//      hovered item's place in the shop's own recommended list (`#ShopModsRecommended`)
//   4. the baked interactions catalogue (`data.interactions`) - the hovered item's
//      own scaling entries and the abilities its granted stats feed, live build only
//
// Every tile carries the source of its number. A number that a source cannot
// answer for is a sentence in the tile, never a zero or a blank, and never another
// item's or another hero's number.
(function () {
    "use strict";

    function log(text) {
        try { $.Msg("[soul-lens] ", text); } catch (e) {}
    }

    function normalize(name) {
        return String(name || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").replace(/^\s+|\s+$/g, "");
    }

    function data() {
        // Panorama's global object is not `window`; the baked file declares a bare
        // global and the browser witness also attaches it to window.
        try { if (typeof SoulLensData !== "undefined" && SoulLensData) return SoulLensData; } catch (e) {}
        try { return window.SoulLensData || null; } catch (e) { return null; }
    }

    // The installed build is stamped by tools/stamp_build.py at install time:
    // Panorama has no build API and cannot read steam.inf, and the install is the
    // one place that file is readable. A missing stamp is a refusal, not a guess.
    function liveBuild() {
        try { if (typeof SoulLensLiveBuild !== "undefined" && SoulLensLiveBuild) return String(SoulLensLiveBuild); } catch (e) {}
        try { return window.SoulLensLiveBuild ? String(window.SoulLensLiveBuild) : ""; } catch (e) { return ""; }
    }

    // Weapon terms belong to a build. The current bake is the build the ingest ran
    // on; any other installed build must have its own archived snapshot
    // (tools/terms_archive.py) or the terms are withheld. WPA and purchase times
    // are match measurements, not build contents, so they still draw.
    function termsFor(document, live) {
        if (!live) return { refusal: "installed build not stamped; run install.ps1" };
        if (!document.build) return { refusal: "bake build unknown" };
        if (document.build === live) return { terms: document.items || {}, build: live };
        var archived = document.term_builds ? document.term_builds[live] : null;
        if (archived) return { terms: archived, build: live };
        return { refusal: "no terms baked for build " + live, baked: document.build };
    }

    function text(panel) {
        try { return panel && panel.text ? String(panel.text) : ""; } catch (e) { return ""; }
    }

    function byId(root, id) {
        try { return root.FindChildTraverse(id); } catch (e) { return null; }
    }

    function hasClass(panel, needle) {
        // Panorama panels expose HasClass; GetAttributeString is not a panel method and
        // silently returned nothing, which is why hero detection never matched.
        try { if (panel.HasClass && panel.HasClass(needle)) return true; } catch (e) {}
        try {
            var cls = panel.GetAttributeString ? (panel.GetAttributeString("class", "") || "") : "";
            return cls.toLowerCase().indexOf(String(needle).toLowerCase()) !== -1;
        } catch (e) { return false; }
    }

    function kids(panel) {
        var out = [];
        var count = 0;
        try { count = panel.GetChildCount ? panel.GetChildCount() : 0; } catch (e) { count = 0; }
        for (var i = 0; i < count; i += 1) {
            var kid = null;
            try { kid = panel.GetChild(i); } catch (e) { kid = null; }
            if (kid) out.push(kid);
        }
        return out;
    }

    // Every descendant of `panel` carrying `needle`, in tree order. Panorama's own
    // class lookup is exact and cheap, so it is tried first; the bounded walk is the
    // fallback for the browser witness and for a class spelled another way.
    function collect(panel, needle) {
        if (!panel) return [];
        try {
            var hits = panel.FindChildrenWithClassTraverse ? panel.FindChildrenWithClassTraverse(needle) : null;
            if (hits && hits.length) return hits;
        } catch (e) {}
        var out = [];
        var queue = [panel];
        var seen = 0;
        while (queue.length && seen < 4000) {
            var node = queue.shift();
            seen += 1;
            if (hasClass(node, needle)) out.push(node);
            var next = kids(node);
            for (var i = 0; i < next.length; i += 1) queue.push(next[i]);
        }
        return out;
    }

    // The card's name label is `.modName`; the price is `#ItemCost`. Both sit under
    // #ModView in the stock layout, and both are re-written when the card is reused
    // for the next hovered item, so they are read every tick rather than cached.
    function readCard(root) {
        var view = byId(root, "ModView") || byId(root, "CitadelTooltipModDetails") || root;
        // The details tooltip names the item `#ModName`; the hover card names it
        // `.modName`. Both are read here so the same script serves either layout.
        var nameNode = byId(view, "ModName") || byId(root, "ModName");
        var queue = [view];
        var seen = 0;
        while (queue.length && !nameNode && seen < 120) {
            var panel = queue.shift();
            seen += 1;
            if (hasClass(panel, "modname")) nameNode = panel;
            var next = kids(panel);
            for (var i = 0; i < next.length; i += 1) queue.push(next[i]);
        }
        var name = text(nameNode);
        if (!name) {
            try {
                name = view.mod_name ? String(view.mod_name) : "";
            } catch (e) { name = ""; }
        }
        var costNode = byId(view, "ItemCost") || byId(root, "ItemCost") || byId(view, "ModCost");
        if (!costNode) {
            var costQueue = [view];
            var costSeen = 0;
            while (costQueue.length && !costNode && costSeen < 120) {
                var costPanel = costQueue.shift();
                costSeen += 1;
                if (hasClass(costPanel, "modcost")) costNode = costPanel;
                var costKids = kids(costPanel);
                for (var ci = 0; ci < costKids.length; ci += 1) costQueue.push(costKids[ci]);
            }
        }
        var cost = 0;
        try { cost = parseInt(String(text(costNode)).replace(/[^0-9]/g, ""), 10) || 0; } catch (e) { cost = 0; }
        return { name: name, cost: cost };
    }

    function clock(seconds) {
        var s = Math.round(Number(seconds) || 0);
        if (s <= 0) return "";
        var m = Math.floor(s / 60);
        var rest = s % 60;
        return m + ":" + (rest < 10 ? "0" + rest : String(rest));
    }

    // WPA is a percentage-point figure; below one point the first decimal would
    // read as zero, so it keeps two.
    function points(value) {
        var number = Number(value);
        if (!isFinite(number)) return String(value);
        var digits = Math.abs(number) < 10 ? 2 : 1;
        var sign = number > 0 ? "+" : (number < 0 ? "" : "+");
        return sign + number.toFixed(digits);
    }

    function commas(value) {
        return String(value).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
    }

    function escapeHtml(value) {
        return String(value == null ? "" : value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
    }

    function span(className, value) {
        return '<span class="' + className + '">' + escapeHtml(value) + "</span>";
    }

    // A tooltip is its own popup tree, and the shop is not an ancestor of the card
    // but the outermost panel this context can see. Both the hero label and the
    // recommended list are found from there.
    function outerPanel() {
        try {
            var node = $.GetContextPanel();
            var outer = node;
            var up = 0;
            while (node && up < 60) {
                outer = node;
                node = node.GetParent ? node.GetParent() : null;
                up += 1;
            }
            return outer;
        } catch (e) { return null; }
    }

    // The main tooltip card marks itself `SoulLensHost` when soul_lens_host.js runs.
    // It is a sibling under the outermost UI panel, not an ancestor of this overlay.
    function findHost() {
        var outer = outerPanel();
        if (!outer) return null;
        try {
            var hits = outer.FindChildrenWithClassTraverse ? outer.FindChildrenWithClassTraverse("SoulLensHost") : null;
            if (hits && hits.length) return hits[0];
        } catch (e) {}
        var queue = [outer];
        var seen = 0;
        while (queue.length && seen < 8000) {
            var panel = queue.shift();
            seen += 1;
            if (hasClass(panel, "SoulLensHost")) return panel;
            var next = kids(panel);
            for (var i = 0; i < next.length; i += 1) queue.push(next[i]);
        }
        return null;
    }

    // The hero's name is a *class* (`HeroFavoritesHeaderLabel`) in the shop layout, not
    // an id, and it reads "<Hero>'s Recommended Mods".
    function heroName() {
        var outer = outerPanel();
        if (!outer) return "";
        try {
            var hits = outer.FindChildrenWithClassTraverse ? outer.FindChildrenWithClassTraverse("HeroFavoritesHeaderLabel") : null;
            if (hits && hits.length) {
                var hitText = text(hits[0]);
                if (hitText) {
                    var hitMatch = hitText.match(/^(.+?)'s /);
                    return hitMatch ? hitMatch[1] : hitText;
                }
            }
        } catch (e) {}
        var queue = [outer];
        var seen = 0;
        while (queue.length && seen < 6000) {
            var panel = queue.shift();
            seen += 1;
            if (hasClass(panel, "HeroFavoritesHeaderLabel")) {
                var raw = text(panel);
                if (raw) {
                    var match = raw.match(/^(.+?)'s /);
                    return match ? match[1] : raw;
                }
            }
            var next = kids(panel);
            for (var i = 0; i < next.length; i += 1) queue.push(next[i]);
        }
        return "";
    }

    // The shop's own recommendation list. `citadel_hud_hero_shop.xml` puts it at
    // `#ShopModsRecommended`; the hero-build editor is a different panel and is not
    // read here. Each entry is a `CitadelShopMod` (`mod_view`) carrying a `.modName`
    // label, and the item's place in that list is the shop's own ordering.
    function shopRecommendation(itemName) {
        if (!itemName) return { value: "" };
        var outer = outerPanel();
        if (!outer) return { refusal: "no shop" };
        var list = byId(outer, "ShopModsRecommended");
        if (!list) return { refusal: "no list" };
        var entries = collect(list, "mod_view");
        var names = [];
        for (var i = 0; i < entries.length; i += 1) {
            var labels = collect(entries[i], "modName");
            var name = labels.length ? text(labels[0]) : "";
            var key = normalize(name);
            if (key && names.indexOf(key) === -1) names.push(key);
        }
        if (!names.length) return { refusal: "no list" };
        var index = names.indexOf(normalize(itemName));
        if (index === -1) return { refusal: "not listed" };
        return { value: "#" + (index + 1) + "/" + names.length };
    }

    // Which WPA the section may print: statlocker's when its keyed answer carried
    // the item, otherwise the measured one for this hero, and otherwise the reason
    // the measured one is not there.
    function wpaReading(document, hero, heroRow, key, row, cost) {
        var sources = document.sources || {};
        var sl = sources["statlocker"] || {};
        if (sl.state === "read" && row && typeof row.wpa === "number") {
            return {
                source: "sl",
                value: row.wpa,
                matches: null,
                minimum: null,
                ratio: cost && row.wpa > 0 ? Math.round(cost / row.wpa) : null,
            };
        }
        if (!hero) {
            return { refusal: "no hero", source: "api" };
        }
        if (!heroRow) {
            return { refusal: "no hero rows", source: "api" };
        }
        var measured = heroRow.wpa ? heroRow.wpa[key] : null;
        if (!measured) {
            return { refusal: "no item row", source: "api" };
        }
        var minimum = (document.model && document.model.min_matches) || 0;
        if (measured.matches < minimum) {
            return { refusal: measured.matches + "m<" + minimum, source: "api",
                     matches: measured.matches, minimum: minimum };
        }
        return {
            source: "dl-api",
            value: measured.wpa,
            matches: measured.matches,
            minimum: minimum,
            ratio: cost && measured.wpa > 0 ? Math.round(cost / measured.wpa) : null,
        };
    }

    // Souls paid per one percentage point of the effect, and the unit says so:
    // a small measured effect gives a large price per point (a bad-value signal),
    // which read as a payout when the unit was only implied.
    function ratio(cost, gain) {
        if (!cost || !gain || gain <= 0) return "";
        return perPoint(cost, gain) + " souls / +1%";
    }

    function perPoint(cost, gain) {
        if (!cost || !gain || gain <= 0) return "";
        var souls = cost / gain;
        var shown = souls >= 1000 ? (souls / 1000).toFixed(1) + "k" : String(Math.round(souls));
        return shown;
    }

    // Statlocker's own per-hero ranking, baked by tools/ingest.py from the endpoint its
    // hero page calls. The rank is a place in that hero's table, the percentage is the
    // share of that hero's analyzed matches that bought the item. A source that did not
    // answer says so; an item it did not rank says that instead.
    function slReading(document, hero, heroRow, key) {
        var source = (document.sources && document.sources["statlocker-ranks"]) || null;
        if (!source || source.state !== "read") return { refusal: "unavailable" };
        if (!hero) return { refusal: "no hero" };
        if (!heroRow) return { refusal: "no hero rows" };
        var row = heroRow.sl ? heroRow.sl[key] : null;
        if (!row) return { refusal: "not listed" };
        return {
            value: "#" + row.rank + "/" + row.of,
            rank: row.rank,
            of: row.of,
            pick: typeof row.pick === "number" ? row.pick : null,
        };
    }

    function pickText(value) {
        if (typeof value !== "number") return "";
        // A pick rate under ten percent keeps a decimal: rounding 1.27% to "1%" erases the
        // difference between a niche item and one nobody buys.
        return (value < 10 ? value.toFixed(1) : String(Math.round(value))) + "% picked";
    }

    function sourceName(source) {
        return source === "sl" || source === "statlocker" ? "statlocker" : "dl-api";
    }

    // The passive section reads as one block: a header, a sentence that states the
    // headline, and tiles that hold the numbers. A tile is collapsed only when it
    // has nothing to say; a refusal is a tile value, never a blank.
    function setTile(tile, valueNode, noteNode, value, note, has, tone) {
        if (valueNode) valueNode.text = value || "";
        if (noteNode) noteNode.text = note || "";
        if (!tile) return;
        try {
            tile.SetHasClass("SoulLensHidden", !has);
            tile.SetHasClass("SoulLensGain", tone === "gain");
            tile.SetHasClass("SoulLensLoss", tone === "loss");
            tile.SetHasClass("SoulLensRefused", tone === "refused");
        } catch (e) {}
    }

    function setBlock(block, visible) {
        if (!block) return;
        try { block.SetHasClass("SoulLensHidden", !visible); } catch (e) {}
    }

    function tileParts(block, id) {
        return {
            tile: byId(block, id + "Tile"),
            value: byId(block, id),
            note: byId(block, id + "Note"),
        };
    }

    function clearTile(block, id) {
        var parts = tileParts(block, id);
        setTile(parts.tile, parts.value, parts.note, "", "", false, "");
    }

    // A property cell from the bake, looked up by its game key. The expanded block
    // reads the same keys the card's own rows name, so a value here can be matched to
    // the stock row above it instead of becoming a second, unrelated number.
    function propValue(row, key) {
        var list = (row && row.props) || [];
        for (var i = 0; i < list.length; i += 1) {
            if (list[i].k === key) return Number(list[i].v);
        }
        return null;
    }

    function property(row, key) {
        var list = (row && row.props) || [];
        for (var i = 0; i < list.length; i += 1) {
            if (list[i].k === key) return list[i];
        }
        return null;
    }

    // The effective lines are hero base plus this item, never a bare item percentage
    // pretending to be a total. A stat whose base the bake does not carry is not
    // invented: the line is skipped and the property rows below still name it.
    function effectiveLines(row, heroRow) {
        var lines = [];
        if (!row || !heroRow) return lines;
        var base = heroRow.base || {};
        var bonusHealth = propValue(row, "BonusHealth") || 0;
        var baseHealth = propValue(row, "BonusBaseHealth") || 0;
        var healthPct = propValue(row, "BonusHealthPercent") || 0;
        if (typeof base.health === "number" && (bonusHealth || baseHealth || healthPct)) {
            lines.push({ l: "Max Health",
                v: String(Math.round(base.health * (1 + healthPct / 100) + bonusHealth + baseHealth)),
                n: "base " + base.health + " · this item" });
        }
        var meleePct = propValue(row, "BonusMeleeDamagePercent") || 0;
        var heavyFlat = propValue(row, "BonusHeavyMeleeDamage") || 0;
        if (typeof base.light === "number" && meleePct) {
            lines.push({ l: "Light Melee", v: String(Math.round(base.light * (1 + meleePct / 100))),
                n: "base " + base.light + " · +" + meleePct + "%" });
        }
        if (typeof base.heavy === "number" && (meleePct || heavyFlat)) {
            lines.push({ l: "Heavy Melee", v: String(Math.round(base.heavy * (1 + meleePct / 100) + heavyFlat)),
                n: "base " + base.heavy + " · this item" });
        }
        var regen = propValue(row, "BonusHealthRegen") || 0;
        if (typeof base.regen === "number" && regen) {
            lines.push({ l: "Health Regen", v: (base.regen + regen).toFixed(1) + "/s",
                n: "base " + base.regen + "/s · this item" });
        }
        // Weapon damage, fire rate and spirit are already property rows below, with
        // their own per-point price. Repeating them here as "effective" lines would
        // print one item number twice under two labels; only stats that need the
        // hero's base to mean anything are derived above.
        if (row.dps > 0) {
            lines.push({ l: "Effective DPS", v: "×" + (1 + row.dps / 100).toFixed(2),
                n: "standing · base ×1.00" });
        }
        return lines.slice(0, 6);
    }

    function setImage(panel, path) {
        if (!panel || !path) return;
        try { if (panel.SetImage) { panel.SetImage(path); return; } } catch (e) {}
        try { panel.style.backgroundImage = 'url("' + path + '")'; } catch (e) {}
    }

    function setRowVisible(panel, visible) {
        if (!panel) return;
        try { panel.SetHasClass("SoulLensHidden", !visible); } catch (e) {}
    }

    // Panorama's JS predates String.repeat; three glyphs is a lookup, not a loop.
    function arrowGlyphs(side, count) {
        var glyph = side === "Good" ? "▲" : "▼";
        return glyph + (count >= 2 ? glyph : "") + (count >= 3 ? glyph : "");
    }

    // The expanded block: effective stats first (hero base plus this item), then every
    // labelled property the item carries, with its own per-point price when it has one.
    // One auto-sized Label carries the whole table: nested fixed-size stat rows were
    // the source of both the zero-height heading and the colliding value columns.
    function renderDetail(block, row, heroRow, cost) {
        var node = byId(block, "SoulLensDetailText");
        var heading = byId(block, "SoulLensDetail");
        if (!row) {
            if (node) node.text = "";
            setBlock(heading, false);
            setBlock(node, false);
            return;
        }
        var lines = effectiveLines(row, heroRow);
        var props = (row && row.props) || [];
        var rows = [];
        for (var i = 0; i < lines.length; i += 1) {
            rows.push(span("SoulLensStatName", lines[i].l) + " " +
                span("SoulLensStatValue", lines[i].v) + " " +
                span("SoulLensStatNote", lines[i].n));
        }
        var pairs = [];
        for (var p = 0; p < props.length; p += 1) {
            var prop = props[p];
            pairs.push(span("SoulLensStatName", prop.label) + " " +
                span("SoulLensStatValue", String(prop.v) + (prop.post || "")));
        }
        var packed = [];
        for (var q = 0; q < pairs.length; q += 2) {
            packed.push(pairs[q] + (pairs[q + 1] ? "   ·   " + pairs[q + 1] : ""));
        }
        var html = rows.concat(packed).join("<br/>");
        if (node) node.text = html;
        setBlock(heading, html !== "");
        setBlock(node, html !== "");
        if (html === "" && row) log("detail refused: item carries no labelled property");
        void cost;
    }

    // The item's target-only properties. The target is the player's current imbue,
    // not a baked choice: the live bake has no per-hero imbue slot, and the game card
    // owns the actual target icon, so this block names the numbers that land on the
    // target without inventing an ability or a slot.
    function renderImbue(block, key, row) {
        var heading = byId(block, "SoulLensImbue");
        var name = byId(block, "SoulLensImbueName");
        var note = byId(block, "SoulLensImbueNote");
        var target = byId(block, "SoulLensImbueTarget");
        if (!row || !row.imbue) {
            setBlock(heading, false);
            setBlock(name, false);
            setBlock(target, false);
            setBlock(note, false);
            return;
        }
        setBlock(heading, true);
        setBlock(name, true);
        setBlock(target, true);
        setBlock(note, true);
        if (name) name.text = "The ability you imbue";
        if (note) note.text = "target-only stats · live item asset";
        var stats = (row.target_stats || []).slice(0, 3);
        if (target) {
            target.text = stats.length ? stats.map(function (item) {
                return item.label + " " + item.v + (item.post || "");
            }).join(" · ") : "no target-only properties";
        }
    }

    // Two tiers, each up to three heroes, each hero with up to three arrows: the
    // arrow count is the hero's place in that tier, so the strongest matchup is three
    // arrows. The lift and its source are in the tooltip line above, not hidden.
    function renderMatch(block, key, hero, heroRow) {
        var wrap = byId(block, "SoulLensMatch");
        if (!wrap) return;
        if (!hero) {
            setBlock(wrap, false);
            setBlock(byId(block, "SoulLensMatchNote"), false);
            setBlock(byId(block, "SoulLensGoodRow"), false);
            setBlock(byId(block, "SoulLensBadRow"), false);
            return;
        }
        setBlock(wrap, true);
        var note = byId(block, "SoulLensMatchNote");
        setBlock(note, true);
        var pair = heroRow && heroRow.match ? heroRow.match[key] : null;
        if (!pair) {
            if (note) note.text = "no matchup rows for " + hero + " · live item-stats";
            // The block keeps the head (it carries the refusal) and collapses both
            // tiers, so a hero with no rows does not leave 92px of empty icon wells.
            try { wrap.SetHasClass("SoulLensMatchEmpty", true); } catch (e) {}
            for (var side = 0; side < 2; side += 1) {
                setBlock(byId(block, side ? "SoulLensBadRow" : "SoulLensGoodRow"), false);
                for (var slot = 1; slot <= 3; slot += 1) {
                    setBlock(byId(block, (side ? "SoulLensBad" : "SoulLensGood") + slot), false);
                }
            }
            return;
        }
        try { wrap.SetHasClass("SoulLensMatchEmpty", false); } catch (e) {}
        setBlock(byId(block, "SoulLensGoodRow"), true);
        setBlock(byId(block, "SoulLensBadRow"), true);
        if (note) note.text = "win-rate lift vs enemy · live item-stats";
        var groups = [["Good", pair.g || []], ["Bad", pair.b || []]];
        for (var g = 0; g < groups.length; g += 1) {
            var prefix = groups[g][0];
            var entries = groups[g][1];
            for (var index = 1; index <= 3; index += 1) {
                var cell = byId(block, "SoulLens" + prefix + index);
                var entry = entries[index - 1];
                setBlock(cell, !!entry);
                if (!cell || !entry) continue;
                setImage(byId(cell, "SoulLens" + prefix + index + "Icon"), entry.i);
                var arrow = byId(cell, "SoulLens" + prefix + index + "Arrow");
                if (arrow) {
                    var count = 3 - (index - 1);
                    arrow.text = arrowGlyphs(prefix, count);
                    try {
                        arrow.SetHasClass("SoulLensUp", prefix === "Good");
                        arrow.SetHasClass("SoulLensDown", prefix === "Bad");
                    } catch (e) {}
                }
                try { cell.SetAttributeString("hint", entry.n + " · " + entry.l.toFixed(1) + "pp lift over " + entry.m + " matches"); } catch (e) {}
            }
        }
    }

    // Hidden stat interactions. Incoming entries are the hovered item's own
    // scaling properties. Outgoing entries are the current hero's signature
    // ability scalings (and hero-level scaling stats) fed by the stats this item
    // grants, plus the transcript-backed Magic Carpet flight edges. Entries are
    // grouped per target: `Target · Source stat → Property ↑, Property ↓ · [source]`.
    function interactionLine(group) {
        var parts = [];
        for (var s = 0; s < group.stats.length; s += 1) {
            var stat = group.stats[s];
            var props = [];
            for (var p = 0; p < stat.props.length; p += 1) {
                var prop = stat.props[p];
                var label = prop.label + (prop.tier ? " (T" + prop.tier + ")" : "");
                var cls = prop.dir === "down" ? "SoulLensDown" : "SoulLensUp";
                props.push(span(cls, label + (prop.dir === "down" ? " ↓" : " ↑")));
            }
            parts.push(span("SoulLensIxStat", stat.label) + " → " + props.join(", "));
        }
        var ref = group.evidence ? " " + span("SoulLensIxRef", "[" + group.evidence + "]") : "";
        return span("SoulLensIxTarget", group.target) + " · " + parts.join(" · ") + ref;
    }

    function groupInteractions(entries) {
        var order = [];
        var groups = {};
        for (var i = 0; i < entries.length; i += 1) {
            var entry = entries[i];
            if (!entry || !entry.stat_label || !entry.owner_name || !entry.dir) continue;
            var target = String(entry.owner_name);
            var evidence = String(entry.evidence || "");
            var gkey = String(entry.owner || target) + "|" + evidence;
            var group = groups[gkey];
            if (!group) {
                group = { target: target, evidence: evidence, stats: [], byStat: {} };
                groups[gkey] = group;
                order.push(group);
            }
            var stat = group.byStat[entry.stat_label];
            if (!stat) {
                stat = { label: entry.stat_label, props: [], seen: {} };
                group.byStat[entry.stat_label] = stat;
                group.stats.push(stat);
            }
            var pkey = String(entry.prop_label || entry.prop || "") + "|" + entry.dir + "|" + (entry.tier || "");
            if (!stat.seen[pkey]) {
                stat.seen[pkey] = true;
                stat.props.push({
                    label: String(entry.prop_label || entry.prop || entry.stat_label),
                    dir: entry.dir,
                    tier: entry.tier || 0,
                });
            }
        }
        var lines = [];
        for (var g = 0; g < order.length; g += 1) lines.push(interactionLine(order[g]));
        return lines;
    }

    function renderInteractions(block, key, hero, document) {
        var heading = byId(block, "SoulLensIx");
        var note = byId(block, "SoulLensIxNote");
        var node = byId(block, "SoulLensIxText");
        if (!heading && !node) return;
        function clear() {
            setBlock(heading, false);
            setBlock(note, false);
            setBlock(node, false);
            if (node) node.text = "";
        }
        function refusal(message) {
            if (node) node.text = span("SoulLensIxRef", "refused: " + message);
            if (note) note.text = "";
            setBlock(heading, true);
            setBlock(note, false);
            setBlock(node, true);
        }
        var ix = document && document.interactions ? document.interactions : null;
        if (!ix || !ix.items || !ix.heroes) { refusal("no hidden interactions baked"); return; }
        var live = liveBuild();
        if (!live) { refusal("installed build not stamped; hidden interactions withheld"); return; }
        if (String(ix.build) !== String(live)) {
            refusal("no hidden interactions baked for build " + live + " (baked " + (ix.build || "unknown") + ")");
            return;
        }
        var item = ix.items[key] || null;
        if (!item) { refusal("no hidden interactions row for this item"); return; }
        var entries = [];
        var incoming = item.incoming || [];
        for (var i = 0; i < incoming.length; i += 1) entries.push(incoming[i]);
        var grants = item.grants || {};
        var granted = [];
        for (var statKey in grants) {
            if (Object.prototype.hasOwnProperty.call(grants, statKey)) granted.push(statKey);
        }
        var heroBlock = normalize(hero) && ix.heroes ? ix.heroes[normalize(hero)] : null;
        if (heroBlock) {
            var abilities = heroBlock.abilities || [];
            for (var a = 0; a < abilities.length; a += 1) {
                var abEntries = abilities[a].entries || [];
                for (var b = 0; b < abEntries.length; b += 1) {
                    if (granted.indexOf(abEntries[b].stat) !== -1) entries.push(abEntries[b]);
                }
            }
            var scalings = heroBlock.scalings || [];
            for (var c = 0; c < scalings.length; c += 1) {
                if (granted.indexOf(scalings[c].stat) !== -1) entries.push(scalings[c]);
            }
        }
        var specials = ix.special || [];
        for (var sp = 0; sp < specials.length; sp += 1) {
            var special = specials[sp];
            if (special && granted.indexOf(special.stat) !== -1) {
                entries.push({
                    stat: special.stat, stat_label: special.stat_label,
                    prop: special.prop, prop_label: special.prop_label,
                    owner: "upgrade_magic_carpet", owner_name: special.target_name,
                    kind: "special", dir: special.dir, evidence: special.evidence,
                });
            }
        }
        var lines = groupInteractions(entries);
        if (!lines.length) { clear(); return; }
        if (note) note.text = "live build " + ix.build + " · source stat → target · direction and evidence per line · transcript edges have no explicit scale field";
        if (node) node.text = lines.join("<br/>");
        setBlock(heading, true);
        setBlock(note, true);
        setBlock(node, true);
    }

    // The sentence a native passive would carry: who the numbers are for, what the
    // item does for them, and what one point costs. It never states a figure that
    // the tile does not also carry.
    function summaryLine(hero, reading, cost, buy) {
        if (!hero) {
            return "Open the shop as a hero to price this item. The tiles below read the item catalogue only.";
        }
        var name = span("highlight", hero);
        if (reading.refusal) {
            return "Soul Lens has no WPA for " + name + " here: " + span("isNegative", reading.refusal) + ".";
        }
        if (reading.value <= 0) {
            return "For " + name + ", the measured WPA is " + span("isNegative", points(reading.value) + "%") +
                ", so there is no souls-per-point reading.";
        }
        var basis = reading.source === "sl"
            ? "Statlocker measures"
            : "Across " + commas(reading.matches) + " recorded matches,";
        var line = basis + " this item adds " + span("highlight", points(reading.value) + "% WPA") +
            " for " + name + " at " + span("highlight", perPoint(cost, reading.value)) + " souls per +1%";
        if (buy) line += ", bought at " + span("highlight", buy);
        return line + ".";
    }

    function render(block, card, document) {
        var key = normalize(card.name);
        var row = key && document && document.items ? document.items[key] : null;
        var ids = ["SoulLensWp", "SoulLensWpa", "SoulLensDps", "SoulLensBuy", "SoulLensShop", "SoulLensSl"];

        if (!row) {
            setBlock(block, false);
            for (var i = 0; i < ids.length; i += 1) clearTile(block, ids[i]);
            // The three additions live outside the tile grid, so collapsing the
            // section is not enough: an earlier hover's target, heroes and stat rows
            // must not survive under an item the bake does not know.
            setBlock(byId(block, "SoulLensImbue"), false);
            setBlock(byId(block, "SoulLensImbueName"), false);
            setBlock(byId(block, "SoulLensImbueTarget"), false);
            setBlock(byId(block, "SoulLensImbueNote"), false);
            setBlock(byId(block, "SoulLensMatch"), false);
            setBlock(byId(block, "SoulLensMatchNote"), false);
            setBlock(byId(block, "SoulLensDetail"), false);
            setBlock(byId(block, "SoulLensDetailText"), false);
            setBlock(byId(block, "SoulLensIx"), false);
            setBlock(byId(block, "SoulLensIxNote"), false);
            setBlock(byId(block, "SoulLensIxText"), false);
            return;
        }
        setBlock(block, true);

        var live = liveBuild();
        var picked = termsFor(document, live);
        var term = picked.terms && key ? picked.terms[key] : null;
        var termCost = term && term.cost ? term.cost : null;
        var cost = card.cost || termCost || row.cost;

        var wp = tileParts(block, "SoulLensWp");
        var dps = tileParts(block, "SoulLensDps");
        if (picked.refusal) {
            setTile(wp.tile, wp.value, wp.note, live ? "no " + live : "no build",
                "no terms snapshot", true, "refused");
            setTile(dps.tile, dps.value, dps.note, "", "", false, "");
        } else {
            var hasWp = !!(term && term.wp > 0);
            setTile(wp.tile, wp.value, wp.note,
                hasWp ? "+" + term.wp + "%" : "",
                hasWp ? ratio(cost, term.wp) : "",
                hasWp, "gain");
            var hasDps = !!(term && term.dps > 0);
            setTile(dps.tile, dps.value, dps.note,
                hasDps ? "+" + term.dps.toFixed(1) + "%" : "",
                hasDps ? ratio(cost, term.dps) : "",
                hasDps, "gain");
        }

        var hero = heroName();
        var heroRow = hero && document.heroes ? document.heroes[normalize(hero)] : null;
        var reading = wpaReading(document, hero, heroRow, key, row, cost);
        var wpa = tileParts(block, "SoulLensWpa");
        if (reading.refusal) {
            if (reading.matches !== null && reading.matches !== undefined) {
                setTile(wpa.tile, wpa.value, wpa.note,
                    commas(reading.matches) + " matches",
                    "under " + commas(reading.minimum) + " · no WPA",
                    true, "refused");
            } else {
                var why = reading.refusal === "no hero" ? "open the shop as a hero"
                    : reading.refusal === "no hero rows" ? "this hero has no item rows"
                    : reading.refusal === "no item row" ? "this item has no row"
                    : "WPA";
                setTile(wpa.tile, wpa.value, wpa.note, reading.refusal, why, true, "refused");
            }
        } else if (reading.value <= 0) {
            setTile(wpa.tile, wpa.value, wpa.note,
                points(reading.value) + "%",
                "no gain · " + sourceName(reading.source),
                true, "loss");
        } else {
            setTile(wpa.tile, wpa.value, wpa.note,
                points(reading.value) + "%",
                ratio(cost, reading.value) + " · " + sourceName(reading.source),
                true, "gain");
        }

        var heroBuy = heroRow && heroRow.buy ? heroRow.buy[key] : null;
        var minute = clock(heroBuy || row.avg_buy_s);
        var buy = tileParts(block, "SoulLensBuy");
        setTile(buy.tile, buy.value, buy.note, minute,
            heroBuy ? "measured for " + hero : "all matches", !!minute, "");

        // A throw in either recommendation read must not take the card with it, and it
        // must not leave an empty tile that reads as "no opinion": the tile says which
        // reader refused.
        var shop = null;
        try { shop = shopRecommendation(card.name); } catch (e) {
            shop = { refusal: "shop err" };
            log("shop read refused: " + String(e));
        }
        var shopTile = tileParts(block, "SoulLensShop");
        setTile(shopTile.tile, shopTile.value, shopTile.note,
            shop.refusal || shop.value,
            shop.refusal ? "shop list" : "this shop",
            !!(shop.refusal || shop.value), shop.refusal ? "refused" : "");

        var locker = null;
        try { locker = slReading(document, hero, heroRow, key); } catch (e) {
            locker = { refusal: "sl err" };
            log("statlocker read refused: " + String(e));
        }
        var sl = tileParts(block, "SoulLensSl");
        var picked2 = locker.refusal ? "" : pickText(locker.pick);
        setTile(sl.tile, sl.value, sl.note,
            locker.refusal || locker.value,
            locker.refusal ? "statlocker" : (picked2 ? picked2 + " · statlocker" : "statlocker"),
            !!(locker.refusal || locker.value), locker.refusal ? "refused" : "");

        var summary = byId(block, "SoulLensSummary");
        if (summary) summary.text = summaryLine(hero, reading, cost, minute);

        // Three additions to the card: the item's measured imbue target, its two
        // matchup tiers for this hero, and the expanded per-stat block that lives in
        // the See Details layout. Each is its own read, so a refused one cannot take
        // the stock rows above it with it.
        try { renderImbue(block, key, row); } catch (e) { log("imbue refused: " + String(e)); }
        try { renderMatch(block, key, hero, heroRow); } catch (e) { log("match refused: " + String(e)); }
        try { renderDetail(block, row, heroRow, cost); } catch (e) { log("detail refused: " + String(e)); }
        try {
            renderInteractions(block, key, hero, document);
        } catch (e) {
            log("interactions refused: " + String(e));
            var ixNode = byId(block, "SoulLensIxText");
            if (ixNode) ixNode.text = span("SoulLensIxRef", "refused: hidden interactions reader error");
            setBlock(byId(block, "SoulLensIx"), true);
            setBlock(byId(block, "SoulLensIxNote"), false);
            setBlock(ixNode, true);
        }

        // The card's own row groups two or three important attributes, and the
        // section uses the same split: four visible tiles keep the 2x2 shape, while
        // three, five or six use the 3-up row. Counting the tiles that survived the
        // render is the only reliable source: a refusal is still a visible tile.
        var visibleTiles = 0;
        for (var t = 0; t < ids.length; t += 1) {
            var parts = tileParts(block, ids[t]);
            try {
                if (parts.tile && !parts.tile.HasClass("SoulLensHidden")) visibleTiles += 1;
            } catch (e) {}
        }
        var threeUp = visibleTiles === 3 || visibleTiles === 5 || visibleTiles === 6;
        var grid = byId(block, "SoulLensGrid");
        if (grid) {
            try { grid.SetHasClass("SoulLensThreeUp", threeUp); } catch (e) {}
        }
        // The width rides on the tile itself: a compound grid selector did not apply
        // in the game, while SetHasClass on the tile is the same mechanism the
        // hidden and tone classes already use.
        for (var u = 0; u < ids.length; u += 1) {
            var upTile = tileParts(block, ids[u]).tile;
            try { if (upTile) upTile.SetHasClass("SoulLensThreeUpTile", threeUp); } catch (e) {}
        }
    }

    function start() {
        var root = null;
        try { root = $.GetContextPanel(); } catch (e) { root = null; }
        if (!root) { log("no context panel; overlay untouched"); return; }

        var block = byId(root, "SoulLens");
        if (!block) { log("no SoulLens section in the overlay layout; overlay untouched"); return; }

        var document = data();
        if (!document) {
            var summary = byId(block, "SoulLensSummary");
            if (summary) summary.text = "Soul Lens has no baked data; the card is untouched.";
            var ids = ["SoulLensWpa", "SoulLensDps", "SoulLensBuy", "SoulLensShop", "SoulLensSl"];
            for (var i = 0; i < ids.length; i += 1) clearTile(block, ids[i]);
            var wp = tileParts(block, "SoulLensWp");
            setTile(wp.tile, wp.value, wp.note, "no data", "baked catalogue", true, "refused");
            setBlock(byId(block, "SoulLensIx"), false);
            setBlock(byId(block, "SoulLensIxNote"), false);
            setBlock(byId(block, "SoulLensIxText"), false);
            log("data refused: no SoulLensData global");
            return;
        }

        // State the reading section before the host card is found, so a section that
        // never receives a name says so instead of showing an empty block.
        render(block, { name: "", cost: 0 }, document);

        var lastKey = "";
        var ticks = 0;
        function tick() {
            try {
                var host = findHost();
                var card = host ? readCard(host) : { name: "", cost: 0 };
                var key = normalize(card.name) + "|" + card.cost;
                // The host card is filled after it is created and is reused for each
                // hover, so the overlay reads it every tick. It renders once the card
                // holds a name and on a slow tick for a hero change under one item.
                if (host && card.name && (key !== lastKey || ticks % 50 === 0)) {
                    lastKey = key;
                    render(block, card, document);
                } else if (!host || !card.name) {
                    if (lastKey !== "") {
                        lastKey = "";
                        render(block, { name: "", cost: 0 }, document);
                    }
                }
                ticks += 1;
                // The overlay panel lives as long as the tooltip layout, so this loop
                // is not bounded: a fixed budget froze the section after its hover.
                $.Schedule(0.1, tick);
            } catch (e) {
                log("tick refused: " + String(e));
                try { $.Schedule(0.1, tick); } catch (e2) {}
            }
        }
        tick();
    }

    try {
        $.Schedule(0.01, start);
    } catch (e) {
        log("REFUSED: " + String(e) + "; hover card untouched");
    }
})();
