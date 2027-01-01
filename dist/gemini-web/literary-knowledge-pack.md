# Literary Knowledge Pack (Gemini Web App)

GENERATED - DO NOT EDIT (source-sha256: 8a9f2b203c95; rebuilt by build_gem_pack)

## Quick Reference Index

| Section ID | Scope |
| :--- | :--- |
| `[REF:PROSE]` | Universal prose craft, local rewrite playbook, and zero-dash punctuation |
| `[REF:NAT-SCI]` | Nature, PNAS, and natural-science empirical dials |
| `[REF:SOC-SCI]` | Nature Human Behaviour and APA JARS Quant/Qual/Mixed |
| `[REF:GENRES]` | PRISMA 2020 syntheses, Pautasso reviews, explainers, and policy essays |
| `[REF:QC]` | 5-dimension grading engine, operational schemas, Locked Spans, and Web fallback |

***

## [REF:PROSE] Universal Prose Craft and Interconnection Mechanics

Grounded in Mensh and Kording (2017, *PLOS Computational Biology*, CC-BY 4.0), Gopen and Swan (1990, *American Scientist*), and Swales (1990, Create a Research Space [CARS] model). Apply these mechanics across every workload unless overridden by a target venue rule or qualitative inquiry tradition.

### 1. Macro Architecture: Single Contribution and Fractal Spine

- **One central contribution:** Every document advances one dominant contribution distilled into the title. Cut tangents that compete with that spine, or demote them to brief contextual notes.
- **Fractal Context, Content, Conclusion:** Apply the same three-beat arc at every scale:
  - *Document scale:* Opening establishes why the question matters and what is missing (Context), body delivers structured evidence or argument (Content), and closing shows how the gap closed and what changes next (Conclusion).
  - *Section scale:* Opening sentence frames the section question, middle paragraphs supply linked evidence, and closing paragraph delivers the section takeaway.
  - *Paragraph scale:* Sentence 1 anchors the topic and links backward, middle sentences develop one concrete step of evidence, and the final sentence states the takeaway carried into the next paragraph.
- **No chronological diary narration:** Never structure an academic explanation around "first we tried A, then we ran B, then we noticed C." Organize strictly by logical dependency so each claim earns the next.
- **No zig-zagging:** Discuss each concept or variable in one dedicated location rather than bouncing back and forth across paragraphs.

### 2. Micro Cohesion: Sentence Architecture and Interconnections

- **Topic Position (sentence opening):** Open each sentence with familiar, already-introduced information or the primary grammatical actor. This creates a clear link from the preceding sentence.
- **Stress Position (sentence ending):** Place the newest, most important insight directly before the period. Never bury the core conclusion mid-sentence while dates, caveats, or citation tags steal the final words.
- **Old-to-New chaining across sentences and paragraphs:** End Sentence A (or Paragraph A) with Concept X, then open Sentence B (or Paragraph B) with Concept X (or a noun-anchored demonstrative such as "That mismatch") before introducing Concept Y. Run the One-Sentence Spine Check to catch unbridged topic jumps.
- **Subject-Verb proximity:** Keep the grammatical subject and its main verb close together (ideally within 1-7 words). Move long qualifying phrases either to a short introductory clause separated by a comma or to the end of the sentence.
- **Concrete agents and active verbs:** Replace buried nominalizations ("made a determination of", "performed an analysis of", "exhibited an increase in") with direct action verbs ("determined", "analyzed", "increased"). Pair every abstract claim with a concrete actor, mechanism, example, or numerical anchor within one sentence.

### 3. Lexical Consistency Paired with Anti-Monotony Cadence

- **Freeze technical nouns:** Use the exact same term for the exact same variable, construct, group, or mechanism throughout the manuscript. Never introduce decorative synonyms for technical concepts, because readers assume a new word means a new entity.
- **Parallel structure for parallel ideas:** Express comparable findings, hypotheses, or policy options with matching grammatical form so differences stand out immediately.
- **Vary syntax and sentence length:** Break robotic cadence by mixing short assertions (8-14 words), medium analytical steps (15-24 words), and structured complex sentences (25-35 words), splitting sentences over 42 words. Outside Methods and Results, aim for a sentence-length standard deviation of at least 4 words.
- **Ban opener repetition:** Outside Methods and Results, never begin three or more consecutive sentences with the same opening word or two-word stem (for example, "We found... We observed... We demonstrated...").
- **Eliminate throat-clearing and promotional filler:** Delete empty sentence openers ("It is important to note that", "It should be noted that", "In today's rapidly evolving", "Interestingly,") and ungrounded promotional adjectives ("seamless", "robust", "groundbreaking", "delve", "tapestry", "underscore").

