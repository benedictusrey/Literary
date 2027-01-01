"""Build the before, after, and tracked-changes Word files for the wood imaging benchmark.

Usage: python benchmarks/wood-imaging/build_docx.py
Reads local/before.md and local/after.md, which are not distributed (see README.md), and
writes three Word files beside them in the two-column layout of the source article.
Needs pandoc. The tracked-changes file also needs Microsoft Word on Windows and pywin32.
"""

from __future__ import annotations

import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from lxml import etree

HERE = pathlib.Path(__file__).resolve().parent
LOCAL = HERE / "local"
NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
W = "{" + NS + "}"
FONT, INK, BLUE, ASK = "Cambria", "1A1A1A", "1B7FB5", "B3261E"
PAGE = {"w": "11906", "h": "15874"}
SIDE, GAP = 750, 310
FULL = 11906 - 2 * SIDE
COLUMN = (FULL - GAP) // 2
AUTHORS = [("Benedictus Reynaldo Hartanto", "a"), ("Te Ma", "a"), ("Yohei Kurata", "b"), ("Hikaru Kobori", "c"),
           ("Satoru Tsuchikawa", "a"), ("Tetsuya Inagaki", "a,*")]
PLACES = [("a", "Department of Forest and Environmental Resources Sciences, Nagoya University, Nagoya, Japan"),
          ("b", "Department of Forest Science, Nihon University, Kanagawa, Japan"),
          ("c", "Department of Bioresource Science, Shizuoka University, Shizuoka, Japan")]
HEADER = {"before": "Original text, Inf. Process. Agric. 13 (2026) 358-372",
          "after": "Literary revision, not the published article"}
UNNUMBERED = ("Abstract", "CRediT", "Declaration", "Acknowledg", "Data and code", "Author contributions",
              "Competing", "References", "Supplementary", "Items Requiring")
# Figure: top or bottom of its page, width in inches, and the paragraph it is anchored before (None keeps its place).
SPOTS = {
    "before": {1: ("top", 5.8, "This study investigates wood"), 2: ("top", 5.6, None), 3: ("top", 5.2, None), 4: ("bottom", 5.6, None), 5: ("top", 3.9, None),
               6: ("bottom", 4.8, "An equation for predicting"), 7: ("top", 5.6, "Furthermore, Fig. 6"), 8: ("top", 5.2, "Further detailed analysis"),
               9: ("top", 4.8, None)},
    "after": {1: ("top", 5.8, None), 2: ("top", 4.6, "Thresholding and contour"), 3: ("bottom", 5.0, "Thresholding and contour"),
              4: ("top", 6.2, "Overall, 43.9%"), 5: ("bottom", 4.2, "Overall, 43.9%"), 6: ("top", 5.4, "Ten-fold cross-validation"),
              7: ("bottom", 5.8, "Ten-fold cross-validation"), 8: ("top", 4.5, "Supplying the predicted"), 9: ("bottom", 4.3, "Supplying the predicted")},
}
NEW_PAGE = ("2.2. Image features separate",)  # headings that open a page so that two figures can share it
# Size in half-points, spacing in twips: taken from the source PDF.
STYLES = {
    "Normal": (16, {}), "BodyText": (16, {"first": 240, "jc": "both"}), "FirstParagraph": (16, {"first": 240, "jc": "both"}),
    "Compact": (16, {"jc": "both"}), "Heading1": (16, {"b": 1, "before": 240, "after": 210, "keep": 1}),
    "Heading2": (16, {"i": 1, "before": 210, "after": 210, "keep": 1}), "Heading3": (16, {"before": 60, "after": 0, "keep": 1, "first": 240}),
    "ArtTitle": (27, {"line": 340, "after": 200, "before": 260}), "ArtAuthors": (21, {"line": 270, "after": 120}),
    "ArtPlace": (13, {"i": 1, "line": 172}), "ArtNotice": (14, {"line": 190, "before": 160, "after": 60, "jc": "both"}),
    "ArtLabel": (14, {"line": 200, "before": 60, "after": 60}), "ArtSmall": (13, {"line": 172}), "ArtAbstract": (15, {"line": 192, "jc": "both"}),
    "FigCaption": (14, {"line": 180, "before": 60, "after": 200, "jc": "both"}), "TabCaption": (14, {"line": 190, "before": 160, "after": 60, "keep": 1}),
    "TabCell": (13, {"line": 172}), "RefItem": (13, {"line": 168, "hang": 300, "jc": "both"}), "EqLine": (16, {"auto": 1, "before": 80, "after": 80}),
    "RunHead": (14, {"i": 1}), "PageNo": (14, {"jc": "center"}),
}


