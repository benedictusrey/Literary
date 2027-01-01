# Grading Engine, Operational Contracts, and Quality Control

[REF:QC]

Run this rubric in standalone `grade` mode (read-only, zero file writes) or in Phase 3 before saving any `.folio-NN` sidecar. Separate **Hard Blockers** (must fix before shipping) from **advisory polish hotspots** (`REWRITE` / `TUNE`) so submission-critical defects are never buried inside optional style advice.

## 1. Five-Dimension Grading Matrix (No Gamed Composite Score)

Assign an explicit band (`PASS`, `TUNE`, or `REWRITE`) per dimension instead of an arbitrary 0-100 score. Never simplify legitimate domain nouns or pad text to chase a formula.

| Dimension | `PASS` Cutoff | `TUNE` Cutoff | `REWRITE` Cutoff (`<=1,500` English prose words) |
| :--- | :--- | :--- | :--- |
| **1. Punctuation Integrity** | 0 em dashes, 0 en dashes, 0 prose double-hyphens | None (hard binary gate) | >=1 em dash, en dash, LaTeX triple-hyphen, or prose double-hyphen |
| **2. Diction Precision** | 0 Tier 1 cliches, 0 clustered style markers, 0 throat-clearing openers, 0 buried nominalizations | 1-2 localized diction hotspots | >=3 diction hotspots |
| **3. Sentence Architecture and Cadence** | Varied rhythm (standard deviation >=4.0 words outside Methods/Results), 0 repeated opener runs, 0 >42w sentences | 1-2 cadence or overlong-sentence hits | >=2 cadence warnings or >=3 total cadence/overlong hits |
| **4. Local Flow and Interconnections** | Adjacent paragraphs and sentences connect cleanly on cold-read One-Sentence Spine Check | 1 advisory local-overlap hotspot | >=2 local-overlap hotspots or pervasive conceptual jumps |
| **5. Evidence and Venue Grounding** | 0 venue cap/policy errors, 0 `FLAGGED_MISSING` items, 0 fabricated facts | Only `UNVERIFIED_EXTERNAL` citations or advisory venue warnings | Any venue cap/policy error, fabricated fact, or `FLAGGED_MISSING` item |

**Length normalization (>1,500 scanned English prose words):** For `diction`, `sentence_architecture`, and `local_flow`, `0` hits stays `PASS`; `>=1` hit below density cutoff grades `TUNE`; `REWRITE` requires hitting the baseline minimum AND `hits / (scanned_words / 1000) >= 2.5`. Global monotonous cadence paired with repeated openers always grades `REWRITE` regardless of length.

## 2. Hard Blockers, Evidence Ledger, and CLI Contracts

1. **Zero Em Dashes, En Dashes, or Prose Double-Hyphens:** Scan prose lines, headings, and YAML frontmatter values for `\u2014`, `\u2013`, inline LaTeX triple-hyphens, `\textemdash`, `\textendash`, and prose double-hyphens (ignoring fenced/inline code, table dividers, horizontal rules, ASCII URLs, and paired HTML comments).
2. **Evidence Ledger and Citation Tokens:** Keep the Evidence Ledger in chat or working notes and strip `[E#]` tags before final venue submission. Use exact 3-column pipe-delimited rows:
   `- [E1] Claim summary | source_key_or_note | <STATUS>`
   where `<STATUS>` is strictly one of `VERIFIED`, `UNVERIFIED_EXTERNAL`, or `FLAGGED_MISSING` (malformed or unknown rows fail closed to `FLAGGED_MISSING`). Reserve `[CITATION NEEDED]` and `[DATA NEEDED]` for missing `FLAGGED_MISSING` Hard Blockers; use `[UNVERIFIED - WEB/OFFLINE]` for non-blocking `UNVERIFIED_EXTERNAL` references.
3. **Venue Policy and Cap Compliance:** Enforce the exact limits and reporting standards defined in the active venue or genre reference (`references/venues-natural-science.md`, `references/venues-social-science.md`, or `references/analytical-genres.md`).
4. **Locked Spans and Monotonic Rollback Guard (`tune` Mode):** Before editing any flagged paragraph, freeze verbatim: (a) numbers, signs, *p* values, confidence intervals (CIs), and units; (b) verbatim quotes and citation keys/DOIs; (c) epistemic hedges (preserve `likely`, `unlikely`, `exploratory`, `preliminary` standalone; allow only morphological/modal equivalents such as `suggests` -> `suggest`, `may` -> `might`); and (d) frozen domain nouns. Local `tune` fixes all Hard Blockers across the draft, then patches at most 5 advisory hotspot paragraphs (`REWRITE` before `TUNE`), listing remaining unpatched hotspots. Roll back any paragraph edit that breaks a Hard Blocker, drops/invents locked spans, or raises hotspot count. For a follow-up `tune` pass on remaining hotspots, pass `<stem>.folio-01.<ext>` as input to emit `<stem>.folio-02.<ext>`.
5. **Optional Local Validator CLI Exit Codes:** When running the optional local validator CLI, interpret exit codes strictly: `0` = zero Hard Blockers (advisory warnings or hotspots may still appear and should be addressed in `tune`); `1` = Hard Blockers or `tune` fidelity drift present; `2` = input, usage, binary-file, or I/O error.

