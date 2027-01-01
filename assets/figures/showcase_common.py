"""Shared type, colour and export for the Literary showcase pieces.

Look: blue book cloth, white pages, red pencil, gilt. Every mark is computed from evals/fixtures.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import matplotlib
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.patches import FancyBboxPatch, PathPatch, Rectangle
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")

import literary_check as lc  # noqa: E402,F401
from figurista.export import export  # noqa: E402
from figurista.passport import write_passport  # noqa: E402
from figurista.preflight import check_figure  # noqa: E402
from figurista.profiles import load_profile  # noqa: E402
from figurista.style import figure  # noqa: E402

CLOTH, DEEP = "#12274d", "#0c1c3a"
PAPER, INK = "#fbfaf6", "#1b2233"
RED, GOLD, MUTED = "#ff7f6d", "#f7c655", "#b3c0da"


def _first(*names: str) -> list[str]:
    have = {f.name for f in fontManager.ttflist}
    return [next(n for n in names if n in have)]


SERIF = _first("Garamond", "EB Garamond", "Palatino Linotype", "Georgia", "DejaVu Serif")
TEXT = _first("Palatino Linotype", "Palatino", "Georgia", "DejaVu Serif")
SANS = _first("Franklin Gothic Medium", "Arial", "DejaVu Sans")
W, H = 183.0, 150.0  # every piece shares one format
FOIL = ["#b8862f", "#f9dc8c", "#e2b04a", "#fff0b8", "#d39a35"]
MM = 72 / 25.4


def cases() -> list[dict]:
    data = json.loads((ROOT / "evals/evals.json").read_text(encoding="utf-8"))["evals"]
    return [e for e in data if e["after_file"]]


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


@lru_cache(maxsize=None)
def width(s: str, family: tuple, size: float, weight: str = "normal", style: str = "normal") -> float:
    """Advance width in millimetres, independent of the renderer."""
    if not s:
        return 0.0
    fp = FontProperties(family=list(family), weight=weight, style=style)
    ext = lambda t: TextPath((0, 0), t, size=100, prop=fp).get_extents().x1  # noqa: E731
    return (ext(s + "|") - ext("|")) * size / 100 / MM


def write_csv(name: str, rows: list[dict]) -> Path:
    path = HERE / "data" / name
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return path


def cloth(ax) -> None:
    """Woven book cloth, lit from the upper left. Fixed seed, so every build is identical."""
    nx, ny = 1464, 1200
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:1:ny * 1j, 0:1:nx * 1j]
    light = np.exp(-(((xx - 0.34) / 0.62) ** 2 + ((yy - 0.22) / 0.72) ** 2))
    base = np.array([10, 24, 54]) + light[..., None] * np.array([16, 30, 52])
    warp = gaussian_filter(rng.normal(size=(ny, nx)), (7, 0.5))
    weft = gaussian_filter(rng.normal(size=(ny, nx)), (0.5, 7))
    weave = (warp / warp.std() + weft / weft.std()) * 1.5
    rgb = np.clip(base + weave[..., None], 0, 255).astype(np.uint8)
    ax.imshow(rgb, extent=(0, W, 0, H), zorder=-10, aspect="auto", interpolation="bilinear")


def glow(ax, boxes, colour: str, blur: float, strength: float, dx: float = 0.0, dy: float = 0.0, z: float = 0.5) -> None:
    """Soft light or shadow under rectangles given as (x, y, w, h) in millimetres."""
    k = 4
    m = np.zeros((int(H * k), int(W * k)))
    for x, y, w, h in boxes:
        r0, r1 = sorted((int((H - y - dy) * k), int((H - y - h - dy) * k)))
        m[max(r0, 0):max(r1, 0), max(int((x + dx) * k), 0):int((x + w + dx) * k)] = 1
    rgba = np.zeros((*m.shape, 4))
    rgba[..., :3] = matplotlib.colors.to_rgb(colour)
    rgba[..., 3] = gaussian_filter(m, blur * k) * strength
    ax.imshow(rgba, extent=(0, W, 0, H), zorder=z, aspect="auto", interpolation="bilinear")


def foil(ax, patch, box, z: float, angle: float = 0.35) -> None:
    """Fill a patch with brushed gilt. box is (x0, x1, y0, y1) in millimetres."""
    x0, x1, y0, y1 = box
    yy, xx = np.mgrid[0:1:60j, 0:1:500j]
    span = (x1 - x0) / 70
    t = ((xx * span + (1 - yy) * angle) % 1.0)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("foil", FOIL + FOIL[:1])
    patch.set(facecolor="none", edgecolor="none")
    ax.add_patch(patch)
    im = ax.imshow(cmap(t), extent=box, origin="lower", zorder=z, aspect="auto", interpolation="bilinear")
    im.set_clip_path(patch)


def stamp(ax, x: float, y: float, s: str, size: float, gilt: bool = False, colour: str = PAPER, ha: str = "left", z: float = 9) -> float:
    """Set display type as outlines; gilt type gets foil and a pressed edge. Returns the advance in mm."""
    fp = FontProperties(family=SERIF, weight="bold")
    adv = width(s, tuple(SERIF), size, "bold")
    x -= {"left": 0, "right": adv, "center": adv / 2}[ha]
    path = TextPath((0, 0), s, size=size, prop=fp)
    place = lambda dx, dy: path.transformed(Affine2D().scale(1 / MM).translate(x + dx, y + dy))  # noqa: E731
    ax.add_patch(PathPatch(place(0.22, -0.28), facecolor="#050c1c", edgecolor="none", alpha=0.55, zorder=z - 0.2))
    if gilt:
        foil(ax, PathPatch(place(0, 0)), (x - 1, x + adv + 1, y - size * 0.1, y + size * 0.3), z)
    else:
        ax.add_patch(PathPatch(place(0, 0), facecolor=colour, edgecolor="none", zorder=z))
    return adv


def balanced(text: str, family: list[str], size: float, room: float, lead: float):
    """typeset() at the narrowest measure that adds no line, so no line ends in a stray word."""
    depth = typeset(text, family, size, room, lead)[1]
    return next(out for m in np.arange(room * 0.4, room + 0.5, 0.5) if (out := typeset(text, family, size, min(m, room), lead))[1] <= depth)


def bookplate(ax, right: float, bottom: float, h: float) -> float:
    """Mount the Literary logo in its own colours on a gilt-edged cream plate. Returns the plate's left edge."""
    src = Image.open(HERE.parent / "Literary_Logo.jpeg").convert("RGB")
    a = np.asarray(src).astype(float)
    cream = np.median(a[:40].reshape(-1, 3), axis=0)
    ink = np.abs(a - cream).max(axis=2)
    ys, xs = np.nonzero(ink > 90)
    keep = np.clip((ink - 14) / 30, 0, 1)[..., None]  # flatten JPEG noise into the plate colour
    a = (a * keep + cream * (1 - keep))[ys.min() - 4:ys.max() + 5, xs.min() - 4:xs.max() + 5]
    logo = Image.fromarray(a.round().astype(np.uint8))
    logo = logo.resize((px := 1200 if h < 12 else 1800, round(px * logo.height / logo.width)), Image.LANCZOS)
    k = h / 7.6  # everything scales from the corner size
    pad_x, pad_y = 1.9 * k, 1.25 * k
    lh = h - 2 * pad_y
    w = lh * logo.width / logo.height + 2 * pad_x
    x = right - w
    glow(ax, [(x, bottom, w, h)], "#030814", 1.1, 0.8, 0.5, -0.7, 8)
    plate = lambda g: FancyBboxPatch((x + g, bottom + g), w - 2 * g, h - 2 * g, boxstyle=f"round,pad=0,rounding_size={0.8 * k ** 0.5 - g}")  # noqa: E731
    foil(ax, plate(0), (x, right, bottom, bottom + h), 8.2)
    face = plate(0.28)
    face.set(facecolor=cream / 255, edgecolor="none", zorder=8.4)
    ax.add_patch(face)
    ax.imshow(np.asarray(logo), extent=(x + pad_x, right - pad_x, bottom + pad_y, bottom + h - pad_y),
              zorder=8.6, aspect="auto", interpolation="antialiased")
    return x