def el(tag: str, *children, **attrs) -> etree._Element:
    node = etree.Element(W + tag)
    for key, value in attrs.items():
        node.set(W + key, str(value))
    node.extend(children)
    return node


def run(text: str, bold=False, italic=False, sup=False, color=None) -> etree._Element:
    props = el("rPr")
    if bold:
        props.append(el("b"))
    if italic:
        props.append(el("i"))
    if color:
        props.append(el("color", val=color))
    if sup:
        props.append(el("vertAlign", val="superscript"))
    body = el("t")
    body.text = text
    body.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return el("r", props, body)


def para(sid: str, *runs, extra=()) -> etree._Element:
    return el("p", el("pPr", el("pStyle", val=sid), *extra), *runs)


def set_styles(root: etree._Element) -> None:
    existing = {s.get(W + "styleId"): s for s in root.findall(W + "style")}
    for sid, (size, o) in STYLES.items():
        node = existing.get(sid)
        if node is None:
            node = el("style", el("name", val=sid), type="paragraph", customStyle="1", styleId=sid)
            root.append(node)
        for tag in ("pPr", "rPr"):
            for old in node.findall(W + tag):
                node.remove(old)
        ppr = el("pPr")
        if o.get("keep"):
            ppr.extend([el("keepNext"), el("keepLines")])
        ppr.append(el("widowControl"))
        ppr.append(el("spacing", before=o.get("before", 0), after=o.get("after", 0), line=240 if o.get("auto") else o.get("line", 210),
                      lineRule="auto" if o.get("auto") else "exact"))
        if o.get("hang"):
            ppr.append(el("ind", left=o["hang"], hanging=o["hang"]))
        else:
            ppr.append(el("ind", left=0, firstLine=o.get("first", 0)))
        ppr.append(el("jc", val=o.get("jc", "left")))
        if sid.startswith("Heading"):
            ppr.append(el("outlineLvl", val=int(sid[-1]) - 1))
        rpr = el("rPr", el("rFonts", ascii=FONT, hAnsi=FONT, cs=FONT, eastAsia=FONT))
        rpr.extend([el("b", val=int(bool(o.get("b")))), el("i", val=int(bool(o.get("i"))))])
        rpr.extend([el("color", val=INK), el("sz", val=size), el("szCs", val=size)])
        node.extend([ppr, rpr])
    for sid, color, bold in (("Cite", BLUE, False), ("Ask", ASK, True)):
        rpr = el("rPr", *([el("b")] if bold else []), el("color", val=color))
        root.append(el("style", el("name", val=sid), rpr, type="character", customStyle="1", styleId=sid))


