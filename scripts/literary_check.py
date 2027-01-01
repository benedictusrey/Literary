#!/usr/bin/env python3
"""Deterministic quality validator, grading engine, fidelity guard, and atomic sidecar manager for Literary."""

from __future__ import annotations

import argparse
from collections import Counter
import errno
import json
import os
import pathlib
import re
import statistics
import sys
import tempfile
from typing import Any

BINARY_FALLBACK_EXTS = {".docx", ".doc", ".pdf", ".rtf", ".odt"}
BINARY_MAGIC_PREFIXES = (
    b"%PDF-",
    b"PK\x03\x04",
    b"PK\x05\x06",
    b"PK\x07\x08",
    b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",
    b"{\\rtf",
)
TEXT_CANDIDATE_EXTS = {".md", ".markdown", ".tex", ".txt", ".rst", ".qmd", ".rmd", ".bib"}
IGNORED_DIRS = {".git", "node_modules", "__pycache__", ".superpowers", ".venv", "venv", "dist", "build"}
SIDECAR_STEM_RE = re.compile(r"^(?P<base>.+)\.folio-(?P<num>\d{2,})$", re.IGNORECASE)
SIDECAR_FILE_RE = re.compile(r"\.folio-\d{2,}\.[^.]+$", re.IGNORECASE)

TABLE_DIVIDER_RE = re.compile(r"^\s*\|?(?:\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?\s*$")
HR_RE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
INLINE_CODE_RE = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1")
ASCII_URL_RE = re.compile(r"https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+")
LATEX_EM_DASH_RE = re.compile(r"(?<!-)---(?!-)|\\textemdash\b")
LATEX_EN_DASH_RE = re.compile(r"\\textendash\b")
PROSE_DOUBLE_HYPHEN_RE = re.compile(r"(?<!-)--(?!-)")
FENCE_OPEN_RE = re.compile(r"^ {0,3}(?:(`{3,})[^`]*$|(~{3,}).*$)")
HTML_COMMENT_INLINE_RE = re.compile(r"<!--.*?-->")
LATEX_DETECT_RE = re.compile(r"\\(?:documentclass|begin\{document\}|begin\{abstract\}|section\*?(?:\[|\{)|title\{)")
STRUCTURED_ABSTRACT_LABEL_RE = re.compile(
    r"^(?:\*\*|\*|_)?(?:background|context|objectives?|aims?|methods?|design|setting|"
    r"participants?|measures?|results?|findings?|conclusions?|interpretation|significance|"
    r"limitations?|registration)\s*[:.]",
    re.IGNORECASE,
)

VALID_VENUES = (
    "general",
    "nature",
    "nhb",
    "pnas",
    "jars-quant",
    "jars-qual",
    "jars-mixed",
    "prisma",
    "comment",
    "opinion",
)

NON_BODY_HEADINGS = {
    "references",
    "bibliography",
    "acknowledgements",
    "acknowledgments",
    "extended data",
    "data availability",
    "code availability",
    "author contributions",
    "competing interests",
    "funding",
    "protocol registration",
    "figure legends",
    "evidence ledger",
}

STRUCTURAL_HEADERS = {
    "summary",
    "summary paragraph",
    "abstract",
    "significance",
    "significance statement",
    "standfirst",
    "introduction",
    "results",
    "findings",
    "discussion",
    "method",
    "methods",
    "materials and methods",
} | NON_BODY_HEADINGS

EXCLUDED_MAIN_SECTIONS = {
    "summary",
    "summary paragraph",
    "abstract",
    "significance",
    "significance statement",
    "standfirst",
    "method",
    "methods",
    "materials and methods",
} | NON_BODY_HEADINGS

H3_SKIP_PARENTS = {
    "method",
    "methods",
    "materials and methods",
    "references",
    "bibliography",
    "evidence ledger",
    "extended data",
}

SKIP_PROSE_SECTIONS = {"references", "bibliography", "evidence ledger"}
CADENCE_OPENER_EXEMPT_SECTIONS = {"method", "methods", "materials and methods", "results"}

PNAS_NOVELTY_RE = re.compile(
    r"(?:\b(?:for the first time|first[- ]ever|unprecedented|groundbreaking|pioneering|unique discovery)\b"
    r"|\bfirst time\b(?!\s+(?:points?|steps?)\b)"
    r"|(?<!\ba\s)(?<!\bthe\s)(?<!\bthis\s)\bnovel(?=\s*[.,;:!?)]|\s*$)"
    r"|\bnovel(?=\s+(?!(?:in|on|at|by|for|from|with|about|that|which|was|is|were|are|to|of|written|published|titled|entitled|set|and|or|but|as)\b)[A-Za-z0-9]))",
    re.IGNORECASE,
)
P_VALUE_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:\*{1,2}|_{1,2})?p(?:\*{1,2}|_{1,2})?(?![A-Za-z0-9])\s*(?:<=|>=|<|>|=|\u2264|\u2265)\s*0?\.\d+",
    re.IGNORECASE,
)
EFFECT_SIZE_CI_RE = re.compile(r"\b(?:95%\s*)?CI\b")
EFFECT_SIZE_RE = re.compile(
    r"(?:\b(?:confidence interval|effect size|cohen'?s?\s*d|odds ratio|hazard ratio|risk ratio|"
    r"eta(?:\s*squared)?|omega(?:\s*squared)?|R(?:\^2|\u00b2)|SMD|"
    r"percentage points?|fold|mean difference)\b"
    r"|\b(?:beta|\u03b2|r|d|g|OR|HR|rho|\u03c1)\s*="
    r"|\[data needed[^\]]*\])",
    re.IGNORECASE,
)
JARS_QUAL_QUANT_RE = re.compile(
    r"\b(?:proved (?:our|the) hypothesis|statistically generalizable|"
    r"hypothesis testing|statistical significance)\b",
    re.IGNORECASE,
)
JARS_QUAL_REFLEXIVITY_RE = re.compile(
    r"\b(?:reflexiv\w*|positionality|researcher(?:s')?\s+background|"
    r"prior understanding\w*|researcher-participant)\b",
    re.IGNORECASE,
)
JARS_QUAL_TRANSFER_RE = re.compile(
    r"\b(?:transferabilit\w*|contextualized understanding\w*|limits of transfer)\b",
    re.IGNORECASE,
)
JARS_QUAL_INQUIRY_RE = re.compile(
    r"\b(?:approach to inquiry|interpretive|constructivist|phenomenolog\w*|"
    r"grounded theory|ethnograph\w*|critical inquiry|pragmatic|thematic analysis|"
    r"qualitative inquiry|descriptive qualitative)\b",
    re.IGNORECASE,
)
JARS_MIXED_WORDS_RE = re.compile(r"\bwords\s+(?:versus|vs\.?|and)\s+numbers\b", re.IGNORECASE)
JARS_MIXED_DESIGN_RE = re.compile(
    r"\b(?:convergent|explanatory sequential|exploratory sequential|"
    r"embedded design|mixed[- ]methods design)\b",
    re.IGNORECASE,
)
ABSTRACT_REF_RE = re.compile(
    r"(?:\[\d+(?:\s*,\s*\d+)*\]|\[@[^\]]+\]|\\cite\w*\{[^}]+\}|\(\d+(?:\s*,\s*\d+)*\)|"
    r"\([A-Z][A-Za-z-]+(?:\s+(?:and|&)\s+[A-Z][A-Za-z-]+|\s+et\s+al\.)?,?\s*\d{4}\))"
)
PLACEHOLDER_RE = re.compile(r"\[(?:CITATION NEEDED|DATA NEEDED)[^\]]*\]", re.IGNORECASE)
WORD_TOKEN_RE = re.compile(r"\d+(?:[.,]\d+)*|[^\W\d_]+(?:['-][^\W\d_]+)*", re.UNICODE)

