#!/usr/bin/env python3
"""Compile canonical SKILL.md and references/ into Gemini Web App Gem artifacts."""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import sys

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import literary_check as lc  # noqa: E402

ORDERED_REFERENCES = [
    ("references/prose-craft.md", "[REF:PROSE]", "Universal prose craft, local rewrite playbook, and zero-dash punctuation"),
    ("references/venues-natural-science.md", "[REF:NAT-SCI]", "Nature, PNAS, and natural-science empirical dials"),
    ("references/venues-social-science.md", "[REF:SOC-SCI]", "Nature Human Behaviour and APA JARS Quant/Qual/Mixed"),
    ("references/analytical-genres.md", "[REF:GENRES]", "PRISMA 2020 syntheses, Pautasso reviews, explainers, and policy essays"),
    ("references/qc-rubric.md", "[REF:QC]", "5-dimension grading engine, operational schemas, Locked Spans, and Web fallback"),
]

MAX_GEM_INSTRUCTIONS_CHARS = 7000
MAX_KNOWLEDGE_PACK_CHARS = 45000
FORBIDDEN_WEB_LEAKS = (
    "references/",
    "Files Loaded",
    "saved to non-destructive sidecar",
    "1 conditional local repair pass",
    "1 pass + 1 conditional repair",
    "Upload literary-knowledge-pack.md",
    "literary_check.py",
    "scripts/",
    "research/sources/",
    "WEB_SWAP:",
    "installed literature or citation skills",
    "--venue",
    "Craft Kernel",
)
FORBIDDEN_PACK_LEAKS = ("scripts/", "literary_check.py", "research/sources/", "WEB_SWAP:")

WEB_SWAP_REPLACEMENTS = {
    "routing": "Consult **at most two** `[REF:...]` Knowledge Pack sections per run using the mode, workload, and profile rules below.",
    "sidecar": (
        "3. **Non-destructive Web output:** Gemini Web App cannot write local files. "
        "In `tune` or `rewrite`, deliver a copy-ready Markdown block labeled `<stem>.folio-01.md` "
        "(or `draft.folio-01.md` when text is pasted inline in chat); in `grade`, emit a read-only scorecard."
    ),
    "triage": "1. **Triage uploaded inputs:** Inspect pasted text or attachments, confirm the target manuscript, and note missing context.",
    "lookup": (
        "4. **Optional live verification:** When asked to verify external references, use built-in web search if available; "
        "when offline, mark external references `[UNVERIFIED - WEB/OFFLINE]` and reserve `[CITATION NEEDED]` strictly for unprovided sources."
    ),
    "craft-kernel": "Apply core prose craft and zero-dash rules from `[REF:PROSE]`.",
    "phase3": (
        "2. **Gemini Web App verification and delivery (1 manual pass cap):**\n"
        "   - Run `[REF:QC]` manually once (no local validator exists on Gemini Web App).\n"
        "   - Label unconfirmed external citations `[UNVERIFIED - WEB/OFFLINE]` and note counts are manual estimates.\n"
        "   - Deliver: (a) read-only scorecard (`grade`) or copy-ready Markdown block labeled `<stem>.folio-01.md` "
        "(or `draft.folio-01.md` for pasted text), (b) 3-5 plain-English change bullets or before/after diffs, and "
        "(c) **Items Requiring Author Verification**."
    ),
}


def _normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _strip_frontmatter(text: str) -> str:
    norm = _normalize_newlines(text)
    body, _ = lc._strip_frontmatter(norm)
    return body.lstrip("\n")