def prepare(text: str) -> tuple[dict, str]:
    """Split off the front matter and mark headings, citations, and author queries for Word."""
    head, body = text.split("\n## Introduction", 1)
    keywords = re.search(r"^Keywords: (.+)$", head, re.M)[1]
    front = {"title": head.split("\n", 1)[0][2:], "notice": re.search(r"^> (.+)$", head, re.M)[1],
             "abstract": head.split("## Abstract", 1)[1].split("Keywords:")[0].strip(), "keywords": keywords.split(", ")}
    major = minor = third = 0
    lines, in_refs = [], False
    for line in ("## Introduction" + body).split("\n"):
        if line.startswith("#### "):
            third += 1
            line = f"### {third}) {line[5:]}"
        elif line.startswith("### "):
            minor, third = minor + 1, 0
            line = f"## {major}.{minor}. {line[4:]}"
        elif line.startswith("## "):
            in_refs = line.startswith("## References")
            if not line[3:].startswith(UNNUMBERED):
                major, minor, third = major + 1, 0, 0
                line = f"## {major}. {line[3:]}"
            line = line[1:]
        elif line and not in_refs and not line.startswith(("![", "|", "$$")):
            line = re.sub(r"(?<!\\)\[(AQ\d)\]|(?<!\\)\[(DATA NEEDED[^\]]*)\]", lambda m: f'[\\[{m[1] or m[2]}\\]]{{custom-style="Ask"}}', line)
            line = re.sub(r"\[(\d[\d,\u2013 -]*)\]", r'[\\[\1\\]]{custom-style="Cite"}', line)
            if not line.startswith("**"):
                line = re.sub(r"(?<!Supplementary )\b((?:Fig\.|Table) \d)", r'[\1]{custom-style="Cite"}', line)
        lines.append(line)
    return front, "\n".join(lines)


def inline(text: str) -> list:
    """Turn **bold**, *italic*, and ^sup^ into runs."""
    out = []
    for part in re.split(r"(\*\*.+?\*\*|\*.+?\*|\^.+?\^)", text):
        if part.startswith("**"):
            out.append(run(part[2:-2], bold=True))
        elif part.startswith("*") and len(part) > 1:
            out.append(run(part[1:-1], italic=True))
        elif part.startswith("^"):
            out.append(run(part[1:-1], sup=True))
        elif part:
            out.append(run(part))
    return out


def rule(side: str, size: int, color: str = INK, space: int = 1) -> etree._Element:
    return el("pBdr", el(side, val="single", sz=size, space=space, color=color))


def grid(widths: list[int], cells: list[list], borders=None) -> etree._Element:
    props = el("tblPr", el("tblW", w=sum(widths), type="dxa"))
    if borders is not None:
        props.append(borders)
    props.extend([el("tblLayout", type="fixed"), el("tblCellMar", el("left", w=0, type="dxa"), el("right", w=0, type="dxa"))])
    row = el("tr", *[el("tc", el("tcPr", el("tcW", w=w, type="dxa"), el("vAlign", val="top")), *c) for w, c in zip(widths, cells)])
    return el("tbl", props, el("tblGrid", *[el("gridCol", w=w) for w in widths]), row)


def front_matter(front: dict, label: str) -> list:
    shade = lambda: el("shd", val="clear", color="auto", fill="F0F0F0")  # noqa: E731
    names = []
    for i, (name, mark) in enumerate(AUTHORS):
        names += [run((", " if i else "") + name), run(" " + mark, sup=True, color=BLUE)]
    masthead = [
        para("ArtLabel", run(" "), extra=(rule("top", 4), shade(), el("spacing", before=0, after=0, line=160, lineRule="exact"))),
        para("ArtLabel", run("Literary full-paper benchmark"), extra=(shade(), el("spacing", before=0, after=0, line=420, lineRule="exact"), el("jc", val="center"))),
        para("ArtLabel", run({"before": "Before: the original text", "after": "After: revised with the Literary skill"}[label]),
             extra=(rule("bottom", 36, "000000", 10), shade(), el("spacing", before=0, after=0, line=220, lineRule="exact"), el("jc", val="center"))),
    ]
    size = masthead[1].find(f"{W}r/{W}rPr")
    size.extend([el("sz", val=28), el("szCs", val=28)])
    left = [para("ArtLabel", run("A R T I C L E  I N F O"), extra=(rule("bottom", 4),)), para("ArtSmall", run("Keywords:", italic=True))]
    left += [para("ArtSmall", run(k[0].upper() + k[1:])) for k in front["keywords"]]
    right = [para("ArtLabel", run("A B S T R A C T"), extra=(rule("bottom", 4),)), para("ArtAbstract", *inline(front["abstract"]))]
    return [
        *masthead, para("ArtTitle", run(front["title"])), para("ArtAuthors", *names),
        *[para("ArtPlace", run(mark, sup=True), run(" " + place)) for mark, place in PLACES],
        para("ArtSmall", run("* Corresponding author.")),
        para("ArtNotice", *inline(front["notice"]), extra=(el("pBdr", el("left", val="single", sz=18, space=6, color=ASK)), el("ind", left=140))),
        para("ArtSmall", extra=(rule("bottom", 4),)),
        grid([2900, 380, FULL - 3280], [left, [para("ArtSmall")], right]),
        para("ArtSmall", extra=(rule("bottom", 4),)), para("ArtSmall"),
    ]


