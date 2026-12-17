"""Build the shop's details-tooltip override from the live build's own file.

The shop's hover card is `citadel_tooltip_mod_details`. The mod keeps the stock
card visually untouched and only adds one `<scripts>` include, `soul_lens_host.js`.
That host reads the hovered item from the card and asks Deadlock's own tooltip
overlay (`UIShowCustomLayoutTooltip`) to show the separate Soul Lens secondary
tooltip beside it, using `panorama/layout/tooltips/soul_lens_overlay.xml`.

The copy stays a copy: the only added element is the `<scripts>` block, and
tools/check_live.py removes it before comparing the rest with the installed build.

usage:
  python tools/overlay_details.py [--live data/live2/panorama/layout/tooltips/citadel_tooltip_mod_details.xml]
                                  [--out panorama/layout/tooltips/citadel_tooltip_mod_details.xml]
"""

from __future__ import annotations

import argparse
import pathlib
import sys

SCRIPTS = (
    "\t<scripts>\n"
    '\t\t<include src="file://{resources}/scripts/soul_lens_host.js" />\n'
    "\t</scripts>\n"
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
    if "<scripts>" in text:
        print("REFUSED: the input already carries a scripts block; extract a clean copy", file=sys.stderr)
        return 1
    if "</styles>" not in text or "</CitadelTooltipModDetails>" not in text:
        print("REFUSED: the layout does not look like citadel_tooltip_mod_details", file=sys.stderr)
        return 1
    if "\t</styles>\n" not in text:
        print("REFUSED: the layout has no styles close line to anchor the script include", file=sys.stderr)
        return 1

    text = text.replace("\t</styles>\n", "\t</styles>\n" + SCRIPTS, 1)

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"overlaid {out} ({len(text.splitlines())} lines, host script include only; stock card body untouched)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
