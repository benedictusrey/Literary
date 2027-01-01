# Universal Prose Craft and Interconnection Mechanics

[REF:PROSE]

Grounded in Mensh and Kording (2017, *PLOS Computational Biology*, CC-BY 4.0), Gopen and Swan (1990, *American Scientist*), and Swales (1990, Create a Research Space [CARS] model). Apply these mechanics across every workload unless overridden by a target venue rule or qualitative inquiry tradition.

## 1. Macro Architecture: Single Contribution and Fractal Spine

- **One central contribution:** Every document advances one dominant contribution distilled into the title. Cut tangents that compete with that spine, or demote them to brief contextual notes.
- **Fractal Context, Content, Conclusion:** Apply the same three-beat arc at every scale:
  - *Document scale:* Opening establishes why the question matters and what is missing (Context), body delivers structured evidence or argument (Content), and closing shows how the gap closed and what changes next (Conclusion).
  - *Section scale:* Opening sentence frames the section question, middle paragraphs supply linked evidence, and closing paragraph delivers the section takeaway.
  - *Paragraph scale:* Sentence 1 anchors the topic and links backward, middle sentences develop one concrete step of evidence, and the final sentence states the takeaway carried into the next paragraph.
- **No chronological diary narration:** Never structure an academic explanation around "first we tried A, then we ran B, then we noticed C." Organize strictly by logical dependency so each claim earns the next.
- **No zig-zagging:** Discuss each concept or variable in one dedicated location rather than bouncing back and forth across paragraphs.

## 2. Micro Cohesion: Sentence Architecture and Interconnections

- **Topic Position (sentence opening):** Open each sentence with familiar, already-introduced information or the primary grammatical actor. This creates a clear link from the preceding sentence.
- **Stress Position (sentence ending):** Place the newest, most important insight directly before the period. Never bury the core conclusion mid-sentence while dates, caveats, or citation tags steal the final words.
- **Old-to-New chaining across sentences and paragraphs:** End Sentence A (or Paragraph A) with Concept X, then open Sentence B (or Paragraph B) with Concept X (or a noun-anchored demonstrative such as "That mismatch") before introducing Concept Y. Run the One-Sentence Spine Check to catch unbridged topic jumps.
- **Subject-Verb proximity:** Keep the grammatical subject and its main verb close together (ideally within 1-7 words). Move long qualifying phrases either to a short introductory clause separated by a comma or to the end of the sentence.
- **Concrete agents and active verbs:** Replace buried nominalizations ("made a determination of", "performed an analysis of", "exhibited an increase in") with direct action verbs ("determined", "analyzed", "increased"). Pair every abstract claim with a concrete actor, mechanism, example, or numerical anchor within one sentence.

## 3. Lexical Consistency Paired with Anti-Monotony Cadence

- **Freeze technical nouns:** Use the exact same term for the exact same variable, construct, group, or mechanism throughout the manuscript. Never introduce decorative synonyms for technical concepts, because readers assume a new word means a new entity.
- **Parallel structure for parallel ideas:** Express comparable findings, hypotheses, or policy options with matching grammatical form so differences stand out immediately.
- **Vary syntax and sentence length:** Break robotic cadence by mixing short assertions (8-14 words), medium analytical steps (15-24 words), and structured complex sentences (25-35 words), splitting sentences over 42 words. Outside Methods and Results, aim for a sentence-length standard deviation of at least 4 words.
- **Ban opener repetition:** Outside Methods and Results, never begin three or more consecutive sentences with the same opening word or two-word stem (for example, "We found... We observed... We demonstrated...").
- **Eliminate throat-clearing and promotional filler:** Delete empty sentence openers ("It is important to note that", "It should be noted that", "In today's rapidly evolving", "Interestingly,") and ungrounded promotional adjectives ("seamless", "robust", "groundbreaking", "delve", "tapestry", "underscore").

## 4. Punctuation Interconnections (Zero Em Dashes or En Dashes)

