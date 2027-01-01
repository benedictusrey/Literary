"""Showcase 6: every over-length section against its journal limit, one cell per word or character."""
from matplotlib.patches import Rectangle

from showcase_common import GOLD, H, INK, MUTED, PAPER, RED, SANS, SERIF, W, cases, glow, lc, piece, read, stamp, write_csv

MONO = ["Consolas", "Courier New", "DejaVu Sans Mono"]
ROWS = 5  # words stacked per column


def build() -> None:
    by_id = {e["id"]: e for e in cases()}
    parsed = {(i, s): lc.extract_sections(read(by_id[i][f"{s}_file"])) for i in (1, 2, 5) for s in ("before", "after")}
    metric = {(i, s): lc.grade_manuscript(read(by_id[i][f"{s}_file"]), venue=by_id[i]["venue"])["metrics"] for i, s in parsed}

    def headings(i, s):
        return [ln.lstrip("# ").strip() for ln in read(by_id[i][f"{s}_file"]).splitlines() if ln.startswith("##")]

    def title(i, s):
        return read(by_id[i][f"{s}_file"]).splitlines()[0].lstrip("# ").strip()

    items = [("Nature title", 75, "characters", *(title(5, s) for s in ("before", "after"))),
             ("Nature subheading, longest", 40, "characters", *(max(headings(5, s), key=len) for s in ("before", "after"))),
             ("Nature Human Behaviour abstract", 150, "words", *(metric[2, s]["summary_words"] for s in ("before", "after"))),
             ("Nature summary", 300, "words", *(metric[5, s]["summary_words"] for s in ("before", "after"))),
             ("PNAS abstract", 250, "words", *(metric[1, s]["summary_words"] for s in ("before", "after")))]
    count = lambda v: len(v) if isinstance(v, str) else v  # noqa: E731
    assert all(count(b) > cap >= count(a) for _, cap, _, b, a in items)
    codes = [b["code"] for e in cases() for b in lc.grade_manuscript(read(e["before_file"]), venue=e["venue"])["hard_blockers"] if b["code"].endswith("TOO_LONG")]
    assert len(codes) == len(items), codes
    data = write_csv("showcase6_limits.csv", [{"section": n, "limit": c, "unit": u, "before": count(b), "after": count(a)} for n, c, u, b, a in items])

    x0, full = 7.3, 88.0
    with piece(
        "showcase6_limits", "Five sections too long, all cut to fit", "all cut to fit",
        "Each strip is drawn against its journal's limit. One cell is one character or one word.",
        "Source: Literary v0.0.1 checker on benchmark cases 1, 2 and 5 (reference revisions, not a user study). These are all the over-length sections in the 7 test drafts.\n"
        "Nature's summary limit is the checker's hard maximum; its preferred length is 200 words.",
        "over-length section (n = 5)", data,
        "Five pairs of strips against a shared limit line. " + "; ".join(f"{n} {count(b)} to {count(a)} (limit {c} {u})" for n, c, u, b, a in items) + ".",
    ) as ax:
        gate, y = x0 + full, H - 35.0
        for name, cap, unit, b, a in items:
            ax.text(x0, y, name, family=SERIF, fontsize=12, fontweight="bold", color=PAPER, va="center_baseline")
            ax.text(gate - 1.6, y, f"limit {cap} {unit}", family=SANS, fontsize=7, color=MUTED, ha="right", va="center_baseline")
            y -= 3.0
            for v, side in ((b, "before"), (a, "after")):
                n, chars = count(v), isinstance(v, str)
                h = 5.0 if chars else 6.2
                over = max(n - cap, 0) * full / cap
                glow(ax, [(x0, y - h, min(n, cap) * full / cap, h)], "#030814" if side == "before" else GOLD, 1.2 if side == "before" else 2.6, 0.7 if side == "before" else 0.4, 0.4 if side == "before" else 0, -0.6 if side == "before" else 0)
                if over:
                    glow(ax, [(gate, y - h, over, h)], RED, 3.2, 0.55)
                step = full / cap * (1 if chars else ROWS)
                ok = PAPER if side == "before" else GOLD
                if chars:
                    for k, ch in enumerate(v):
                        ax.add_patch(Rectangle((x0 + k * step, y - h), step - 0.12, h, color=ok if k < cap else RED, lw=0, zorder=3))
                        if ch != " ":
                            ax.text(x0 + (k + 0.5) * step, y - h / 2, ch, family=MONO, fontsize=min(6.4, step * 4.9), color=INK, ha="center", va="center_baseline", zorder=5, gid="micro")
                else:
                    ch = h / ROWS
                    for k in range(n):
                        ax.add_patch(Rectangle((x0 + (k // ROWS) * step, y - (k % ROWS + 1) * ch + 0.14), step - 0.22, ch - 0.2, color=ok if k < cap else RED, lw=0, zorder=3))
                end = x0 + (n if chars else -(-n // ROWS) * ROWS) * full / cap
                stamp(ax, end + 2, y - h / 2 - 2.1, str(n), 19, side == "after", RED)
                y -= h + 1.1
            y -= 4.2
        ax.plot([gate, gate], [y + 4.2, H - 29.5], color=PAPER, lw=1.6, zorder=8)
        ax.text(gate + 2, H - 30.8, "the journal's limit", family=SANS, fontsize=8, color=PAPER, va="center")
        kx = W - 7.3
        ax.text(kx, H - 30.8, "after", family=SANS, fontsize=8, color=GOLD, ha="right", va="center")
        ax.text(kx - 9.5, H - 30.8, "before", family=SANS, fontsize=8, color=RED, ha="right", va="center")


if __name__ == "__main__":
    build()