def section(columns: int, kind: str, first: bool) -> etree._Element:
    node = el("sectPr")
    for tag, rid in (("header", "rIdHead"), ("footer", "rIdFoot")):
        ref = el(tag + "Reference", type="default")
        ref.set(f"{{{REL}}}id", rid)
        node.append(ref)
    if first:
        ref = el("footerReference", type="first")
        ref.set(f"{{{REL}}}id", "rIdFoot")
        node.append(ref)
    node.extend([el("type", val=kind), el("pgSz", **PAGE),
                 el("pgMar", top=1020, right=SIDE, bottom=1060, left=SIDE, header=620, footer=520, gutter=0),
                 el("cols", space=GAP, **({"num": columns} if columns > 1 else {}))])
    if first:
        node.append(el("titlePg"))
    return node


def set_style(node: etree._Element, sid: str) -> etree._Element:
    ppr = node.find(W + "pPr")
    if ppr is None:
        ppr = el("pPr")
        node.insert(0, ppr)
    for child in list(ppr):
        ppr.remove(child)
    ppr.append(el("pStyle", val=sid))
    return ppr


def text_of(node: etree._Element) -> str:
    return "".join(t.text or "" for t in node.iter(W + "t"))


def style_table(table: etree._Element) -> None:
    count = len(table.find(W + "tblGrid"))
    widths = [760, 860, 820, 780, 720] if count == 6 else [900, 700, 1180, 1180]
    widths.append(COLUMN - sum(widths))
    side = lambda name: el(name, val="single", sz=4, space=0, color=INK)  # noqa: E731
    props = el("tblPr", el("tblW", w=COLUMN, type="dxa"), el("tblBorders", side("top"), side("bottom")), el("tblLayout", type="fixed"),
               el("tblCellMar", el("left", w=50, type="dxa"), el("right", w=30, type="dxa")))
    table.replace(table.find(W + "tblPr"), props)
    table.replace(table.find(W + "tblGrid"), el("tblGrid", *[el("gridCol", w=w) for w in widths]))
    rows = table.findall(W + "tr")
    for r, row in enumerate(rows):
        for old in row.findall(W + "trPr"):
            row.remove(old)
        row.insert(0, el("trPr", el("cantSplit"), *([el("tblHeader")] if r == 0 else [])))
        for width, cell in zip(widths, row.findall(W + "tc")):
            for old in cell.findall(W + "tcPr"):
                cell.remove(old)
            cpr = el("tcPr", el("tcW", w=width, type="dxa"))
            if r == 0:
                cpr.append(el("tcBorders", side("bottom")))
            cell.insert(0, cpr)
            for p in cell.iter(W + "p"):
                ppr = set_style(p, "TabCell")
                if r < len(rows) - 1:
                    ppr.append(el("keepNext"))
                if r == 0:
                    ppr.append(el("spacing", before=40, after=40, line=172, lineRule="exact"))