### 4. Punctuation Interconnections (Zero Em Dashes or En Dashes)

Never use em dashes (U+2014), en dashes (U+2013), or prose double-hyphens to join clauses. Choose the exact punctuation mark that encodes the logical relationship between ideas:

| Logical Relationship | Use Instead of Em/En Dash | Example |
| :--- | :--- | :--- |
| Parenthetical aside or inline gloss | Commas or parentheses | `kinesin-5, a tetrameric motor protein, drives sliding` |
| Explanation, definition, or amplification | Colon (`:`) | `The assay solves one bottleneck: it measures two opposing motors simultaneously.` |
| Tightly linked independent clauses | Semicolon (`;`) or period + bridge | `Sample sizes doubled across sites; effect precision rose accordingly.` |
| Compound modifier, range, or negative | Standard hyphen (`-`) | `double-blind trial`, `pages 14-18`, `-0.40 C` |
| Contrast or shift in direction | Comma + conjunction or new sentence | `The correlation held in biology, whereas it reversed in chemistry.` |

### 5. Voice Preservation and Interdisciplinary Clarity

- **Sample before rewriting:** On revision tasks, read 2-3 paragraphs of the user's draft to note tense, sentence rhythm, and disciplinary register. Repair structural gaps, buried verbs, and flat transitions while preserving the author's phrasing where it already works.
- **Define specialist terms once, concisely, never didactically:** Gloss essential domain terms inline in 3-7 words on first appearance (using commas or parentheses) so a reader outside the subspecialty never stalls.
- **Minimize abbreviations:** Keep only widely recognized or high-frequency abbreviations; expand every non-standard acronym on first use and avoid inventing ad-hoc abbreviations used fewer than four times.

### 6. Targeted Local Rewriting Playbook (`tune` Mode and Local Repair)

Grounded in Kobak et al. (2025, `arXiv:2406.07016v5`), Plaven-Sigray et al. (2017, *eLife*, `PMC5584989`), and Crossley et al. (2023, *Behavior Research Methods*, `PMC10027808`). Apply surgical local edits to flagged paragraphs rather than regenerating clean prose.

See `references/qc-rubric.md` for the canonical **Locked Spans**, exact diction/allowlist inventories, and **Monotonic Rollback Guard** checklist before modifying any flagged paragraph. Mutate only unlocked style spans: flat style verbs/adjectives, throat-clearing openers, buried light-verb nominalizations, overloaded modifier stacks, and broken sentence or paragraph bridges.

#### High-Precision Local Rewrite Moves

| Local Weakness | Targeted Local Fix | Before -> After Example |
| :--- | :--- | :--- |
| Flat style verb or adjective (`delves`, `underscores`, `showcasing`, `pivotal`, `intricate`, `meticulously`, `realm`, `tapestry`) | Swap for concrete mechanism verb or domain-specific noun | "This pattern underscores a pivotal mechanism" -> "This pattern shows that sodium influx sets the firing threshold" |
| Sentence-initial throat-clearing (`It is important to note that`, `Interestingly,`) | Delete the empty lead-in and open directly with the actor | "It is important to note that drift doubled in winter" -> "Sensor drift doubled in winter" |
| Buried light-verb nominalization | Pull the hidden action into the main verb | "We conducted an analysis of drift and exhibited an increase in error" -> "We analyzed drift and measured higher error" |
| Stacked modifiers (4+ nouns/adjectives) | Unpack into a short relative clause or verb phrase | "Coastal municipal waste sorting compliance rate variance" -> "Variance in how reliably coastal residents sort municipal waste" |
| Overlong tangled sentence (>42 words) | Split at the logical hinge into setup + stress-position takeaway | Split one 50-word chain into a 26-word condition sentence and a 16-word result sentence |
| Broken sentence or paragraph bridge | Carry the closing concept of Sentence A into the opening slot of Sentence B | End Para 1 with "interconnection queues"; open Para 2 with "That queue mismatch stems from..." |

***

## [REF:NAT-SCI] Natural Science Venue Rules and Empirical Dials

Grounded in verified editorial guidelines from *Nature* (`formatting-guide`, `editorial-criteria-and-processes`, `initial-submission`, `other-subs`), *Nature* summary paragraph guides (2010 and 2019), *Proceedings of the National Academy of Sciences* (PNAS) Author Center, Mensh and Kording (2017), and Weinberger, Evans, and Allesina (2015, *PLOS Computational Biology*, PDF pp. 2-4 and Fig. 1).

