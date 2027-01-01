"""Showcase 1: all seven benchmark drafts typeset in full, with every blocker marked where it sits."""
import re

from matplotlib.patches import Rectangle
from matplotlib.transforms import Affine2D

from showcase_common import (DROP, GOLD, H, INK, PAPER, RED, SANS, TEXT, W, ROOT, cases, foil, glow, lc, piece,
                             read, stamp, width, write_csv)

NAMES = {1: "PNAS", 2: "Nat. Human\nBehaviour", 3: "JARS-Qual", 4: "Policy\ncomment", 5: "Nature", 6: "PRISMA", 7: "General"}
# Text the checker objects to, per blocker code. Length limits and dashes are located by rule below.
PHRASES = {
    "PNAS_NOVELTY_CLAIM": r"first-ever|novel\b|unprecedented",
    "CITATION_FLAGGED_MISSING": r"\[@unverified_ghost2026\]|\[DATA NEEDED[^\]]*\]",
    "NHB_ABSTRACT_REFERENCED": r"\[\d\]",
    "NHB_DISCUSSION_SUBHEADING": r"Theoretical mechanisms|Policy limits",
    "JARS_QUANT_MISSING_EFFECT_SIZE": r"\(p = 0\.\d+\)",
    "JARS_QUAL_QUANT_JARGON": r"proved our hypothesis|statistically generalizable",
    "EM_DASH": "\u2014", "EN_DASH": "\u2013",
}
WORD_CAPS = {"PNAS_ABSTRACT_TOO_LONG": 250, "NHB_ABSTRACT_TOO_LONG": 150, "NATURE_SUMMARY_TOO_LONG": 300}
CHAR_CAPS = {"NATURE_TITLE_TOO_LONG": (75, "title"), "NATURE_SUBHEADING_TOO_LONG": (40, "head")}
ABSENT = {"PNAS_SIGNIFICANCE_MISSING", "JARS_QUAL_MISSING_REFLEXIVITY", "JARS_QUAL_MISSING_TRANSFERABILITY",
          "PRISMA_TITLE_MISSING_LABEL", "PRISMA_MISSING_CORE_ELEMENT"}
PW, PAD, SIZE, LEAD = 22.6, 1.5, 1.6, 0.69


def blocks(text):
    for raw in text.splitlines():
        if s := raw.strip():
            kind = "title" if s.startswith("# ") else "head" if s.startswith("#") else "body"
            yield kind, re.sub(r"^[#>]+\s*", "", s).replace("*", "")


def flagged(kind, text, codes, in_summary):
    """Character spans in one block that carry a blocker."""
    spans = [m.span() for c in codes if c in PHRASES for m in re.finditer(PHRASES[c], text, re.I)
             if not (c == "NHB_ABSTRACT_REFERENCED" and not in_summary)]
    for c, (cap, where) in CHAR_CAPS.items():
        if c in codes and kind == where and len(text) > cap:
            spans.append((cap, len(text)))
    for c, cap in WORD_CAPS.items():
        if c in codes and in_summary and kind == "body":
            n = 0
            for m in re.finditer(r"\S+", text):
                n += lc._word_count(m.group())
                if n > cap:
                    spans.append((m.start(), len(text)))
                    break
    return spans


def layout(text, codes):
    """Return (words, marks, depth): positions in mm from the page's top-left corner."""
    words, marks, y, head = [], [], PAD + 0.6, ""
    for kind, s in blocks(text):
        size = {"title": 2.5, "head": 1.85, "body": SIZE}[kind]
        weight = "normal" if kind == "body" else "bold"
        lead = LEAD * size / SIZE
        if kind == "head":
            head = s.lower()
            y += 0.45
        spans = flagged(kind, s, codes, head in ("abstract", "summary"))
        x, space = PAD, width("n n", tuple(TEXT), size, weight) - width("nn", tuple(TEXT), size, weight)
        for m in re.finditer(r"\S+", s):
            w = width(m.group(), tuple(TEXT), size, weight)
            if x + w > PW - PAD and x > PAD:
                x, y = PAD, y + lead
            words.append((x, y, m.group(), size, weight))
            if any(a < m.end() and b > m.start() for a, b in spans):
                wide = max(w, 0.8)
                runs_on = any(a < m.end() + 1 < b for a, b in spans)
                marks.append((x - 0.2, y, wide + (space if runs_on else 0) + 0.4, lead))
            x += w + space
        y += lead + (0.75 if kind != "head" else 0.1)
    return words, marks, y


def height(text, blockers):
    depth = layout(text, {b["code"] for b in blockers})[2]
    return depth + sum(b["code"] in ABSENT for b in blockers) * 2.5 + PAD


TILT = [-1.1, 0.9, -0.7, 1.2, -1.2, 0.8, -0.9]  # degrees; loose drafts only, decorative


