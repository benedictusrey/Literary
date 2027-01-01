"""Build the README header from the Literary logo, plus web-sized copies of the showcase pieces."""
import matplotlib
from matplotlib.patches import Rectangle
from PIL import Image

import showcase_common as sc

OUT = sc.HERE.parent / "readme"
HEAD, GILT = "Clearer papers, with ", "your facts kept intact"


def header() -> None:
    sc.H = 62.0  # cloth, glow and frame all read the shared height
    fig = matplotlib.figure.Figure(figsize=(sc.W / 25.4, sc.H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, sc.W), ylim=(0, sc.H))
    ax.axis("off")
    sc.cloth(ax)
    for inset, lw in ((2.5, 1.5), (3.5, 0.45)):
        ax.add_patch(Rectangle((inset, inset), sc.W - 2 * inset, sc.H - 2 * inset, facecolor="none", edgecolor="#d8a945", lw=lw, zorder=1))
    h = 28.0
    w = sc.W / 2 - sc.bookplate(fig.add_axes([0, 0, 0.01, 0.01], visible=False), sc.W / 2, 0, h)
    sc.bookplate(ax, sc.W / 2 + w / 2, 23.0, h)
    size = 17
    adv = [sc.width(s, tuple(sc.SERIF), size, "bold") for s in (HEAD, GILT)]
    x = (sc.W - sum(adv)) / 2
    sc.stamp(ax, x, 11.6, HEAD, size)
    sc.stamp(ax, x + adv[0], 11.6, GILT, size, True)
    ax.set(xlim=(0, sc.W), ylim=(0, sc.H))
    tmp = OUT / "header.png"
    fig.savefig(tmp, dpi=450)
    im = Image.open(tmp).convert("RGB")
    im.resize((2000, round(2000 * im.height / im.width)), Image.LANCZOS).save(OUT / "header.webp", quality=90, method=6)
    tmp.unlink()


def copies() -> None:
    for src in sorted(sc.HERE.glob("showcase?_*.png")):
        im = Image.open(src).convert("RGB")
        im.resize((1600, round(1600 * im.height / im.width)), Image.LANCZOS).save(OUT / f"{src.stem}.webp", quality=88, method=6)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    copies()
    header()