# Grading Engine diction and cohesion patterns (Kobak 2025, Plaven-Sigray 2017, Crossley 2023)
DOMAIN_ALLOWLIST_RE = re.compile(
    r"\b(?:robust standard errors?|robust regression|robustness checks?|within-subjects?|"
    r"novel coronavirus|novel object recognition|statistically significant|significant difference)\b",
    re.IGNORECASE,
)
TIER1_LLM_CLICHE_RE = re.compile(
    r"\b(?:delv(?:e|es|ed|ing)|underscor(?:e|es|ed|ing)|showcas(?:e|es|ed|ing)|"
    r"pivotal|intricat(?:e|ely)|intricacies|meticulous(?:ly)?|realm|tapestry)\b",
    re.IGNORECASE,
)
TIER2_G_COMMON_WORDS = {
    "additionally",
    "comprehensive",
    "crucial",
    "enhancing",
    "exhibited",
    "insights",
    "notably",
    "particularly",
}
NOMINALIZATION_RE = re.compile(
    r"(?:\b(?:conduct(?:ed|ing|s)?|perform(?:ed|ing|s)?|carr(?:y|ied|ies|ying)\s+out)\s+an?\s+"
    r"(?:analysis|evaluation|assessment|investigation|examination|review|study)\s+of\b"
    r"|\b(?:mak(?:e|es|ing)|made)\s+a\s+(?:determination|comparison|decision)\s+of\b"
    r"|\bexhibit(?:ed|s|ing)?\s+an?\s+(?:increase|decrease|reduction|improvement|rise|drop)\s+in\b"
    r"|\butiliz(?:e|es|ed|ing)\b)",
    re.IGNORECASE,
)
THROAT_CLEARING_RE = re.compile(
    r"^(?:(?:it is important to note that|it should be noted that|"
    r"in today['\u2019]s rapidly evolving)\b|interestingly,)",
    re.IGNORECASE,
)
SCIENTIFIC_LOWER_START_RE = re.compile(
    r"^(?:pH|mRNA|cDNA|miRNA|siRNA|tRNA|rRNA|qPCR|fMRI|kDa|t-tests?|z-scores?|[pnrd]\s*[<=>\u2264\u2265])"
)
QUOTED_SPAN_RE = re.compile(r'"[^"]*"|\u201c[^\u201d]*\u201d')
LATEX_MATH_RE = re.compile(r"\$\$[\s\S]*?\$\$|\$[^$\n]+\$")
EXPLICIT_BRIDGE_RE = re.compile(
    r"^(?:instead|however|consequently|therefore|meanwhile|conversely|"
    r"by contrast|in contrast|for example|for instance|as a result|in response|"
    r"first|second|third|finally|even so|"
    r"(?:this|these|that|those|such)\s+(?!(?:is|are|was|were|be|been|has|have|had|"
    r"can|could|may|might|will|would|should|shows?|suggests?|indicates?|demonstrates?|"
    r"means?|implies?|proves?|remains?|occurs?)\b)[A-Za-z][A-Za-z-]{2,})\b",
    re.IGNORECASE,
)
ENGLISH_LANG_STOPWORDS = {
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has", "had",
    "not", "but", "they", "their", "which", "who", "what", "when", "where", "how", "all", "more",
    "most", "other", "some", "such", "only", "than", "can", "will", "should", "into", "after",
    "before", "between", "under", "during", "while", "because", "although", "however", "therefore",
    "within", "without", "across", "among", "been", "being", "does", "did", "would", "could",
    "might", "must", "our", "your", "its", "of", "to", "in", "is", "by", "at", "it", "we", "be",
    "or", "on", "as", "an",
}
NON_ENGLISH_STOPWORDS = {
    "el", "la", "los", "las", "del", "una", "con", "por", "para", "como", "pero", "este", "esta",
    "estos", "estas", "entre", "sobre", "desde", "hacia", "tambien", "le", "les", "des", "une",
    "dans", "pour", "avec", "sur", "pas", "plus", "mais", "comme", "cette", "ces", "sont", "nous",
    "vous", "der", "die", "das", "und", "den", "dem", "ein", "eine", "einer", "nicht", "mit",
    "auf", "fur", "sind", "wird", "werden", "auch", "nach", "bei", "oder", "aus", "durch",
    "yang", "dan", "dari", "untuk", "dengan", "pada", "dalam", "tidak", "ini", "itu", "oleh",
    "sebagai", "adalah", "atau", "juga", "dapat", "akan", "telah", "tersebut", "dos", "uma",
    "nao", "com", "pelos", "pelas", "degli", "della", "delle", "nel", "nella", "sono", "anche",
}
FIDELITY_NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9.-])-\d+(?:,\d{3})*(?:\.\d+)?(?:[eE][+-]?\d+)?%?"
    r"|(?<![A-Za-z0-9.])\d+(?:,\d{3})*(?:\.\d+)?(?:[eE][+-]?\d+)?%?"
)
FIDELITY_PVALUE_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:\*{1,2}|_{1,2})?p(?:\*{1,2}|_{1,2})?(?![A-Za-z0-9])\s*(<=|>=|<|>|=|\u2264|\u2265)\s*(0?\.\d+)",
    re.IGNORECASE,
)
CI_PREFIX_RE = re.compile(r"(?:(?:CI|IQR|CrI|HDI|PI|range|interval|bounds?)\s*:?|=)\s*$", re.IGNORECASE)
NUMERIC_BRACKET_RE = re.compile(r"\[(\d+(?:\s*[,;-]\s*\d+)*)\]")
DOI_INLINE_RE = re.compile(r"(?:https?://(?:dx\.)?doi\.org/|doi:\s*)(10\.\d{4,9}/[^\s)\],;\"'`]+)", re.IGNORECASE)
OFFLINE_TAG_RE = re.compile(r"\[UNVERIFIED\s*-\s*WEB/OFFLINE(?::[^\]]*)?\]", re.IGNORECASE)
HEDGE_CANONICAL_MAP = {
    "may": "may",
    "might": "may",
    "could": "may",
    "suggest": "suggest",
    "suggests": "suggest",
    "suggested": "suggest",
    "appear": "appear",
    "appears": "appear",
    "appeared": "appear",
    "possible": "possible",
    "possibly": "possible",
    "approximately": "approximately",
    "roughly": "approximately",
    "likely": "likely",
    "unlikely": "unlikely",
    "exploratory": "exploratory",
    "preliminary": "preliminary",
}
FIDELITY_HEDGE_WORDS = set(HEDGE_CANONICAL_MAP.keys())
APA_EXCLUDE_LABELS = {
    "january", "february", "march", "april", "may", "june", "july", "august", "september",
    "october", "november", "december", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep",
    "sept", "oct", "nov", "dec", "spring", "summer", "autumn", "fall", "winter", "figure", "fig",
    "figs", "table", "section", "sec", "chapter", "appendix", "study", "experiment", "model",
    "phase", "stage", "year", "since", "circa", "version", "copyright",
}
ENGLISH_STOPWORDS = {
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has", "had",
    "not", "but", "they", "their", "them", "these", "those", "which", "who", "whom", "whose", "what",
    "when", "where", "why", "how", "all", "any", "both", "each", "few", "more", "most", "other", "some",
    "such", "only", "own", "same", "than", "too", "very", "can", "will", "just", "should", "now", "also",
    "into", "over", "after", "before", "between", "under", "again", "further", "then", "once", "here",
    "there", "about", "above", "below", "through", "during", "while", "because", "although", "though",
    "whereas", "however", "therefore", "thus", "hence", "yet", "still", "since", "until", "unless",
    "whether", "either", "neither", "within", "without", "across", "among", "against", "toward",
    "towards", "upon", "onto", "been", "being", "does", "did", "doing", "would", "could", "might",
    "must", "shall", "may", "our", "your", "its", "his", "her", "out", "off", "per", "via", "many",
    "much", "well", "even", "ever", "already", "often", "rather", "quite", "almost", "several", "two",
    "one", "three", "four", "five", "first", "second", "third", "new", "used", "using", "based",
}


def _find_frontmatter_end(lines: list[str]) -> int | None:
    """Return 0-based closing index of valid YAML frontmatter, or None if unclosed/absent."""
    if not lines or lines[0].strip() != "---":
        return None
    has_yaml_key = False
    for idx in range(1, len(lines)):
        stripped = lines[idx].strip()
        if stripped == "---":
            return idx if has_yaml_key else None
        if re.match(r"^#{1,6}\s+", stripped):
            return None
        if re.match(r"^[A-Za-z_][A-Za-z0-9_-]*\s*:", stripped):
            has_yaml_key = True
    return None


def _is_latex_document(lines: list[str], fenced_lines: set[int]) -> bool:
    """Detect LaTeX syntax only outside paired fenced code blocks and inline code spans."""
    non_code = [INLINE_CODE_RE.sub(" ", ln) for i, ln in enumerate(lines) if i not in fenced_lines]
    return bool(LATEX_DETECT_RE.search("\n".join(non_code)))


def _mask_markdown_links_and_urls(text: str) -> str:
    """Strip Markdown link URLs and bare ASCII URLs without swallowing unmatched closing parens or trailing dashes."""
    cleaned = re.sub(r"\[([^\]]+)\]\(https?://[^)\s]+\)", r"\1", text)

    def _mask_url(m: re.Match[str]) -> str:
        tok = m.group(0)
        depth = 0
        cut = len(tok)
        for i, ch in enumerate(tok):
            if ch == "(":
                depth += 1
            elif ch == ")":
                if depth == 0:
                    cut = i
                    break
                depth -= 1
        return " " + tok[cut:]

    return ASCII_URL_RE.sub(_mask_url, cleaned)


def _strip_frontmatter(text: str) -> tuple[str, int]:
    """Return body without valid YAML frontmatter and count of stripped lines."""
    lines = text.splitlines()
    end_idx = _find_frontmatter_end(lines)
    if end_idx is not None:
        return "\n".join(lines[end_idx + 1 :]), end_idx + 1
    return text, 0


def _paired_fence_lines(lines: list[str]) -> set[int]:
    """Return 0-based line indices inside properly paired fenced code blocks."""
    fenced: set[int] = set()
    idx = 0
    total = len(lines)
    while idx < total:
        m = FENCE_OPEN_RE.match(lines[idx])
        if not m:
            idx += 1
            continue
        marker = m.group(1) or m.group(2)
        assert marker is not None
        ch = marker[0]
        min_len = len(marker)
        close_re = re.compile(rf"^ {{0,3}}{re.escape(ch)}{{{min_len},}}\s*$")
        close_idx: int | None = None
        for probe in range(idx + 1, total):
            if close_re.match(lines[probe]):
                close_idx = probe
                break
        if close_idx is not None:
            for k in range(idx, close_idx + 1):
                fenced.add(k)
            idx = close_idx + 1
        else:
            idx += 1
    return fenced


def _word_count(text: str) -> int:
    cleaned = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    return len(WORD_TOKEN_RE.findall(cleaned))


def _is_english_prose(text: str) -> bool:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return False
    ascii_letters = sum(1 for ch in letters if "a" <= ch.lower() <= "z")
    return (ascii_letters / len(letters)) >= 0.70


def _is_english_document(paragraphs: list[dict[str, Any]]) -> bool:
    """Distinguish English from Latin-script non-English manuscripts using disjoint document stopwords."""
    en_hits = 0
    non_en_hits = 0
    ascii_paras = [p for p in paragraphs if _is_english_prose(p["text"])]
    if not ascii_paras:
        return False
    for para in ascii_paras:
        cleaned = _strip_quotes_and_math(para["text"])
        for tok in re.findall(r"[a-z]+", cleaned.lower()):
            if tok in ENGLISH_LANG_STOPWORDS:
                en_hits += 1
            elif tok in NON_ENGLISH_STOPWORDS:
                non_en_hits += 1
    return non_en_hits <= en_hits


def _clean_for_diction(text: str) -> str:
    cleaned = INLINE_CODE_RE.sub(" ", text)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    cleaned = ASCII_URL_RE.sub(" ", cleaned)
    cleaned = _strip_quotes_and_math(cleaned)
    return DOMAIN_ALLOWLIST_RE.sub(" ", cleaned)


def _strip_quotes_and_math(text: str) -> str:
    cleaned = QUOTED_SPAN_RE.sub(" ", text)
    cleaned = LATEX_MATH_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\\cite\w*(?:\[[^\]]*\])*\{[^}]+\}", " ", cleaned)
    cleaned = re.sub(r"\[@[^\]]+\]", " ", cleaned)
    cleaned = re.sub(r"\\(?:emph|textbf|textit)\{([^}]+)\}", r"\1", cleaned)
    return cleaned


def _quote_anchor(text: str, max_words: int = 7) -> str:
    words = text.strip().split()
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words]) + "..."


def _split_sentences(paragraph_text: str) -> list[str]:
    protected = re.sub(
        r"\b(?:Ph\.D|U\.S\.A|U\.S|e\.g|i\.e|et al|Figs?|Eqs?|Dr|Prof|Mrs|Mr|Ms|vs|cf|No|Ref|Vol|Sec|p)\.",
        lambda m: m.group(0).replace(".", "<DOT>"),
        paragraph_text,
    )
    protected = re.sub(r"\bTable\s+\d+\.", lambda m: m.group(0).replace(".", "<DOT>"), protected)
    marked = re.sub(
        r'([.!?]["\'\u201d\u2019)]*)\s+(?=[0-9"\'(\u201c]|[^\W\d_])',
        r"\1\n",
        protected,
        flags=re.UNICODE,
    )
    raw = marked.splitlines()
    out: list[str] = []
    for chunk in raw:
        restored = chunk.replace("<DOT>", ".").strip()
        if not restored:
            continue
        if out and restored[0].islower() and not SCIENTIFIC_LOWER_START_RE.match(restored):
            out[-1] = out[-1] + " " + restored
        else:
            out.append(restored)
    return [s for s in out if _word_count(s) >= 2]


def _normalize_heading_label(heading: str) -> str:
    stripped = re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", heading.strip())
    return stripped.lower()


def _mask_paired_html_comments(lines: list[str], fenced_lines: set[int]) -> list[str]:
    """Replace only properly paired HTML comments outside fenced/inline code, preserving line indices."""
    probe_lines: list[str] = []
    for idx, line in enumerate(lines):
        if idx in fenced_lines:
            probe_lines.append(" " * len(line))
        else:
            probe_lines.append(INLINE_CODE_RE.sub(lambda m: " " * len(m.group(0)), line))
    probe_joined = "\n".join(probe_lines)
    orig_chars = list("\n".join(lines))

    for m in re.finditer(r"<!--[\s\S]*?-->", probe_joined):
        for pos in range(m.start(), m.end()):
            if orig_chars[pos] != "\n":
                orig_chars[pos] = " "
    return "".join(orig_chars).split("\n")


