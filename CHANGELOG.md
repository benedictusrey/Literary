# Changelog

All notable changes to `literary` are documented in this file.

## [0.0.1] - 2027-01-01

### Added
- **Full-paper benchmark (`benchmarks/wood-imaging/`):** Measurements from a complete `rewrite` of a published wood science article to the guidelines of *Nature Communications*, plus `score.py` and `build_docx.py`. The release check runs wherever the manuscripts are present; their license keeps them out of the repository.
- **Priority-ordered writing, grading, and local rewriting skill (`SKILL.md`):** Thin canonical router (<=200 lines) with three explicit modes (`grade`, `tune`, `rewrite`), four primary-source-grounded workloads (`research-natural`, `research-social`, `literature-synthesis`, `explainer-essay`), deterministic profile-to-reference routing, an inlined local Universal Prose Craft Kernel (swapped to `[REF:PROSE]` on Gemini Web), two-reference load cap per run, untrusted-data isolation, and zero em/en dash enforcement.
- **Five single-owner reference modules (`references/`):**
  - `prose-craft.md`: Context-Content-Conclusion spine, Topic-Stress Old-to-New sentence chaining, zero-dash substitution table, and targeted local rewrite examples.
  - `venues-natural-science.md`: *Nature* 7-move summary and formatting limits, *PNAS* Significance Statement and priority-claim ban, and Weinberger et al. (2015) discipline dials.
  - `venues-social-science.md`: *Nature Human Behaviour* rules (unreferenced <=150w abstract, unheaded Introduction, zero Discussion subheadings) and *APA JARS* Quant, Qual, and Mixed-Methods standards.
  - `analytical-genres.md`: *PRISMA 2020* 27-item systematic review structure, *Pautasso (2013)* anti-stamp-collecting narrative review rules, conceptual explainer ladder, and policy *Comment*/*Opinion* structures.
  - `qc-rubric.md`: Length-normalized 5-dimension Grading Engine (`PASS`, `TUNE`, `REWRITE` bands), canonical 3-column Evidence Ledger schema, Locked Spans and Monotonic Rollback Guard checklist, exact CLI exit codes, plain-English diagnostic translations, and Gemini Web App 1-pass fallback.
- **Zero-dependency Python 3 validator, grader, and fidelity guard (`scripts/literary_check.py`):**
  - Single-pass `_parse_document` engine with parent-H2 inheritance under subsections, gated Markdown NHB/Nature unheaded-Introduction separation, LaTeX-gated `%` stripping, multi-value `--venue` composition (`nhb,jars-quant`), and document-level English/non-English stopword detection.
  - `grade` and `audit`: Deterministic punctuation bans (`\u2014`, `\u2013`, inline LaTeX triple-hyphens, `\textemdash`, `\textendash`, frontmatter and prose double-hyphens), venue limits, Methods/Results-aware cadence checks, throat-clearing and cliche hotspot locators, Blocker-first CLI output, and strict 3-column Evidence Ledger plus BibTeX DOI citation auditing.
  - `diff-check`: Bidirectional `tune` fidelity guard catching dropped or newly fabricated numbers, confidence intervals, *p*-value operators, verbatim quotes, numeric/APA/Pandoc/LaTeX/DOI citations, and non-equivalent hedge changes.
  - `save-sidecar`, `sidecar-path`, and `triage`: Crash-atomic exclusive `<stem>.folio-NN.<ext>` saving (protecting originals and dangling symlinks), UTF-8 stdin (`-`) piping, uniform exit-code-2 binary guarding, and top-level folder triage reporting text and binary manuscripts.
- **Single-source Gemini Web App compiler (`scripts/build_gem_pack.py`):** Six-block `WEB_SWAP` compiler emitting `dist/gemini-web/gem-instructions.md` (`<=6,500` target, `<=7,000` hard cap) and H2-demoted `dist/gemini-web/literary-knowledge-pack.md` (`<=45,000` chars), with `--check` drift and leak guards.
- **Standalone Apache-2.0 distribution and 8-case golden evaluation suite:** `.gitattributes` `export-ignore` rules excluding `research/`, `docs/`, `evals/`, `concepts_brief.md`, and `*.pdf` from release archives, portable Python-free install instructions in `README.md`, and full `evals/` coverage across `grade`, `tune`, `rewrite`, and all 4 workloads.
- **README showcase (`assets/`):** Logo header and six before/after banners drawn from the evaluation fixtures, each with its script, data, and alt text, plus web-sized copies for the README.

### Fixed
- **Source fidelity in the golden rewrites (`evals/fixtures/`):** Removed details that the "after" drafts had added without a source, including invented review-time figures, search and screening procedures, and a data archive. Missing details now appear as `[DATA NEEDED]` requests, and the *Nature* case expects one.
- **Published figure records:** Removed local folder paths.
- **License files:** `LICENSE` now holds the official Apache License 2.0 text, and the third-party notices moved to `NOTICE`.

### Known limits
- `diff-check` compares numbers, quotes, citations, and hedges. It does not detect a change of meaning in reworded prose.
