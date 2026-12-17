"""Build the shop's details-tooltip override from the live build's own file.

The shop's hover card is `citadel_tooltip_mod_details`, not the `..._hover` layout
that was replaced first: hovering a shop item opens the details card, which is why
the strip did not appear in the game even when the addon was mounted. This takes
the live details layout exactly as extracted from the installed VPK, adds the
stylesheet, the scripts and the `#SoulLens` section, and writes the override.

The section goes directly under `#SectionsContainer`, where the card already draws
the item's own stat rows. It is shaped like the card's native passive blocks: a
`CooldownHeader` with an `ActivePassiveLabel`, a `ModInfoLabel` sentence, and six
stat tiles under it. The tiles replace the earlier raw key/value rows.

The copy stays a copy: the only inserted text is inside the soul-lens:begin/end
markers, and tools/check_live.py removes that block before comparing the rest
with the installed build.

usage:
  python tools/overlay_details.py [--live data/live2/panorama/layout/tooltips/citadel_tooltip_mod_details.xml]
                                  [--out panorama/layout/tooltips/citadel_tooltip_mod_details.xml]
"""

from __future__ import annotations

import argparse
import pathlib
import sys

STYLE_LINE = '\t\t<include src="file://{resources}/styles/soul_lens.css" />\n'
SCRIPTS = (
    "\t<scripts>\n"
    '\t\t<include src="file://{resources}/scripts/soul_lens_build.js" />\n'
    '\t\t<include src="file://{resources}/scripts/soul_lens_data.js" />\n'
    '\t\t<include src="file://{resources}/scripts/soul_lens.js" />\n'
    "\t</scripts>\n"
)

# The stats block the card builds its item rows into; the section sits right under
# it, still inside #AttributesContainer.
STATS_BLOCK = '\t\t\t\t\t\t<Panel id="SectionsContainer" class="TopBottomFlow" />\n'

# id, value label id, note label id, tile label.
TILES = (
    ("SoulLensWpTile", "SoulLensWp", "SoulLensWpNote", "Weapon Power"),
    ("SoulLensWpaTile", "SoulLensWpa", "SoulLensWpaNote", "WPA"),
    ("SoulLensDpsTile", "SoulLensDps", "SoulLensDpsNote", "Standing DPS"),
    ("SoulLensBuyTile", "SoulLensBuy", "SoulLensBuyNote", "Average Buy"),
    ("SoulLensShopTile", "SoulLensShop", "SoulLensShopNote", "Shop List"),
    ("SoulLensSlTile", "SoulLensSl", "SoulLensSlNote", "Statlocker"),
)


def tile(tile_id: str, value_id: str, note_id: str, label: str) -> str:
    return (
        f'\t\t\t\t\t\t\t\t\t<Panel id="{tile_id}" class="SoulLensTile">\n'
        '\t\t\t\t\t\t\t\t\t\t<Panel class="ImportantStatContent">\n'
        f'\t\t\t\t\t\t\t\t\t\t\t<Label id="{value_id}" class="SoulLensTileValue" text="" />\n'
        f'\t\t\t\t\t\t\t\t\t\t\t<Label class="SoulLensTileLabel" text="{label}" />\n'
        f'\t\t\t\t\t\t\t\t\t\t\t<Label id="{note_id}" class="SoulLensTileNote" text="" />\n'
        "\t\t\t\t\t\t\t\t\t\t</Panel>\n"
        "\t\t\t\t\t\t\t\t\t</Panel>\n"
    )


ROWS = "".join(tile(*entry) for entry in TILES)


def match_cell(prefix: str, index: int) -> str:
    tone = "SoulLensUp" if prefix == "Good" else "SoulLensDown"
    return (
        f'\t\t\t\t\t\t\t\t\t\t<Panel id="SoulLens{prefix}{index}" class="SoulLensMatchHero">\n'
        f'\t\t\t\t\t\t\t\t\t\t\t<Image id="SoulLens{prefix}{index}Icon" class="SoulLensMatchIcon" scaling="stretch" />\n'
        f'\t\t\t\t\t\t\t\t\t\t\t<Label id="SoulLens{prefix}{index}Arrow" class="SoulLensMatchArrow {tone}" text="" />\n'
        "\t\t\t\t\t\t\t\t\t\t</Panel>\n"
    )


GOOD_CELLS = "".join(match_cell("Good", index) for index in range(1, 4))
BAD_CELLS = "".join(match_cell("Bad", index) for index in range(1, 4))