### 1. Nature (Original Research Articles and Summaries)

#### Structural and Numerical Limits
- **Title:** Maximum 75 characters including spaces (fits two print lines). Avoid numbers, acronyms, abbreviations, punctuation, technical jargon, and active verbs. Include enough domain detail for indexing while staying intelligible outside the specialty.
- **Summary Paragraph (Bold First Paragraph):** Separate from main text, fully referenced, ideally no more than 200 words (up to 300 words only if an extended broader-perspective close improves interdisciplinary accessibility). Avoid numbers, abbreviations, acronyms, or measurements unless essential.
- **Main Text Length:** Typical 6-page physical-sciences Article is ~2,500 words (summary plus body) with 4 modest display items; typical 8-page biological/clinical/social Article is ~4,300 words with 5-6 modest display items. Word count excludes title, author list, acknowledgements, Methods, figure legends, and references.
- **Subheadings:** Standard Articles do not require rigid "Introduction / Results / Discussion" headers; divide main text with topical subheadings of at most 40 characters including spaces.
- **Methods:** Online-only, typically <=3,000 words, subdivided by short bold topical headings (such as Statistics, Reagents, Animal models); include no figures or tables inside Methods. Provide separate Data Availability and Code Availability statements, and cite published protocols rather than repeating them.
- **References and Display Items:** Up to 50 main-text references (Methods and Extended Data references continue numbering separately without counting toward the 50-ref cap). Allow at most 10 Extended Data display items, and keep figure legends under 250-300 words without repeating Methods.

#### Mandatory 7-Move Nature Summary Paragraph Architecture
Follow this exact progression (using commas, colons, semicolons, and periods, never em or en dashes):
1. **Basic field introduction (1-2 sentences):** Comprehensible to a scientist in any discipline.
2. **Detailed background (2-3 sentences):** Comprehensible to scientists in related disciplines.
3. **Specific problem (1 sentence):** Clearly state the unknown or barrier ("However, the precise role of X remains unknown.").
4. **Main result (1 sentence):** Open with "Here we show" (or exact equivalent) to state the central finding.
5. **Comparison to prior knowledge (2-3 sentences):** Explain directly what the result reveals relative to previous models or how it advances existing knowledge.
6. **General context (1-2 sentences):** Place the findings into broader mechanistic or disciplinary context ("Our results demonstrate how...").
7. **Optional broader perspective (2-3 sentences, if total <=300 words):** Explain wider cross-disciplinary or practical significance for any scientist.

#### Editorial Significance Standard
Nature editors evaluate whether results are original, arresting (illuminating, unexpected, or surprising), and carry both immediate and far-reaching interdisciplinary implications. Explain unavoidable specialized terms concisely without lecturing.

### 2. PNAS (Physical, Biological, and Social Sciences)

#### Structural and Numerical Limits
- **Title:** Strictly fewer than 135 characters, descriptive, and broadly comprehensible. Include the studied organism when applicable, and avoid numbers, acronyms, abbreviations, punctuation, and puns.
- **Abstract:** Maximum 250 words; explains major contributions to a general scientific reader. Any cited references inside the abstract must be cited in full both in the abstract and in the text.
- **Significance Statement (Direct and Contributed Submissions):** Maximum **120 words**. Explain why the finding matters beyond the specialty at a level intelligible to an undergraduate-educated scientist, without duplicating the abstract verbatim.
- **Length Caps:** Research Reports prefer 6 pages (~4,000 words, 50 references, 4 medium display items; max 12 pages). Brief Reports cap at 4 pages (~1,600 words total including title, abstract, and legends; max 15 references). Perspectives cap at 10 pages, and Opinions run ~1,500-2,000 words (no abstract; state argument early and address counter-arguments). Note: PNAS does not consider standard Review articles.
- **Self-Contained Main Text:** Main text must stand on its own without requiring Supporting Information.

#### Strict PNAS Policy Override: Zero Novelty or Priority Claims
PNAS explicitly instructs: **"Do not include statements of novelty or priority"** across the title, abstract, significance statement, and main text. Remove priority phrasing ("for the first time", "first-ever", "first ever", "novel", "unprecedented", "groundbreaking", "pioneering", "unique discovery") while preserving domain-allowlisted scientific terms such as `novel coronavirus` and `novel object recognition`. Venue policy strictly overrides general heuristics.

### 3. Empirical Discipline Dials (Weinberger, Evans, and Allesina 2015)