def page(ax, x, y_edge, text, blockers, up, col, tilt=0.0):
    words, marks, depth = layout(text, {b["code"] for b in blockers})
    gaps = [b for b in blockers if b["code"] in ABSENT]
    h = height(text, blockers)
    top = y_edge + h if up else y_edge
    turn = Affine2D().rotate_deg_around(x + PW / 2, top - h / 2, tilt)
    put = lambda p: (p.set_transform(turn + ax.transData), ax.add_patch(p))  # noqa: E731
    put(Rectangle((x, top - h), PW, h, color=PAPER, lw=0, zorder=2))
    for mx, my, mw, mh in marks:
        put(Rectangle((x + mx, top - my - mh * 0.55), min(mw, PW - mx - 0.4), mh * 1.06, color=col, lw=0, zorder=3))
    for wx, wy, s, size, weight in words:
        px, py = turn.transform((x + wx, top - wy - size * DROP))
        ax.text(px, py, s, rotation=tilt, rotation_mode="anchor", family=TEXT, fontsize=size, fontweight=weight, color=INK, va="baseline", zorder=4, gid="micro")
    for k, _ in enumerate(gaps):  # required section that is not there at all
        put(Rectangle((x + PAD, top - depth - 1.75 - k * 2.5), PW - 2 * PAD, 1.75, facecolor="none",
                               edgecolor=RED, lw=0.9, ls=(0, (2.4, 1.6)), zorder=4))
    return h


def build() -> None:
    graded, rows = [], []
    for e in cases():
        bib = ROOT / e["bib_file"] if e.get("bib_file") else None
        pair = {}
        for s in ("before", "after"):
            t = read(e[f"{s}_file"])
            pair[s] = (t, lc.grade_manuscript(t, venue=e["venue"], bib_path=bib)["hard_blockers"])
            for b in pair[s][1]:
                assert b["code"] in PHRASES or b["code"] in WORD_CAPS or b["code"] in CHAR_CAPS or b["code"] in ABSENT, b
                rows.append({"case_id": e["id"], "side": s, "code": b["code"], "message": b["message"]})
        graded.append((e["id"], pair))
    n = {s: sum(r["side"] == s for r in rows) for s in ("before", "after")}
    assert all("DATA NEEDED" in r["message"] for r in rows if r["side"] == "after")
    data = write_csv("showcase1_blockers.csv", rows)
    order = [5, 1, 2, 7, 4, 3, 6]  # longest first drafts at left
    graded.sort(key=lambda g: order.index(g[0]))

    crest = H - 27.0
    mid = crest - max(height(*p["before"]) for _, p in graded) - 6.4
    with piece(
        "showcase1_manuscripts", f"{n['before']} blockers in, {n['after']} questions out", f"{n['after']} questions",
        "Seven test drafts, typeset in full, before and after Literary.",
        "Source: Literary v0.0.1 checker on its 7 before/after benchmark fixtures (reference revisions, not a user study). Zoom in: the pages carry the full text.",
        "benchmark draft (n = 7 pairs)", data,
        f"Two rows of typeset manuscript pages. The before row carries {n['before']} submission blockers marked in red; the after row carries "
        f"{n['after']}, all gold [DATA NEEDED] flags in the Nature, Nature Human Behaviour and PRISMA drafts.",
    ) as ax:
        pitch = (W - 14 - PW) / 6
        boxes = []
        for i, (_, pair) in enumerate(graded):
            hb, ha = height(*pair["before"]), height(*pair["after"])
            boxes += [(7 + i * pitch, mid + 6.4, PW, hb), (7 + i * pitch, mid - 6.0 - ha, PW, ha)]
        glow(ax, boxes, "#030814", 1.3, 0.75, 0.6, -0.9)
        for i, (cid, pair) in enumerate(graded):
            x = 7 + i * pitch
            page(ax, x, mid + 6.4, *pair["before"], True, "#ff9a8b", TILT[i])
            page(ax, x, mid - 6.0, *pair["after"], False, GOLD)
            b, a = len(pair["before"][1]), len(pair["after"][1])
            ax.text(x, mid, NAMES[cid], family=SANS, fontsize=6.2, color=PAPER, va="center", linespacing=1.1)
            ax.text(x + PW, mid, f"{b} \u2192 {a}", family=SANS, fontsize=9.3, color=GOLD if a else PAPER, ha="right", va="center")
        # Key sits in the open space above the short drafts
        kx, ky = 7 + 4 * pitch, crest - 1.4
        ax.add_patch(Rectangle((kx, ky - 1.2), 5, 2.4, color="#ff9a8b", lw=0))
        ax.text(kx + 7, ky, "Stops submission", family=SANS, fontsize=7.6, color=PAPER, va="center")
        ax.add_patch(Rectangle((kx, ky - 5.9), 5, 2.4, facecolor="none", edgecolor=RED, lw=1, ls=(0, (2.4, 1.6))))
        ax.text(kx + 7, ky - 4.7, "Required part is missing", family=SANS, fontsize=7.6, color=PAPER, va="center")
        ax.add_patch(Rectangle((kx, ky - 10.6), 5, 2.4, color=GOLD, lw=0))
        ax.text(kx + 7, ky - 9.4, "Data only the author can supply", family=SANS, fontsize=7.6, color=PAPER, va="center")


if __name__ == "__main__":
    build()
