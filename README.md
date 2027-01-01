<p align="center">
<img src="assets/readme/header.webp" alt="Literary. Clearer papers, with your facts kept intact." width="100%">
</p>

<p align="center">
  <a href="docs/releases/v0.0.1.md"><img src="https://img.shields.io/badge/version-0.0.1-9A6B12?style=flat-square" alt="Version 0.0.1" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache_2.0-1A3668?style=flat-square" alt="License: Apache 2.0" /></a>
  <a href="SKILL.md"><img src="https://img.shields.io/badge/format-Agent_Skill-1A3668?style=flat-square" alt="Format: Agent Skill" /></a>
  <a href="#platform-capability-matrix"><img src="https://img.shields.io/badge/works%20with-Claude%20%7C%20Codex%20%7C%20Antigravity%20%7C%20Gemini-1A3668?style=flat-square" alt="Works with Claude Code, OpenAI Codex, Antigravity, and Gemini" /></a>
  <a href="#optional-local-cli-commands-python-310-stdlib-zero-dependencies"><img src="https://img.shields.io/badge/python-3.10%2B%20(optional)-1A3668?style=flat-square&logo=python&logoColor=white" alt="Python 3.10 or later, optional" /></a>
  <a href="https://github.com/benedictusrey"><img src="https://img.shields.io/badge/author-%40benedictusrey-1A3668?style=flat-square&logo=github" alt="Author: benedictusrey" /></a>
  <a href="https://buymeacoffee.com/benedictusrey"><img src="https://img.shields.io/badge/Sponsor-Buy%20Me%20a%20Coffee-2b3140?style=flat-square&logo=githubsponsors&logoColor=ea4aaa" alt="Sponsor on Buy Me a Coffee" /></a>
</p>

# Literary (`v0.0.1`): Research and Analytical Writing Skill

Good research often hides behind flat verbs, tangled sentences, and abstracts that overrun the journal's limit. Literary is a writing skill for AI assistants that finds those problems in a draft and fixes them, while your numbers, quotes, citations, and hedges stay locked.

Use it to draft, grade, polish, or restructure papers, literature reviews, explainers, and policy essays. It runs in **Claude Code**, **OpenAI Codex**, **Antigravity**, **Gemini CLI**, and the **Gemini Web App**, and it saves every revision as a new copy beside your original.