Based on empirical analysis of over 1 million abstracts across 8 disciplines (pp. 2-4, Fig. 1):
- **Abstract retrievability vs. cap compliance:** Overly brief abstracts and replacing technical vocabulary with vague common words correlated negatively with citations because readers find papers via search queries. Obey the venue's hard word cap (`Nature` <=200w, `PNAS` <=250w), preserve exact searchable domain terms (glossed concisely), and avoid mechanically repeating keyword strings.
- **Three abstract features varied by discipline:**
  - *Sentence compression:* Shorter sentences helped in Mathematics and Condensed Matter Physics, hurt in Geology, Genetics, Evolution, Ecology, and Analytical Chemistry, and were neutral in Psychology. Keep formal math/physics prose tight while allowing measured explanatory clauses in biology, earth sciences, and chemistry.
  - *Present tense:* Helped in Ecology, Evolution, and Psychology, hurt in Condensed Matter Physics and Analytical Chemistry, and was neutral in Mathematics, Geology, and Genetics. Match target field convention rather than forcing present tense universally.
  - *Hedging:* Avoiding hedges helped in Analytical Chemistry, hurt in Genetics, Evolution, Ecology, and Condensed Matter Physics, and was neutral in Mathematics, Geology, and Psychology. Calibrate epistemic certainty strictly to evidence strength rather than erasing scientific caveats.
- **Vivid precision:** Active verbs and clear importance framing (subject to PNAS priority bans) consistently aid clarity and impact.

***

## [REF:SOC-SCI] Social, Behavioral, and Interdisciplinary Science Standards

Grounded in verified editorial guidelines from *Nature Human Behaviour* (NHB) and archived 2024 *American Psychological Association Journal Article Reporting Standards* (APA JARS: Quantitative [`JARS-Quant`], Qualitative [`JARS-Qual`], and Mixed-Methods Article Reporting Standards [`JARS-Mixed` / MMARS] Table 1).

### 1. Nature Human Behaviour (Social, Behavioral, Policy, and Biological Sciences)

- **Main Text (Article, Registered Report, Resource):** Maximum 5,000 words (excluding abstract, Methods, references, and figure legends).
- **Abstract:** Maximum **150 words, unreferenced**. Must be readily understood by any scientist across disciplines.
- **Display Items and References:** Up to 8 main display items (figures and/or tables), up to 10 Extended Data items, and no upper limit on reference lists.
- **Mandatory Section and Subheading Architecture:**
  - `Introduction`: **Without heading** (opens immediately after abstract, funneling from broad societal stake to specific research gap; in Markdown, separate from a multi-paragraph abstract with a horizontal rule `***` if needed).
  - `Results`: Concise, focused account divided by **topical subheadings** stating key empirical steps.
  - `Discussion`: **Must NOT contain subheadings.** Synthesizes how the gap closed, addresses limitations and alternative explanations, and states disciplinary or societal significance.
  - `Methods`: Divided by short bold topical subheadings (such as Statistics, Sample, Preregistration), followed by separate `Data availability` and `Code availability` sections.
- **Transparency and Advance Rubric:**
  - Distinguish confirmatory vs. exploratory analyses explicitly. For Registered Reports (Stage 2), report all registered analyses in main Results (exact *p* values, effect sizes, confidence intervals [CIs]) and place unplanned post hoc analyses under a separate Results subsection titled `Exploratory analyses` plus a standalone `Protocol Registration` section.
  - When preregistered, state the active link and preregistration date in Methods, disclose every deviation with rationale, and report the originally planned analysis unless a fundamental flaw or feasibility limit prevented it.
  - Recognize all four editorial advance paths: Conceptual Novelty, Methodological Novelty, Health/Societal/Policy Advance, and **Advance in Evidence** (including rigorous replications).

### 2. Quantitative Social and Behavioral Sciences (APA JARS-Quant)

- **Title and Abstract:** Name main variables, theoretical issues, relationships, and studied populations. State objectives, participants, study design, sample size, key findings (including effect sizes and CIs or significance levels), and conclusions.
- **Primary vs. Secondary vs. Exploratory Partition:** Divide hypotheses, analytic tests, and conclusions into primary, secondary, and exploratory tiers so exploratory discoveries never masquerade as confirmatory tests.
- **Method Completeness:** Report inclusion/exclusion criteria, demographics, recruitment/self-selection details, ethics approval (Institutional Review Board [IRB] or local ethics committee [REC/REB]), intended vs. achieved sample size with power or precision justification, psychometric reliability/validity in the actual sample, missing-data diagnostics, and multiple-comparison controls.
- **Results and Discussion:** Trace participant flow, specify missing-data handling, and report exact *p* values alongside effect sizes and CIs (insert `[DATA NEEDED]` where missing; never invent numbers). Evaluate internal, statistical, and external validity transparently.

