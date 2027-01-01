"""Showcase 2: one benchmark sentence as a flow. Ribbon height is word count."""
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath

from showcase_common import GOLD, H, PAPER, RED, SANS, SERIF, W, glow, lc, piece, read, stamp, write_csv

# (before phrase, after phrase, role). Joined in order they must rebuild each fixture sentence exactly.
FLOW = [
    ("It is important to note that", None, "cut"),
    ("our team", "Our team", "keep"),
    ("conducted an analysis of", "analyzed", "tighten"),
    ("peak-hour car volume", "peak-hour car volume", "keep"),
    ("and observed a decline within", "and observed a decline within", "keep"),
    ("[-0.40, -0.10]", "[-0.40, -0.10]", "fact"),
    ("(p < 0.05)", "(p < 0.05)", "fact"),
    ("across arterial bridges", "across arterial bridges", "keep"),
]
AFTER_ORDER = [1, 2, 3, 7, 4, 5, 6]
UNIT, GAP = 2.5, 3.2
XL, XR = 73.0, 111.0


def sentence(side):
    ps = lc._extract_prose_paragraphs(read(f"evals/fixtures/case7_tune_{side}.md"))
    return lc._split_sentences(ps[2]["text"])[0].replace("*", "")


def stack(items, centre):
    """Top and bottom of each phrase, in mm."""
    total = sum(n for _, n in items) * UNIT + GAP * (len(items) - 1)
    y, out = centre + total / 2, {}
    for i, n in items:
        out[i] = (y, y - n * UNIT)
        y -= n * UNIT + GAP
    return out


def ribbon(ax, a, b, c0, c1, alpha, z):
    (t0, b0), (t1, b1), xm = a, b, (XL + XR) / 2
    M, L, C = MPath.MOVETO, MPath.LINETO, MPath.CURVE4
    path = MPath([(XL, t0), (xm, t0), (xm, t1), (XR, t1), (XR, b1), (xm, b1), (xm, b0), (XL, b0), (XL, t0)],
                 [M, C, C, C, L, C, C, C, L])
    lo, hi = min(b0, b1), max(t0, t1)
    clip = PathPatch(path, facecolor="none", edgecolor="none")
    ax.add_patch(clip)
    cmap = LinearSegmentedColormap.from_list("r", [(*to_rgba(c0)[:3], alpha[0]), (*to_rgba(c1)[:3], alpha[1])])
    im = ax.imshow(np.linspace(0, 1, 512)[None, :], extent=(XL, XR, lo, hi), cmap=cmap, aspect="auto", zorder=z, interpolation="bilinear")
    im.set_clip_path(clip)


def build() -> None:
    src = {s: sentence(s) for s in ("before", "after")}
    assert " ".join(f[0] for f in FLOW) + "." == src["before"], src["before"]
    assert " ".join(FLOW[i][1] for i in AFTER_ORDER) + "." == src["after"], src["after"]
    wc = lc._word_count
    n = {s: wc(t) for s, t in src.items()}
    left = [(i, wc(f[0])) for i, f in enumerate(FLOW)]
    right = [(i, wc(FLOW[i][1])) for i in AFTER_ORDER]
    assert sum(k for _, k in left) == n["before"] and sum(k for _, k in right) == n["after"]
    data = write_csv("showcase2_phrases.csv", [
        {"before": f[0], "before_words": wc(f[0]), "after": f[1] or "", "after_words": wc(f[1] or ""), "role": f[2]} for f in FLOW])
    gone = n["before"] - n["after"]
    assert gone == 9, "update the headline"

    cy = 59.5
    with piece(
        "showcase2_sentence", "Nine fewer words, every number kept", "every number kept",
        "One sentence from a benchmark draft, before and after Literary. Ribbon height is word count.",
        "Source: benchmark case 7 (reference revision, not a user study). Word counts follow Literary's checker, which counts each number as a word.",
        "sentence (n = 1 pair)", data,
        f"Flow diagram of one sentence shrinking from {n['before']} to {n['after']} words. 'It is important to note that' is cut, 'conducted an analysis of' "
        "becomes 'analyzed', and the interval and p value pass through unchanged.",
    ) as ax:
        L, R = stack(left, cy), stack(right, cy)
        glow(ax, [(XL, R[i][1], XR - XL, R[i][0] - R[i][1]) for i in (5, 6)], GOLD, 4.5, 0.5)
        glow(ax, [(XL, L[i][1], 12, L[i][0] - L[i][1]) for i in (0, 2)], RED, 4.5, 0.4)
        top = L[0][0] + 5.0
        stamp(ax, XL - 3.5, top, str(n["before"]), 34, colour=RED, ha="right")
        ax.text(XL - 18.5, top, "words before", family=SANS, fontsize=8.5, color=PAPER, ha="right", va="baseline")
        stamp(ax, XR + 3.5, top, str(n["after"]), 34, True)
        ax.text(XR + 18.5, top, "words after", family=SANS, fontsize=8.5, color=PAPER, ha="left", va="baseline")
        for i, (b, a, role) in enumerate(FLOW):
            colour = {"cut": RED, "tighten": RED, "keep": "#8fa6d3", "fact": "#e9b243"}[role]
            if role == "cut":  # thins to nothing
                y = sum(L[i]) / 2 + 1
                ribbon(ax, L[i], (y, y), RED, RED, (1, 0), 2)
            else:
                end = {"tighten": PAPER, "fact": "#ffe59a"}.get(role, colour)
                ribbon(ax, L[i], R[i], colour, end, {"tighten": (1, 1), "keep": (0.62, 0.62), "fact": (1, 1)}[role], 3 if role == "keep" else 4)
            ink = {"cut": RED, "tighten": RED, "keep": PAPER, "fact": GOLD}[role]
            bold = "normal" if role == "keep" else "bold"
            fix = lambda s: s.replace("-0.", "\u22120.").replace("(p ", "($p$ ")  # noqa: E731
            ax.text(XL - 3.5, sum(L[i]) / 2 + 0.5, fix(b), family=SERIF, fontsize=14.6, fontweight=bold, color=ink, ha="right", va="center_baseline")
            if a:
                ax.text(XR + 3.5, sum(R[i]) / 2 + 0.5, fix(a), family=SERIF, fontsize=14.6, fontweight=bold, color=PAPER if role == "tighten" else ink, ha="left", va="center_baseline")


if __name__ == "__main__":
    build()