## 3. Hotspot Inventories and False-Positive Protections

Deterministic hotspots locate candidate spans; cold-read judgment confirms whether a hotspot is a genuine defect before editing.
- **Anchor every hotspot with a 5-7 word verbatim quote** plus section/paragraph label (`REWRITE` priority: Tier 1 cliches, repeated openers, low local overlap; `TUNE` priority: clustered markers, buried nominalizations, throat-clearing openers, >42w sentences).
- **Exact diction inventories:**
  - *Tier 1 cliches:* `delve*`, `underscore*`, `showcase*`, `pivotal`, `intricate*`, `intricacies`, `meticulous*`, `realm`, `tapestry`.
  - *Tier 2 clustered common markers (>=3 distinct words in one paragraph):* `additionally`, `comprehensive`, `crucial`, `enhancing`, `exhibited`, `insights`, `notably`, `particularly`.
  - *Throat-clearing openers:* `It is important to note that`, `It should be noted that`, `In today's rapidly evolving`, `Interestingly,`.
  - *Buried nominalizations:* `conduct/perform/carry out an analysis/evaluation/assessment/investigation/examination/review/study of`, `make a determination/comparison/decision of`, `exhibit an increase/decrease/reduction/improvement/rise/drop in`, `utilize*`.
- **Protected prose:** Skip verbatim quotes, blockquotes, fenced/inline code, Markdown link URLs, LaTeX math, non-English prose (document-level stopword gate + non-Latin script check), Methods/Results parallel structures (inheriting parent H2 under subsections), and domain allowlist phrases (`robust standard errors`, `robust regression`, `robustness checks`, `within-subjects`, `novel coronavirus`, `novel object recognition`, `statistically significant`, `significant difference`).
- **One-Sentence Spine Check:** Compress each paragraph to 1 plain-English sentence and read only that spine; repair any adjacent pair that jumps topics without an explicit conceptual bridge.

## 4. Grade-Only Output Format (`grade` Mode)

Emit in strict order without writing files:
1. **Hard Blockers** (empty list if clean).
2. **Dimension Bands** (`PASS` / `TUNE` / `REWRITE` for all 5 dimensions).
3. **Warnings** (cadence and advisory venue notices).
4. **Top Prioritized Local Hotspots** (max 15 items plus total count, ordered `REWRITE` then `TUNE`, each with a 5-7 word verbatim quote and plain-English fix).
5. **Next-Step Offer:** Ask whether the user wants `tune` (patch flagged paragraphs) or `rewrite` (full structural pass).

## 5. Plain-English Diagnostic Translation Table

Never leak internal framework names or study authors (`Mensh-Kording`, `Swales`, `CARS`, `Gopen-Swan`, `TAACO`, `Kobak`, `Pautasso`, `Weinberger`, `Plaven-Sigray`, `Crossley`) in user-facing reports unless requested:

| Internal Diagnostic | User-Facing Plain-English Feedback |
| :--- | :--- |
| Broken Topic-Stress Old-to-New link | "Paragraph 4 opens with a new variable before linking back to paragraph 3's closing claim; bridge them in sentence 1." |
| Subject-Verb distance too wide | "Move the main verb closer to the subject in paragraph 2, sentence 3 so the reader does not hold a long clause in memory." |
| Missing niche statement | "The introduction summarizes prior work but never states the specific knowledge gap this study resolves." |
| Tier 1 style cliche / cluster | "Replace generic phrasing (`underscores a pivotal`) with the concrete physical or social mechanism observed." |
| Buried nominalization | "Replace `conducted an analysis of` with `analyzed` to put the action directly in the verb." |

## 6. Scriptless and Gemini Web App Degradation Protocol

When running without local shell or disk tools (such as Gemini Web App or sandboxed offline runs):
- Run at most **one manual grading and revision pass** against Sections 1-3 to prevent truncation or score drift.
- Label unconfirmed external citations `[UNVERIFIED - WEB/OFFLINE]` and note that character/word counts are manual estimates.
- Deliver a copy-ready Markdown block (labeled `<stem>.folio-01.md`, or `draft.folio-01.md` when pasted in chat), 3-5 plain-English change bullets, and **Items Requiring Author Verification**.
