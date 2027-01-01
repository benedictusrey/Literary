"""Showcase 5: facts in the author's field notes, threaded to where they land in the revision."""
import re

from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MPath

from showcase_common import DROP, GOLD, H, INK, PAPER, RED, SANS, TEXT, W, glow, piece, read, typeset, write_csv

BLUE = "#8db6ff"
COLOUR = {"study": GOLD, "finding": BLUE, "voice": RED}
Q4 = '"You look at the waiting room and know nobody else is clocking in until seven."'
Q9 = '"Sometimes you hold back tears just to keep the intake line moving."'
# (words in the notes, words in the revision, kind). Each must be found verbatim or the build stops.
FACTS = [
    ("small rural outpatient-emergency clinics", "small rural outpatient-emergency facilities", "study"),
    ("without resident trainees", "without resident trainees", "study"),
    ("staffed by a single registered triage nurse", "dropped to a single registered nurse", "study"),
    ("no on-site physician backup for four-hour stretches", "four-hour stretch without physician backup", "study"),
    ("interpretive phenomenological inquiry", "interpretive phenomenological approach to inquiry", "study"),
    ("five years as an inpatient nurse in a regional hospital", "five years as an inpatient nurse in a regional hospital", "study"),
    ("reflexive memo log", "reflexive memo log", "study"),
    ("neither researcher held supervisory authority", "neither researcher held supervisory authority", "study"),
    ("ethics board approval", "ethics board approval", "study"),
    ("purposive sampling across day and overnight rosters", "purposive sampling across day and overnight rosters", "study"),
    ("fourteen registered triage nurses", "fourteen registered triage nurses", "study"),
    ("thematic saturation", "thematic saturation", "study"),
    ("audio-recorded and transcribed verbatim", "audio-recorded, transcribed verbatim", "study"),
    ("mean 64 minutes, range 48 to 82 minutes", "mean duration 64 minutes, range 48 to 82 minutes", "study"),
    ("emergent thematic analysis", "emergent thematic analysis", "study"),
    ("reconciled coding discrepancies collaboratively", "reconciled coding discrepancies collaboratively", "study"),
    ("member checks conducted with four participants", "member checks with four participants", "study"),
    ("two daytime nurses who reported adequate backup", "two nurses who reported adequate daytime backup", "finding"),
    ("overlapping shift handoffs", "overlapping shift handoffs", "finding"),
    ("avoid waiting-room panic", "prevent waiting-room panic", "finding"),
    ("cross-role signaling with front-desk clerks", "informal cross-role signaling with clerks", "finding"),
    ("continuous visual reassessment rounds of the waiting room", "continuous visual scanning of the waiting room", "finding"),
    ("emotional compartmentalization carrying delayed post-shift exhaustion", "emotional compartmentalization that carried delayed post-shift exhaustion", "finding"),
    (Q4, Q4, "voice"),
    (Q9, Q9, "voice"),
]


def page(ax, x, top, pw, text, size, phrases):
    """Typeset one page; return its height and, per phrase, the y where it starts."""
    pad, lead, y, found, ink = 4.2, size * 0.475, 5.6, {}, []
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        bullet = s.startswith("- ")
        level = len(s) - len(s.lstrip("#"))
        s = re.sub(r"^(#+|-)\s*", "", s)
        fs = size * {1: 1.55, 2: 1.15, 3: 1.0}.get(level, 1.0)
        wt = "bold" if level else "normal"
        if level > 1:
            y += lead * 0.3
        indent = 2.2 if bullet else 0.0
        words, depth = typeset(s, TEXT, fs, pw - 2 * pad - indent, lead * fs / size, wt)
        spans = [(k, m.start(), m.end()) for k, (p, _) in enumerate(phrases) if k not in found and (m := re.search(re.escape(p), s, re.I))]
        for k, a, b in spans:
            hit = [w for w in words if w[3] < b and w[4] > a]
            found[k] = y + hit[0][1]
            for line in sorted({w[1] for w in hit}):
                row = [w for w in hit if w[1] == line]
                x0, x1 = row[0][0], row[-1][0] + row[-1][5]
                ink.append((x + pad + indent + x0 - 0.3, y + line, x1 - x0 + 0.6, lead, COLOUR[phrases[k][1]]))
        if bullet:
            ax.text(x + pad, top - y, "\u2022", family=TEXT, fontsize=fs, color=INK, va="center_baseline", zorder=6, gid="micro")
        for wx, wy, w, *_ in words:
            ax.text(x + pad + indent + wx, top - y - wy - fs * DROP, w, family=TEXT, fontsize=fs, fontweight=wt, color=INK, va="baseline", zorder=6, gid="micro")
        y += depth + lead * (0.15 if level > 1 else 0.55)
    h = y + 2.6
    glow(ax, [(x, top - h, pw, h)], "#030814", 1.8, 0.8, 0.8, -1.2, 1.5)
    ax.add_patch(Rectangle((x, top - h), pw, h, color=PAPER, lw=0, zorder=3))
    for hx, hy, hw, hh, c in ink:
        ax.add_patch(Rectangle((hx, top - hy - hh * 0.5), hw, hh * 0.98, color=c, alpha=0.62, lw=0, zorder=4))
    missing = [phrases[k][0] for k in range(len(phrases)) if k not in found]
    assert not missing, missing
    return h, {k: top - v for k, v in found.items()}


