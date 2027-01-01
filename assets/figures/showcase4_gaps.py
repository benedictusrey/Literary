"""Showcase 4: a real result whose effect size was never supplied, and every gap Literary left open."""
import re

from matplotlib.patches import FancyBboxPatch

from showcase_common import balanced, GOLD, H, INK, PAPER, RED, SANS, SERIF, W, cases, foil, glow, lc, piece, read, typeset, width, write_csv

TAG = re.compile(r"\[DATA NEEDED: ([^\]]+)\]")
NUM = re.compile(r"\d[\d,.]*\d|\d")


def ticket(ax, x, y, w, h, z=2):
    foil(ax, FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.1"), (x, x + w, y, y + h), z)


def build() -> None:
    by_id = {e["id"]: e for e in cases()}
    text = {(i, s): read(by_id[i][f"{s}_file"]) for i in (2, 5, 6) for s in ("before", "after")}
    gaps = {i: TAG.findall(text[i, "after"]) for i in (2, 5, 6)}
    new = {i: set(NUM.findall(TAG.sub("", text[i, "after"]))) - set(NUM.findall(text[i, "before"])) for i in gaps}
    assert not any(new.values()), new  # the footer and alt text say no new number appears
    total = sum(map(len, gaps.values()))
    data = write_csv("showcase4_gaps.csv", [{"case_id": i, "request": g} for i in gaps for g in gaps[i]])

    was = next(s for p in lc._extract_prose_paragraphs(text[2, "before"]) for s in lc._split_sentences(p["text"]) if "p = 0.002" in s)
    now = re.search(r"Block-level sorting feedback raised.*?\]\)\.", text[2, "after"]).group()
    lead_in, ask, tail = re.match(r"(.*?)\[DATA NEEDED: ([^\]]+)\](.*)", now).groups()

    with piece(
        "showcase4_gaps", "When the number is missing, it asks", "it asks",
        "A result with no effect size, before and after Literary. The gold gap is a request to the author.",
        "Source: benchmark cases 2, 5 and 6 (reference revisions, not a user study). Outside the gold requests,\n"
        "no numeral appears in these revisions that was not in the draft.",
        "open data request (n = 8, in 3 drafts)", data,
        f"A recycling-trial result is rewritten with a gold gap reading '{ask}'. Below, all {total} requests left open in three drafts: 3 for Nature Human Behaviour, 4 for PRISMA, 1 for Nature.",
    ) as ax:
        y = H - 31
        ax.text(7.3, y, "Before", family=SANS, fontsize=8.5, color=RED, va="center")
        words, _ = typeset(was, SERIF, 12.0, W - 14.6, 6.2)
        for wx, wy, s, *_ in words:
            ax.text(7.3 + wx, y - 7.6 - wy, s, family=SERIF, fontsize=12.0, color="#f2a89c", va="baseline")
        y -= 15.5
        ax.text(7.3, y, "After", family=SANS, fontsize=8.5, color=GOLD, va="center")
        y -= 10.2
        size, lead = 23, 9.9
        words, depth = typeset(lead_in.strip(), SERIF, size, W - 14.6, lead, "bold")
        for wx, wy, s, *_ in words:
            ax.text(7.3 + wx, y - wy, s, family=SERIF, fontsize=size, fontweight="bold", color=PAPER, va="baseline")
        # The gap takes its own line, as wide as the words the author still owes
        y -= depth + 1.0
        gw = width(ask, tuple(SERIF), size, "bold") + 7
        glow(ax, [(7.3, y - 3.0, gw, 10.2)], GOLD, 6, 0.75)
        ticket(ax, 7.3, y - 3.0, gw, 10.2)
        ax.text(7.3 + gw / 2, y, ask, family=SERIF, fontsize=size, fontweight="bold", color=INK, ha="center", va="baseline", zorder=5)
        ax.text(7.3 + gw + 1.4, y, tail.strip(), family=SERIF, fontsize=size, fontweight="bold", color=PAPER, va="baseline")

        every = [(name, g) for i, name in ((2, "Nature Human Behaviour"), (5, "Nature"), (6, "PRISMA")) for g in gaps[i]]
        assert total == len(every) == 8, "update the heading"
        y -= 11.6
        ax.text(7.3, y, "Eight gaps, eight requests, no invented numbers", family=SERIF, fontsize=14, fontweight="bold", color=PAPER, va="baseline")
        gut, ch = 3.2, 15.0
        cw = (W - 14.6 - 3 * gut) / 4
        slots = [(7.3 + (k % 4) * (cw + gut), y - 4.0 - (k // 4) * (ch + 2.2) - ch, cw, ch) for k in range(8)]
        glow(ax, slots, "#030814", 1.2, 0.7, 0.5, -0.7)
        for (cx, cy, _, _), (name, g) in zip(slots, every):
            ax.add_patch(FancyBboxPatch((cx, cy), cw, ch, boxstyle="round,pad=0,rounding_size=0.9", facecolor=PAPER, edgecolor="none", zorder=2))
            ticket(ax, cx, cy + ch - 1.3, cw, 1.3, 3)
            ax.text(cx + 2, cy + ch - 4.0, name, family=SANS, fontsize=6.0, color="#7a5a0c", va="baseline", zorder=5)
            lines, _ = balanced(g[0].upper() + g[1:], SANS, 6.6, cw - 4, 2.75)
            for wx, wy, s, *_ in lines:
                ax.text(cx + 2 + wx, cy + ch - 7.0 - wy, s, family=SANS, fontsize=6.6, color=INK, va="baseline", zorder=5)


if __name__ == "__main__":
    build()