def layout(root: etree._Element, front: dict, label: str, spots: dict) -> None:
    body = root.find(W + "body")
    for old in body.findall(W + "sectPr"):
        body.remove(old)
    figure, in_refs = 0, False
    for node in list(body):
        if node.tag == W + "tbl":
            if node.find(f".//{W}drawing") is not None:
                raise ValueError("figure wrapped in a table: use implicit figure paragraphs")
            style_table(node)
            follower = node.getnext()
            if follower is not None and follower.tag == W + "p":
                set_gap = follower.find(W + "pPr")
                if set_gap is None:
                    set_gap = el("pPr")
                    follower.insert(0, set_gap)
                set_gap.append(el("spacing", before=200))
            continue
        if node.tag != W + "p":
            continue
        sid = node.find(f"{W}pPr/{W}pStyle")
        sid = sid.get(W + "val") if sid is not None else ""
        words = text_of(node)
        if words.startswith(NEW_PAGE):
            node.find(W + "pPr").append(el("pageBreakBefore"))
        if sid == "Heading1":
            in_refs = words == "References"
        elif sid == "ImageCaption":
            match = re.match(r"Figure (\d)\. ", words)
            # pandoc may split the caption into runs: drop the label, then add a bold one
            drop = len(match[0])
            for t in node.iter(W + "t"):
                cut = min(drop, len(t.text or ""))
                t.text, drop = (t.text or "")[cut:], drop - cut
                t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            ppr = set_style(node, "FigCaption")
            ppr.append(frame(spots[int(match[1])][0]))
            node.insert(1, run(f"Fig. {match[1]}.  ", bold=True))
        elif node.find(f".//{W}drawing") is not None:
            figure += 1
            ppr = set_style(node, "FigCaption")
            ppr.extend([el("keepNext"), frame(spots[figure][0]), el("spacing", before=0, after=60, line=240, lineRule="auto"), el("jc", val="center")])
        elif re.match(r"(Supplementary )?Table \d\. ", words) and node.find(f".//{W}b") is not None:
            set_style(node, "TabCaption")
        elif in_refs and words:
            set_style(node, "RefItem")
        elif node.find("{http://schemas.openxmlformats.org/officeDocument/2006/math}oMathPara") is not None:
            set_style(node, "EqLine")
        elif node.find(f"{W}pPr/{W}numPr") is not None:
            ppr = node.find(W + "pPr")
            for old in ppr.findall(W + "ind"):
                ppr.remove(old)
            ppr.append(el("ind", left=260, hanging=180))
    place_figures(body, spots)
    tops = front_matter(front, label)
    ender = tops[-1].find(W + "pPr")
    ender.append(section(1, "nextPage", True))
    for i, node in enumerate(tops):
        body.insert(i, node)
    body.append(section(2, "continuous", False))


def place_figures(body: etree._Element, spots: dict) -> None:
    images = [n for n in body if n.tag == W + "p" and n.find(f".//{W}drawing") is not None]
    for number, image in enumerate(images, 1):
        start = spots[number][2]
        if start:
            caption = image.getnext()
            target = next(n for n in body if n.tag == W + "p" and text_of(n).startswith(start))
            target.addprevious(image)
            target.addprevious(caption)


def frame(spot: str) -> etree._Element:
    """Float a figure across both columns at the top or bottom of its page, as the article does."""
    return el("framePr", w=FULL, hSpace=0, vSpace=160, wrap="notBeside", vAnchor="margin", hAnchor="margin", xAlign="center", yAlign=spot)


def order_properties(root: etree._Element) -> None:
    rank = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr", "suppressLineNumbers", "pBdr", "shd",
            "tabs", "suppressAutoHyphens", "spacing", "ind", "contextualSpacing", "jc", "outlineLvl", "rPr", "sectPr"]
    for ppr in root.iter(W + "pPr"):
        ppr[:] = sorted(ppr, key=lambda n: rank.index(etree.QName(n).localname))


def scrub(name: str, data: bytes) -> bytes:
    if name == "docProps/core.xml":
        data = re.sub(rb"(<cp:lastModifiedBy>).*?(</cp:lastModifiedBy>)", rb"\1\2", data)
        data = re.sub(rb"<dc:creator>.*?</dc:creator>|<dc:creator\s*/>", b"<dc:creator>Hartanto et al.</dc:creator>", data)
    elif name == "docProps/app.xml":
        data = re.sub(rb"<(Company|Manager)>.*?</\1>", b"", data)
    return data