[See what changes](#see-what-changes) | [Choose a mode](#three-ways-to-use-literary) | [Install](#quick-install-by-platform-standalone-apache-20-runtime-files-only) | [Try it in 30 seconds](#30-second-smoke-test)

## See What Changes

<table>
<tr>
<td width="50%" valign="top">
<a href="assets/figures/showcase5_threads.png"><img src="assets/readme/showcase5_threads.webp" alt="Every field note lands in the paper: 25 facts threaded from a page of notes to the finished manuscript." width="100%"></a>
<br><b>Notes become a paper.</b> Threads trace 25 facts from a researcher's notes to their place in the manuscript, with participants' quotes kept word for word.
</td>
<td width="50%" valign="top">
<a href="assets/figures/showcase4_gaps.png"><img src="assets/readme/showcase4_gaps.webp" alt="When the number is missing, it asks: a result with no effect size gains a gold gap requesting it." width="100%"></a>
<br><b>Missing data becomes a question.</b> Where a result lacks an effect size, Literary marks the gap and names what the author must supply.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="assets/figures/showcase1_manuscripts.png"><img src="assets/readme/showcase1_manuscripts.webp" alt="29 blockers in, 8 questions out: seven typeset drafts before and after revision." width="100%"></a>
<br><b>Blockers come first.</b> Across seven test drafts, 29 problems that stop submission fall to 8, and all 8 are requests for data only the author holds.
</td>
<td width="50%" valign="top">
<a href="assets/figures/showcase6_limits.png"><img src="assets/readme/showcase6_limits.webp" alt="Five sections too long, all cut to fit: titles and abstracts measured against journal limits." width="100%"></a>
<br><b>Limits are measured.</b> Titles, subheadings, and abstracts are counted against the limits of <i>Nature</i>, <i>Nature Human Behaviour</i>, and PNAS.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="assets/figures/showcase2_sentence.png"><img src="assets/readme/showcase2_sentence.webp" alt="Nine fewer words, every number kept: one sentence shrinks from 27 words to 18." width="100%"></a>
<br><b>Filler goes, statistics stay.</b> One sentence drops from 27 words to 18 while its interval and <i>p</i> value pass through unchanged.
</td>
<td width="50%" valign="top">
<a href="assets/figures/showcase3_rhythm.png"><img src="assets/readme/showcase3_rhythm.webp" alt="Same study, now with a pulse: sentence lengths before and after revision." width="100%"></a>
<br><b>Rhythm returns.</b> In the PNAS test draft, sentences of 16 to 20 words give way to a range of 4 to 32.
</td>
</tr>
</table>

Select any banner to open it at full size. Each one is drawn from the before and after drafts in `evals/fixtures/`, which are reference revisions written to test the skill, so they show what Literary aims for rather than results from a user study.

## Tested on a Full Paper

Literary rewrote a complete research article by the maintainer and five co-authors, on predicting wood density and moisture from images. The rewrite follows the article guidelines of *Nature Communications*.

| Measure | Before | After |
| :--- | :---: | :---: |
| Writing dimensions that pass, of 5 | 0 | 4 |
| Passages flagged for revision | 45 | 0 |
| Passages with long dashes, which Literary avoids | 8 | 0 |
| Open requests to the authors | 0 | 2 |
| Words | 8,273 | 3,628 |

Every table and reference is identical in both versions, no number or citation was added, and the text is 56% shorter.

The fifth dimension stays open on purpose. Where the target format calls for information that only the authors can supply, Literary leaves a marked request instead of inventing an answer.

The [benchmark page](benchmarks/wood-imaging/README.md) gives the full results, the limits, and the checks each later release must pass.

Source: Hartanto et al., *Information Processing in Agriculture* 13 (2026) 358-372, [doi:10.1016/j.inpa.2025.11.008](https://doi.org/10.1016/j.inpa.2025.11.008). The license of this source, CC BY-NC-ND 4.0, does not allow sharing adapted versions, so the rewritten text is not included here. The article was not written with Literary, and the rewrite has not been submitted to any journal.

> **Important Note on Word (`.docx`) and PDF (`.pdf`) Inputs:** Local revisions are saved as plain-text files (`.md`, `.tex`, or `.txt`). The optional local CLI inspects plain UTF-8 text or stdin (`-`) only and rejects binary `.docx`/`.pdf` files cleanly with exit code `2`. Extract your manuscript text first (using your host agent's document reader or `pandoc`), and `literary` will save revised text to a new Markdown copy (`<filename>.folio-01.md`) while leaving your original document untouched.

## Three Ways to Use Literary

| Mode | When to Ask for It | What Literary Does | Files Written |
| :--- | :--- | :--- | :--- |
| `grade` | "Grade this draft for PNAS" or "Diagnose weak paragraphs only" | Lists Hard Blockers first, grades 5 writing dimensions (`PASS`, `TUNE`, `REWRITE`), lists warnings, and quotes 5-7 word hotspots with plain-English fixes | None (read-only) |
| `tune` | "Polish diction and sentence flow without changing my citations" | Fixes Hard Blockers, then rewrites up to 5 hotspot paragraphs while locking numbers, quotes, citations, and hedges (verified before saving) | New versioned copy (`<name>.folio-01.<ext>`) |
| `rewrite` | "Restructure these notes into a Nature Human Behaviour article" | Builds a grounded claim table and 1-sentence-per-paragraph outline, drafts section-by-section to venue rules, checks flow and citations, and saves safely | New versioned copy (`<name>.folio-01.<ext>`) |

**What `.folio-01` means:** A `.folio-01` file is a safe versioned copy saved beside your original file. Revising `paper.md` creates `paper.folio-01.md`, and a second `tune` pass on that copy creates `paper.folio-02.md`. Your original file is never replaced unless you explicitly confirm an overwrite. When text is pasted directly in chat, outputs are labeled `draft.folio-01.md`.

## What Literary Protects

1. **No em dashes or en dashes:** Clauses and ideas connect through commas, colons, semicolons, parentheses, periods, and familiar-to-new sentence links.
2. **Locked facts:** Local `tune` edits keep numbers, signs, confidence intervals, *p*-value operators, verbatim quotes, citations, and epistemic hedges (`may`, `suggests`, `likely`, `exploratory`) intact without inventing new numbers or references.
3. **Gaps marked, not filled:** Literary instructs the assistant never to invent a citation or statistic. Confirmed references, references it could not check, and missing items each get their own label, and missing items appear as `[CITATION NEEDED]` or `[DATA NEEDED]`.
4. **Grounded in verified primary sources:** Rules are distilled from *Nature*, *Nature Human Behaviour*, *Proceedings of the National Academy of Sciences* (PNAS), *PLOS Computational Biology* (Mensh and Kording 2017, Weinberger et al. 2015, Pautasso 2013), *eLife* (Plaven-Sigray et al. 2017), *Behavior Research Methods* (Crossley et al. 2023), Kobak et al. (2025), *American Psychological Association Journal Article Reporting Standards* (APA JARS Quant, Qual, Mixed), and *Preferred Reporting Items for Systematic Reviews and Meta-Analyses* (PRISMA 2020).

**Read every revision before you submit it.** The automated fidelity check compares numbers, quotes, citations, and hedges. It cannot tell when a reworded sentence changes your meaning, so that judgment stays with you.

## Quick Install by Platform (Standalone Apache-2.0 Runtime Files Only)

Install only the runtime skill payload (`SKILL.md`, `references/`, `scripts/literary_check.py`, `LICENSE`). Do **not** copy `.git/`, `research/`, `*.pdf`, `evals/`, `docs/`, `assets/`, or `dist/gemini-web/` into local skill directories. Replace `<path-to-literary>` with your local checkout path; the commands below are safe to re-run when upgrading.

### Claude Code (`~/.claude/skills/literary`)
```bash
# macOS / Linux
SRC="<path-to-literary>"; DEST="$HOME/.claude/skills/literary"
mkdir -p "$DEST/references" "$DEST/scripts"
cp "$SRC/SKILL.md" "$SRC/LICENSE" "$DEST/"
cp -R "$SRC/references/." "$DEST/references/"
cp "$SRC/scripts/literary_check.py" "$DEST/scripts/"
```
```powershell
# Windows PowerShell
$Src = "<path-to-literary>"; $Dest = "$HOME\.claude\skills\literary"
New-Item -ItemType Directory -Force "$Dest\references","$Dest\scripts" | Out-Null
Copy-Item -Force "$Src\SKILL.md","$Src\LICENSE" "$Dest\"
Copy-Item -Force "$Src\references\*" "$Dest\references\"
Copy-Item -Force "$Src\scripts\literary_check.py" "$Dest\scripts\"
```
Invoke in chat with `/literary` or by asking to `grade`, `tune`, or `rewrite` a manuscript.

### OpenAI Codex (`~/.agents/skills/literary`)
Run the same copy commands above with `DEST="$HOME/.agents/skills/literary"` (macOS/Linux) or `$Dest = "$HOME\.agents\skills\literary"` (Windows PowerShell). Invoke by asking Codex to use the `literary` skill in `grade`, `tune`, or `rewrite` mode.

### Antigravity (`~/.gemini/skills/literary`)
Run the same copy commands above with `DEST="$HOME/.gemini/skills/literary"` (macOS/Linux) or `$Dest = "$HOME\.gemini\skills\literary"` (Windows PowerShell). Invoke by mentioning `literary` and your target mode (`grade`, `tune`, or `rewrite`) in chat.

### Gemini CLI (`~/.gemini/skills/literary`)
Use the same `~/.gemini/skills/literary` (user-wide) or `.gemini/skills/literary` (workspace-local) installation as Antigravity, then ask Gemini CLI to apply the `literary` skill to your draft.

### Gemini Web App (Gems)
Gemini Web App runs without local disk or Python scripts, so `literary` ships a pre-compiled two-file Web pack generated from the same canonical source:
1. Open Gemini Web App and create a new **Gem** named `Literary`.
2. Copy the full text of `dist/gemini-web/gem-instructions.md` into the Gem **Instructions** box.
3. Upload `dist/gemini-web/literary-knowledge-pack.md` under **Gem Knowledge** (1 file, well under the 10-file Gem limit).
4. Paste your draft or upload notes and request `grade`, `tune`, or `rewrite`. Revised output appears in a copy-ready Markdown block labeled `<stem>.folio-01.md` (or `draft.folio-01.md` for pasted text).

## 30-Second Smoke Test

After installing on any platform, run this prompt to verify `literary` is active:
> "Use literary in `grade` mode for PNAS on this paragraph (do not edit yet): This novel study delves into an intricate realm; we conducted an analysis of 18 stations and proved first-ever warming (p = 0.004)."

Expected result: `literary` prints a 2-line plan (`grade` mode + `pnas`), reports Hard Blockers first (PNAS priority claims `novel` and `first-ever`, missing Significance Statement), flags flat diction (`delves`, `intricate`, `realm`, `conducted an analysis of`), and writes zero files.

## Platform Capability Matrix

| Platform | Skill Entry | Reference Loading | Safe Versioned Output | Optional Python 3 CLI | Citation Verification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Claude Code** | `SKILL.md` | Automatic (max 2/run) | Non-destructive `.folio-NN` file | Supported (`literary_check.py`) | Host search/literature skills or `.bib` |
| **OpenAI Codex** | `SKILL.md` | Automatic (max 2/run) | Non-destructive `.folio-NN` file | Supported (`literary_check.py`) | `.bib` / local files (or search if enabled) |
| **Antigravity** | `SKILL.md` | Automatic (max 2/run) | Non-destructive `.folio-NN` file | Supported (`literary_check.py`) | Host search, browser, or literature skills |
| **Gemini CLI** | `SKILL.md` | Automatic (max 2/run) | Non-destructive `.folio-NN` file | Supported (`literary_check.py`) | Host web search or `.bib` |
| **Gemini Web App** | `dist/gemini-web/gem-instructions.md` | Single uploaded Knowledge Pack | Copy-ready Markdown block | 1-pass manual checklist | Built-in search or `[UNVERIFIED - WEB/OFFLINE]` |

## Optional Local CLI Commands (Python 3.10+ Stdlib, Zero Dependencies)

Valid `--venue` profiles: `general`, `nature`, `nhb`, `pnas`, `jars-quant`, `jars-qual`, `jars-mixed`, `prisma`, `comment`, `opinion`. Combine compatible profiles with commas or repeated flags (for example, `--venue nhb,jars-quant`). Use standard Markdown headings (`## Summary`, `## Abstract`, `## Significance`, `## Standfirst`, `## Results`, `## Discussion`, `## Methods`, `## References`) so word and section limits are measured accurately; for *Nature Human Behaviour*, place the unheaded Introduction directly after `## Abstract` (optionally separated by `***` after a multi-paragraph abstract).

```bash
# Grade a manuscript (Hard Blockers first, 5 dimension bands, warnings, quote-anchored hotspots)
python3 "<skill-dir>/scripts/literary_check.py" grade --venue pnas --bib path/to/refs.bib -- path/to/paper.md

# Audit against combined journal and reporting standards, or pipe extracted text via stdin '-'
python3 "<skill-dir>/scripts/literary_check.py" audit --venue nhb,jars-quant -- path/to/paper.md
pandoc paper.docx -t markdown | python3 "<skill-dir>/scripts/literary_check.py" grade --venue nhb -

# Verify a local tune rewrite preserved numbers, CIs, operators, quotes, citations, and hedges
python3 "<skill-dir>/scripts/literary_check.py" diff-check -- path/to/paper.md path/to/paper.folio-01.md

# Save revised text atomically without touching the original file (supports --input - from stdin)
python3 "<skill-dir>/scripts/literary_check.py" save-sidecar --input path/to/draft.md -- path/to/paper.md

# Inspect top-level text and binary manuscripts in a folder safely
python3 "<skill-dir>/scripts/literary_check.py" triage path/to/manuscript-folder
```

Exit codes: `0` = no Hard Blockers (advisory warnings or hotspots may still be listed), `1` = Hard Blockers or `tune` fidelity drift detected, `2` = input, usage, binary-file, or I/O error.

## Maintainer Commands (Repository Checkout Only)

```bash
# Rebuild and verify Gemini Web App artifacts after editing SKILL.md or references/
python3 scripts/build_gem_pack.py
python3 scripts/build_gem_pack.py --check

# Run the full automated unit and 8-case golden evaluation suite
python3 -m unittest discover -s evals -p "test_*.py" -v
```

Redrawing the README images needs Matplotlib, SciPy, Pillow, and the Figurista package. Run any `assets/figures/showcase*_*.py` script, then `assets/figures/readme_assets.py`.

## License

Literary is released under the Apache License 2.0. See `LICENSE` for the full terms and for the notice covering third-party papers.