@contextmanager
def piece(stem: str, title: str, gilt: str, deck: str, footer: str, unit: str, data: Path, alt: str):
    """Yield a framed millimetre axes on blue cloth, then export PNG, SVG and the record files."""
    assert title.count(gilt) == 1, (title, gilt)
    height = H
    prof = load_profile("neutral")
    prof.raster_dpi["mixed"] = 450  # the small type is meant to be read when zoomed
    with figure(prof, "double", height, look="editorial", mode="editorial") as fig, \
            matplotlib.rc_context({
                "svg.fonttype": "path", "text.hinting": "none", "mathtext.fontset": "custom",
                "mathtext.it": f"{SERIF[0]}:italic:bold", "mathtext.rm": f"{SERIF[0]}:bold"}):
        fig.set_layout_engine("none")
        fig.set_facecolor(CLOTH)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set(xlim=(0, W), ylim=(0, height))
        ax.axis("off")
        cloth(ax)
        for inset, lw in ((2.5, 1.5), (3.5, 0.45)):  # gilt fillets, as on a bound cover
            ax.add_patch(Rectangle((inset, inset), W - 2 * inset, H - 2 * inset, facecolor="none", edgecolor="#d8a945", lw=lw, zorder=1))
        x, (head, tail) = 7.3, title.split(gilt)
        for part, is_gilt in ((head, False), (gilt, True), (tail, False)):
            if part:
                x += stamp(ax, x, height - 15.6, part, 29, is_gilt)
        assert x < W - 5, ("title too wide", x)
        edge = bookplate(ax, W - 7.3, 4.9, 7.6)
        room = edge - 7.3 - 4
        rows: dict[float, list[str]] = {}
        for _, wy, word, *_ in balanced(footer, SANS, 6, room, 1)[0]:
            rows.setdefault(wy, []).append(word)
        assert len(rows) <= 2, (stem, "footer too long")
        footer = "\n".join(" ".join(r) for r in rows.values())
        ax.text(7.3, height - 20.4, deck, family=SANS, fontsize=8.2, color=MUTED, va="top", linespacing=1.4)
        ax.text(7.3, 5.6, footer, family=SANS, fontsize=6, color=MUTED, va="bottom", linespacing=1.35)
        yield ax
        ax.set(xlim=(0, W), ylim=(0, H))
        micro = [t for t in ax.texts if t.get_gid() == "micro"]
        for t in micro:
            t.remove()  # facsimile type: texture at banner size, readable on zoom
        for f in check_figure(fig, prof):
            if f.level != "ok":
                print("PREFLIGHT:", f.id, f.level, f.message)
        for t in micro:
            ax.add_artist(t)
        export(fig, HERE / stem, prof, ["png", "svg"])
    brief = {"claim": title, "unit_of_n": unit, "look": "custom (blue cloth, red pencil, gilt)", "mode": "editorial"}
    (HERE / f"{stem}.brief.yaml").write_text("\n".join(f"{k}: {json.dumps(v)}" for k, v in {
        **brief, "comparison": "before vs after benchmark fixture", "uncertainty_metric": "none (exact counts)",
        "missingness": "none", "journal": "neutral", "width": "double", "height_mm": height,
        "data_files": [f"data/{data.name}"]}.items()) + "\n", encoding="utf-8")
    (HERE / f"{stem}.alt-text.md").write_text(alt + "\n", encoding="utf-8")
    write_passport(HERE / stem, brief, prof, [data], HERE / f"{stem}.py", ai_tool="Figurista")
    record = HERE / f"{stem}.passport.md"  # keep the builder's local folders out of the published record
    record.write_text(record.read_text(encoding="utf-8").replace(str(HERE) + "\\", "").replace(str(HERE) + "/", ""), encoding="utf-8")


DROP = 0.115  # mm per point from a line's optical centre to its baseline; keeps words on one line level


def typeset(text: str, family: list[str], size: float, measure: float, lead: float, weight: str = "normal", x0: float = 0.0):
    """Wrap text to a measure. Return ([(x, y, word, start, end)], depth) in mm, y growing downward."""
    fam = tuple(family)
    space = width("n n", fam, size, weight) - width("nn", fam, size, weight)
    out, x, y = [], x0, 0.0
    for m in re.finditer(r"\S+", text):
        w = width(m.group(), fam, size, weight)
        if x + w > measure and x > 0:
            x, y = 0.0, y + lead
        out.append((x, y, m.group(), m.start(), m.end(), w))
        x += w + space
    return out, y + lead