def _compute_source_digest(root: pathlib.Path) -> str:
    h = hashlib.sha256()
    paths = [root / "SKILL.md"] + [root / rel for rel, _, _ in ORDERED_REFERENCES]
    for path in paths:
        h.update(path.relative_to(root).as_posix().encode("utf-8"))
        h.update(b"\n")
        h.update(_normalize_newlines(path.read_text(encoding="utf-8")).encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()[:12]


def _swap_marker_block(text: str, block_id: str, replacement: str) -> str:
    start_tag = f"[//]: # (WEB_SWAP:{block_id}:start)"
    end_tag = f"[//]: # (WEB_SWAP:{block_id}:end)"
    start_count = text.count(start_tag)
    end_count = text.count(end_tag)
    if start_count != 1 or end_count != 1 or text.index(start_tag) >= text.index(end_tag):
        raise ValueError(
            f"Malformed WEB_SWAP markers for '{block_id}': start={start_count}, end={end_count}."
        )
    pattern = re.compile(re.escape(start_tag) + r"\n.*?\n" + re.escape(end_tag), flags=re.DOTALL)
    updated, count = pattern.subn(lambda _m: replacement, text)
    if count != 1:
        raise ValueError(f"Expected 1 paired WEB_SWAP block for '{block_id}', found {count}.")
    return updated


def _assert_no_leaks(text: str, forbidden: tuple[str, ...], artifact_name: str) -> None:
    for token in forbidden:
        if token in text:
            raise ValueError(f"Forbidden token '{token}' leaked into {artifact_name}.")


def _demote_reference_markdown(content: str, ref_id: str) -> str:
    """Demote headings by 1 level (capped at H6, skipping fenced code) and hoist ref_id into H2."""
    lines = _normalize_newlines(content).strip().splitlines()
    fenced = lc._paired_fence_lines(lines)
    out: list[str] = []
    hoisted_h1 = False

    for idx, line in enumerate(lines):
        if idx in fenced:
            out.append(line)
            continue
        if line.strip() == ref_id:
            continue
        m = re.match(r"^(#{1,6})(\s+.*)$", line)
        if m:
            hashes, rest = m.group(1), m.group(2)
            if len(hashes) == 1 and not hoisted_h1:
                out.append(f"## {ref_id}{rest}")
                hoisted_h1 = True
            else:
                new_level = min(6, len(hashes) + 1)
                out.append("#" * new_level + rest)
        else:
            out.append(line)

    collapsed = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    return collapsed


def _adapt_skill_for_gemini_web(skill_body: str, digest: str) -> str:
    text = skill_body

    for block_id, replacement in WEB_SWAP_REPLACEMENTS.items():
        text = _swap_marker_block(text, block_id, replacement)

    for rel_path, ref_id, _ in ORDERED_REFERENCES:
        text = text.replace(f"`{rel_path}`", f"`{ref_id}`")
        text = text.replace(rel_path, ref_id)

    header = f"GENERATED - DO NOT EDIT (source-sha256: {digest}; rebuilt by build_gem_pack)\n\n"
    compiled = header + text.strip() + "\n"

    punct = lc.check_punctuation(compiled)
    if punct:
        raise ValueError(f"Compiled Gem instructions failed punctuation check: {punct}")
    _assert_no_leaks(compiled, FORBIDDEN_WEB_LEAKS, "gem-instructions.md")
    if len(compiled) > MAX_GEM_INSTRUCTIONS_CHARS:
        raise ValueError(
            f"Compiled Gem instructions exceed {MAX_GEM_INSTRUCTIONS_CHARS} characters ({len(compiled)})."
        )
    return compiled


def _build_knowledge_pack(root: pathlib.Path, digest: str) -> str:
    lines = [
        "# Literary Knowledge Pack (Gemini Web App)",
        "",
        f"GENERATED - DO NOT EDIT (source-sha256: {digest}; rebuilt by build_gem_pack)",
        "",
        "## Quick Reference Index",
        "",
        "| Section ID | Scope |",
        "| :--- | :--- |",
    ]
    for _, ref_id, desc in ORDERED_REFERENCES:
        lines.append(f"| `{ref_id}` | {desc} |")
    lines.append("")

    for rel_path, ref_id, _ in ORDERED_REFERENCES:
        raw_content = (root / rel_path).read_text(encoding="utf-8")
        demoted = _demote_reference_markdown(raw_content, ref_id)
        lines.append("***")
        lines.append("")
        lines.append(demoted)
        lines.append("")

    pack = "\n".join(lines).rstrip() + "\n"
    punct = lc.check_punctuation(pack)
    if punct:
        raise ValueError(f"Compiled Knowledge Pack failed punctuation check: {punct}")
    _assert_no_leaks(pack, FORBIDDEN_PACK_LEAKS, "literary-knowledge-pack.md")
    if len(pack) > MAX_KNOWLEDGE_PACK_CHARS:
        raise ValueError(
            f"Compiled Knowledge Pack exceeds {MAX_KNOWLEDGE_PACK_CHARS} characters ({len(pack)})."
        )
    return pack


def build_gem_pack(root: pathlib.Path) -> tuple[str, str]:
    """Compile (gem_instructions, knowledge_pack) deterministically from canonical skill files."""
    skill_path = root / "SKILL.md"
    if not skill_path.is_file():
        raise FileNotFoundError(f"Canonical SKILL.md not found at {skill_path}")
    for rel_path, _, _ in ORDERED_REFERENCES:
        if not (root / rel_path).is_file():
            raise FileNotFoundError(f"Canonical reference missing: {root / rel_path}")

    digest = _compute_source_digest(root)
    skill_body = _strip_frontmatter(skill_path.read_text(encoding="utf-8"))
    gem_instructions = _adapt_skill_for_gemini_web(skill_body, digest)
    knowledge_pack = _build_knowledge_pack(root, digest)
    return gem_instructions, knowledge_pack


def write_or_check(root: pathlib.Path, check_only: bool = False) -> int:
    """Write compiled Gemini Web App artifacts or verify they match canonical sources."""
    gem_text, pack_text = build_gem_pack(root)
    out_dir = root / "dist" / "gemini-web"
    targets = {
        out_dir / "gem-instructions.md": gem_text,
        out_dir / "literary-knowledge-pack.md": pack_text,
    }

    if check_only:
        stale: list[str] = []
        for path, expected in targets.items():
            if not path.is_file():
                stale.append(f"missing: {path.relative_to(root).as_posix()}")
                continue
            actual = _normalize_newlines(path.read_text(encoding="utf-8"))
            if actual != expected:
                stale.append(f"stale: {path.relative_to(root).as_posix()}")
        if stale:
            for item in stale:
                print(f"DRIFT: {item}", file=sys.stderr)
            return 1
        print("OK: dist/gemini-web artifacts are fresh and match canonical sources.")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    for path, content in targets.items():
        path.write_text(content, encoding="utf-8", newline="\n")
    print(
        f"Built dist/gemini-web/gem-instructions.md ({len(gem_text)} chars) "
        f"and dist/gemini-web/literary-knowledge-pack.md ({len(pack_text)} chars)."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="build_gem_pack",
        description="Compile canonical SKILL.md and references/ into Gemini Web App Gem files.",
    )
    parser.add_argument("--check", action="store_true", help="Fail non-zero if dist/gemini-web is stale or missing.")
    parser.add_argument(
        "--root",
        type=pathlib.Path,
        default=SCRIPT_DIR.parent,
        help="Repository root containing SKILL.md and references/.",
    )
    args = parser.parse_args(argv)
    return write_or_check(args.root.resolve(), check_only=args.check)


if __name__ == "__main__":
    sys.exit(main())
