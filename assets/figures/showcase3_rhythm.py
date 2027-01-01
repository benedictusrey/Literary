"""Showcase 3: every sentence of the PNAS benchmark draft as a column, one block per word."""
import re

from matplotlib.patches import Rectangle

from showcase_common import GOLD, INK, PAPER, RED, SANS, SERIF, TEXT, W, cases, glow, lc, piece, read, stamp, width, write_csv

CELL = 2.7


def sentences(rel):
    return [x for p in lc._extract_prose_paragraphs(read(rel)) for x in lc._split_sentences(p["text"])]


def build() -> None:
    case = cases()[0]
    sents = {s: sentences(case[f"{s}_file"]) for s in ("before", "after")}
    count = {s: [lc._word_count(x) for x in v] for s, v in sents.items()}
    sd = {}
    for e in cases():
        if e["mode"] == "rewrite":
            sd[e["id"]] = [lc.grade_manuscript(read(e[f"{s}_file"]), venue=e["venue"])["metrics"]["sentence_length_stdev"] for s in ("before", "after")]
    up = sum(a > b for b, a in sd.values())
    run = sum(x.startswith("We found that") for x in sents["before"])
    assert all(x.startswith("We found that") for x in sents["before"][-run:]) and run == 6 and (up, len(sd)) == (4, 6)
    data = write_csv("showcase3_sentences.csv", [
        {"side": s, "sentence": i, "words": n, "opener": x.split()[0]}
        for s in sents for i, (x, n) in enumerate(zip(sents[s], count[s]), 1)])

    base = 15.5
    with piece(
        "showcase3_rhythm", "Same study, now with a pulse", "with a pulse",
        "Every sentence in the PNAS test draft, before and after Literary. One column per sentence, one block per word.",
        "Source: Literary v0.0.1 checker on benchmark case 1 (reference revision, not a user study). Sentence-length variation rose in 4 of 6 rewritten drafts;\n"
        "it fell in the 2 that already varied most (Nature, Nature Human Behaviour). A citation key counts as two words, so its block is double height.",
        "sentence (21 before, 18 after) in one paired draft", data,
        f"Column chart of sentence lengths. Before: 21 sentences of {min(count['before'])} to {max(count['before'])} words, a flat block. After: 18 sentences of "
        f"{min(count['after'])} to {max(count['after'])} words, an uneven skyline.",
    ) as ax:
        gap, x0 = 11.0, 7.3
        pitch = (W - 2 * x0 - gap) / (len(sents["before"]) + len(sents["after"]))
        ax_right = x0 + gap + 21 * pitch
        glow(ax, [(ax_right + i * pitch, base, pitch, n * CELL) for i, n in enumerate(count["after"])], GOLD, 5, 0.34)
        glow(ax, [(x0 + i * pitch, base, pitch - 0.5, n * CELL) for i, n in enumerate(count["before"])], "#030814", 1.4, 0.7, 0.6, -0.8, 0.6)
        for s, x, body, tile, lead in (("before", x0, "#e0796d", "#ffc2b8", RED), ("after", x0 + gap + 21 * pitch, "#e9e4d3", GOLD, GOLD)):
            for i, sent in enumerate(sents[s]):
                words = [w for w in re.findall(r"\S+", sent) if lc._word_count(w)]
                n = count[s][i]
                cx = x + i * pitch
                assert sum(map(lc._word_count, words)) == n, sent
                y = base + n * CELL
                for k, token in enumerate(words):
                    span = lc._word_count(token) * CELL  # a citation key counts as two words
                    y -= span
                    ax.add_patch(Rectangle((cx, y), pitch - 0.55, span - 0.28, color=tile if k == 0 else body, lw=0, zorder=2))
                    if w := token.strip(".,;:()"):
                        size = min(3.7, 3.7 * (pitch - 1.0) / max(width(w, tuple(TEXT), 3.7), 0.1))
                        ax.text(cx + (pitch - 0.55) / 2, y + (span - 0.28) / 2, w, family=TEXT, fontsize=size, color=INK,
                                ha="center", va="center_baseline", zorder=3, gid="micro")
                ax.text(cx + (pitch - 0.55) / 2, base + n * CELL + 0.9, sent.split()[0].strip(","), family=SERIF, fontsize=7.6, color=lead,
                        rotation=90, ha="center", va="bottom", zorder=3)
        for s, x, col in (("before", x0, RED), ("after", x0 + gap + 21 * pitch, GOLD)):
            stamp(ax, x, 114.5, f"{min(count[s])} to {max(count[s])}", 30, s == "after", col)
            ax.text(x, 110.3, "words per sentence", family=SANS, fontsize=7.6, color=PAPER, va="center")
        ax.plot([x0 + 15 * pitch, x0 + 21 * pitch - 0.55], [80.0] * 2, color=PAPER, lw=0.9)
        ax.text(x0 + 21 * pitch - 0.55, 83.2, "Six in a row open \u201cWe found that\u201d", family=SANS, fontsize=7.6, color=PAPER, ha="right", va="center")


if __name__ == "__main__":
    build()