# The additions are Labels, not nested flow Panels: a Panorama Panel has no
# intrinsic height, which is what collapsed the earlier headings onto their content.
# A Label sizes to its text, and the only Panels left are the fixed 46px hero tiles.
PANEL = (
    '\t\t\t\t\t\t<!-- soul-lens:begin (tools/check_live.py removes this block before comparing) -->\n'
    '\t\t\t\t\t\t<Panel id="SoulLens" class="SoulLens TopBottomFlow" hittest="false" hittestchildren="false">\n'
    '\t\t\t\t\t\t\t<Panel class="SoulLensHeader">\n'
    '\t\t\t\t\t\t\t\t<Label id="SoulLensHead" class="ActivePassiveLabel" text="Soul Lens" />\n'
    "\t\t\t\t\t\t\t</Panel>\n"
    '\t\t\t\t\t\t\t<Panel class="SoulLensBody">\n'
    '\t\t\t\t\t\t\t\t<Label id="SoulLensSummary" class="SoulLensSummary ModInfoLabel" html="true" text="" />\n'
    '\t\t\t\t\t\t\t\t<Panel id="SoulLensGrid" class="SoulLensGrid">\n'
    + ROWS
    + "\t\t\t\t\t\t\t\t</Panel>\n"
    + (
        '\t\t\t\t\t\t\t\t<Label id="SoulLensImbue" class="SoulLensSectionLabel" text="Imbue target" />\n'
        '\t\t\t\t\t\t\t\t<Label id="SoulLensImbueName" class="SoulLensLine" text="" />\n'
        '\t\t\t\t\t\t\t\t<Label id="SoulLensImbueTarget" class="SoulLensLine SoulLensTargetLine" text="" />\n'
        '\t\t\t\t\t\t\t\t<Label id="SoulLensImbueNote" class="SoulLensFine" text="" />\n'
        '\t\t\t\t\t\t\t\t<Label id="SoulLensMatch" class="SoulLensSectionLabel" text="Matchups" />\n'
        '\t\t\t\t\t\t\t\t<Label id="SoulLensMatchNote" class="SoulLensFine" text="" />\n'
        '\t\t\t\t\t\t\t\t<Panel id="SoulLensGoodRow" class="SoulLensMatchRow">\n'
        '\t\t\t\t\t\t\t\t\t<Label class="SoulLensMatchSide SoulLensUp" text="Good against" />\n'
        '\t\t\t\t\t\t\t\t\t<Panel class="SoulLensMatchTier">\n'
        + GOOD_CELLS
        + "\t\t\t\t\t\t\t\t\t</Panel>\n"
        "\t\t\t\t\t\t\t\t</Panel>\n"
        '\t\t\t\t\t\t\t\t<Panel id="SoulLensBadRow" class="SoulLensMatchRow">\n'
        '\t\t\t\t\t\t\t\t\t<Label class="SoulLensMatchSide SoulLensDown" text="Bad against" />\n'
        '\t\t\t\t\t\t\t\t\t<Panel class="SoulLensMatchTier">\n'
        + BAD_CELLS
        + "\t\t\t\t\t\t\t\t\t</Panel>\n"
        "\t\t\t\t\t\t\t\t</Panel>\n"
        '\t\t\t\t\t\t\t\t<Label id="SoulLensDetail" class="SoulLensSectionLabel" text="Effective stats" />\n'
        '\t\t\t\t\t\t\t\t<Label class="SoulLensFine" text="base + this item · then every item stat" />\n'
        '\t\t\t\t\t\t\t\t<Label id="SoulLensDetailText" class="SoulLensDetailText" html="true" text="" />\n'
        '\t\t\t\t\t\t\t\t<Label id="SoulLensIx" class="SoulLensSectionLabel" text="Hidden interactions" />\n'
        '\t\t\t\t\t\t\t\t<Label id="SoulLensIxNote" class="SoulLensFine" text="" />\n'
        '\t\t\t\t\t\t\t\t<Label id="SoulLensIxText" class="SoulLensIxText" html="true" text="" />\n'
    )
    + "\t\t\t\t\t\t\t</Panel>\n"
    "\t\t\t\t\t\t</Panel>\n"
    '\t\t\t\t\t\t<!-- soul-lens:end -->\n'
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", default="data/live2/panorama/layout/tooltips/citadel_tooltip_mod_details.xml")
    parser.add_argument("--out", default="panorama/layout/tooltips/citadel_tooltip_mod_details.xml")
    args = parser.parse_args()

    live = pathlib.Path(args.live)
    if not live.exists():
        print(f"REFUSED: {live} is not present; extract it from the installed build first", file=sys.stderr)
        return 1
    text = live.read_text(encoding="utf-8")
    if "soul-lens:begin" in text:
        print("REFUSED: the input already carries the block; extract a clean copy", file=sys.stderr)
        return 1
    if "</styles>" not in text or "</CitadelTooltipModDetails>" not in text:
        print("REFUSED: the layout does not look like citadel_tooltip_mod_details", file=sys.stderr)
        return 1
    if STATS_BLOCK not in text:
        print("REFUSED: the layout has no SectionsContainer to put the section under", file=sys.stderr)
        return 1

    text = text.replace("\t</styles>\n", STYLE_LINE + "\t</styles>\n", 1)
    text = text.replace("\t</styles>\n", "\t</styles>\n" + SCRIPTS, 1)
    text = text.replace(STATS_BLOCK, STATS_BLOCK + PANEL, 1)

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"overlaid {out} ({len(text.splitlines())} lines, markers in place)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