### 3. Qualitative Social Sciences and Interpretive Inquiry (APA JARS-Qual)

Never impose quantitative hypothesis-testing language ("proved hypothesis", "statistically generalizable") onto qualitative manuscripts.

- **Research Questions and Inquiry Approach:** Frame the study around research questions and goals rather than statistical hypotheses. Name the **approach to inquiry** (descriptive, interpretive, constructivist, critical, grounded theory, phenomenological, feminist, or pragmatic) whenever it illuminates study design and rationale.
- **Researcher Reflexivity and Relationship:** Include a **Researcher Description** explaining relevant backgrounds, prior understandings of the phenomenon, and how those were managed during collection and analysis, plus a **Researcher-Participant Relationship** note addressing prior ties and ethics.
- **Sampling and Transferability:** Justify participant/document counts and stopping rationale (such as theoretical saturation) in relation to study goals rather than a fixed minimum `n`. Frame scope in terms of **transferability** (contextualized understandings readers can judge across settings) instead of population generalization, and report interview durations (mean and range) plus protocol adaptations.
- **Methodological Integrity (Fidelity and Utility):** Ground interpretations in evidence, reconcile contradictions and disconfirming cases openly, explain coding or analytic unit formation (emergent vs. a priori), and note supplemental integrity checks actually performed (triangulation, member checks, auditing, or reflexivity memos).
- **Findings and Discussion Structure:** Qualitative Method and Findings sections are legitimately longer than quantitative counterparts, and **Findings and Discussion may be combined** when appropriate. Contextualize participant quotes or archival excerpts before presenting them and interpret each quote analytically.

### 4. Mixed-Methods Social and Policy Research (APA JARS-Mixed / MMARS)

- **Balanced Title and Vocabulary:** Signal mixed, qualitative, and quantitative methods in the title without relying exclusively on qualitative-only verbs ("explore", "understand") or quantitative-only terms ("determinants", "correlates"). Refer to data as **open-ended information** and **closed-ended information** rather than "words versus numbers."
- **Tripartite Aims and Design Ordering:** State three explicit objectives (qualitative, quantitative, and mixed-methods integration) and name the core design (convergent, explanatory sequential, or exploratory sequential). Mirror the design's procedural order consistently across Aims, Methods, Findings/Results (separate Qualitative, Quantitative, and Mixed integration subsections), and Discussion.
- **Integration Evidence:** Justify why both data types were necessary and what integration adds. Author guidance recommends (without mandating) an **implementation matrix** mapping sources to aims and **joint display** tables aligning qualitative themes directly against quantitative outcomes.

***

## [REF:GENRES] Literature Syntheses, Conceptual Explainers, and Policy Essays

Grounded in *Preferred Reporting Items for Systematic Reviews and Meta-Analyses* (PRISMA 2020; Page et al., 2021, *BMJ* 372:n71, CC-BY 4.0), *Nature Human Behaviour* (NHB) Review/Perspective/Comment/Matters Arising guidelines, and *Proceedings of the National Academy of Sciences* (PNAS) Opinion and Significance Statement standards. Load this module for `literature-synthesis` and `explainer-essay` workloads so primary-research templates never bleed into syntheses or essays.

### 1. Systematic Literature Syntheses (PRISMA 2020 Standard)

Use when synthesizing an explicitly searched body of literature (systematic review, scoping review, or meta-analysis).

- **Title and Structured Abstract:** Identify the report explicitly as a systematic review, scoping review, or meta-analysis in the title. Write a structured abstract covering rationale, eligibility criteria, information sources and search dates, synthesis methods, included study count, key results, major limitations, and protocol registration.
- **Introduction (Items 3-4):** Frame the rationale in context of existing knowledge, identify the unresolved contradiction or evidence gap, and state explicit review questions or objectives.
- **Transparent Methods (Items 5-15):** Report:
  1. Eligibility criteria and synthesis groupings (Item 5);
  2. Databases, registers, websites, and exact dates last searched (Item 6);
  3. Full reproducible search strategies and filters (Item 7);
  4. Screening and data-extraction workflows, including independent reviewers and any automation tools used (Items 8-9);
  5. Outcomes and variables extracted (Item 10);
  6. Risk-of-bias tools, effect measures, synthesis models (differentiating meta-analysis vs. narrative synthesis), publication-bias checks, and certainty assessment such as Grading of Recommendations Assessment, Development, and Evaluation (GRADE, a structured evidence-certainty rubric) (Items 11-15).