Never use em dashes (U+2014), en dashes (U+2013), or prose double-hyphens to join clauses. Choose the exact punctuation mark that encodes the logical relationship between ideas:

| Logical Relationship | Use Instead of Em/En Dash | Example |
| :--- | :--- | :--- |
| Parenthetical aside or inline gloss | Commas or parentheses | `kinesin-5, a tetrameric motor protein, drives sliding` |
| Explanation, definition, or amplification | Colon (`:`) | `The assay solves one bottleneck: it measures two opposing motors simultaneously.` |
| Tightly linked independent clauses | Semicolon (`;`) or period + bridge | `Sample sizes doubled across sites; effect precision rose accordingly.` |
| Compound modifier, range, or negative | Standard hyphen (`-`) | `double-blind trial`, `pages 14-18`, `-0.40 C` |
| Contrast or shift in direction | Comma + conjunction or new sentence | `The correlation held in biology, whereas it reversed in chemistry.` |

## 5. Voice Preservation and Interdisciplinary Clarity

- **Sample before rewriting:** On revision tasks, read 2-3 paragraphs of the user's draft to note tense, sentence rhythm, and disciplinary register. Repair structural gaps, buried verbs, and flat transitions while preserving the author's phrasing where it already works.
- **Define specialist terms once, concisely, never didactically:** Gloss essential domain terms inline in 3-7 words on first appearance (using commas or parentheses) so a reader outside the subspecialty never stalls.
- **Minimize abbreviations:** Keep only widely recognized or high-frequency abbreviations; expand every non-standard acronym on first use and avoid inventing ad-hoc abbreviations used fewer than four times.

## 6. Targeted Local Rewriting Playbook (`tune` Mode and Local Repair)

Grounded in Kobak et al. (2025, `arXiv:2406.07016v5`), Plaven-Sigray et al. (2017, *eLife*, `PMC5584989`), and Crossley et al. (2023, *Behavior Research Methods*, `PMC10027808`). Apply surgical local edits to flagged paragraphs rather than regenerating clean prose.

See `references/qc-rubric.md` for the canonical **Locked Spans**, exact diction/allowlist inventories, and **Monotonic Rollback Guard** checklist before modifying any flagged paragraph. Mutate only unlocked style spans: flat style verbs/adjectives, throat-clearing openers, buried light-verb nominalizations, overloaded modifier stacks, and broken sentence or paragraph bridges.

### High-Precision Local Rewrite Moves

| Local Weakness | Targeted Local Fix | Before -> After Example |
| :--- | :--- | :--- |
| Flat style verb or adjective (`delves`, `underscores`, `showcasing`, `pivotal`, `intricate`, `meticulously`, `realm`, `tapestry`) | Swap for concrete mechanism verb or domain-specific noun | "This pattern underscores a pivotal mechanism" -> "This pattern shows that sodium influx sets the firing threshold" |
| Sentence-initial throat-clearing (`It is important to note that`, `Interestingly,`) | Delete the empty lead-in and open directly with the actor | "It is important to note that drift doubled in winter" -> "Sensor drift doubled in winter" |
| Buried light-verb nominalization | Pull the hidden action into the main verb | "We conducted an analysis of drift and exhibited an increase in error" -> "We analyzed drift and measured higher error" |
| Stacked modifiers (4+ nouns/adjectives) | Unpack into a short relative clause or verb phrase | "Coastal municipal waste sorting compliance rate variance" -> "Variance in how reliably coastal residents sort municipal waste" |
| Overlong tangled sentence (>42 words) | Split at the logical hinge into setup + stress-position takeaway | Split one 50-word chain into a 26-word condition sentence and a 16-word result sentence |
| Broken sentence or paragraph bridge | Carry the closing concept of Sentence A into the opening slot of Sentence B | End Para 1 with "interconnection queues"; open Para 2 with "That queue mismatch stems from..." |