def build() -> None:
    notes = read("evals/fixtures/case3_jars_qual_notes.md").replace("# Case 3 Author Field Notes (Source Material for Qualitative Revision)", "# Author field notes")
    after = read("evals/fixtures/case3_jars_qual_after.md")
    data = write_csv("showcase5_threads.csv", [{"kind": k, "in_notes": a, "in_revision": b} for a, b, k in FACTS])
    top = 118.2
    with piece(
        "showcase5_threads", "Every field note lands in the paper", "lands in the paper",
        f"{len(FACTS)} facts from a researcher's notes, each threaded to where Literary placed it in the manuscript.",
        "Source: benchmark case 3, a qualitative interview study (reference revision, not a user study). Facts were matched by hand and are checked against both texts at\n"
        "build time. Threads run from notes to paper only: they do not show that every sentence in the paper has a source.",
        "fact in the author's notes (n = 25)", data,
        f"Two typeset pages: field notes on the left, the finished manuscript on the right, joined by {len(FACTS)} coloured threads for study details, findings and two verbatim quotes.",
    ) as ax:
        lw, rw, rx = 62.0, 76.0, W - 7.3 - 76.0
        hl, L = page(ax, 7.3, top, lw, notes, 4.85, [(a, k) for a, _, k in FACTS])
        hr, R = page(ax, rx, top, rw, after, 3.89, [(b, k) for _, b, k in FACTS])
        print("page heights", round(hl, 1), round(hr, 1))
        x0, x1 = 7.3 + lw, rx
        for k, (_, _, kind) in enumerate(FACTS):
            a, b, c = L[k], R[k], (x1 - x0) * 0.55
            dash = (0, (5, 1.3)) if kind == "finding" else "-"  # second cue besides colour
            path = MPath([(x0, a), (x0 + c, a), (x1 - c, b), (x1, b)], [MPath.MOVETO] + [MPath.CURVE4] * 3)
            for lw_, al in ((7, 0.07), (4.2, 0.12)):
                ax.add_patch(PathPatch(path, facecolor="none", edgecolor=COLOUR[kind], lw=lw_, alpha=al, zorder=4.2))
            ax.add_patch(PathPatch(path, facecolor="none", edgecolor=COLOUR[kind], ls=dash, lw=2.8 if kind == "voice" else 1.4,
                                   alpha=1 if kind == "voice" else 0.85, zorder=5 if kind == "voice" else 4.5, capstyle="butt"))
            ax.scatter([x0, x1], [a, b], s=9 if kind != "voice" else 20, color=COLOUR[kind], linewidths=0, zorder=7)
        ky = H - 28.6
        x = 7.3
        for kind, lab, step in (("study", "Study details", 27), ("finding", "Findings", 21), ("voice", "Participants' own words", 0)):
            ax.plot([x, x + 5], [ky] * 2, color=COLOUR[kind], lw=3, ls=(0, (2.2, 0.7)) if kind == "finding" else "-", dash_capstyle="butt", solid_capstyle="butt")
            ax.text(x + 6.6, ky, lab, family=SANS, fontsize=7.6, color=PAPER, va="center")
            x += step

if __name__ == "__main__":
    build()