- **Structured Results (Items 16-22):** Progress from study selection flow to included study characteristics, risk-of-bias findings, individual outcomes, synthesized findings, reporting bias, and certainty of evidence per outcome. Organize Results around thematic or methodological comparisons rather than a study-by-study catalog ("Author A found X; Author B found Y").
- **Discussion and Open-Science Metadata (Items 23-27):** Interpret implications alongside evidence limitations. Report protocol registration ID and deviations (Items 24a-c), funding, competing interests, and public availability of extraction forms, data, and analytic code (Items 25-27), flagging unprovided items with `[DATA NEEDED]`.

### 2. Narrative Reviews and Perspectives (NHB and Pautasso 2013 Standards)

Use when writing an authoritative conceptual synthesis without a formal PRISMA protocol (grounded in NHB guidelines and Pautasso 2013, *PLOS Computational Biology*, CC-BY 4.0).

- **Reviews (4,000-5,000 words, ~150 references):** Deliver a balanced, scholarly synthesis spanning the field rather than centering on one lab's output; include recent primary studies (~30-40 from the last 3 years where available).
- **Perspectives (3,000-4,000 words, ~100 references):** Advance a forward-looking conceptual model or reinterpretation from a clear authorial viewpoint while engaging counter-evidence fairly.
- **Anti-stamp-collecting synthesis:** Never list study-by-study summaries ("Author A found X; Author B found Y"). Map three pillars across every thematic section: (1) major achievements, (2) areas of debate and methodological flaws, and (3) outstanding research questions, keeping voice and tense consistent.
- **Conceptual architecture over rigid Introduction-Methods-Results-Discussion (IMRaD):** Organize sections by competing mechanisms, frameworks, or scales rather than publication chronology. Close every section with an explicit synthesis bridge setting up the next conceptual question, and end with a concise take-home recapitulation.
- **Objectivity and temporal completeness:** Treat your own prior research objectively (neither self-promotional nor artificially omitted), focus interdisciplinary reviews on the interface between parent fields, and pair current findings with overlooked foundational studies ("sleeping beauties").

### 3. Conceptual Explainers (Cross-Disciplinary Clarity Architecture)

Use when explaining a complex scientific, technical, mathematical, or social-science concept to readers outside the narrow subspecialty.

- **Audience Calibration:** Target the PNAS Significance Statement benchmark unless the user specifies otherwise: immediately intelligible to an undergraduate-educated reader outside the specialty, without stripping away precision.
- **Four-Step Explanation Ladder:**
  1. **Concrete Anchor First:** Open with an observable phenomenon, concrete problem, or stakes-setting contrast before introducing abstract definitions.
  2. **Mechanism Over Labels:** Explain *how* the mechanism operates using concrete actors and active verbs before naming formal terminology. Gloss unavoidable terms inline in 3-7 words with commas or parentheses.
  3. **Progressive Complexity:** Move strictly from intuitive core to formal precision to boundary conditions or failure modes. Build the mental model before introducing equations or typology tables.
  4. **Explicit Interconnections:** Connect every analogy back to the actual mechanism and state where the analogy stops holding so readers never internalize a false simplification.

### 4. Policy Comments and Analytical Social-Science Essays

Grounded in NHB Comment (`<=1,800` words, standfirst `<=360` characters including spaces, `<=10` references) and PNAS Opinion (`~1,500-2,000` words, no abstract).

- **Thesis Early, Zero Throat-Clearing:** State the central claim or policy intervention within the first two paragraphs. Avoid slow historical preambles ("Since the dawn of...").
- **Evidence-Backed Argument Arc:** Build each body section around one crisp claim supported by concrete empirical, historical, or institutional evidence (bound to the Evidence Ledger or marked `[CITATION NEEDED]`).
- **Steelman Counter-Arguments Explicitly:** Dedicate at least one focused paragraph to the strongest opposing argument or institutional constraint and answer it directly with evidence rather than dismissing it rhetorically.
- **Measured, Actionable Conclusion:** Translate the analysis into specific institutional, methodological, or policy choices (who acts, under what constraint, with what measurable trade-off). Maintain measured, non-inflammatory tone throughout (matching *Nature* Matters Arising standards).

***

## [REF:QC] Grading Engine, Operational Contracts, and Quality Control

Run this rubric in standalone `grade` mode (read-only, zero file writes) or in Phase 3 before saving any `.folio-NN` sidecar. Separate **Hard Blockers** (must fix before shipping) from **advisory polish hotspots** (`REWRITE` / `TUNE`) so submission-critical defects are never buried inside optional style advice.