def rewrite(path: pathlib.Path, change, extra: dict | None = None) -> None:
    tmp = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for name in zin.namelist():
            if not name.endswith("/"):
                zout.writestr(name, scrub(name, change(name, zin.read(name))))
        for name, data in (extra or {}).items():
            zout.writestr(name, data)
    shutil.move(tmp, path)


def xml(node: etree._Element) -> bytes:
    return etree.tostring(node, xml_declaration=True, encoding="UTF-8", standalone=True)


def build(label: str, work: pathlib.Path) -> pathlib.Path:
    spots = SPOTS[label]
    front, text = prepare((LOCAL / f"{label}.md").read_text(encoding="utf-8"))
    source, out = work / f"{label}.md", LOCAL / f"wood-imaging-{label}.docx"
    source.write_text(re.sub(r"\]\(figures/fig(\d\d)\.png\)", lambda m: f"{m[0]}{{width={spots[int(m[1])][1]}in}}", text), encoding="utf-8")
    subprocess.run(["pandoc", "-f", "markdown-smart", str(source), "-o", str(out), "--resource-path", str(LOCAL), "-M", "lang=en-US"], check=True)
    head = etree.Element(W + "hdr", nsmap={"w": NS, "r": REL})
    tabs = el("tabs", el("tab", val="right", pos=FULL))
    head.append(para("RunHead", run("B.R. Hartanto et al."), el("r", el("tab")), run(HEADER[label]), extra=(tabs,)))
    foot = etree.Element(W + "ftr", nsmap={"w": NS, "r": REL})
    foot.append(para("PageNo", el("fldSimple", run("1"), instr=" PAGE ")))

    def change(name: str, data: bytes) -> bytes:
        if name == "word/styles.xml":
            root = etree.fromstring(data)
            set_styles(root)
            return xml(root)
        if name == "word/document.xml":
            root = etree.fromstring(data)
            layout(root, front, label, spots)
            order_properties(root)
            return xml(root)
        if name == "word/_rels/document.xml.rels":
            add = "".join(f'<Relationship Id="{i}" Type="{REL}/{kind}" Target="{kind}1.xml"/>' for i, kind in (("rIdHead", "header"), ("rIdFoot", "footer")))
            return data.replace(b"</Relationships>", add.encode() + b"</Relationships>")
        if name == "[Content_Types].xml":
            kind = "application/vnd.openxmlformats-officedocument.wordprocessingml."
            add = "".join(f'<Override PartName="/word/{k}1.xml" ContentType="{kind}{k}+xml"/>' for k in ("header", "footer"))
            return data.replace(b"</Types>", add.encode() + b"</Types>")
        return data

    rewrite(out, change, {"word/header1.xml": xml(head), "word/footer1.xml": xml(foot)})
    return out


def compare(before: pathlib.Path, after: pathlib.Path) -> None:
    import win32com.client

    word = win32com.client.DispatchEx("Word.Application")
    target = LOCAL / "wood-imaging-changes.docx"
    try:
        word.Visible = False
        word.DisplayAlerts = 0
        old = word.Documents.Open(str(before), ReadOnly=True)
        new = word.Documents.Open(str(after), ReadOnly=True)
        out = word.CompareDocuments(old, new, 2, 1, False, True, False, True, True, True, True, True, True, True, "Literary", True)
        out.SaveAs2(str(target), 16)
        for doc in (out, new, old):
            doc.Close(0)
    finally:
        word.Quit(0)
    rewrite(target, lambda name, data: data)


if __name__ == "__main__":
    if not (LOCAL / "after.md").is_file():
        sys.exit("local/before.md and local/after.md are not distributed with this repository. See README.md.")
    with tempfile.TemporaryDirectory() as folder:
        pair = [build(label, pathlib.Path(folder)) for label in ("before", "after")]
    if "--no-compare" not in sys.argv:
        try:
            compare(*pair)
        except ImportError:
            print("Skipped the tracked-changes file: it needs Microsoft Word and pywin32.")
    for made in sorted(LOCAL.glob("*.docx")):
        print(made.name, made.stat().st_size // 1024, "KB")