def _parse_document(text: str) -> dict[str, Any]:
    """Parse Markdown or LaTeX sections and prose paragraphs once with parent-H2 inheritance."""
    body, fm_offset = _strip_frontmatter(text)
    raw_lines = body.splitlines()
    raw_fenced = _paired_fence_lines(raw_lines)
    is_latex = _is_latex_document(raw_lines, raw_fenced)

    title = ""
    if is_latex:
        comment_stripped = [re.sub(r"(?<!\\)%.*$", "", ln) for ln in raw_lines]
        latex_title = re.search(r"\\title\{([^}]+)\}", "\n".join(comment_stripped))
        if latex_title:
            title = latex_title.group(1).strip()
        start_idx = next((i for i, ln in enumerate(comment_stripped) if "\\begin{document}" in ln), None)
        if start_idx is not None:
            fm_offset += start_idx + 1
            lines = comment_stripped[start_idx + 1 :]
        else:
            lines = comment_stripped
        end_idx = next((i for i, ln in enumerate(lines) if "\\end{document}" in ln), None)
        if end_idx is not None:
            lines = lines[:end_idx]
    else:
        lines = raw_lines

    fenced_lines = _paired_fence_lines(lines)

    sections: dict[str, str] = {}
    discussion_subheadings: list[str] = []
    topical_subheadings: list[str] = []
    headed_sections: set[str] = set()
    current_h2: str | None = None
    current_key: str | None = None
    current_section = ""
    buckets: dict[str, list[str]] = {}
    main_lines: list[str] = []
    non_ref_lines: list[str] = []
    paragraphs: list[dict[str, Any]] = []
    buf_lines: list[str] = []
    buf_start: int | None = None
    buf_end: int | None = None
    para_counter = 0

    in_latex_abstract = False
    in_latex_bib = False
    latex_abstract = False
    explicit_abstract_hr_split = False
    seen_abstract_section = False
    has_downstream_body_heading = False
    h2_count = 0

    def flush_para() -> None:
        nonlocal buf_lines, buf_start, buf_end, para_counter
        if not buf_lines or buf_start is None or buf_end is None:
            buf_lines = []
            buf_start = None
            buf_end = None
            return
        parent = current_h2 or "body"
        sec_label = current_section or parent
        if parent not in SKIP_PROSE_SECTIONS and sec_label not in SKIP_PROSE_SECTIONS:
            joined = " ".join(buf_lines).strip()
            sentences = _split_sentences(joined)
            if sentences:
                para_counter += 1
                paragraphs.append(
                    {
                        "parent_h2": parent,
                        "section": sec_label,
                        "paragraph_idx": para_counter,
                        "start_line": buf_start,
                        "end_line": buf_end,
                        "text": joined,
                        "sentences": sentences,
                    }
                )
        buf_lines = []
        buf_start = None
        buf_end = None

    for idx, raw_line in enumerate(lines):
        line_no = idx + 1 + fm_offset
        if idx in fenced_lines:
            flush_para()
            if current_key:
                buckets.setdefault(current_key, []).append(raw_line)
            continue

        stripped = raw_line.strip()
        if not stripped:
            flush_para()
            if current_key:
                buckets.setdefault(current_key, []).append("")
            if current_h2 not in EXCLUDED_MAIN_SECTIONS:
                main_lines.append("")
            if current_h2 not in SKIP_PROSE_SECTIONS:
                non_ref_lines.append("")
            continue

        if re.match(r"^\\begin\{abstract\}$", stripped):
            flush_para()
            in_latex_abstract = True
            latex_abstract = True
            seen_abstract_section = True
            current_h2 = "abstract"
            current_key = "abstract"
            current_section = "abstract"
            buckets.setdefault("abstract", [])
            continue
        if re.match(r"^\\end\{abstract\}$", stripped):
            flush_para()
            in_latex_abstract = False
            current_h2 = None
            current_key = None
            current_section = ""
            continue
        if re.match(r"^\\begin\{thebibliography\}", stripped):
            flush_para()
            in_latex_bib = True
            current_h2 = "references"
            current_key = "references"
            current_section = "references"
            buckets.setdefault("references", [])
            continue
        if re.match(r"^\\end\{thebibliography\}$", stripped):
            flush_para()
            in_latex_bib = False
            current_h2 = None
            current_key = None
            current_section = ""
            continue

        if in_latex_abstract:
            buckets.setdefault("abstract", []).append(raw_line)
            non_ref_lines.append(raw_line)
            if buf_start is None:
                buf_start = line_no
            buf_end = line_no
            buf_lines.append(stripped)
            continue

        if in_latex_bib:
            buckets.setdefault("references", []).append(raw_line)
            continue

        h_match = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        tex_sec = (
            re.match(r"^\\((?:sub){0,2})section\*?(?:\[[^\]]*\])?\{([^}]+)\}", stripped)
            if not h_match
            else None
        )

        if h_match or tex_sec:
            flush_para()
            if h_match:
                level = len(h_match.group(1))
                heading = h_match.group(2).strip()
            else:
                assert tex_sec is not None
                prefix = tex_sec.group(1) or ""
                level = 2 + (len(prefix) // 3)
                heading = tex_sec.group(2).strip()

            norm = _normalize_heading_label(heading)
            if level == 1:
                if not title:
                    title = heading
                non_ref_lines.append(raw_line)
                continue
            if level == 2:
                h2_count += 1
                headed_sections.add(norm)
                current_h2 = norm
                current_key = norm
                current_section = norm
                buckets.setdefault(current_key, [])
                if norm in {"summary", "summary paragraph", "abstract"}:
                    seen_abstract_section = True
                elif seen_abstract_section and norm not in NON_BODY_HEADINGS:
                    has_downstream_body_heading = True
                if norm not in STRUCTURAL_HEADERS:
                    topical_subheadings.append(heading)
                if norm not in SKIP_PROSE_SECTIONS:
                    non_ref_lines.append(raw_line)
                continue
            if level >= 3:
                current_section = norm
                if current_h2 == "discussion":
                    discussion_subheadings.append(heading)
                if norm not in STRUCTURAL_HEADERS and current_h2 not in H3_SKIP_PARENTS:
                    topical_subheadings.append(heading)
                if current_key:
                    buckets.setdefault(current_key, []).append(raw_line)
                if current_h2 not in SKIP_PROSE_SECTIONS:
                    non_ref_lines.append(raw_line)
                continue

        if HR_RE.match(stripped) and current_h2 in {"abstract", "summary", "summary paragraph"}:
            flush_para()
            explicit_abstract_hr_split = True
            current_h2 = "introduction"
            current_key = "introduction"
            current_section = "introduction"
            buckets.setdefault("introduction", [])
            continue

        if current_key:
            buckets.setdefault(current_key, []).append(raw_line)
        if current_h2 not in EXCLUDED_MAIN_SECTIONS:
            main_lines.append(raw_line)
        if current_h2 not in SKIP_PROSE_SECTIONS:
            non_ref_lines.append(raw_line)

        if (
            stripped.startswith("|")
            or stripped.startswith(">")
            or HR_RE.match(stripped)
            or re.match(r"^(?:[-*]|\d+\.)\s+", stripped)
            or stripped.startswith("[//]: #")
        ):
            flush_para()
            continue

        if buf_start is None:
            buf_start = line_no
        buf_end = line_no
        buf_lines.append(stripped)

    flush_para()

    for key, val in buckets.items():
        sections[key] = "\n".join(val).strip()

    abstract_key = (
        "summary"
        if sections.get("summary")
        else ("summary paragraph" if sections.get("summary paragraph") else ("abstract" if sections.get("abstract") else ""))
    )
    summary_text = sections.get(abstract_key, "") if abstract_key else ""
    significance_text = sections.get("significance") or sections.get("significance statement") or ""
    standfirst_text = sections.get("standfirst") or ""
    refs_text = sections.get("references") or sections.get("bibliography") or ""
    ref_entries = [
        ln
        for ln in refs_text.splitlines()
        if re.match(r"^\s*(?:\d+[.)]|\[\d+\]|[-*]|\\bibitem(?:\[[^\]]*\])?\{[^}]+\})\s*\S*", ln)
        and ln.strip() != ""
    ]

    return {
        "sections": {
            "title": title,
            "summary": summary_text,
            "abstract_key": abstract_key,
            "significance": significance_text,
            "standfirst": standfirst_text,
            "sections": sections,
            "headed_sections": headed_sections,
            "topical_subheadings": topical_subheadings,
            "discussion_subheadings": discussion_subheadings,
            "reference_count": len(ref_entries),
            "main_text": "\n".join(main_lines).strip(),
            "non_ref_text": "\n".join(non_ref_lines).strip(),
            "h2_count": h2_count,
            "latex_abstract": latex_abstract,
            "explicit_abstract_hr_split": explicit_abstract_hr_split,
            "has_downstream_body_heading": has_downstream_body_heading,
            "unheaded_intro_inferred": False,
        },
        "paragraphs": paragraphs,
    }


def _apply_unheaded_intro_projection(parsed: dict[str, Any], venues: list[str]) -> dict[str, Any]:
    """Project Markdown NHB/Nature unheaded Introduction paragraphs out of Abstract/Summary when eligible."""
    sec = dict(parsed["sections"])
    sec["sections"] = dict(parsed["sections"]["sections"])
    paragraphs = [dict(p) for p in parsed["paragraphs"]]
    sec["unheaded_intro_inferred"] = False

    if not ({"nhb", "nature"} & set(venues)):
        return {"sections": sec, "paragraphs": paragraphs}
    if sec["latex_abstract"] or sec["explicit_abstract_hr_split"] or "introduction" in sec["headed_sections"]:
        return {"sections": sec, "paragraphs": paragraphs}
    if not sec["has_downstream_body_heading"] or not sec["summary"]:
        return {"sections": sec, "paragraphs": paragraphs}

    blocks = [b.strip() for b in re.split(r"\n\s*\n", sec["summary"]) if b.strip()]
    if len(blocks) < 2:
        return {"sections": sec, "paragraphs": paragraphs}
    if STRUCTURED_ABSTRACT_LABEL_RE.match(blocks[1]):
        return {"sections": sec, "paragraphs": paragraphs}

    first_para = blocks[0]
    intro_text = "\n\n".join(blocks[1:])
    sec["summary"] = first_para
    if sec["abstract_key"]:
        sec["sections"][sec["abstract_key"]] = first_para
    sec["sections"]["introduction"] = intro_text
    sec["main_text"] = (intro_text + "\n\n" + sec["main_text"]).strip() if sec["main_text"] else intro_text
    sec["unheaded_intro_inferred"] = True

    abs_key = sec["abstract_key"] or "abstract"
    seen_first = False
    for para in paragraphs:
        if para.get("parent_h2") == abs_key or para.get("section") == abs_key:
            if not seen_first:
                seen_first = True
            else:
                para["parent_h2"] = "introduction"
                para["section"] = "introduction"

    return {"sections": sec, "paragraphs": paragraphs}


def _extract_prose_paragraphs(text: str) -> list[dict[str, Any]]:
    """Compatibility wrapper returning parsed prose paragraphs."""
    return _parse_document(text)["paragraphs"]


def _normalize_venues(venue: str | list[str] | tuple[str, ...]) -> list[str]:
    """Parse comma-separated or list venue inputs, deduplicate, and reject invalid/contradictory profiles."""
    raw_items = [venue] if isinstance(venue, str) else list(venue)
    ordered: list[str] = []
    for item in raw_items:
        for part in str(item).split(","):
            norm = part.strip().lower()
            if not norm:
                continue
            if norm not in VALID_VENUES:
                raise ValueError(f"Unknown venue profile '{norm}'. Valid profiles: {', '.join(VALID_VENUES)}.")
            if norm not in ordered:
                ordered.append(norm)
    if not ordered:
        return ["general"]
    if len(ordered) > 1 and "general" in ordered:
        ordered = [v for v in ordered if v != "general"]
    if "jars-quant" in ordered and "jars-qual" in ordered:
        raise ValueError("Contradictory profiles 'jars-quant' and 'jars-qual'; use 'jars-mixed' instead.")
    return ordered


def _stem_token(tok: str) -> str:
    w = tok.lower().strip("'")
    if w.endswith("'s"):
        w = w[:-2]
    if len(w) > 5 and w.endswith("ies"):
        return w[:-3] + "y"
    for suffix in ("ing", "ed", "es", "s"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 4:
            return w[: -len(suffix)]
    return w


def _content_stems(sentence: str) -> set[str]:
    cleaned = _strip_quotes_and_math(sentence)
    tokens = re.findall(r"[^\W\d_]{3,}", cleaned.lower(), re.UNICODE)
    stems = {_stem_token(t) for t in tokens if t not in ENGLISH_STOPWORDS}
    return {s for s in stems if len(s) >= 3 and s not in ENGLISH_STOPWORDS}


def check_punctuation(text: str) -> list[dict[str, Any]]:
    """Flag em dashes, en dashes, LaTeX dash macros/triple-hyphens, and prose double-hyphens."""
    issues: list[dict[str, Any]] = []
    lines = text.splitlines()
    fm_end = _find_frontmatter_end(lines)
    fenced_lines = _paired_fence_lines(lines)
    comment_masked = _mask_paired_html_comments(lines, fenced_lines)

    for idx, raw_line in enumerate(lines):
        line_no = idx + 1
        if idx in fenced_lines:
            continue
        if fm_end is not None and (idx == 0 or idx == fm_end):
            continue

        masked = comment_masked[idx]
        if "\u2014" in masked:
            issues.append(
                {
                    "code": "EM_DASH",
                    "severity": "error",
                    "line": line_no,
                    "message": f"Line {line_no}: em dash found; replace with comma, colon, semicolon, or parentheses.",
                }
            )
        if "\u2013" in masked:
            issues.append(
                {
                    "code": "EN_DASH",
                    "severity": "error",
                    "line": line_no,
                    "message": f"Line {line_no}: en dash found; replace with standard hyphen '-' for ranges or punctuation.",
                }
            )
        if HR_RE.match(raw_line) or TABLE_DIVIDER_RE.match(raw_line):
            continue

        clean_line = INLINE_CODE_RE.sub(" ", masked)
        clean_line = _mask_markdown_links_and_urls(clean_line)

        if LATEX_EM_DASH_RE.search(clean_line):
            issues.append(
                {
                    "code": "EM_DASH",
                    "severity": "error",
                    "line": line_no,
                    "message": f"Line {line_no}: LaTeX em dash found; replace with comma, colon, semicolon, or parentheses.",
                }
            )
            clean_line = LATEX_EM_DASH_RE.sub(" ", clean_line)
        if LATEX_EN_DASH_RE.search(clean_line):
            issues.append(
                {
                    "code": "EN_DASH",
                    "severity": "error",
                    "line": line_no,
                    "message": f"Line {line_no}: LaTeX en dash found; replace with standard hyphen '-' for ranges or punctuation.",
                }
            )
        if PROSE_DOUBLE_HYPHEN_RE.search(clean_line):
            issues.append(
                {
                    "code": "PROSE_DOUBLE_HYPHEN",
                    "severity": "error",
                    "line": line_no,
                    "message": f"Line {line_no}: prose double-hyphen found; replace with comma, colon, or semicolon.",
                }
            )

    return issues


def extract_sections(text: str) -> dict[str, Any]:
    """Compatibility wrapper returning parsed sections dictionary."""
    return _parse_document(text)["sections"]


def check_venue_limits(
    text: str,
    venue: str | list[str],
    parsed: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Run deterministic venue cap and reporting policy checks across one or more profiles."""
    venues = _normalize_venues(venue)
    base_parsed = parsed if parsed is not None else _parse_document(text)
    projected = _apply_unheaded_intro_projection(base_parsed, venues)
    sec = projected["sections"]
    issues: list[dict[str, Any]] = []
    title = sec["title"]
    summary = sec["summary"]
    main_text = sec["main_text"]
    non_ref_text = sec["non_ref_text"]

    for venue_norm in venues:
        if venue_norm == "nature":
            if title and len(title) > 75:
                issues.append(
                    {
                        "code": "NATURE_TITLE_TOO_LONG",
                        "severity": "error",
                        "message": f"Nature title is {len(title)} characters (limit: 75 including spaces).",
                    }
                )
            if not summary and sec["h2_count"] >= 2:
                issues.append(
                    {
                        "code": "NATURE_SUMMARY_MISSING",
                        "severity": "warning",
                        "message": "Nature manuscript is missing a Summary paragraph section.",
                    }
                )
            summary_words = _word_count(summary)
            if summary_words > 300:
                issues.append(
                    {
                        "code": "NATURE_SUMMARY_TOO_LONG",
                        "severity": "error",
                        "message": f"Nature summary paragraph is {summary_words} words (hard max: 300; ideal: <=200).",
                    }
                )
            elif summary_words > 200:
                issues.append(
                    {
                        "code": "NATURE_SUMMARY_EXTENDED",
                        "severity": "warning",
                        "message": f"Nature summary paragraph is {summary_words} words (ideal <=200; <=300 only with extended perspective).",
                    }
                )
            for sh in sec["topical_subheadings"]:
                if len(sh) > 40:
                    issues.append(
                        {
                            "code": "NATURE_SUBHEADING_TOO_LONG",
                            "severity": "error",
                            "message": f"Nature subheading '{sh}' is {len(sh)} characters (limit: 40 including spaces).",
                        }
                    )
            if sec["reference_count"] > 50:
                issues.append(
                    {
                        "code": "NATURE_REFS_TOO_MANY",
                        "severity": "error",
                        "message": f"Nature main references count is {sec['reference_count']} (limit: 50).",
                    }
                )

        elif venue_norm == "nhb":
            if not summary and sec["h2_count"] >= 2:
                issues.append(
                    {
                        "code": "NHB_ABSTRACT_MISSING",
                        "severity": "warning",
                        "message": "Nature Human Behaviour manuscript is missing an Abstract section.",
                    }
                )
            abs_words = _word_count(summary)
            if abs_words > 150:
                issues.append(
                    {
                        "code": "NHB_ABSTRACT_TOO_LONG",
                        "severity": "error",
                        "message": f"Nature Human Behaviour abstract is {abs_words} words (limit: 150).",
                    }
                )
            if summary and ABSTRACT_REF_RE.search(summary):
                issues.append(
                    {
                        "code": "NHB_ABSTRACT_REFERENCED",
                        "severity": "error",
                        "message": "Nature Human Behaviour abstracts must be unreferenced.",
                    }
                )
            if "introduction" in sec["headed_sections"]:
                issues.append(
                    {
                        "code": "NHB_INTRODUCTION_HEADED",
                        "severity": "error",
                        "message": "Nature Human Behaviour requires the Introduction section without a heading.",
                    }
                )
            for dsh in sec["discussion_subheadings"]:
                issues.append(
                    {
                        "code": "NHB_DISCUSSION_SUBHEADING",
                        "severity": "error",
                        "message": f"Nature Human Behaviour Discussion must not contain subheadings (found '{dsh}').",
                    }
                )
            main_words = _word_count(main_text)
            if main_words > 5000:
                issues.append(
                    {
                        "code": "NHB_MAIN_TEXT_TOO_LONG",
                        "severity": "error",
                        "message": f"Nature Human Behaviour main text is {main_words} words (limit: 5,000).",
                    }
                )

        elif venue_norm == "pnas":
            if title and len(title) >= 135:
                issues.append(
                    {
                        "code": "PNAS_TITLE_TOO_LONG",
                        "severity": "error",
                        "message": f"PNAS title is {len(title)} characters (must be <135).",
                    }
                )
            if not summary and sec["h2_count"] >= 2:
                issues.append(
                    {
                        "code": "PNAS_ABSTRACT_MISSING",
                        "severity": "warning",
                        "message": "PNAS manuscript is missing an Abstract section.",
                    }
                )
            abs_words = _word_count(summary)
            if abs_words > 250:
                issues.append(
                    {
                        "code": "PNAS_ABSTRACT_TOO_LONG",
                        "severity": "error",
                        "message": f"PNAS abstract is {abs_words} words (limit: 250).",
                    }
                )
            sig = sec["significance"]
            if not sig:
                issues.append(
                    {
                        "code": "PNAS_SIGNIFICANCE_MISSING",
                        "severity": "error",
                        "message": "PNAS submission is missing a Significance Statement (<=120 words).",
                    }
                )
            else:
                sig_words = _word_count(sig)
                if sig_words > 120:
                    issues.append(
                        {
                            "code": "PNAS_SIGNIFICANCE_TOO_LONG",
                            "severity": "error",
                            "message": f"PNAS Significance Statement is {sig_words} words (limit: 120).",
                        }
                    )
            pnas_scope = "\n".join(part for part in (title, main_text, summary, sig) if part)
            pnas_masked = DOMAIN_ALLOWLIST_RE.sub(" ", _strip_quotes_and_math(pnas_scope))
            novelty_hits = sorted({m.group(0).lower() for m in PNAS_NOVELTY_RE.finditer(pnas_masked)})
            if novelty_hits:
                issues.append(
                    {
                        "code": "PNAS_NOVELTY_CLAIM",
                        "severity": "error",
                        "message": f"PNAS prohibits novelty or priority claims (found: {', '.join(novelty_hits)}).",
                    }
                )

        elif venue_norm == "jars-quant":
            results_scope = sec["sections"].get("results") or main_text or non_ref_text
            scope_lines = results_scope.splitlines()
            scope_fenced = _paired_fence_lines(scope_lines)
            unmasked_scope = "\n".join(ln for idx, ln in enumerate(scope_lines) if idx not in scope_fenced)
            paragraphs = [p.strip() for p in re.split(r"\n\s*\n", unmasked_scope) if p.strip()]
            for para in paragraphs:
                para_check = QUOTED_SPAN_RE.sub(" ", INLINE_CODE_RE.sub(" ", para))
                if P_VALUE_RE.search(para_check) and not (EFFECT_SIZE_RE.search(para_check) or EFFECT_SIZE_CI_RE.search(para_check)):
                    issues.append(
                        {
                            "code": "JARS_QUANT_MISSING_EFFECT_SIZE",
                            "severity": "error",
                            "message": "Statistical significance reported without effect sizes or confidence intervals (add values or [DATA NEEDED]).",
                        }
                    )

        elif venue_norm == "jars-qual":
            qual_scope = non_ref_text or text
            quant_hits = sorted({m.group(0).lower() for m in JARS_QUAL_QUANT_RE.finditer(_strip_quotes_and_math(qual_scope))})
            if quant_hits:
                issues.append(
                    {
                        "code": "JARS_QUAL_QUANT_JARGON",
                        "severity": "error",
                        "message": f"Qualitative draft uses mismatched quantitative phrasing: {', '.join(quant_hits)}.",
                    }
                )
            if not JARS_QUAL_REFLEXIVITY_RE.search(qual_scope):
                issues.append(
                    {
                        "code": "JARS_QUAL_MISSING_REFLEXIVITY",
                        "severity": "error",
                        "message": "Qualitative manuscript is missing researcher reflexivity or background description.",
                    }
                )
            if not JARS_QUAL_TRANSFER_RE.search(qual_scope):
                issues.append(
                    {
                        "code": "JARS_QUAL_MISSING_TRANSFERABILITY",
                        "severity": "error",
                        "message": "Qualitative manuscript is missing limits of transferability.",
                    }
                )
            if not JARS_QUAL_INQUIRY_RE.search(qual_scope):
                issues.append(
                    {
                        "code": "JARS_QUAL_MISSING_INQUIRY_APPROACH",
                        "severity": "warning",
                        "message": "Consider naming the qualitative approach to inquiry (for example, interpretive or grounded theory).",
                    }
                )

        elif venue_norm == "jars-mixed":
            mixed_scope = non_ref_text or text
            if JARS_MIXED_WORDS_RE.search(mixed_scope):
                issues.append(
                    {
                        "code": "JARS_MIXED_WORDS_VS_NUMBERS",
                        "severity": "error",
                        "message": "Prefer 'open-ended information' and 'closed-ended information' over 'words versus numbers'.",
                    }
                )
            if not JARS_MIXED_DESIGN_RE.search(mixed_scope):
                issues.append(
                    {
                        "code": "JARS_MIXED_DESIGN_UNSPECIFIED",
                        "severity": "error",
                        "message": "State the mixed-methods design explicitly (convergent, explanatory sequential, or exploratory sequential).",
                    }
                )

        elif venue_norm == "prisma":
            if title and not re.search(r"\b(?:systematic review|meta-analysis|scoping review)\b", title, re.IGNORECASE):
                issues.append(
                    {
                        "code": "PRISMA_TITLE_MISSING_LABEL",
                        "severity": "error",
                        "message": "PRISMA 2020 requires identifying the report as a systematic review, scoping review, or meta-analysis in the title.",
                    }
                )
            lowered = (non_ref_text or text).lower()
            required_signals = [
                ("eligibility criteria", r"eligib"),
                ("information sources or search strategy", r"database|search strateg|searched"),
                ("risk of bias assessment", r"risk[- ]of[- ]bias"),
                ("protocol registration or data availability", r"registr|protocol|data availability|\[data needed"),
            ]
            for label, pattern in required_signals:
                if not re.search(pattern, lowered):
                    issues.append(
                        {
                            "code": "PRISMA_MISSING_CORE_ELEMENT",
                            "severity": "error",
                            "message": f"PRISMA 2020 element missing: {label}.",
                        }
                    )

        elif venue_norm == "comment":
            words = _word_count(main_text)
            if words > 1800:
                issues.append(
                    {
                        "code": "COMMENT_TOO_LONG",
                        "severity": "error",
                        "message": f"Comment body is {words} words (limit: 1,800).",
                    }
                )
            if sec["standfirst"] and len(sec["standfirst"]) > 360:
                issues.append(
                    {
                        "code": "COMMENT_STANDFIRST_TOO_LONG",
                        "severity": "error",
                        "message": f"Comment standfirst is {len(sec['standfirst'])} characters (limit: 360).",
                    }
                )
            if sec["reference_count"] > 10:
                issues.append(
                    {
                        "code": "COMMENT_REFS_TOO_MANY",
                        "severity": "error",
                        "message": f"Comment references count is {sec['reference_count']} (limit: 10).",
                    }
                )

        elif venue_norm == "opinion":
            if sec["sections"].get("abstract"):
                issues.append(
                    {
                        "code": "OPINION_HAS_ABSTRACT",
                        "severity": "warning",
                        "message": "PNAS Opinion pieces do not include an Abstract section.",
                    }
                )
            words = _word_count(main_text)
            if words > 2200:
                issues.append(
                    {
                        "code": "OPINION_TOO_LONG",
                        "severity": "warning",
                        "message": f"Opinion body is {words} words (PNAS target: 1,500-2,000).",
                    }
                )

    return issues


def check_cadence(text: str, parsed: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Detect monotonous sentence lengths and repeated sentence openings (exempting Methods/Results lists)."""
    paragraphs = parsed["paragraphs"] if parsed is not None else _parse_document(text)["paragraphs"]
    issues: list[dict[str, Any]] = []
    if not _is_english_document(paragraphs):
        return issues

    non_exempt_sentences = [
        s
        for p in paragraphs
        if _is_english_prose(p["text"]) and p.get("parent_h2", p["section"]) not in CADENCE_OPENER_EXEMPT_SECTIONS
        for s in p["sentences"]
    ]
    if len(non_exempt_sentences) >= 6:
        lengths = [_word_count(s) for s in non_exempt_sentences]
        spread = statistics.pstdev(lengths)
        if spread < 4.0:
            issues.append(
                {
                    "code": "CADENCE_MONOTONOUS_LENGTH",
                    "severity": "warning",
                    "message": (
                        f"Sentence lengths are overly uniform (std dev {spread:.2f} words across {len(non_exempt_sentences)} sentences; "
                        "mix shorter assertions with structured analytical sentences)."
                    ),
                }
            )

    articles = {"the", "a", "an"}
    for para in paragraphs:
        if not _is_english_prose(para["text"]) or para.get("parent_h2", para["section"]) in CADENCE_OPENER_EXEMPT_SECTIONS:
            continue
        sents = para["sentences"]
        if len(sents) < 3:
            continue
        openers: list[tuple[str, str]] = []
        for sent in sents:
            words = re.findall(r"[^\W\d_]+", sent.lower(), re.UNICODE)
            w1 = words[0] if words else ""
            w2 = f"{words[0]} {words[1]}" if len(words) >= 2 else w1
            openers.append((w1, w2))
        run = 1
        run_start = 0
        seen_para_labels: set[str] = set()
        for idx in range(1, len(openers)):
            prev_w1, prev_w2 = openers[idx - 1]
            cur_w1, cur_w2 = openers[idx]
            same_two = bool(cur_w2 and cur_w2 == prev_w2)
            same_non_article = bool(cur_w1 and cur_w1 == prev_w1 and cur_w1 not in articles)
            if same_two or same_non_article:
                run += 1
                if run == 3:
                    label = cur_w2 if same_two else cur_w1
                    if label not in seen_para_labels:
                        seen_para_labels.add(label)
                        issues.append(
                            {
                                "code": "CADENCE_REPEATED_OPENER",
                                "severity": "warning",
                                "section": para["section"],
                                "paragraph": para["paragraph_idx"],
                                "line": para["start_line"],
                                "quote": _quote_anchor(sents[run_start]),
                                "message": (
                                    f"Paragraph {para['paragraph_idx']} ({para['section']}): "
                                    f"three or more consecutive sentences begin with '{label}'; vary sentence openings."
                                ),
                            }
                        )
            else:
                run = 1
                run_start = idx

    return issues


def check_diction(text: str, parsed: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Flag non-blocking diction hotspots: cliches, clusters, throat-clearing, and nominalizations."""
    paragraphs = parsed["paragraphs"] if parsed is not None else _parse_document(text)["paragraphs"]
    issues: list[dict[str, Any]] = []
    if not _is_english_document(paragraphs):
        return issues

    for para in paragraphs:
        if not _is_english_prose(para["text"]):
            continue
        cleaned_para = _clean_for_diction(para["text"])

        tier1_hits = sorted({m.group(0).lower() for m in TIER1_LLM_CLICHE_RE.finditer(cleaned_para)})
        if tier1_hits:
            anchor_sent = next(
                (s for s in para["sentences"] if TIER1_LLM_CLICHE_RE.search(_clean_for_diction(s))),
                para["sentences"][0],
            )
            issues.append(
                {
                    "code": "LLM_STYLE_CLICHE",
                    "severity": "warning",
                    "section": para["section"],
                    "paragraph": para["paragraph_idx"],
                    "line": para["start_line"],
                    "quote": _quote_anchor(anchor_sent),
                    "message": (
                        f"Paragraph {para['paragraph_idx']} ({para['section']}): flat style wording "
                        f"({', '.join(tier1_hits)}); replace with concrete mechanism verbs or domain nouns."
                    ),
                }
            )

        tokens = set(re.findall(r"[a-z]+", cleaned_para.lower()))
        cluster_hits = sorted(tokens & TIER2_G_COMMON_WORDS)
        if len(cluster_hits) >= 3:
            cluster_anchor = next(
                (
                    s
                    for s in para["sentences"]
                    if set(re.findall(r"[a-z]+", _clean_for_diction(s).lower())) & TIER2_G_COMMON_WORDS
                ),
                para["sentences"][0],
            )
            issues.append(
                {
                    "code": "LLM_STYLE_CLUSTER",
                    "severity": "warning",
                    "section": para["section"],
                    "paragraph": para["paragraph_idx"],
                    "line": para["start_line"],
                    "quote": _quote_anchor(cluster_anchor),
                    "message": (
                        f"Paragraph {para['paragraph_idx']} ({para['section']}): clustered generic style words "
                        f"({', '.join(cluster_hits)}); tighten phrasing with specific evidence."
                    ),
                }
            )

        throat_sent = next(
            (
                s
                for s in para["sentences"]
                if _strip_quotes_and_math(s).strip()
                and THROAT_CLEARING_RE.match(_strip_quotes_and_math(s).lstrip(" ("))
            ),
            None,
        )
        if throat_sent is not None:
            issues.append(
                {
                    "code": "DICTION_THROAT_CLEARING",
                    "severity": "warning",
                    "section": para["section"],
                    "paragraph": para["paragraph_idx"],
                    "line": para["start_line"],
                    "quote": _quote_anchor(throat_sent),
                    "message": (
                        f"Paragraph {para['paragraph_idx']} ({para['section']}): empty sentence lead-in; "
                        "delete the throat-clearing opener and begin directly with the actor or claim."
                    ),
                }
            )

        nom_hits = sorted({m.group(0).lower() for m in NOMINALIZATION_RE.finditer(cleaned_para)})
        if nom_hits:
            anchor_sent = next(
                (s for s in para["sentences"] if NOMINALIZATION_RE.search(_clean_for_diction(s))),
                para["sentences"][0],
            )
            issues.append(
                {
                    "code": "DICTION_NOMINALIZATION",
                    "severity": "warning",
                    "section": para["section"],
                    "paragraph": para["paragraph_idx"],
                    "line": para["start_line"],
                    "quote": _quote_anchor(anchor_sent),
                    "message": (
                        f"Paragraph {para['paragraph_idx']} ({para['section']}): wordy verb phrase "
                        f"({', '.join(nom_hits)}); pull the main action into a direct verb."
                    ),
                }
            )

    return issues


def _compute_local_overlap_stats(paragraphs: list[dict[str, Any]]) -> tuple[float, list[dict[str, Any]]]:
    """Compute intra-paragraph adjacent content-word overlap ratios and flag low-overlap paragraphs."""
    all_pair_scores: list[float] = []
    flagged: list[dict[str, Any]] = []
    total_sentences = sum(len(p["sentences"]) for p in paragraphs)

    for para in paragraphs:
        if not _is_english_prose(para["text"]) or len(para["sentences"]) < 2:
            continue
        stems_per_sent = [_content_stems(s) for s in para["sentences"]]
        pair_scores: list[float] = []
        first_zero_idx: int | None = None
        zero_pairs = 0
        bridge_credits_used = 0
        for idx in range(len(stems_per_sent) - 1):
            a, b = stems_per_sent[idx], stems_per_sent[idx + 1]
            if not a or not b:
                continue
            next_sent = para["sentences"][idx + 1].lstrip("\"'(\u201c ")
            if a & b:
                overlap = 1.0
            elif bridge_credits_used < 1 and EXPLICIT_BRIDGE_RE.match(next_sent):
                overlap = 0.5
                bridge_credits_used += 1
            else:
                overlap = 0.0
            pair_scores.append(overlap)
            all_pair_scores.append(overlap)
            if overlap == 0.0:
                zero_pairs += 1
                if first_zero_idx is None:
                    first_zero_idx = idx + 1

        if total_sentences >= 6 and len(para["sentences"]) >= 3 and pair_scores:
            mean_ov = sum(pair_scores) / len(pair_scores)
            if mean_ov < 0.20 and zero_pairs >= 2 and first_zero_idx is not None:
                flagged.append(
                    {
                        "code": "FLOW_LOW_LOCAL_OVERLAP",
                        "severity": "warning",
                        "section": para["section"],
                        "paragraph": para["paragraph_idx"],
                        "line": para["start_line"],
                        "quote": _quote_anchor(para["sentences"][first_zero_idx]),
                        "message": (
                            f"Paragraph {para['paragraph_idx']} ({para['section']}): low sentence-to-sentence lexical continuity "
                            f"(overlap {mean_ov:.2f}); confirm whether adjacent sentences need an explicit conceptual bridge."
                        ),
                    }
                )

    avg_ratio = round(sum(all_pair_scores) / len(all_pair_scores), 2) if all_pair_scores else 1.0
    return avg_ratio, flagged


def check_local_flow(text: str, parsed: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Flag advisory local cohesion jumps and overlong tangled sentences (>42 words)."""
    paragraphs = parsed["paragraphs"] if parsed is not None else _parse_document(text)["paragraphs"]
    if not _is_english_document(paragraphs):
        return []
    _, flow_issues = _compute_local_overlap_stats(paragraphs)
    issues = list(flow_issues)

    for para in paragraphs:
        if para.get("parent_h2", para["section"]) in {"method", "methods", "materials and methods"}:
            continue
        if not _is_english_prose(para["text"]):
            continue
        for sent in para["sentences"]:
            cleaned = _strip_quotes_and_math(sent)
            wc = _word_count(cleaned)
            if wc > 42:
                issues.append(
                    {
                        "code": "SENTENCE_OVERLONG",
                        "severity": "warning",
                        "section": para["section"],
                        "paragraph": para["paragraph_idx"],
                        "line": para["start_line"],
                        "quote": _quote_anchor(sent),
                        "message": (
                            f"Paragraph {para['paragraph_idx']} ({para['section']}): {wc}-word sentence (>42); "
                            "split at the logical hinge to sharpen emphasis."
                        ),
                    }
                )

    return issues


def _normalize_doi(raw: str) -> str:
    cleaned = raw.strip().strip("{}")
    cleaned = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", cleaned, flags=re.IGNORECASE)
    return cleaned.rstrip(".,;)]}").lower()


def _extract_bib_metadata(bib_path: pathlib.Path | None) -> tuple[set[str], set[str]]:
    if bib_path is None:
        return set(), set()
    if not bib_path.is_file():
        raise FileNotFoundError(f"BibTeX file not found: {bib_path}")
    raw = bib_path.read_text(encoding="utf-8", errors="replace")
    keys = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", raw))
    dois: set[str] = set()
    for m in re.finditer(r"(?i)\bdoi\s*=\s*(?:\{([^}]+)\}|\"([^\"]+)\"|([^\s,}]+))", raw):
        val = m.group(1) or m.group(2) or m.group(3) or ""
        norm = _normalize_doi(val)
        if norm.startswith("10."):
            dois.add(norm)
    return keys, dois


def _load_bib_keys(bib_path: pathlib.Path | None) -> set[str]:
    keys, _ = _extract_bib_metadata(bib_path)
    return keys


def _parse_inline_ledger(ledger_text: str) -> tuple[set[str], set[str], set[str], set[str], set[str]]:
    """Parse strictly 3-column pipe-delimited rows inside ## Evidence Ledger, failing closed."""
    verified_ids: set[str] = set()
    verified_keys: set[str] = set()
    verified_dois: set[str] = set()
    unverified_ids: set[str] = set()
    flagged_ids: set[str] = set()

    for m in re.finditer(r"(?m)^\s*[-*]?\s*\[(E\d+)\]\s*(.+)$", ledger_text):
        eid = m.group(1)
        parts = [p.strip() for p in m.group(2).split("|")]
        if len(parts) < 3:
            flagged_ids.add(eid)
            continue
        source_col = parts[1]
        status = parts[2].upper()
        if status == "VERIFIED":
            if not source_col.strip():
                flagged_ids.add(eid)
                continue
            verified_ids.add(eid)
            for doi_m in DOI_INLINE_RE.finditer(source_col):
                verified_dois.add(_normalize_doi(doi_m.group(1)))
            for raw_doi in re.findall(r"\b(10\.\d{4,9}/[^\s,;\"'`]+)", source_col):
                verified_dois.add(_normalize_doi(raw_doi))
            for chunk in re.split(r"[,;]+", source_col):
                tok = chunk.strip().strip("`[]")
                if tok.startswith("@"):
                    tok = tok[1:]
                if tok and re.match(r"^[A-Za-z0-9_:.+'-]+$", tok) and not tok.lower().startswith("10."):
                    verified_keys.add(tok)
        elif status == "UNVERIFIED_EXTERNAL":
            unverified_ids.add(eid)
        else:
            flagged_ids.add(eid)

    unverified_ids -= flagged_ids
    verified_ids -= flagged_ids | unverified_ids
    return verified_ids, verified_keys, verified_dois, unverified_ids, flagged_ids


def _prose_without_fences_and_ledger(text: str) -> str:
    """Return manuscript text excluding paired fenced code blocks, LaTeX comments, and ## Evidence Ledger body."""
    body, _ = _strip_frontmatter(text)
    raw_lines = body.splitlines()
    raw_fenced = _paired_fence_lines(raw_lines)
    is_latex = _is_latex_document(raw_lines, raw_fenced)
    if is_latex:
        comment_stripped = [re.sub(r"(?<!\\)%.*$", "", ln) for ln in raw_lines]
        start_idx = next((i for i, ln in enumerate(comment_stripped) if "\\begin{document}" in ln), None)
        lines = comment_stripped[start_idx + 1 :] if start_idx is not None else comment_stripped
        end_idx = next((i for i, ln in enumerate(lines) if "\\end{document}" in ln), None)
        if end_idx is not None:
            lines = lines[:end_idx]
        fenced = _paired_fence_lines(lines)
    else:
        lines = raw_lines
        fenced = raw_fenced
    kept: list[str] = []
    in_ledger = False
    for idx, line in enumerate(lines):
        if idx in fenced:
            continue
        stripped = line.strip()
        h = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        tex_h = re.match(r"^\\((?:sub){0,2})section\*?(?:\[[^\]]*\])?\{([^}]+)\}", stripped) if not h else None
        if h or tex_h:
            level = len(h.group(1)) if h else 2 + (len(tex_h.group(1) or "") // 3)  # type: ignore[union-attr]
            heading = h.group(2) if h else tex_h.group(2)  # type: ignore[union-attr]
            norm = _normalize_heading_label(heading)
            if level == 2:
                in_ledger = norm == "evidence ledger"
            if in_ledger:
                continue
        if in_ledger:
            continue
        kept.append(line)
    return "\n".join(kept)


def _strip_non_ci_numeric_brackets(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        prefix = text[max(0, m.start() - 24) : m.start()]
        if CI_PREFIX_RE.search(prefix):
            return m.group(0)
        return " "

    return NUMERIC_BRACKET_RE.sub(repl, text)


def _extract_apa_author_year_tokens(text: str) -> list[str]:
    tokens: list[str] = []
    particle_pat = r"(?:(?:van|von|de|del|della|der|den|ter|da|di|la|le)\s+){0,2}"
    surname_pat = rf"({particle_pat}[A-Z\u00C0-\u024F][A-Za-z\u00C0-\u024F'\-]+)"
    year_pat = r"((?:19|20)\d{2}[a-z]?)"
    coauthor_pat = rf"(?:\s+et\s+al\.|(?:,\s*{surname_pat})*,?\s+(?:and|&)\s+{surname_pat})?"

    # Parenthetical APA: (Smith et al., 2020; Smith, Jones, & Lee, 2020; de Vries, 2020)
    for paren_m in re.finditer(r"\(([^()]+)\)", text):
        inner = paren_m.group(1)
        for chunk in inner.split(";"):
            part = re.sub(r"^\s*(?:see\s+also|see|e\.g\.,?|cf\.?)\s+", "", chunk.strip(), flags=re.IGNORECASE)
            m = re.match(
                rf"^{surname_pat}{coauthor_pat},?\s*{year_pat}\b",
                part,
            )
            if m:
                surname = " ".join(m.group(1).lower().split())
                year = m.groups()[-1]
                if surname not in APA_EXCLUDE_LABELS:
                    tokens.append(f"{surname}:{year}")

    # Narrative APA: Smith et al. (2020), Smith, Jones, and Lee (2020), or de Vries (2020)
    for nav_m in re.finditer(
        rf"(?<![A-Za-z\u00C0-\u024F]){surname_pat}{coauthor_pat}\s*\({year_pat}\)",
        text,
    ):
        surname = " ".join(nav_m.group(1).lower().split())
        year = nav_m.groups()[-1]
        if surname not in APA_EXCLUDE_LABELS:
            tokens.append(f"{surname}:{year}")

    return tokens


def verify_rewrite_fidelity(before_text: str, after_text: str) -> dict[str, Any]:
    """Verify tune rewrites preserve numbers, operators, quotes, citations, and hedges without fabrications."""

    def extract_numbers(s: str) -> Counter[str]:
        cleaned = re.sub(r"\[[^\]@]*@[^\]]+\]|\\cite\w*(?:\[[^\]]*\])*\{[^}]+\}|\[E\d+\]", " ", s)
        cleaned = DOI_INLINE_RE.sub(" ", cleaned)
        cleaned = ASCII_URL_RE.sub(" ", cleaned)
        cleaned = _strip_non_ci_numeric_brackets(cleaned)
        counts: Counter[str] = Counter()
        for raw_num in FIDELITY_NUMBER_RE.findall(cleaned):
            norm = re.sub(r",(?=\d{3}(?!\d))", "", raw_num).lower()
            counts[norm] += 1
        for op, val in FIDELITY_PVALUE_RE.findall(cleaned):
            norm_op = op.replace("\u2264", "<=").replace("\u2265", ">=")
            counts[f"p{norm_op}{val}"] += 1
        return counts

    def extract_quotes(s: str) -> Counter[str]:
        counts: Counter[str] = Counter()
        for m in QUOTED_SPAN_RE.finditer(s):
            inner = re.sub(r"\s+", " ", m.group(0)[1:-1].strip())
            if len(inner) >= 6:
                counts[inner] += 1
        return counts

    def extract_cite_keys(s: str) -> Counter[str]:
        counts: Counter[str] = Counter(re.findall(r"\[(E\d+)\]", s))
        for block in re.findall(r"\[([^\]@]*@[^\]]+)\]", s):
            counts.update(re.findall(r"@([A-Za-z0-9_:.+'-]+)", block))
        for block in re.findall(r"\\cite\w*(?:\[[^\]]*\])*\{([^}]+)\}", s):
            counts.update(k.strip() for k in block.split(",") if k.strip())
        for doi_m in DOI_INLINE_RE.finditer(s):
            counts[_normalize_doi(doi_m.group(1))] += 1
        for num_m in NUMERIC_BRACKET_RE.finditer(s):
            prefix = s[max(0, num_m.start() - 24) : num_m.start()]
            if CI_PREFIX_RE.search(prefix):
                continue
            for part in re.split(r"[,;]+", num_m.group(1)):
                tok = part.strip()
                if tok:
                    counts[f"ref:{tok}"] += 1
        counts.update(_extract_apa_author_year_tokens(s))
        return counts

    def extract_hedges(s: str) -> Counter[str]:
        counts: Counter[str] = Counter()
        for raw_word in re.findall(r"[A-Za-z]+", _strip_quotes_and_math(s)):
            if raw_word == "May":
                continue
            canon = HEDGE_CANONICAL_MAP.get(raw_word.lower())
            if canon is not None:
                counts[canon] += 1
        return counts

    before_nums = extract_numbers(before_text)
    after_nums = extract_numbers(after_text)
    before_cites = extract_cite_keys(before_text)
    after_cites = extract_cite_keys(after_text)

    dropped_numbers = sorted((before_nums - after_nums).elements())
    added_numbers = sorted(set(after_nums.keys()) - set(before_nums.keys()))
    dropped_quotes = sorted((extract_quotes(before_text) - extract_quotes(after_text)).elements())
    dropped_citations = sorted((before_cites - after_cites).elements())
    added_citations = sorted(set(after_cites.keys()) - set(before_cites.keys()))
    dropped_hedges = sorted((extract_hedges(before_text) - extract_hedges(after_text)).elements())

    preserved = not (
        dropped_numbers
        or added_numbers
        or dropped_quotes
        or dropped_citations
        or added_citations
        or dropped_hedges
    )
    return {
        "preserved": preserved,
        "dropped_numbers": dropped_numbers,
        "added_numbers": added_numbers,
        "dropped_quotes": dropped_quotes,
        "dropped_citations": dropped_citations,
        "added_citations": added_citations,
        "dropped_hedges": dropped_hedges,
    }


def check_citations(
    text: str,
    bib_path: pathlib.Path | None = None,
    ledger_keys: set[str] | None = None,
    parsed: dict[str, Any] | None = None,
) -> dict[str, list[str]]:
    """Classify citation items into VERIFIED, UNVERIFIED_EXTERNAL, and FLAGGED_MISSING."""
    sec = parsed["sections"] if parsed is not None else _parse_document(text)["sections"]
    bib_keys, bib_dois = _extract_bib_metadata(bib_path)
    ext_ledger = set(ledger_keys or set())

    ledger_text = sec["sections"].get("evidence ledger", "")
    v_ids, v_keys, v_dois, unv_ids, flag_ids = _parse_inline_ledger(ledger_text)
    known_verified = bib_keys | ext_ledger | v_ids | v_keys
    known_dois = bib_dois | v_dois

    verified: set[str] = set()
    unverified_external: set[str] = set(unv_ids)
    flagged_missing: set[str] = set(flag_ids)

    prose = _prose_without_fences_and_ledger(text)

    for ph in PLACEHOLDER_RE.findall(prose):
        flagged_missing.add(ph.strip("[]"))

    if OFFLINE_TAG_RE.search(prose):
        unverified_external.add("UNVERIFIED - WEB/OFFLINE")

    for eid in re.findall(r"\[(E\d+)\]", prose):
        if eid in (v_ids | ext_ledger):
            verified.add(eid)
        elif eid in unv_ids:
            unverified_external.add(eid)
        else:
            flagged_missing.add(eid)

    cite_keys: list[str] = []
    for block in re.findall(r"\[([^\]@]*@[^\]]+)\]", prose):
        cite_keys.extend(re.findall(r"@([A-Za-z0-9_:.+'-]+)", block))
    for block in re.findall(r"\\cite\w*(?:\[[^\]]*\])*\{([^}]+)\}", prose):
        cite_keys.extend(k.strip() for k in block.split(",") if k.strip())

    for key in cite_keys:
        if key in known_verified:
            verified.add(key)
        elif bib_path is not None:
            flagged_missing.add(key)
        else:
            unverified_external.add(key)

    for doi_m in DOI_INLINE_RE.finditer(prose):
        norm_doi = _normalize_doi(doi_m.group(1))
        if norm_doi in known_dois:
            verified.add(norm_doi)
        else:
            unverified_external.add(norm_doi)

    return {
        "VERIFIED": sorted(verified),
        "UNVERIFIED_EXTERNAL": sorted(unverified_external),
        "FLAGGED_MISSING": sorted(flagged_missing),
    }


def _read_plain_text_input(path_arg: pathlib.Path, allow_stdin: bool = True) -> str:
    """Read UTF-8 plain text from a file or stdin ('-'), rejecting binary documents and NUL bytes."""
    if str(path_arg) == "-":
        if not allow_stdin:
            raise ValueError("Stdin '-' is not supported for this argument; pass a plain-text file path.")
        raw = sys.stdin.buffer.read()
        label = "<stdin>"
    else:
        if path_arg.is_dir():
            raise IsADirectoryError(f"Expected a plain-text file, got directory: {path_arg}")
        if path_arg.suffix.lower() in BINARY_FALLBACK_EXTS:
            raise ValueError(
                f"Binary document '{path_arg.name}' cannot be parsed directly; "
                "extract plain UTF-8 text or Markdown first, or pipe extracted text via stdin '-'."
            )
        raw = path_arg.read_bytes()
        label = str(path_arg)

    if any(raw.startswith(sig) for sig in BINARY_MAGIC_PREFIXES) or b"\x00" in raw:
        raise ValueError(
            f"Input '{label}' appears to be binary data; extract plain UTF-8 text or Markdown first."
        )
    return raw.decode("utf-8")


def next_sidecar_path(
    source_path: pathlib.Path,
    out_dir: pathlib.Path | None = None,
) -> tuple[pathlib.Path, str | None]:
    """Compute collision-safe <stem>.folio-NN.<ext> sidecar path without mutating originals."""
    if str(source_path).strip() == "-":
        raise ValueError("Refusing to use '-' as a sidecar source path.")
    src = pathlib.Path(source_path)
    target_dir = pathlib.Path(out_dir) if out_dir is not None else src.parent
    ext = src.suffix
    notice: str | None = None

    if ext.lower() in BINARY_FALLBACK_EXTS:
        notice = (
            f"Input '{src.name}' is a binary document; exported revision to Markdown sidecar "
            "to preserve clean text diffing without corrupting binary formatting."
        )
        out_ext = ".md"
    else:
        out_ext = ext if ext else ".md"

    stem = src.stem
    m = SIDECAR_STEM_RE.match(stem)
    if m:
        base_stem = m.group("base")
        min_num = int(m.group("num")) + 1
    else:
        base_stem = stem
        min_num = 1

    highest = min_num - 1
    if target_dir.is_dir():
        pattern = re.compile(rf"^{re.escape(base_stem)}\.folio-(\d{{2,}}){re.escape(out_ext)}$", re.IGNORECASE)
        for child in target_dir.iterdir():
            cm = pattern.match(child.name)
            if cm:
                highest = max(highest, int(cm.group(1)))

    next_num = max(min_num, highest + 1)
    candidate = target_dir / f"{base_stem}.folio-{next_num:02d}{out_ext}"
    while os.path.lexists(candidate):
        next_num += 1
        candidate = target_dir / f"{base_stem}.folio-{next_num:02d}{out_ext}"
    return candidate, notice


def write_sidecar_atomic(
    source_path: pathlib.Path,
    content: str,
    out_dir: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Crash-atomically and exclusively write revised content to a new sidecar file without overwriting."""
    if str(source_path).strip() == "-":
        raise ValueError("Refusing to use '-' as a sidecar source path.")
    src = pathlib.Path(source_path)
    target, notice = next_sidecar_path(src, out_dir=out_dir)
    if target.resolve() == src.resolve():
        raise ValueError("Refusing to overwrite source file with sidecar target.")

    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".literary_tmp_", suffix=target.suffix, dir=str(target.parent))
    tmp_path = pathlib.Path(tmp_name)
    posix_fallback_errnos = {
        errno.EPERM,
        errno.ENOTSUP,
        getattr(errno, "EOPNOTSUPP", -1),
        errno.EXDEV,
    }
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())

        published: pathlib.Path | None = None
        for attempt in range(64):
            if attempt > 0:
                target, notice = next_sidecar_path(src, out_dir=out_dir)
                if target.resolve() == src.resolve():
                    raise ValueError("Refusing to overwrite source file with sidecar target.")
            try:
                if os.name == "nt":
                    os.rename(tmp_path, target)
                else:
                    try:
                        os.link(tmp_path, target)
                        tmp_path.unlink()
                    except OSError as link_err:
                        if link_err.errno not in posix_fallback_errnos:
                            raise
                        excl_fd = os.open(str(target), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                        try:
                            with os.fdopen(excl_fd, "w", encoding="utf-8", newline="\n") as out_h:
                                out_h.write(content)
                                out_h.flush()
                                os.fsync(out_h.fileno())
                        except Exception:
                            if os.path.lexists(target):
                                target.unlink()
                            raise
                        if tmp_path.exists():
                            tmp_path.unlink()
                published = target
                break
            except FileExistsError:
                continue

        if published is None:
            raise FileExistsError(f"Could not allocate exclusive sidecar path after 64 retries for {src}.")
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise

    return {
        "source_path": str(src),
        "sidecar_path": str(published),
        "format_notice": notice,
    }


def triage_folder(folder: pathlib.Path, max_files: int = 20) -> dict[str, Any]:
    """List top-level candidate text and binary manuscript files while skipping dotfiles and prior sidecars."""
    if max_files < 1:
        raise ValueError(f"max_files must be >= 1 (got {max_files}).")
    root = pathlib.Path(folder)
    if not root.exists():
        raise FileNotFoundError(f"Folder not found: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Expected a directory, got file: {root}")

    candidates: list[str] = []
    binary_manuscripts: list[str] = []
    skipped_sidecars = 0

    for entry in sorted(root.iterdir(), key=lambda p: p.name):
        if not entry.is_file():
            continue
        if entry.name.startswith("."):
            continue
        if SIDECAR_FILE_RE.search(entry.name):
            skipped_sidecars += 1
            continue
        ext = entry.suffix.lower()
        if ext in TEXT_CANDIDATE_EXTS:
            candidates.append(str(entry))
        elif ext in BINARY_FALLBACK_EXTS:
            binary_manuscripts.append(str(entry))

    total_found = len(candidates)
    total_binary_found = len(binary_manuscripts)
    return {
        "folder": str(root),
        "total_found": total_found,
        "truncated": total_found > max_files,
        "skipped_sidecars": skipped_sidecars,
        "candidates": candidates[:max_files],
        "binary_manuscripts": binary_manuscripts[:max_files],
        "total_binary_found": total_binary_found,
    }


def audit_manuscript(
    text: str,
    venue: str | list[str] = "general",
    bib_path: pathlib.Path | None = None,
    ledger_keys: set[str] | None = None,
    _parsed_out: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run all deterministic Literary QC checks and return a backward-compatible report."""
    venues = _normalize_venues(venue)
    projected = _apply_unheaded_intro_projection(_parse_document(text), venues)
    if _parsed_out is not None:
        _parsed_out.update(projected)

    punct_issues = check_punctuation(text)
    venue_issues = check_venue_limits(text, venues, parsed=projected)
    cadence_issues = check_cadence(text, parsed=projected)
    citations = check_citations(text, bib_path=bib_path, ledger_keys=ledger_keys, parsed=projected)
    diction_issues = check_diction(text, parsed=projected)

    errors = [i for i in punct_issues + venue_issues + cadence_issues if i["severity"] == "error"]
    warnings = [i for i in punct_issues + venue_issues + cadence_issues if i["severity"] != "error"]

    for missing in citations["FLAGGED_MISSING"]:
        errors.append(
            {
                "code": "CITATION_FLAGGED_MISSING",
                "severity": "error",
                "message": f"Unresolved citation or verification placeholder requires author input: {missing}",
            }
        )

    sec = projected["sections"]
    paragraphs = projected["paragraphs"]
    sentences = [s for p in paragraphs for s in p["sentences"]]
    non_exempt_sentences = [
        s
        for p in paragraphs
        if p.get("parent_h2", p["section"]) not in CADENCE_OPENER_EXEMPT_SECTIONS
        for s in p["sentences"]
    ]
    overlap_ratio, _ = _compute_local_overlap_stats(paragraphs) if _is_english_document(paragraphs) else (1.0, [])

    metrics = {
        "title_chars": len(sec["title"]),
        "summary_words": _word_count(sec["summary"]),
        "significance_words": _word_count(sec["significance"]),
        "main_text_words": _word_count(sec["main_text"]),
        "reference_count": sec["reference_count"],
        "prose_paragraphs": len(paragraphs),
        "prose_sentences": len(sentences),
        "sentence_length_stdev": round(statistics.pstdev([_word_count(s) for s in non_exempt_sentences]), 2)
        if len(non_exempt_sentences) >= 2
        else 0.0,
        "adjacent_overlap_ratio": overlap_ratio,
        "llm_style_hits": sum(
            1
            for d in diction_issues
            if d["code"] in {"LLM_STYLE_CLICHE", "LLM_STYLE_CLUSTER", "DICTION_THROAT_CLEARING"}
        ),
        "nominalization_hits": sum(1 for d in diction_issues if d["code"] == "DICTION_NOMINALIZATION"),
        "unheaded_intro_inferred": bool(sec["unheaded_intro_inferred"]),
    }

    return {
        "venue": ",".join(venues),
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "citations": citations,
        "metrics": metrics,
    }


def grade_manuscript(
    text: str,
    venue: str | list[str] = "general",
    bib_path: pathlib.Path | None = None,
    ledger_keys: set[str] | None = None,
) -> dict[str, Any]:
    """Produce a 5-dimension diagnostic scorecard with Hard Blockers first and quote-anchored hotspots."""
    projected: dict[str, Any] = {}
    audit = audit_manuscript(text, venue=venue, bib_path=bib_path, ledger_keys=ledger_keys, _parsed_out=projected)
    diction_issues = check_diction(text, parsed=projected)
    flow_issues = check_local_flow(text, parsed=projected)

    punct_errors = [e for e in audit["errors"] if e["code"] in {"EM_DASH", "EN_DASH", "PROSE_DOUBLE_HYPHEN"}]
    venue_or_cite_errors = [e for e in audit["errors"] if e not in punct_errors]
    cadence_warns = [w for w in audit["warnings"] if w["code"].startswith("CADENCE_")]
    venue_warns = [w for w in audit["warnings"] if not w["code"].startswith("CADENCE_")]
    overlong_issues = [f for f in flow_issues if f["code"] == "SENTENCE_OVERLONG"]
    overlap_issues = [f for f in flow_issues if f["code"] == "FLOW_LOW_LOCAL_OVERLAP"]

    paragraphs = projected["paragraphs"]
    scanned_words = (
        sum(_word_count(p["text"]) for p in paragraphs if _is_english_prose(p["text"]))
        if _is_english_document(paragraphs)
        else 0
    )

    def _exceeds_density(hits: int, baseline_min: int) -> bool:
        if hits < baseline_min:
            return False
        if scanned_words <= 1500:
            return True
        return (hits / (scanned_words / 1000.0)) >= 2.5

    # 5 explicit diagnostic bands (PASS | TUNE | REWRITE)
    punct_band = "REWRITE" if punct_errors else "PASS"

    diction_count = len(diction_issues)
    if diction_count == 0:
        diction_band = "PASS"
    elif _exceeds_density(diction_count, 3):
        diction_band = "REWRITE"
    else:
        diction_band = "TUNE"

    has_mono = any(w["code"] == "CADENCE_MONOTONOUS_LENGTH" for w in cadence_warns)
    opener_warns = [w for w in cadence_warns if w["code"] == "CADENCE_REPEATED_OPENER"]
    arch_hits = len(cadence_warns) + len(overlong_issues)
    if arch_hits == 0:
        arch_band = "PASS"
    elif (
        (has_mono and len(opener_warns) >= 1)
        or (len(cadence_warns) >= 2 and scanned_words <= 1500)
        or _exceeds_density(arch_hits, 3)
    ):
        arch_band = "REWRITE"
    else:
        arch_band = "TUNE"

    overlap_count = len(overlap_issues)
    if overlap_count == 0:
        flow_band = "PASS"
    elif _exceeds_density(overlap_count, 2):
        flow_band = "REWRITE"
    else:
        flow_band = "TUNE"

    if venue_or_cite_errors:
        ev_band = "REWRITE"
    elif venue_warns or audit["citations"]["UNVERIFIED_EXTERNAL"]:
        ev_band = "TUNE"
    else:
        ev_band = "PASS"

    hotspots: list[dict[str, Any]] = []
    for item in diction_issues + overlong_issues + overlap_issues + opener_warns:
        priority = (
            "REWRITE"
            if item["code"] in {"LLM_STYLE_CLICHE", "FLOW_LOW_LOCAL_OVERLAP", "CADENCE_REPEATED_OPENER"}
            else "TUNE"
        )
        hotspots.append(
            {
                "priority": priority,
                "code": item["code"],
                "section": item.get("section", "body"),
                "paragraph": item.get("paragraph", 0),
                "line": item.get("line", 0),
                "quote": item.get("quote", ""),
                "message": item["message"],
            }
        )
    hotspots.sort(key=lambda h: (0 if h["priority"] == "REWRITE" else 1, h["line"], h["paragraph"]))

    return {
        "venue": audit["venue"],
        "ready_to_ship": audit["passed"],
        "hard_blockers": audit["errors"],
        "dimensions": {
            "punctuation": punct_band,
            "diction": diction_band,
            "sentence_architecture": arch_band,
            "local_flow": flow_band,
            "evidence_and_venue": ev_band,
        },
        "warnings": audit["warnings"],
        "total_hotspots": len(hotspots),
        "hotspots": hotspots[:15],
        "citations": audit["citations"],
        "metrics": audit["metrics"],
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="literary_check",
        description="Deterministic QC validator, grading engine, fidelity guard, and atomic sidecar manager for Literary.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    venue_choices = ["general", "nature", "nhb", "pnas", "jars-quant", "jars-qual", "jars-mixed", "prisma", "comment", "opinion"]

    p_audit = sub.add_parser("audit", help="Audit a manuscript file against Literary and venue rules.")
    p_audit.add_argument("file", type=pathlib.Path, help="Path to Markdown, LaTeX, or text file.")
    p_audit.add_argument(
        "--venue",
        action="append",
        default=None,
        help="Target venue or reporting standard (repeatable or comma-separated).",
    )
    p_audit.add_argument("--bib", type=pathlib.Path, default=None, help="Optional BibTeX file for key verification.")
    p_audit.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    p_grade = sub.add_parser("grade", help="Grade a manuscript and locate paragraph-level diction and flow hotspots.")
    p_grade.add_argument("file", type=pathlib.Path, help="Path to Markdown, LaTeX, or text file.")
    p_grade.add_argument(
        "--venue",
        action="append",
        default=None,
        help="Target venue or reporting standard (repeatable or comma-separated).",
    )
    p_grade.add_argument("--bib", type=pathlib.Path, default=None, help="Optional BibTeX file for key verification.")
    p_grade.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    p_diff = sub.add_parser("diff-check", help="Verify a local rewrite preserved numbers, quotes, citations, and hedges.")
    p_diff.add_argument("before", type=pathlib.Path, help="Original source file.")
    p_diff.add_argument("after", type=pathlib.Path, help="Rewritten candidate file.")
    p_diff.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    p_path = sub.add_parser("sidecar-path", help="Print the next collision-safe .folio-NN sidecar path.")
    p_path.add_argument("source", type=pathlib.Path, help="Original source file path.")
    p_path.add_argument("--out-dir", type=pathlib.Path, default=None, help="Optional output directory.")

    p_save = sub.add_parser("save-sidecar", help="Atomically save draft text to a non-destructive .folio-NN sidecar.")
    p_save.add_argument("source", type=pathlib.Path, help="Original source file path (never overwritten).")
    p_save.add_argument("--input", type=pathlib.Path, required=True, help="Draft file containing revised text.")
    p_save.add_argument("--out-dir", type=pathlib.Path, default=None, help="Optional output directory.")

    p_triage = sub.add_parser("triage", help="List candidate manuscript/note files in a folder safely.")
    p_triage.add_argument("folder", type=pathlib.Path, help="Folder path to inspect.")
    p_triage.add_argument("--max-files", type=int, default=20, help="Maximum candidate files to return.")
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "audit":
            text = _read_plain_text_input(args.file, allow_stdin=True)
            report = audit_manuscript(text, venue=args.venue or ["general"], bib_path=args.bib)
            if args.as_json:
                print(json.dumps(report, indent=2))
            else:
                status = "PASS" if report["passed"] else "FAIL"
                print(f"[{status}] venue={report['venue']} errors={len(report['errors'])} warnings={len(report['warnings'])}")
                for err in report["errors"]:
                    print(f"  ERROR ({err['code']}): {err['message']}")
                for warn in report["warnings"]:
                    print(f"  WARN  ({warn['code']}): {warn['message']}")
                cites = report["citations"]
                print(
                    f"  CITATIONS: VERIFIED={len(cites['VERIFIED'])} "
                    f"UNVERIFIED_EXTERNAL={len(cites['UNVERIFIED_EXTERNAL'])} "
                    f"FLAGGED_MISSING={len(cites['FLAGGED_MISSING'])}"
                )
            return 0 if report["passed"] else 1

        if args.command == "grade":
            text = _read_plain_text_input(args.file, allow_stdin=True)
            report = grade_manuscript(text, venue=args.venue or ["general"], bib_path=args.bib)
            if args.as_json:
                print(json.dumps(report, indent=2))
            else:
                status = "READY" if report["ready_to_ship"] else "BLOCKED"
                print(
                    f"[{status}] venue={report['venue']} blockers={len(report['hard_blockers'])} "
                    f"hotspots={len(report['hotspots'])}/{report['total_hotspots']}"
                )
                for err in report["hard_blockers"]:
                    print(f"  BLOCKER ({err['code']}): {err['message']}")
                for dim, band in report["dimensions"].items():
                    print(f"  {dim}: {band}")
                for warn in report["warnings"]:
                    print(f"  WARN ({warn['code']}): {warn['message']}")
                for hs in report["hotspots"]:
                    print(f"  {hs['priority']} ({hs['code']}) L{hs['line']} \"{hs['quote']}\": {hs['message']}")
            return 0 if report["ready_to_ship"] else 1

        if args.command == "diff-check":
            before_text = _read_plain_text_input(args.before, allow_stdin=False)
            after_text = _read_plain_text_input(args.after, allow_stdin=False)
            res = verify_rewrite_fidelity(before_text, after_text)
            if args.as_json:
                print(json.dumps(res, indent=2))
            else:
                status = "PRESERVED" if res["preserved"] else "DRIFT"
                print(
                    f"[{status}] dropped_numbers={res['dropped_numbers']} added_numbers={res['added_numbers']} "
                    f"dropped_citations={res['dropped_citations']} added_citations={res['added_citations']} "
                    f"dropped_hedges={res['dropped_hedges']} dropped_quotes={len(res['dropped_quotes'])}"
                )
            return 0 if res["preserved"] else 1

        if args.command == "sidecar-path":
            target, notice = next_sidecar_path(args.source, out_dir=args.out_dir)
            print(json.dumps({"sidecar_path": str(target), "format_notice": notice}, indent=2))
            return 0

        if args.command == "save-sidecar":
            content = _read_plain_text_input(args.input, allow_stdin=True)
            result = write_sidecar_atomic(args.source, content, out_dir=args.out_dir)
            print(json.dumps(result, indent=2))
            return 0

        if args.command == "triage":
            print(json.dumps(triage_folder(args.folder, max_files=args.max_files), indent=2))
            return 0
    except (
        FileNotFoundError,
        NotADirectoryError,
        IsADirectoryError,
        PermissionError,
        UnicodeDecodeError,
        ValueError,
        OSError,
    ) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    return 2


if __name__ == "__main__":
    sys.exit(main())
