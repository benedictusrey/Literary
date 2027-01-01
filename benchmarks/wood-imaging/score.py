"""Score a Literary rewrite of the wood imaging article against the original.

Usage: python benchmarks/wood-imaging/score.py [candidate.md]
Without an argument it scores the stored reference rewrite. Exit code 1 means a release check failed.
The manuscripts in local/ are not distributed: see README.md.
"""

from __future__ import annotations

import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))

import literary_check as lc  # noqa: E402

BEFORE = HERE / "local" / "before.md"
AFTER = HERE / "local" / "after.md"
NUMBER = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*")
# Results of the stored rewrite. A later release must match or beat them.
BASELINE = {"passing_dimensions": 4, "hotspots": 0}
OPEN_REQUESTS = 2  # [DATA NEEDED] marks that only the authors can resolve
REFORMATTED = {"14.000": "14,000"}  # same number, house format
ROUNDED = {"13"}  # part of a rounded range that the rewrite gives as exact values
# Nature Communications article guidelines, checked on 2027-01-01.
CAPS = {"title_words": 15, "abstract_words": 200, "main_text_words": 5000, "methods_words": 3000, "longest_legend": 350,
        "references": 70, "display_items": 10}


def paper(text: str) -> str:
    """Return the article without the notice and the author queries."""
    return "\n".join(line for line in text.split("\n## Items Requiring", 1)[0].split("\n") if not line.startswith("> "))


def parts(text: str) -> dict[str, str]:
    return dict(re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", paper(text), re.M | re.S))


def prose(text: str) -> str:
    """Drop figures, tables, equations, and table titles, which journals do not count as main text."""
    return "\n".join(line for line in text.split("\n") if not line.startswith(("![", "|", "$$", "**Table", "**Supp", "#")))


def measure(text: str) -> dict:
    report = lc.grade_manuscript(paper(text), venue="general")
    errors = lc.audit_manuscript(paper(text), venue="general")["errors"]
    words = sum(len(prose(body).split()) for name, body in parts(text).items() if not name.startswith(("References", "Supp")))
    return {
        "style_errors": sum("DATA NEEDED" not in e["message"] for e in errors),
        "open_requests": sum("DATA NEEDED" in e["message"] for e in errors),
        "passing_dimensions": sum(band == "PASS" for band in report["dimensions"].values()),
        "hotspots": report["total_hotspots"],
        "words": words,
        "sentence_stdev": round(report["metrics"]["sentence_length_stdev"], 2),
        "adjacent_overlap": round(report["metrics"]["adjacent_overlap_ratio"], 2),
    }


def journal(text: str) -> dict:
    """Measure the draft against the word and item limits of Nature Communications."""
    section, count = parts(text), lambda s: len(prose(s).split())
    methods = sum(count(v) for k, v in section.items() if "ethods" in k)
    main = sum(count(v) for k, v in section.items() if k.startswith(("Introduction", "Result", "Discussion", "Conclusion")))
    legends = re.findall(r"^!\[(.*?)\]\(", text, re.M)
    return {
        "title_words": len(text.split("\n", 1)[0][2:].split()),
        "abstract_words": len(section["Abstract"].split("Keywords:")[0].split()),
        "main_text_words": main,
        "methods_words": methods,
        "longest_legend": max(len(x.split()) for x in legends),
        "references": len(re.findall(r"^\\\[\d+", section["References"], re.M)),
        "display_items": len(legends) + len(re.findall(r"^\*\*Table \d", text, re.M)),
    }


def cited(text: str) -> set[int]:
    found: set[int] = set()
    for group in re.findall(r"(?<!\\)\[(\d[\d,\u2013 -]*)\]", text):
        for item in group.split(","):
            ends = [int(n) for n in re.findall(r"\d+", item)]
            found |= set(range(ends[0], ends[-1] + 1))
    return found


def fidelity(before: str, after: str) -> dict:
    def numbers(text: str) -> set[str]:
        body = "\n".join(v for k, v in parts(text).items() if k != "References")
        body = re.sub(r"\(figures/\S+\)|(?<!\\)\[\d[\d,\u2013 -]*\]|\[AQ\d\]", " ", body)
        return {REFORMATTED.get(n, n) for n in NUMBER.findall(body)}

    old, new = paper(before), paper(after)
    tables = lambda t: sorted(re.findall(r"^\|.*$", t, re.M))  # noqa: E731
    return {
        "numbers_lost": sorted(numbers(old) - numbers(new) - ROUNDED),
        "numbers_invented": sorted(numbers(new) - numbers(old)),
        "citations_lost": sorted(cited(old) - cited(new)),
        "citations_invented": sorted(cited(new) - cited(old)),
        "tables_identical": tables(old) == tables(new),
        "references_identical": parts(before)["References"].strip() == parts(after)["References"].strip(),
    }


def failures(result: dict, facts: dict, limits: dict) -> list[str]:
    bad = [k for k, v in facts.items() if (v is False if k.endswith("identical") else bool(v))]
    bad += [k for k, v in limits.items() if v > CAPS[k]]
    if result["style_errors"]:
        bad.append("style_errors")
    if result["open_requests"] < OPEN_REQUESTS:
        bad.append("open_requests: a request to the authors was filled in or dropped")
    if result["passing_dimensions"] < BASELINE["passing_dimensions"]:
        bad.append("passing_dimensions")
    if result["hotspots"] > BASELINE["hotspots"]:
        bad.append("hotspots")
    return bad


if __name__ == "__main__":
    if not BEFORE.is_file():
        sys.exit("local/before.md is not distributed with this repository. See README.md.")
    candidate = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else AFTER
    source, revised = BEFORE.read_text(encoding="utf-8"), candidate.read_text(encoding="utf-8")
    first, second = measure(source), measure(revised)
    for key in first:
        print(f"{key:20} {first[key]:>8} -> {second[key]}")
    was, now = journal(source), journal(revised)
    for key in now:
        print(f"{key:20} {was[key]:>8} -> {now[key]} (limit {CAPS[key]})")
    facts = fidelity(source, revised)
    for key, value in facts.items():
        print(f"{key:20} {value}")
    problems = failures(second, facts, now)
    print("PASS" if not problems else "FAIL: " + ", ".join(problems))
    sys.exit(bool(problems))