### 1. Five-Dimension Grading Matrix (No Gamed Composite Score)

Assign an explicit band (`PASS`, `TUNE`, or `REWRITE`) per dimension instead of an arbitrary 0-100 score. Never simplify legitimate domain nouns or pad text to chase a formula.

| Dimension | `PASS` Cutoff | `TUNE` Cutoff | `REWRITE` Cutoff (`<=1,500` English prose words) |
| :--- | :--- | :--- | :--- |
| **1. Punctuation Integrity** | 0 em dashes, 0 en dashes, 0 prose double-hyphens | None (hard binary gate) | >=1 em dash, en dash, LaTeX triple-hyphen, or prose double-hyphen |
| **2. Diction Precision** | 0 Tier 1 cliches, 0 clustered style markers, 0 throat-clearing openers, 0 buried nominalizations | 1-2 localized diction hotspots | >=3 diction hotspots |
| **3. Sentence Architecture and Cadence** | Varied rhythm (standard deviation >=4.0 words outside Methods/Results), 0 repeated opener runs, 0 >42w sentences | 1-2 cadence or overlong-sentence hits | >=2 cadence warnings or >=3 total cadence/overlong hits |
| **4. Local Flow and Interconnections** | Adjacent paragraphs and sentences connect cleanly on cold-read One-Sentence Spine Check | 1 advisory local-overlap hotspot | >=2 local-overlap hotspots or pervasive conceptual jumps |
| **5. Evidence and Venue Grounding** | 0 venue cap/policy errors, 0 `FLAGGED_MISSING` items, 0 fabricated facts | Only `UNVERIFIED_EXTERNAL` citations or advisory venue warnings | Any venue cap/policy error, fabricated fact, or `FLAGGED_MISSING` item |

**Length normalization (>1,500 scanned English prose words):** For `diction`, `sentence_architecture`, and `local_flow`, `0` hits stays `PASS`; `>=1` hit below density cutoff grades `TUNE`; `REWRITE` requires hitting the baseline minimum AND `hits / (scanned_words / 1000) >= 2.5`. Global monotonous cadence paired with repeated openers always grades `REWRITE` regardless of length.

### 2. Hard Blockers, Evidence Ledger, and CLI Contracts

1. **Zero Em Dashes, En Dashes, or Prose Double-Hyphens:** Scan prose lines, headings, and YAML frontmatter values for `\u2014`, `\u2013`, inline LaTeX triple-hyphens, `\textemdash`, `\textendash`, and prose double-hyphens (ignoring fenced/inline code, table dividers, horizontal rules, ASCII URLs, and paired HTML comments).
2. **Evidence Ledger and Citation Tokens:** Keep the Evidence Ledger in chat or working notes and strip `[E#]` tags before final venue submission. Use exact 3-column pipe-delimited rows:
   `- [E1] Claim summary | source_key_or_note | <STATUS>`
   where `<STATUS>` is strictly one of `VERIFIED`, `UNVERIFIED_EXTERNAL`, or `FLAGGED_MISSING` (malformed or unknown rows fail closed to `FLAGGED_MISSING`). Reserve `[CITATION NEEDED]` and `[DATA NEEDED]` for missing `FLAGGED_MISSING` Hard Blockers; use `[UNVERIFIED - WEB/OFFLINE]` for non-blocking `UNVERIFIED_EXTERNAL` references.
3. **Venue Policy and Cap Compliance:** Enforce the exact limits and reporting standards defined in the active venue or genre reference (`references/venues-natural-science.md`, `references/venues-social-science.md`, or `references/analytical-genres.md`).
4. **Locked Spans and Monotonic Rollback Guard (`tune` Mode):** Before editing any flagged paragraph, freeze verbatim: (a) numbers, signs, *p* values, confidence intervals (CIs), and units; (b) verbatim quotes and citation keys/DOIs; (c) epistemic hedges (preserve `likely`, `unlikely`, `exploratory`, `preliminary` standalone; allow only morphological/modal equivalents such as `suggests` -> `suggest`, `may` -> `might`); and (d) frozen domain nouns. Local `tune` fixes all Hard Blockers across the draft, then patches at most 5 advisory hotspot paragraphs (`REWRITE` before `TUNE`), listing remaining unpatched hotspots. Roll back any paragraph edit that breaks a Hard Blocker, drops/invents locked spans, or raises hotspot count. For a follow-up `tune` pass on remaining hotspots, pass `<stem>.folio-01.<ext>` as input to emit `<stem>.folio-02.<ext>`.
5. **Optional Local Validator CLI Exit Codes:** When running the optional local validator CLI, interpret exit codes strictly: `0` = zero Hard Blockers (advisory warnings or hotspots may still appear and should be addressed in `tune`); `1` = Hard Blockers or `tune` fidelity drift present; `2` = input, usage, binary-file, or I/O error.

### 3. Hotspot Inventories and False-Positive Protections

Deterministic hotspots locate candidate spans; cold-read judgment confirms whether a hotspot is a genuine defect before editing.
- **Anchor every hotspot with a 5-7 word verbatim quote** plus section/paragraph label (`REWRITE` priority: Tier 1 cliches, repeated openers, low local overlap; `TUNE` priority: clustered markers, buried nominalizations, throat-clearing openers, >42w sentences).
- **Exact diction inventories:**
  - *Tier 1 cliches:* `delve*`, `underscore*`, `showcase*`, `pivotal`, `intricate*`, `intricacies`, `meticulous*`, `realm`, `tapestry`.
  - *Tier 2 clustered common markers (>=3 distinct words in one paragraph):* `additionally`, `comprehensive`, `crucial`, `enhancing`, `exhibited`, `insights`, `notably`, `particularly`.
  - *Throat-clearing openers:* `It is important to note that`, `It should be noted that`, `In today's rapidly evolving`, `Interestingly,`.
  - *Buried nominalizations:* `conduct/perform/carry out an analysis/evaluation/assessment/investigation/examination/review/study of`, `make a determination/comparison/decision of`, `exhibit an increase/decrease/reduction/improvement/rise/drop in`, `utilize*`.
- **Protected prose:** Skip verbatim quotes, blockquotes, fenced/inline code, Markdown link URLs, LaTeX math, non-English prose (document-level stopword gate + non-Latin script check), Methods/Results parallel structures (inheriting parent H2 under subsections), and domain allowlist phrases (`robust standard errors`, `robust regression`, `robustness checks`, `within-subjects`, `novel coronavirus`, `novel object recognition`, `statistically significant`, `significant difference`).
- **One-Sentence Spine Check:** Compress each paragraph to 1 plain-English sentence and read only that spine; repair any adjacent pair that jumps topics without an explicit conceptual bridge.

### 4. Grade-Only Output Format (`grade` Mode)

Emit in strict order without writing files:
1. **Hard Blockers** (empty list if clean).
2. **Dimension Bands** (`PASS` / `TUNE` / `REWRITE` for all 5 dimensions).
3. **Warnings** (cadence and advisory venue notices).
4. **Top Prioritized Local Hotspots** (max 15 items plus total count, ordered `REWRITE` then `TUNE`, each with a 5-7 word verbatim quote and plain-English fix).
5. **Next-Step Offer:** Ask whether the user wants `tune` (patch flagged paragraphs) or `rewrite` (full structural pass).

### 5. Plain-English Diagnostic Translation Table

Never leak internal framework names or study authors (`Mensh-Kording`, `Swales`, `CARS`, `Gopen-Swan`, `TAACO`, `Kobak`, `Pautasso`, `Weinberger`, `Plaven-Sigray`, `Crossley`) in user-facing reports unless requested:

| Internal Diagnostic | User-Facing Plain-English Feedback |
| :--- | :--- |
| Broken Topic-Stress Old-to-New link | "Paragraph 4 opens with a new variable before linking back to paragraph 3's closing claim; bridge them in sentence 1." |
| Subject-Verb distance too wide | "Move the main verb closer to the subject in paragraph 2, sentence 3 so the reader does not hold a long clause in memory." |
| Missing niche statement | "The introduction summarizes prior work but never states the specific knowledge gap this study resolves." |
| Tier 1 style cliche / cluster | "Replace generic phrasing (`underscores a pivotal`) with the concrete physical or social mechanism observed." |
| Buried nominalization | "Replace `conducted an analysis of` with `analyzed` to put the action directly in the verb." |

### 6. Scriptless and Gemini Web App Degradation Protocol

When running without local shell or disk tools (such as Gemini Web App or sandboxed offline runs):
- Run at most **one manual grading and revision pass** against Sections 1-3 to prevent truncation or score drift.
- Label unconfirmed external citations `[UNVERIFIED - WEB/OFFLINE]` and note that character/word counts are manual estimates.
- Deliver a copy-ready Markdown block (labeled `<stem>.folio-01.md`, or `draft.folio-01.md` when pasted in chat), 3-5 plain-English change bullets, and **Items Requiring Author Verification**.
