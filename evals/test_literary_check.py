import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import literary_check as lc  # noqa: E402


class TestPunctuationValidator(unittest.TestCase):
    def test_flags_em_en_and_prose_double_hyphen_but_ignores_markdown_syntax(self):
        sample = (
            "---\n"
            "title: Clean Frontmatter\n"
            "---\n\n"
            "| Col A | Col B |\n"
            "| :--- | --- |\n"
            "| 1 | 2 |\n\n"
            "---\n\n"
            "```python\n"
            "# code comment -- allowed inside fence\n"
            "x = 1 - 2\n"
            "```\n\n"
            "Line with em dash \u2014 should fail.\n"
            "Line with en dash 2010\u20132020 should fail.\n"
            "Line with prose double hyphen -- should fail.\n"
            "Clean line with comma, colon: and compound cross-field range 10-20.\n"
        )
        issues = lc.check_punctuation(sample)
        codes = [i["code"] for i in issues]
        self.assertEqual(codes.count("EM_DASH"), 1)
        self.assertEqual(codes.count("EN_DASH"), 1)
        self.assertEqual(codes.count("PROSE_DOUBLE_HYPHEN"), 1)
        self.assertEqual(len(issues), 3)

    def test_punctuation_handles_nested_fences_unclosed_fence_html_comments_table_cells_and_frontmatter(self):
        nested_and_comments = (
            "---\n"
            "title: Bad \u2014 Frontmatter\n"
            "---\n\n"
            "<!-- html comment should not trigger double hyphen -->\n\n"
            "````markdown\n"
            "```python\n"
            "# inner -- comment\n"
            "```\n"
            "still inside 4-backtick fence -- allowed\n"
            "````\n\n"
            "| Metric | Note |\n"
            "| :--- | --- |\n"
            "| Gain | Bad \u2014 Cell |\n"
        )
        issues = lc.check_punctuation(nested_and_comments)
        codes = [i["code"] for i in issues]
        self.assertEqual(codes, ["EM_DASH", "EM_DASH"], issues)

        unclosed = "```python\nx = 1\nReal prose with \u2014 dash after accidental unclosed fence.\n"
        unclosed_codes = [i["code"] for i in lc.check_punctuation(unclosed)]
        self.assertIn("EM_DASH", unclosed_codes)


class TestVenueLimits(unittest.TestCase):
    def test_nature_limits_catch_violations_and_accept_valid_draft(self):
        bad_title = "# " + ("A" * 80) + "\n\n"
        bad_summary = "## Summary\n\n" + ("word " * 310) + "\n\n"
        bad_subhead = "## " + ("This subheading exceeds forty characters by far") + "\n\nBody text.\n\n"
        bad_refs = "## References\n\n" + "\n".join(f"{i}. Ref {i}." for i in range(1, 55)) + "\n"
        issues = lc.check_venue_limits(bad_title + bad_summary + bad_subhead + bad_refs, "nature")
        codes = {i["code"] for i in issues}
        self.assertIn("NATURE_TITLE_TOO_LONG", codes)
        self.assertIn("NATURE_SUMMARY_TOO_LONG", codes)
        self.assertIn("NATURE_SUBHEADING_TOO_LONG", codes)
        self.assertIn("NATURE_REFS_TOO_MANY", codes)

        good = (
            "# Microtubule motor orientation controls mitotic spindle polarity\n\n"
            "## Summary\n\n"
            + ("Cell division relies on coordinated motor forces across spindles. " * 22)
            + "\n\n"
            "## Motor sliding dynamics\n\n"
            "Controlled assays quantify directional sliding across antiparallel overlaps.\n\n"
            "## References\n\n"
            "1. Kapitein, L. C. et al. Nature 435, 114-118 (2005).\n"
        )
        good_errors = [i for i in lc.check_venue_limits(good, "nature") if i["severity"] == "error"]
        self.assertEqual(good_errors, [])

    def test_nhb_limits_catch_referenced_long_abstract_and_discussion_subheadings(self):
        bad = (
            "# Social norms shape civic recycling across coastal cities\n\n"
            "## Abstract\n\n"
            + ("Civic programs rely on peer feedback [1] across neighborhoods. " * 22)
            + "\n\n"
            "## Results\n\n### Primary effect\n\nParticipation rose by 12 percent.\n\n"
            "## Discussion\n\n### Policy implications\n\nThis subheading violates NHB rules.\n"
        )
        codes = {i["code"] for i in lc.check_venue_limits(bad, "nhb")}
        self.assertIn("NHB_ABSTRACT_TOO_LONG", codes)
        self.assertIn("NHB_ABSTRACT_REFERENCED", codes)
        self.assertIn("NHB_DISCUSSION_SUBHEADING", codes)

        good = (
            "# Social norms shape civic recycling across coastal cities\n\n"
            "## Abstract\n\n"
            "Municipal recycling stalls when households doubt neighbor participation. "
            "Across twelve coastal cities, peer feedback raised sorting accuracy by nine percentage points.\n\n"
            "## Results\n\n### Household sorting accuracy\n\nEffects persisted over six months.\n\n"
            "## Discussion\n\nThese findings clarify how visible norms sustain civic cooperation without subsidies.\n"
        )
        good_errors = [i for i in lc.check_venue_limits(good, "nhb") if i["severity"] == "error"]
        self.assertEqual(good_errors, [])

        # NHB: headed Introduction and two-author parenthetical abstract citation must fail
        headed_intro = (
            "# Civic norms\n\n"
            "## Abstract\n\nShort summary (Smith and Jones, 2020).\n\n"
            "## Introduction\n\nNHB forbids an Introduction heading.\n"
        )
        nhb_codes = {i["code"] for i in lc.check_venue_limits(headed_intro, "nhb")}
        self.assertIn("NHB_INTRODUCTION_HEADED", nhb_codes)
        self.assertIn("NHB_ABSTRACT_REFERENCED", nhb_codes)

    def test_nature_extended_summary_warning_comment_opinion_and_latex_sections(self):
        ext_nature = "# Short valid title\n\n## Summary\n\n" + ("word " * 220) + "\n"
        warn_codes = {i["code"] for i in lc.check_venue_limits(ext_nature, "nature") if i["severity"] == "warning"}
        self.assertIn("NATURE_SUMMARY_EXTENDED", warn_codes)

        bad_comment = (
            "# Policy note\n\n## Standfirst\n\n" + ("A" * 370) + "\n\n"
            "## Main Text\n\n" + ("word " * 1850) + "\n\n"
            "## References\n\n" + "\n".join(f"{i}. Ref {i}." for i in range(1, 13)) + "\n"
        )
        comment_codes = {i["code"] for i in lc.check_venue_limits(bad_comment, "comment")}
        self.assertIn("COMMENT_TOO_LONG", comment_codes)
        self.assertIn("COMMENT_STANDFIRST_TOO_LONG", comment_codes)
        self.assertIn("COMMENT_REFS_TOO_MANY", comment_codes)

        long_opinion = "# Opinion\n\n" + ("word " * 2250) + "\n"
        self.assertIn("OPINION_TOO_LONG", {i["code"] for i in lc.check_venue_limits(long_opinion, "opinion")})

        # Basic LaTeX sections and abstract parsing
        tex = (
            "\\title{Enzyme proton relay dynamics}\n"
            "\\begin{abstract}\nShort abstract here.\n\\end{abstract}\n"
            "\\section{Significance}\nExplains broad relevance cleanly.\n"
            "\\section{Results}\nObserved steady turnover.\n"
        )
        tex_errors = [i for i in lc.check_venue_limits(tex, "pnas") if i["severity"] == "error"]
        self.assertEqual(tex_errors, [])

    def test_pnas_limits_catch_priority_claims_and_significance_statement(self):
        bad = (
            "# " + ("X" * 140) + "\n\n"
            "## Abstract\n\n" + ("signal " * 260) + "\n\n"
            "## Results\n\n"
            "We report for the first time a novel, unprecedented catalytic pathway.\n"
        )
        codes = {i["code"] for i in lc.check_venue_limits(bad, "pnas")}
        self.assertIn("PNAS_TITLE_TOO_LONG", codes)
        self.assertIn("PNAS_ABSTRACT_TOO_LONG", codes)
        self.assertIn("PNAS_SIGNIFICANCE_MISSING", codes)
        self.assertIn("PNAS_NOVELTY_CLAIM", codes)

        good = (
            "# Enzyme conformation couples proton transfer to carbon fixation\n\n"
            "## Significance\n\n"
            "Understanding how natural enzymes capture carbon guides cleaner industrial catalysts. "
            "Here, structural measurements map the exact proton relay that sets reaction speed.\n\n"
            "## Abstract\n\n"
            "Carbon fixation depends on rapid proton transfer across catalytic pockets. "
            "Time-resolved spectroscopy tracks residue motion across four reaction intermediates.\n\n"
            "## Results\n\n"
            "Mutating histidine-42 reduced turnover rate by fourfold under physiological pH.\n"
        )
        good_errors = [i for i in lc.check_venue_limits(good, "pnas") if i["severity"] == "error"]
        self.assertEqual(good_errors, [])

        # PNAS: novelty inside Abstract/Significance and 'unique discovery' caught; literary noun 'a novel' ignored
        in_abstract = (
            "# Clean title\n\n## Significance\n\nThis unique discovery helps broadly.\n\n"
            "## Abstract\n\nA novel pathway shifts rates.\n\n"
            "## Results\n\nParticipants read a novel in school.\n"
        )
        pnas_hits = [i for i in lc.check_venue_limits(in_abstract, "pnas") if i["code"] == "PNAS_NOVELTY_CLAIM"]
        self.assertEqual(len(pnas_hits), 1)
        self.assertIn("unique discovery", pnas_hits[0]["message"])
        self.assertIn("novel", pnas_hits[0]["message"])

        a_novel_enzyme = (
            "# Clean title\n\n## Significance\n\nThis helps broadly.\n\n"
            "## Abstract\n\nWe found a novel enzyme in coastal plankton.\n"
        )
        self.assertIn("PNAS_NOVELTY_CLAIM", {i["code"] for i in lc.check_venue_limits(a_novel_enzyme, "pnas")})

        noun_only = (
            "# Reading comprehension in schools\n\n## Significance\n\n"
            "Classroom reading shapes adolescent vocabulary growth across public schools.\n\n"
            "## Abstract\n\nStudents read a novel in class during autumn and finished a novel.\n\n"
            "## Results\n\nParticipants read a novel in school and wrote summaries.\n"
        )
        noun_errors = [i for i in lc.check_venue_limits(noun_only, "pnas") if i["severity"] == "error"]
        self.assertEqual(noun_errors, [])

    def test_jars_quant_qual_mixed_and_prisma_checks(self):
        bad_quant = (
            "# Cash transfers and school attendance\n\n"
            "## Results\n\n"
            "Attendance improved significantly (p = 0.004) in treated districts.\n"
        )
        quant_codes = {i["code"] for i in lc.check_venue_limits(bad_quant, "jars-quant")}
        self.assertIn("JARS_QUANT_MISSING_EFFECT_SIZE", quant_codes)

        # JARS-Quant: bare [DATA NEEDED] placeholder satisfies non-fabrication without triggering missing effect-size error
        honest_quant = (
            "# Cash transfers and school attendance\n\n"
            "## Results\n\n"
            "Attendance improved (p = 0.004) [DATA NEEDED].\n"
        )
        self.assertEqual(lc.check_venue_limits(honest_quant, "jars-quant"), [])

        # Unrelated CI mention in Introduction must not mask bare p-value in Results
        masked_quant = (
            "# Cash transfers and school attendance\n\n"
            "## Introduction\n\nWe reviewed CI protocols earlier.\n\n"
            "## Results\n\nAttendance improved (p = 0.004).\n"
        )
        self.assertIn("JARS_QUANT_MISSING_EFFECT_SIZE", {i["code"] for i in lc.check_venue_limits(masked_quant, "jars-quant")})

        bad_qual = (
            "# Clinic nurses navigating triage shortages\n\n"
            "## Method\n\nWe interviewed twelve nurses.\n\n"
            "## Findings\n\nThe interviews proved our hypothesis and are statistically generalizable.\n"
        )
        qual_codes = {i["code"] for i in lc.check_venue_limits(bad_qual, "jars-qual")}
        self.assertIn("JARS_QUAL_QUANT_JARGON", qual_codes)
        self.assertIn("JARS_QUAL_MISSING_REFLEXIVITY", qual_codes)
        self.assertIn("JARS_QUAL_MISSING_TRANSFERABILITY", qual_codes)

        bad_mixed = (
            "# Urban transit access\n\n"
            "## Method\n\nWe combined words versus numbers from riders.\n"
        )
        mixed_codes = {i["code"] for i in lc.check_venue_limits(bad_mixed, "jars-mixed")}
        self.assertIn("JARS_MIXED_WORDS_VS_NUMBERS", mixed_codes)
        self.assertIn("JARS_MIXED_DESIGN_UNSPECIFIED", mixed_codes)

        bad_prisma = "# Remote learning outcomes\n\n## Methods\n\nWe read several papers.\n"
        prisma_codes = {i["code"] for i in lc.check_venue_limits(bad_prisma, "prisma")}
        self.assertIn("PRISMA_TITLE_MISSING_LABEL", prisma_codes)
        self.assertIn("PRISMA_MISSING_CORE_ELEMENT", prisma_codes)

    def test_nhb_and_nature_unheaded_intro_separation_and_multi_para_abstract_guards(self):
        # Compliant NHB draft: 110w Abstract + blank line + 300w cited unheaded Introduction + Results
        abstract_para = " ".join(["Civic feedback shapes neighborhood sorting."] * 22)
        intro_para = " ".join(["Prior studies examined outreach campaigns [1] across coastal towns."] * 33)
        nhb_good = (
            "# Peer visibility sustains civic recycling\n\n"
            f"## Abstract\n\n{abstract_para}\n\n{intro_para}\n\n"
            "## Results\n\n### Primary outcome\n\nClean sorting rose by nine percentage points.\n\n"
            "## Discussion\n\nVisible norms sustained compliance without ongoing fines.\n"
        )
        rep = lc.audit_manuscript(nhb_good, venue="nhb")
        self.assertTrue(rep["passed"], rep)
        self.assertTrue(rep["metrics"]["unheaded_intro_inferred"])
        self.assertLessEqual(rep["metrics"]["summary_words"], 150)
        self.assertGreater(rep["metrics"]["main_text_words"], 250)
        parsed_proj = lc._apply_unheaded_intro_projection(lc._parse_document(nhb_good), ["nhb"])
        intro_paras = [p for p in parsed_proj["paragraphs"] if p["section"] == "introduction"]
        self.assertEqual(len(intro_paras), 1)

        # Explicit *** separator splits without inferred flag and without triggering NHB_INTRODUCTION_HEADED
        nhb_hr = (
            "# Peer visibility sustains civic recycling\n\n"
            f"## Abstract\n\n{abstract_para}\n\n***\n\n{intro_para}\n\n"
            "## Results\n\nClean sorting rose.\n\n"
            "## Discussion\n\nSustained compliance.\n"
        )
        rep_hr = lc.audit_manuscript(nhb_hr, venue="nhb")
        self.assertTrue(rep_hr["passed"], rep_hr)
        self.assertFalse(rep_hr["metrics"]["unheaded_intro_inferred"])

        # Structured-abstract para 2 (**Methods:**) or no downstream body heading must NOT split
        structured_abs = (
            "# Study title\n\n## Abstract\n\n"
            + ("Background sentence covering municipal recycling trials. " * 15)
            + "\n\n**Methods:** "
            + ("We sampled forty districts across three regions. " * 18)
            + "\n\n## Results\n\nSorting rose.\n"
        )
        self.assertIn("NHB_ABSTRACT_TOO_LONG", {i["code"] for i in lc.check_venue_limits(structured_abs, "nhb")})

        refs_only_after = (
            "# Study title\n\n## Abstract\n\n"
            + ("Background sentence covering municipal recycling trials. " * 15)
            + "\n\n"
            + ("Second abstract paragraph without body headings afterward. " * 18)
            + "\n\n## References\n\n1. Smith 2020.\n"
        )
        self.assertIn("NHB_ABSTRACT_TOO_LONG", {i["code"] for i in lc.check_venue_limits(refs_only_after, "nhb")})

        # LaTeX \begin{abstract} with 2 paragraphs totaling >150w must NOT split
        latex_two_para = (
            "\\title{Study title}\n\\begin{document}\n\\begin{abstract}\n"
            + ("Background sentence covering municipal recycling trials. " * 15)
            + "\n\n"
            + ("Second paragraph inside explicit LaTeX abstract block. " * 18)
            + "\n\\end{abstract}\n\\section{Results}\nSorting rose.\n\\end{document}\n"
        )
        self.assertIn("NHB_ABSTRACT_TOO_LONG", {i["code"] for i in lc.check_venue_limits(latex_two_para, "nhb")})

    def test_parent_h2_inheritance_h5_h6_numbered_headings_excluded_main_and_latex(self):
        doc = (
            "# Study\n\n"
            "## 2. Methods\n\n"
            "### Sample collection\n\n"
            "We measured voltage across trials. We measured current across trials. We measured temperature across trials.\n\n"
            "##### Deep detail\n\n"
            "We recorded conductivity across trials. We recorded salinity across trials. We recorded pressure across trials.\n\n"
            "## Data Availability\n\n"
            + ("Dataset word " * 40)
            + "\n\n## Figure Legends\n\n"
            + ("Legend word " * 40)
            + "\n\n## References\n\n### Primary sources\n\n"
            "1. This reference delves into pivotal intricacies.\n"
        )
        parsed = lc._parse_document(doc)
        self.assertEqual(lc.check_cadence(doc), [])
        self.assertEqual(lc.check_diction(doc), [])
        self.assertLess(lc._word_count(parsed["sections"]["main_text"]), 20)

        # Markdown literal % must NOT be truncated as LaTeX comment
        md_pct = "# Study\n\n## Results\n\nGain was 20% with 95% CI [0.12, 0.48] (p = 0.004).\n"
        self.assertEqual(lc.check_venue_limits(md_pct, "jars-quant"), [])

        # LaTeX preamble \title before \begin{document}, % comments (preserving \%), [short] sections, \bibitem, \end{document}
        tex_doc = (
            "\\documentclass{article}\n"
            "\\usepackage{amsmath}\n"
            "\\title{Catalytic proton relay dynamics}\n"
            "\\begin{document}\n"
            "\\begin{abstract}\n"
            "We observed 20\\% efficiency gain. % hidden novel priority comment\n"
            "\\end{abstract}\n"
            "\\section[Sig]{Significance}\n"
            "Explains catalytic relevance clearly for general scientists.\n"
            "\\section[Res]{Results}\n"
            "Steady turnover held across conditions.\n"
            "\\begin{thebibliography}{9}\n"
            "\\bibitem{k1} Author A 2020.\n"
            "\\bibitem{k2} Author B 2021.\n"
            "\\end{thebibliography}\n"
            "\\end{document}\n"
            "Trailing text after end document with novel claim.\n"
        )
        tex_parsed = lc._parse_document(tex_doc)
        self.assertEqual(tex_parsed["sections"]["title"], "Catalytic proton relay dynamics")
        self.assertEqual(tex_parsed["sections"]["reference_count"], 2)
        self.assertEqual(lc.check_venue_limits(tex_doc, "pnas"), [])
        res_para = next(p for p in tex_parsed["paragraphs"] if p["section"] == "results")
        self.assertEqual(res_para["start_line"], 11)

    def test_punctuation_frontmatter_latex_urls_code_and_paired_html_comments(self):
        sample = (
            "---\n"
            "title: Bad -- Frontmatter\n"
            "---\n\n"
            "<!-- multi-line comment\n"
            "with \u2014 and -- inside\n"
            "that ends cleanly -->\n"
            "Clean line with ``--`` and `\\textemdash` and https://example.org/a--b path.\n"
            "Bad URL touch https://example.org\u2014see here.\n"
            "Bad inline LaTeX --- triple hyphen.\n"
            "Bad macro \\textemdash and \\textendash here.\n"
        )
        issues = lc.check_punctuation(sample)
        codes = [i["code"] for i in issues]
        self.assertEqual(codes.count("PROSE_DOUBLE_HYPHEN"), 1, issues)
        self.assertEqual(codes.count("EM_DASH"), 3, issues)
        self.assertEqual(codes.count("EN_DASH"), 1, issues)
        # Line numbers preserved after multi-line HTML comment
        url_issue = next(i for i in issues if i["line"] == 9)
        self.assertEqual(url_issue["code"], "EM_DASH")

        # Unclosed HTML comment and backtick inside fence info string must NOT silence trailing errors
        unclosed_comment = "<!-- unclosed comment\nLine with -- prose double hyphen.\n"
        self.assertIn("PROSE_DOUBLE_HYPHEN", [i["code"] for i in lc.check_punctuation(unclosed_comment)])

        bad_fence = "```inline `backtick` info\nLine with \u2014 dash.\n```\n"
        self.assertIn("EM_DASH", [i["code"] for i in lc.check_punctuation(bad_fence)])

    def test_multi_value_venue_composition_and_all_ten_profiles(self):
        dual_doc = (
            "# Recycling norms\n\n## Abstract\n\nShort abstract.\n\n"
            "## Results\n\nSorting rose (p = 0.004).\n\n"
            "## Discussion\n\n### Bad subheading\n\nText.\n"
        )
        dual_rep = lc.audit_manuscript(dual_doc, venue="nhb,jars-quant")
        self.assertEqual(dual_rep["venue"], "nhb,jars-quant")
        dual_codes = {e["code"] for e in dual_rep["errors"]}
        self.assertIn("NHB_DISCUSSION_SUBHEADING", dual_codes)
        self.assertIn("JARS_QUANT_MISSING_EFFECT_SIZE", dual_codes)

        self.assertEqual(lc._normalize_venues("general,pnas"), ["pnas"])
        with self.assertRaises(ValueError):
            lc._normalize_venues("unknown_venue")
        with self.assertRaises(ValueError):
            lc._normalize_venues("jars-quant,jars-qual")

        # PNAS: title novelty, first ever, clause-final novel.; ignore first time point and 'read a novel.'
        pnas_title_bad = (
            "# First ever study of novel catalysts\n\n## Significance\n\nBroad importance.\n\n"
            "## Abstract\n\nShort abstract.\n\n## Results\n\nThis catalytic path is novel.\n"
        )
        self.assertIn("PNAS_NOVELTY_CLAIM", {i["code"] for i in lc.check_venue_limits(pnas_title_bad, "pnas")})

        pnas_benign = (
            "# Classroom reading study\n\n## Significance\n\nBroad importance.\n\n"
            "## Abstract\n\nShort abstract.\n\n"
            "## Results\n\nAt the first time point, students read a novel.\n"
        )
        self.assertEqual(lc.check_venue_limits(pnas_benign, "pnas"), [])

        # JARS-Quant: italic *p* <= 0.05 across multiple paragraphs, OR=/HR=/R^2/SMD accepted
        jq_multi = (
            "# Study\n\n## Results\n\n"
            "Group A differed (*p* <= 0.05).\n\n"
            "Group B also differed (p \u2264 0.01).\n\n"
            "Group C differed (p = 0.002, OR = 1.45, R^2 = 0.18).\n"
        )
        jq_errs = [i for i in lc.check_venue_limits(jq_multi, "jars-quant") if i["code"] == "JARS_QUANT_MISSING_EFFECT_SIZE"]
        self.assertEqual(len(jq_errs), 2)

        # Positive passing fixtures for prisma (with hyphenated risk-of-bias), jars-mixed, and opinion
        good_prisma = (
            "# Remote learning outcomes: a systematic review\n\n"
            "## Methods\n\nEligibility criteria covered randomized trials. We searched PubMed and Scopus. "
            "Two reviewers scored risk-of-bias using RoB 2. Protocol registration ID is CRD420260001.\n\n"
            "## Results\n\nSynthesized findings showed modest gains.\n"
        )
        self.assertEqual(lc.check_venue_limits(good_prisma, "prisma"), [])

        good_mixed = (
            "# Urban transit access\n\n## Methods\n\n"
            "We used a convergent design combining open-ended information and closed-ended information.\n"
        )
        self.assertEqual(lc.check_venue_limits(good_mixed, "jars-mixed"), [])

        good_opinion = "# Grid reform now\n\n## Main Text\n\nCities should streamline microgrid queues.\n"
        self.assertEqual(lc.check_venue_limits(good_opinion, "opinion"), [])

        opinion_with_abs = "# Grid reform now\n\n## Abstract\n\nShould not exist.\n\n## Main Text\n\nBody.\n"
        self.assertIn("OPINION_HAS_ABSTRACT", {i["code"] for i in lc.check_venue_limits(opinion_with_abs, "opinion")})

        # Multi-section missing abstract warning vs single-paragraph snippet
        multi_sec_no_abs = "# Short title\n\n## Results\n\nBody.\n\n## Discussion\n\nEnd.\n"
        self.assertIn("NATURE_SUMMARY_MISSING", {i["code"] for i in lc.check_venue_limits(multi_sec_no_abs, "nature")})
        self.assertIn("NHB_ABSTRACT_MISSING", {i["code"] for i in lc.check_venue_limits(multi_sec_no_abs, "nhb")})
        self.assertIn("PNAS_ABSTRACT_MISSING", {i["code"] for i in lc.check_venue_limits(multi_sec_no_abs, "pnas")})

        single_snippet = "Short paragraph without headings."
        self.assertNotIn("NATURE_SUMMARY_MISSING", {i["code"] for i in lc.check_venue_limits(single_snippet, "nature")})

        # CLI repeatable --venue flag
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "dual.md"
            p.write_text(dual_doc, encoding="utf-8")
            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "literary_check.py"),
                    "audit",
                    str(p),
                    "--venue",
                    "nhb",
                    "--venue",
                    "jars-quant",
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["venue"], "nhb,jars-quant")


class TestCadenceAndCitations(unittest.TestCase):
    def test_cadence_flags_monotonous_lengths_and_repeated_openers(self):
        flat = (
            "We found that sensor drift increased across every single trial run. "
            "We found that battery decay accelerated under every winter weather test. "
            "We found that thermal shielding lowered drift across every outdoor node. "
            "We found that firmware resets restored balance after every power drop. "
            "We found that recalibration tables held steady during every lab check. "
            "We found that field crews preferred simple alerts over dense charts.\n"
        )
        codes = {i["code"] for i in lc.check_cadence(flat)}
        self.assertIn("CADENCE_MONOTONOUS_LENGTH", codes)
        self.assertIn("CADENCE_REPEATED_OPENER", codes)

        varied = (
            "Sensor drift spiked during winter deployments. "
            "Because lithium cells lose voltage below freezing, unshielded outdoor nodes accumulated calibration errors within forty-eight hours of installation. "
            "Thermal insulation cut that error rate in half. "
            "After firmware updates added automatic zero-point resets after each voltage dip, field teams ran fourteen consecutive weeks without manual intervention, confirming that hardware shielding and software recovery reinforce each other. "
            "Costs stayed low. "
            "Municipal operators then adopted the combined retrofit across three coastal monitoring networks.\n"
        )
        self.assertEqual(lc.check_cadence(varied), [])

    def test_citations_three_state_verdicts_do_not_falsely_accuse_paywalled_dois(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = pathlib.Path(tmp) / "refs.bib"
            bib.write_text("@article{mensh2017, title={Ten simple rules}}\n", encoding="utf-8")
            text = (
                "Structure matters [@mensh2017]. "
                "See also evidence [E1] and paywalled study (https://doi.org/10.1126/science.1234567). "
                "Unsupported claim [CITATION NEEDED] and missing key \\cite{ghost2026}.\n"
            )
            result = lc.check_citations(text, bib_path=bib, ledger_keys={"E1"})
            self.assertIn("mensh2017", result["VERIFIED"])
            self.assertIn("E1", result["VERIFIED"])
            self.assertTrue(any("10.1126/science.1234567" in x for x in result["UNVERIFIED_EXTERNAL"]))
            self.assertTrue(any("CITATION NEEDED" in x for x in result["FLAGGED_MISSING"]))
            self.assertTrue(any("ghost2026" in x for x in result["FLAGGED_MISSING"]))

            # When only VERIFIED + UNVERIFIED_EXTERNAL exist, audit must NOT fail on citations
            paywalled_only = (
                "# Clean title\n\n"
                "Structure matters [@mensh2017] alongside paywalled work (doi:10.1126/science.1234567).\n"
            )
            report = lc.audit_manuscript(paywalled_only, venue="general", bib_path=bib)
            self.assertTrue(report["passed"], report)

            # Review Focus #1: ledger_keys verifies [@key], dot/apostrophe keys preserved, case-insensitive placeholders, missing --bib raises
            ledger_doc = (
                "## Evidence Ledger\n"
                "- [E1] Finding | smith.2020 | VERIFIED\n\n"
                "## Results\n"
                "Confirmed [@smith.2020] and [@o'brien2021] plus [citation needed] and [Data Needed].\n"
            )
            c_res = lc.check_citations(ledger_doc, bib_path=None, ledger_keys={"smith.2020", "o'brien2021"})
            self.assertIn("smith.2020", c_res["VERIFIED"])
            self.assertIn("o'brien2021", c_res["VERIFIED"])
            self.assertEqual(len(c_res["FLAGGED_MISSING"]), 2)

            with self.assertRaises(FileNotFoundError):
                lc.check_citations("Text [@mensh2017].", bib_path=pathlib.Path(tmp) / "missing.bib")

    def test_unicode_and_decimal_word_count(self):
        self.assertEqual(lc._word_count("0.40 C to 0.04 C, 4,800 households"), 7)
        self.assertEqual(lc._word_count("caf\u00e9 na\u00efve \u03b2-blocker"), 3)


class TestSidecarAndFolderTriage(unittest.TestCase):
    def test_sidecar_idempotent_collision_safe_binary_fallback_and_immutability(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            orig = d / "paper.md"
            orig_bytes = b"# Original Manuscript\n\nDo not overwrite.\n"
            orig.write_bytes(orig_bytes)

            p1, notice1 = lc.next_sidecar_path(orig)
            self.assertEqual(p1.name, "paper.folio-01.md")
            self.assertIsNone(notice1)

            res = lc.write_sidecar_atomic(orig, "# Revised Manuscript\n")
            self.assertEqual(pathlib.Path(res["sidecar_path"]).name, "paper.folio-01.md")
            self.assertEqual(orig.read_bytes(), orig_bytes)

            # Re-run on folio-02 when folio-03 already exists -> must jump to folio-04 without nesting
            f2 = d / "paper.folio-02.tex"
            f3 = d / "paper.folio-03.tex"
            f2.write_text("v2", encoding="utf-8")
            f3.write_text("v3", encoding="utf-8")
            p_next, _ = lc.next_sidecar_path(f2)
            self.assertEqual(p_next.name, "paper.folio-04.tex")

            # Binary .docx and .pdf -> .md with format-loss notice
            docx = d / "report.docx"
            docx.write_bytes(b"PK\x03\x04fake")
            p_doc, notice_doc = lc.next_sidecar_path(docx)
            self.assertEqual(p_doc.name, "report.folio-01.md")
            self.assertIsNotNone(notice_doc)

            # PDF and uppercase .FOLIO-02 sidecar must stay non-nested
            pdf = d / "scan.pdf"
            pdf.write_bytes(b"%PDF-1.4")
            p_pdf, notice_pdf = lc.next_sidecar_path(pdf)
            self.assertEqual(p_pdf.name, "scan.folio-01.md")
            self.assertIsNotNone(notice_pdf)

            upper = d / "paper.FOLIO-02.tex"
            upper.write_text("v2", encoding="utf-8")
            p_upper, _ = lc.next_sidecar_path(upper)
            self.assertEqual(p_upper.name, "paper.folio-04.tex")

    def test_triage_folder_skips_git_sidecars_and_caps(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            (d / ".git").mkdir()
            (d / ".git" / "config.txt").write_text("ignored", encoding="utf-8")
            (d / "draft.md").write_text("keep", encoding="utf-8")
            (d / "draft.folio-01.md").write_text("skip sidecar", encoding="utf-8")
            (d / "DRAFT.FOLIO-02.MD").write_text("skip uppercase sidecar", encoding="utf-8")
            (d / ".hidden.md").write_text("skip dotfile", encoding="utf-8")
            (d / "notes.tex").write_text("keep", encoding="utf-8")
            (d / "archive.zip").write_bytes(b"PK")

            with self.assertRaises(ValueError):
                lc.triage_folder(d, max_files=0)

            info = lc.triage_folder(d, max_files=1)
            self.assertEqual(len(info["candidates"]), 1)
            self.assertTrue(info["truncated"])
            self.assertEqual(info["total_found"], 2)

            full = lc.triage_folder(d, max_files=20)
            names = {pathlib.Path(p).name for p in full["candidates"]}
            self.assertEqual(names, {"draft.md", "notes.tex"})

    def test_cli_audit_and_save_sidecar(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            src = d / "sample.md"
            draft = d / "revised_tmp.md"
            src.write_text("# Old\n\nText with \u2014 dash.\n", encoding="utf-8")
            draft.write_text("# Clean title\n\nShort line. Longer analytical line with clear commas, colons: and links.\n", encoding="utf-8")

            bad_run = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "literary_check.py"), "audit", str(src), "--venue", "general", "--json"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(bad_run.returncode, 0)
            payload = json.loads(bad_run.stdout)
            self.assertFalse(payload["passed"])

            save_run = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "literary_check.py"), "save-sidecar", str(src), "--input", str(draft)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(save_run.returncode, 0, save_run.stderr)
            self.assertTrue((d / "sample.folio-01.md").is_file())
            self.assertIn("\u2014", src.read_text(encoding="utf-8"))

    def test_exclusive_sidecar_symlink_and_dash_source_guards(self):
        with self.assertRaises(ValueError):
            lc.next_sidecar_path(pathlib.Path("-"))
        with self.assertRaises(ValueError):
            lc.write_sidecar_atomic(pathlib.Path("-"), "content")

        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            src = d / "paper.md"
            src.write_text("# Source\n", encoding="utf-8")
            existing = d / "paper.folio-01.md"
            existing.write_text("keep-v1", encoding="utf-8")
            res = lc.write_sidecar_atomic(src, "v2")
            self.assertEqual(pathlib.Path(res["sidecar_path"]).name, "paper.folio-02.md")
            self.assertEqual(existing.read_text(encoding="utf-8"), "keep-v1")

            sym_src = d / "sym.md"
            sym_src.write_text("# Sym\n", encoding="utf-8")
            dangling = d / "sym.folio-01.md"
            try:
                dangling.symlink_to(d / "does_not_exist.md")
            except OSError:
                dangling = None
            if dangling is not None:
                sym_res = lc.write_sidecar_atomic(sym_src, "safe-v2")
                self.assertEqual(pathlib.Path(sym_res["sidecar_path"]).name, "sym.folio-02.md")
                self.assertTrue(dangling.is_symlink())

            # Deterministic lexists dangling-symlink test (runs even on Windows without symlink privileges)
            import os
            from unittest import mock

            sim_src = d / "sim.md"
            sim_src.write_text("# Sim\n", encoding="utf-8")
            sim_first = d / "sim.folio-01.md"
            real_lexists = os.path.lexists

            def fake_lexists(path):
                if pathlib.Path(path) == sim_first:
                    return True
                return real_lexists(path)

            with mock.patch("literary_check.os.path.lexists", side_effect=fake_lexists):
                nxt, _ = lc.next_sidecar_path(sim_src)
                self.assertEqual(nxt.name, "sim.folio-02.md")
                written = lc.write_sidecar_atomic(sim_src, "safe-sim-v2")
                self.assertEqual(pathlib.Path(written["sidecar_path"]).name, "sim.folio-02.md")
                self.assertFalse(sim_first.exists())

    def test_cli_stdin_binary_exit_code_2_and_unicode_stdout(self):
        import os

        cli = [sys.executable, str(ROOT / "scripts" / "literary_check.py")]
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            src = d / "manuscript.md"
            src.write_text("# Original\n", encoding="utf-8")
            draft = d / "clean.md"
            draft.write_text("# Clean\n\nCaf\u00e9 \u03b2-blocker delves into signal drift.\n", encoding="utf-8")

            # Stdin grade - and save-sidecar --input -
            g_stdin = subprocess.run(
                cli + ["grade", "-", "--json"],
                input="# Title\n\nClean sentence with clear links.\n",
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(g_stdin.returncode, 0, g_stdin.stderr)
            self.assertTrue(json.loads(g_stdin.stdout)["ready_to_ship"])

            s_stdin = subprocess.run(
                cli + ["save-sidecar", str(src), "--input", "-"],
                input="# Revised via stdin\n",
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(s_stdin.returncode, 0, s_stdin.stderr)
            self.assertEqual((d / "manuscript.folio-01.md").read_text(encoding="utf-8"), "# Revised via stdin\n")

            # Binary source to save-sidecar with clean text input still succeeds with format notice
            docx = d / "report.docx"
            docx.write_bytes(b"PK\x03\x04fake-docx")
            s_doc = subprocess.run(
                cli + ["save-sidecar", str(docx), "--input", str(draft)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(s_doc.returncode, 0, s_doc.stderr)
            self.assertTrue((d / "report.folio-01.md").is_file())
            self.assertIsNotNone(json.loads(s_doc.stdout)["format_notice"])

            # Uniform exit code 2 (zero Traceback) on binaries, NUL-byte fake.md, directory, dash source, diff-check stdin, missing bib
            pdf = d / "paper.pdf"
            pdf.write_bytes(b"%PDF-1.7\nbody")
            fake_md = d / "fake.md"
            fake_md.write_bytes(b"hello\x00world")
            failing_cmds = [
                cli + ["audit", str(docx)],
                cli + ["grade", str(pdf)],
                cli + ["grade", str(fake_md)],
                cli + ["audit", str(d)],
                cli + ["save-sidecar", "-", "--input", str(draft)],
                cli + ["diff-check", "-", str(draft)],
                cli + ["audit", str(draft), "--bib", str(d / "missing.bib")],
            ]
            for cmd in failing_cmds:
                proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(proc.returncode, 2, f"Expected exit 2 for {cmd}, got {proc.returncode}: {proc.stderr}")
                self.assertNotIn("Traceback", proc.stderr)

            # Unicode non-JSON stdout under cp1252 child env
            env = dict(os.environ)
            env["PYTHONIOENCODING"] = "cp1252"
            u_proc = subprocess.run(
                cli + ["grade", str(draft)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
            self.assertEqual(u_proc.returncode, 0, u_proc.stderr)
            self.assertIn("LLM_STYLE_CLICHE", u_proc.stdout)

            # CLI sidecar-path and triage emit valid JSON
            sp_proc = subprocess.run(cli + ["sidecar-path", str(src)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(sp_proc.returncode, 0, sp_proc.stderr)
            self.assertIn("manuscript.folio-02.md", json.loads(sp_proc.stdout)["sidecar_path"])

            tr_proc = subprocess.run(cli + ["triage", str(d)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(tr_proc.returncode, 0, tr_proc.stderr)
            tr_data = json.loads(tr_proc.stdout)
            self.assertEqual(tr_data["folder"], str(d))
            self.assertGreaterEqual(tr_data["total_binary_found"], 2)

    def test_triage_folder_top_level_binary_reporting_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            (d / "top.md").write_text("top", encoding="utf-8")
            nested = d / "subdir"
            nested.mkdir()
            (nested / "deep.md").write_text("ignored nested", encoding="utf-8")
            for name in ("a.docx", "b.pdf", "c.odt"):
                (d / name).write_bytes(b"bin")

            info = lc.triage_folder(d, max_files=2)
            self.assertEqual(info["folder"], str(d))
            self.assertEqual([pathlib.Path(p).name for p in info["candidates"]], ["top.md"])
            self.assertEqual(info["total_binary_found"], 3)
            self.assertEqual(len(info["binary_manuscripts"]), 2)

            with self.assertRaises(FileNotFoundError):
                lc.triage_folder(d / "missing_dir")
            with self.assertRaises(NotADirectoryError):
                lc.triage_folder(d / "top.md")


class TestGradingEngineAndFidelityGuard(unittest.TestCase):
    def test_paragraph_parser_isolates_sections_skips_quotes_and_handles_unicode(self):
        doc = (
            "# Study\n\n"
            "## Introduction\n\n"
            "Caf\u00e9 attendance rose during summer. \u00c9cole surveys tracked daily visits.\n\n"
            "> \"This blockquote delves into pivotal territory.\"\n\n"
            "## Methods\n\n"
            "We measured voltage across trials. We measured current across trials. We measured temperature across trials.\n"
        )
        paras = lc._extract_prose_paragraphs(doc)
        self.assertEqual(len(paras), 2)
        self.assertEqual(paras[0]["section"], "introduction")
        self.assertEqual(len(paras[0]["sentences"]), 2)
        self.assertEqual(paras[1]["section"], "methods")
        # Sentences ending with closing quotation marks must split cleanly
        quoted_split = lc._split_sentences('Nurse 9 said, "Keep moving." Two nurses disagreed.')
        self.assertEqual(len(quoted_split), 2)
        # Methods parallel opener runs must be exempted from false-positive cadence warnings
        self.assertEqual(lc.check_cadence(doc), [])

        # Results-only 6-sentence uniform draft must also be exempt from CADENCE_MONOTONOUS_LENGTH
        results_only = (
            "# Study\n\n## Results\n\n"
            "Trial one yielded stable counts across every tested basin. "
            "Trial two yielded stable counts across every tested basin. "
            "Trial three yielded stable counts across every tested basin. "
            "Trial four yielded stable counts across every tested basin. "
            "Trial five yielded stable counts across every tested basin. "
            "Trial six yielded stable counts across every tested basin.\n"
        )
        self.assertEqual(lc.check_cadence(results_only), [])

    def test_diction_catches_llm_cliches_clusters_nominalizations_and_protects_quotes_and_allowlist(self):
        flat = (
            "# Analysis\n\n"
            "## Introduction\n\n"
            "This study delves into an intricate realm that underscores pivotal dynamics.\n\n"
            "Additionally, this comprehensive framework yields crucial insights by notably enhancing outcomes.\n\n"
            "We conducted an analysis of sensor error and utilized legacy boards.\n"
        )
        issues = lc.check_diction(flat)
        codes = {i["code"] for i in issues}
        self.assertIn("LLM_STYLE_CLICHE", codes)
        self.assertIn("LLM_STYLE_CLUSTER", codes)
        self.assertIn("DICTION_NOMINALIZATION", codes)
        for item in issues:
            self.assertTrue(item.get("quote"), f"Missing verbatim quote anchor in {item}")
            self.assertEqual(item["severity"], "warning")

        # Quotes, domain allowlist, repeated 'across', and non-English prose must NOT trigger false alarms
        clean = (
            "# Robust regression across sites\n\n"
            "## Results\n\n"
            "Participant 4 remarked, \"This experience delves into pivotal stress and underscores everything.\"\n\n"
            "We estimated robust standard errors across twelve clinics, across three seasons, across age tiers, across shifts, and across regions using a within-subjects model of novel object recognition with statistically significant contrasts.\n"
        )
        self.assertEqual(lc.check_diction(clean), [])

        non_english = (
            "# \u7814\u7a76\u6982\u8981\n\n"
            "## \u5e8f\u8ad6\n\n"
            "\u672c\u7814\u7a76\u306f\u90fd\u5e02\u306e\u96fb\u529b\u7db2\u306b\u304a\u3051\u308b\u5206\u6563\u578b\u84c4\u96fb\u6c60\u306e\u5236\u5fa1\u3092\u5206\u6790\u3059\u308b\u3002\n"
        )
        self.assertEqual(lc.check_diction(non_english), [])

    def test_local_flow_flags_disjoint_paragraphs_and_overlong_sentences_without_crossing_sections(self):
        disjoint = (
            "# Disjoint notes\n\n"
            "## Introduction\n\n"
            "Solar panels convert midday photons into direct current. "
            "Municipal bond yields shifted after federal rate announcements. "
            "Arctic permafrost thawed rapidly across northern tundra valleys. "
            "Hospital triage nurses rotate overnight shifts every third Tuesday. "
            "Microtubule motors walk toward polymer plus ends in solution. "
            "Ancient amphorae preserve olive oil traces along Mediterranean ports.\n\n"
            "## Discussion\n\n"
            "Because regulators evaluate every storage application through legacy transmission simulations designed for regional coal generators rather than isolated backup inverters that disconnect automatically within milliseconds of feeder faults, small community clinics wait thirty months while diesel backup generators burn costly fuel every single storm season across coastal neighborhoods.\n"
        )
        issues = lc.check_local_flow(disjoint)
        codes = {i["code"] for i in issues}
        self.assertIn("FLOW_LOW_LOCAL_OVERLAP", codes)
        self.assertIn("SENTENCE_OVERLONG", codes)
        for item in issues:
            self.assertTrue(item.get("quote"))

        chained = (
            "# Chained analysis\n\n"
            "## Introduction\n\n"
            "Coastal buoys measure shallow ocean temperature across shifting tidal cycles. "
            "Those tidal cycles heat underwater thermistors and introduce cumulative calibration drift. "
            "Cumulative calibration drift distorts multi-year ocean temperature records unless corrected in situ. "
            "In situ correction pairs each thermistor against a sealed platinum coil inside the buoy housing. "
            "The sealed platinum coil provides a stable thermal reference across twelve months of deployment. "
            "Stable thermal references cut residual buoy drift tenfold while lowering vessel maintenance trips.\n"
        )
        self.assertEqual(lc.check_local_flow(chained), [])

        pivot = (
            "# Policy note\n\n## Main Text\n\n"
            "Municipalities publish climate resilience plans every year, yet local microgrids rarely break ground. "
            "The bottleneck is seldom battery hardware. "
            "Instead, small neighborhood systems stall inside legacy utility interconnection queues.\n\n"
            "Utility commissions can reform review tiers quickly. "
            "Those fast-track tiers protect line workers while cutting administrative delays. "
            "Cities then deploy backup storage before storm season arrives.\n"
        )
        self.assertEqual(lc.check_local_flow(pivot), [])

        # Generic discourse starters must NOT mask a paragraph of 6 unrelated sentences
        masked_disjoint = (
            "# Disjoint masked\n\n## Introduction\n\n"
            "Solar panels convert midday photons into direct current. "
            "This municipal bond yield shifted after federal rate announcements. "
            "However, arctic permafrost thawed rapidly across northern tundra valleys. "
            "Instead, hospital triage nurses rotate overnight shifts every third Tuesday. "
            "That microtubule motor walks toward polymer plus ends in solution. "
            "Similarly, ancient amphorae preserve olive oil traces along Mediterranean ports.\n"
        )
        self.assertIn("FLOW_LOW_LOCAL_OVERLAP", {i["code"] for i in lc.check_local_flow(masked_disjoint)})

    def test_grade_manuscript_cli_and_audit_additive_metrics(self):
        sample = (
            "# Flat draft\n\n"
            "## Introduction\n\n"
            "This study delves into pivotal mechanisms \u2014 we conducted an analysis of data.\n"
        )
        graded = lc.grade_manuscript(sample, venue="general")
        self.assertFalse(graded["ready_to_ship"])
        self.assertTrue(len(graded["hard_blockers"]) >= 1)
        self.assertEqual(
            set(graded["dimensions"].keys()),
            {"punctuation", "diction", "sentence_architecture", "local_flow", "evidence_and_venue"},
        )
        self.assertEqual(graded["dimensions"]["punctuation"], "REWRITE")
        self.assertIn(graded["dimensions"]["diction"], {"TUNE", "REWRITE"})
        self.assertTrue(len(graded["hotspots"]) >= 1)

        # Warnings-only draft must still pass audit_manuscript (backward-compatible exit 0)
        warn_only = (
            "# Clean title\n\n"
            "## Introduction\n\n"
            "This study delves into local mechanisms with clear punctuation.\n"
        )
        audit = lc.audit_manuscript(warn_only, venue="general")
        self.assertTrue(audit["passed"])
        for metric_key in ("prose_paragraphs", "adjacent_overlap_ratio", "llm_style_hits", "nominalization_hits"):
            self.assertIn(metric_key, audit["metrics"])

        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "draft.md"
            p.write_text(warn_only, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "literary_check.py"), "grade", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["ready_to_ship"])

    def test_document_language_gate_protects_dense_english_and_skips_latin_non_english(self):
        self.assertEqual(lc.ENGLISH_LANG_STOPWORDS & lc.NON_ENGLISH_STOPWORDS, set())

        # Dense 25-word English biomedical paragraph with short function words must still be audited as English
        dense_en = (
            "# Assay\n\n## Introduction\n\n"
            "ATP hydrolysis in cells drives kinesin steps on tracks of tubulin, and this study delves "
            "into binding rates at low pH by assaying mutants.\n"
        )
        self.assertIn("LLM_STYLE_CLICHE", {i["code"] for i in lc.check_diction(dense_en)})

        # Spanish (>90% ASCII) and Indonesian (>95% ASCII) manuscripts must skip English diction/flow/cadence
        spanish = (
            "# Analisis del consumo electrico urbano\n\n## Introduccion\n\n"
            "El estudio analiza los datos de consumo para los hogares de la ciudad durante el invierno. "
            "El estudio analiza las tarifas de los usuarios con paneles solares en los barrios del sur. "
            "El estudio analiza los cambios del sistema electrico para mejorar la eficiencia energetica. "
            "El estudio analiza las encuestas de los residentes sobre el almacenamiento de energia local. "
            "El estudio analiza los costos de instalacion para las clinicas municipales del distrito. "
            "El estudio analiza las politicas publicas del sector con datos de los ultimos anos.\n"
        )
        self.assertEqual(lc.check_diction(spanish), [])
        self.assertEqual(lc.check_local_flow(spanish), [])
        self.assertEqual(lc.check_cadence(spanish), [])

        indonesian = (
            "# Analisis jaringan mikrogrid kota\n\n## Pendahuluan\n\n"
            "Penelitian ini menganalisis data dari jaringan listrik untuk rumah tangga di kota pesisir. "
            "Penelitian ini menganalisis pola beban pada sistem baterai yang digunakan oleh klinik daerah. "
            "Penelitian ini menganalisis biaya operasi yang timbul selama musim hujan di wilayah barat. "
            "Penelitian ini menganalisis kebijakan tarif yang berlaku bagi pelanggan dengan panel surya. "
            "Penelitian ini menganalisis kendala teknis yang dialami oleh operator jaringan dalam kota. "
            "Penelitian ini menganalisis dampak pemadaman terhadap layanan darurat pada tingkat distrik.\n"
        )
        self.assertEqual(lc.check_diction(indonesian), [])
        self.assertEqual(lc.check_local_flow(indonesian), [])
        self.assertEqual(lc.check_cadence(indonesian), [])

    def test_diction_code_url_stripping_throat_clearing_and_cluster_anchor(self):
        code_and_url = (
            "# Tooling\n\n## Introduction\n\n"
            "The helper `delve` and ``realm`` tokens plus [documentation](https://example.org/delve-pivotal-realm) "
            "stay clean in technical prose.\n"
        )
        self.assertEqual(lc.check_diction(code_and_url), [])

        throat = (
            "# Findings\n\n## Introduction\n\n"
            "It is important to note that voltage rose in winter.\n\n"
            "In today's rapidly evolving grid, batteries stabilize voltage.\n\n"
            "Interestingly, cooling reduced drift across chambers.\n"
        )
        t_issues = lc.check_diction(throat)
        self.assertEqual(sum(1 for i in t_issues if i["code"] == "DICTION_THROAT_CLEARING"), 3)

        cluster_para = (
            "# Analysis\n\n## Results\n\n"
            "Coastal buoys logged daily temperatures across twelve stations. "
            "Additionally, this comprehensive dataset offers crucial insights by notably enhancing accuracy.\n"
        )
        c_issues = [i for i in lc.check_diction(cluster_para) if i["code"] == "LLM_STYLE_CLUSTER"]
        self.assertEqual(len(c_issues), 1)
        self.assertTrue(c_issues[0]["quote"].startswith("Additionally"), c_issues[0])

    def test_cadence_short_drafts_demonstrative_bridges_and_scientific_sentence_splits(self):
        short_repeat = (
            "# Summary\n\n## Introduction\n\n"
            "Sensor arrays tracked shallow tides across twelve docks. "
            "Sensor arrays logged rapid warming during summer storms. "
            "Sensor arrays recorded voltage drops after cold fronts. "
            "Calibration corrected drift.\n"
        )
        cad = lc.check_cadence(short_repeat)
        rep_items = [i for i in cad if i["code"] == "CADENCE_REPEATED_OPENER"]
        self.assertEqual(len(rep_items), 1)
        self.assertTrue(rep_items[0].get("quote"))
        self.assertEqual(rep_items[0].get("paragraph"), 1)
        graded = lc.grade_manuscript(short_repeat, venue="general")
        self.assertTrue(any(h["code"] == "CADENCE_REPEATED_OPENER" for h in graded["hotspots"]))
        self.assertTrue(any(w["code"] == "CADENCE_REPEATED_OPENER" for w in graded["warnings"]))

        # Noun-anchored demonstrative bridge counts; bare 'This shows' does not
        demo_ok = (
            "# Bridge test\n\n## Introduction\n\n"
            "Municipal clinics wait two years inside utility queues. "
            "That bottleneck pushes operators toward diesel generators. "
            "Backup generators emit nitrogen oxides across dense blocks.\n\n"
            "State regulators can reform interconnection screening tiers. "
            "These expedited tiers protect line crews during feeder faults. "
            "Certified inverters disconnect circuits within milliseconds.\n"
        )
        self.assertEqual(lc.check_local_flow(demo_ok), [])

        # Scientific lowercase sentence openers and multi-dot abbreviations
        sci_split = lc._split_sentences("We measured acidity (e.g., Dr. Lin, Ph.D.). pH rose rapidly after dosing.")
        self.assertEqual(len(sci_split), 2, sci_split)
        self.assertTrue(sci_split[1].startswith("pH"), sci_split)

    def test_length_normalized_grading_warnings_payload_and_blocker_first_cli(self):
        # 2,000-word clean draft with 0 hits must grade PASS across all 5 dimensions (not TUNE)
        varied_block = (
            "Coastal buoys measure shallow temperature across tidal cycles. "
            "Because tidal warming heats unshielded thermistors rapidly, drifting buoy sensors accumulate temperature bias over multi-week coastal deployments unless calibrated continuously. "
            "Sealed platinum coils prevent that sensor drift. "
            "Hourly coil checks cut residual temperature error tenfold while preserving multi-year lithium battery margins across remote shelf moorings. "
            "Battery demand stayed low.\n\n"
        )
        long_clean = "# Long study\n\n## Introduction\n\n" + (varied_block * 36)
        g_clean = lc.grade_manuscript(long_clean, venue="general")
        self.assertEqual(g_clean["dimensions"]["diction"], "PASS")
        self.assertEqual(g_clean["dimensions"]["sentence_architecture"], "PASS")
        self.assertEqual(g_clean["dimensions"]["local_flow"], "PASS")
        self.assertIn("warnings", g_clean)
        self.assertIn("total_hotspots", g_clean)

        # 5,000-word draft with 3 nominalizations -> diction TUNE (not REWRITE)
        long_three_hits = (
            "# Very long study\n\n## Introduction\n\n"
            + (varied_block * 85)
            + "We conducted an analysis of drift.\n\n"
            + "We performed an evaluation of coils.\n\n"
            + "We utilized sealed boards.\n"
        )
        g_long = lc.grade_manuscript(long_three_hits, venue="general")
        self.assertEqual(g_long["dimensions"]["diction"], "TUNE", g_long["dimensions"])

        # Global monotonous cadence + repeated opener stays REWRITE even on long draft
        mono_sent = "Sensor arrays measured estuarine drift across twelve coastal monitoring stations.\n"
        long_mono = "# Monotonous long study\n\n## Introduction\n\n" + (mono_sent * 170)
        g_mono = lc.grade_manuscript(long_mono, venue="general")
        self.assertEqual(g_mono["dimensions"]["sentence_architecture"], "REWRITE")

        # Non-JSON CLI grade prints Hard Blockers strictly BEFORE Dimension Bands and hotspots=X/Y
        blocked_doc = (
            "# Blocked draft\n\n## Introduction\n\n"
            "This study delves into drift \u2014 we conducted an analysis of readings.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "blocked.md"
            p.write_text(blocked_doc, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "literary_check.py"), "grade", str(p)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("hotspots=", proc.stdout)
            self.assertIn("/", proc.stdout.splitlines()[0])
            blocker_pos = proc.stdout.index("BLOCKER (")
            dim_pos = proc.stdout.index("punctuation:")
            self.assertLess(blocker_pos, dim_pos, f"Expected BLOCKER before dimensions:\n{proc.stdout}")

    def test_verify_rewrite_fidelity_and_cli_diff_check(self):
        before = (
            "Across 18 stations, drift may fall from 0.40 C to 0.04 C [@chen2022buoy]. "
            "Nurse 4 said, \"Nobody else is clocking in until seven.\"\n"
        )
        good_after = (
            "Drift across 18 coastal stations may drop from 0.40 C to 0.04 C [@chen2022buoy]. "
            "As Nurse 4 stated, \"Nobody else is clocking in until seven.\"\n"
        )
        bad_after = (
            "Drift across 18 stations drops to 0.04 C. "
            "Nurse 4 reported feeling alone on overnight shifts.\n"
        )
        ok = lc.verify_rewrite_fidelity(before, good_after)
        self.assertTrue(ok["preserved"], ok)

        broken = lc.verify_rewrite_fidelity(before, bad_after)
        self.assertFalse(broken["preserved"])
        self.assertIn("0.40", broken["dropped_numbers"])
        self.assertIn("chen2022buoy", broken["dropped_citations"])
        self.assertIn("may", broken["dropped_hedges"])
        self.assertEqual(len(broken["dropped_quotes"]), 1)

        # Duplicate value drop, duplicate hedge drop, sign flip, and p-value operator flip must all fail fidelity
        dup_num = lc.verify_rewrite_fidelity("Group A: 0.40 C; Group B: 0.40 C.", "Group A: 0.40 C; Group B: 0.99 C.")
        self.assertFalse(dup_num["preserved"], dup_num)
        self.assertIn("0.40", dup_num["dropped_numbers"])

        dup_hedge = lc.verify_rewrite_fidelity(
            "Results may shift in winter; summer may remain flat.",
            "Results shift in winter; summer may remain flat.",
        )
        self.assertFalse(dup_hedge["preserved"], dup_hedge)
        self.assertIn("may", dup_hedge["dropped_hedges"])

        sign_flip = lc.verify_rewrite_fidelity("Drift was -0.40 C and rose 20%.", "Drift was 0.40 C and rose 20%.")
        self.assertFalse(sign_flip["preserved"], sign_flip)
        self.assertIn("-0.40", sign_flip["dropped_numbers"])

        op_flip = lc.verify_rewrite_fidelity("Effect was significant (p < 0.05).", "Effect was absent (p > 0.05).")
        self.assertFalse(op_flip["preserved"], op_flip)
        self.assertTrue(any("p<0.05" in x for x in op_flip["dropped_numbers"]), op_flip)

        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            b_file = d / "before.md"
            a_file = d / "after.md"
            b_file.write_text(before, encoding="utf-8")
            a_file.write_text(bad_after, encoding="utf-8")
            res = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "literary_check.py"), "diff-check", str(b_file), str(a_file), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 1)
            self.assertFalse(json.loads(res.stdout)["preserved"])

    def test_verify_rewrite_fidelity_cis_operators_apa_additions_and_hedge_precision(self):
        # Bracketed decimal CI, integer CI, negative CI, italic *p*, Unicode <=, scientific notation, % unit
        ci_mut = lc.verify_rewrite_fidelity(
            "Gain was 0.30 (95% CI [0.12, 0.48]).",
            "Gain was 0.30 (95% CI [0.12, 0.99]).",
        )
        self.assertFalse(ci_mut["preserved"], ci_mut)
        self.assertIn("0.48", ci_mut["dropped_numbers"])

        int_ci_mut = lc.verify_rewrite_fidelity(
            "Count rose (95% CI [12, 48]).",
            "Count rose (95% CI [12, 99]).",
        )
        self.assertFalse(int_ci_mut["preserved"], int_ci_mut)
        self.assertIn("48", int_ci_mut["dropped_numbers"])

        neg_ci = lc.verify_rewrite_fidelity(
            "Shift fell in 95% CI [-0.40, -0.10].",
            "Shift fell in 95% CI [0.40, -0.10].",
        )
        self.assertFalse(neg_ci["preserved"], neg_ci)
        self.assertIn("-0.40", neg_ci["dropped_numbers"])

        italic_p = lc.verify_rewrite_fidelity("Effect held (*p* < 0.05).", "Effect held (*p* > 0.05).")
        self.assertFalse(italic_p["preserved"], italic_p)
        self.assertIn("p<0.05", italic_p["dropped_numbers"])

        uni_p = lc.verify_rewrite_fidelity("Effect held (p \u2264 0.01).", "Effect held (p \u2265 0.01).")
        self.assertFalse(uni_p["preserved"], uni_p)
        self.assertIn("p<=0.01", uni_p["dropped_numbers"])

        sci_drop = lc.verify_rewrite_fidelity("Rate was 1.2e-4 and share was 20%.", "Rate was 1.2e-3 and share was 20.")
        self.assertFalse(sci_drop["preserved"], sci_drop)
        self.assertIn("1.2e-4", sci_drop["dropped_numbers"])
        self.assertIn("20%", sci_drop["dropped_numbers"])

        # Citation drops across numeric [1]/[2, 3], APA, [see @key], DOI
        cite_before = "Prior work [1], [2, 3] and (Smith et al., 2020) plus [see @chen2022buoy] and doi:10.1000/xyz agreed."
        cite_drop = lc.verify_rewrite_fidelity(cite_before, "Prior work agreed.")
        self.assertFalse(cite_drop["preserved"], cite_drop)
        self.assertIn("ref:1", cite_drop["dropped_citations"])
        self.assertIn("ref:2", cite_drop["dropped_citations"])
        self.assertIn("ref:3", cite_drop["dropped_citations"])
        self.assertIn("smith:2020", cite_drop["dropped_citations"])
        self.assertIn("chen2022buoy", cite_drop["dropped_citations"])
        self.assertIn("10.1000/xyz", cite_drop["dropped_citations"])

        # Ungrounded fabricated additions in tune mode must FAIL
        fab = lc.verify_rewrite_fidelity(
            "Drift fell across 18 stations [@chen2022buoy].",
            "Drift fell by 42% across 18 stations [@chen2022buoy; @fake2027].",
        )
        self.assertFalse(fab["preserved"], fab)
        self.assertIn("42%", fab["added_numbers"])
        self.assertIn("fake2027", fab["added_citations"])

        # Hedge antonyms and exploratory standalone protection
        antonym = lc.verify_rewrite_fidelity(
            "Cooling is likely in exploratory runs.",
            "Cooling is unlikely in follow-up runs.",
        )
        self.assertFalse(antonym["preserved"], antonym)
        self.assertIn("likely", antonym["dropped_hedges"])
        self.assertIn("exploratory", antonym["dropped_hedges"])

        # Passing cases: 4,800 -> 4800, 14-18 range, suggests -> suggest, may -> might, May 2024 rephrased,
        # parenthetical -> narrative APA, repeating existing number/citation across split sentences
        ok_res = lc.verify_rewrite_fidelity(
            "Across 4,800 homes on pages 14-18 in May 2024, data suggests results may shift (Smith et al., 2020) [@chen2022buoy].",
            "Across 4800 homes on pages 14-18 in late spring 2024, Smith et al. (2020) report data that suggest results might shift [@chen2022buoy]. Those 4800 homes confirmed earlier readings [@chen2022buoy].",
        )
        self.assertTrue(ok_res["preserved"], ok_res)
        self.assertEqual(ok_res["dropped_hedges"], [])
        self.assertEqual(ok_res["added_numbers"], [])
        self.assertEqual(ok_res["added_citations"], [])

    def test_strict_evidence_ledger_verdicts_bib_dois_and_offline_tokens(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = pathlib.Path(tmp) / "refs.bib"
            bib.write_text(
                "@article{mensh2017, title={Ten rules}, doi={10.1038/s41586-020-0001-1}}\n",
                encoding="utf-8",
            )
            doc = (
                "## Evidence Ledger\n"
                "- [E1] Claim A | ghost2026 | FLAGGED_MISSING\n"
                "- [E2] Claim B | ext2025 | UNVERIFIED_EXTERNAL\n"
                "- [E3] Missing status column\n"
                "- [E4] Valid finding | mensh2017 | VERIFIED\n\n"
                "## Results\n"
                "See [see @mensh2017] and https://doi.org/10.1038/s41586-020-0001-1 plus [E4].\n"
                "[E99] showed high drift.\n"
                "Prior work [1] and (Smith, 2020) plus `[UNVERIFIED - WEB/OFFLINE]`.\n"
            )
            res = lc.check_citations(doc, bib_path=bib)
            self.assertIn("mensh2017", res["VERIFIED"])
            self.assertIn("10.1038/s41586-020-0001-1", res["VERIFIED"])
            self.assertIn("E4", res["VERIFIED"])
            self.assertNotIn("E1", res["VERIFIED"])
            self.assertNotIn("E2", res["VERIFIED"])
            self.assertNotIn("E3", res["VERIFIED"])
            self.assertNotIn("E99", res["VERIFIED"])
            self.assertIn("E1", res["FLAGGED_MISSING"])
            self.assertIn("E3", res["FLAGGED_MISSING"])
            self.assertIn("E99", res["FLAGGED_MISSING"])
            self.assertIn("E2", res["UNVERIFIED_EXTERNAL"])
            self.assertIn("UNVERIFIED - WEB/OFFLINE", res["UNVERIFIED_EXTERNAL"])
            # Numeric [1] and APA (Smith, 2020) must NOT trigger FLAGGED_MISSING against --bib
            self.assertNotIn("1", res["FLAGGED_MISSING"])
            self.assertNotIn("Smith", res["FLAGGED_MISSING"])

    def test_final_review_edge_cases_parser_punctuation_venues_diction_and_fidelity(self):
        # Critical #2: Markdown quoting LaTeX macros in code must not switch to LaTeX mode or truncate at '%'
        md_with_tex_code = (
            "# Tool\n\n"
            "## Results\n\n"
            "We escape `\\section{Results}` and `\\title{Example}` in docs. "
            "Effect rose 20% with 95% CI [0.12, 0.48] (p = 0.004).\n"
        )
        sec = lc.extract_sections(md_with_tex_code)
        self.assertEqual(sec["title"], "Tool")
        self.assertIn("(p = 0.004)", sec["main_text"])
        self.assertEqual(lc.check_venue_limits(md_with_tex_code, "jars-quant"), [])

        # Important #1: CI_PREFIX_RE allows colon (95% CI: [12, 48])
        ci_mut = lc.verify_rewrite_fidelity("Effect 95% CI: [12, 48].", "Effect 95% CI: [12, 99].")
        self.assertFalse(ci_mut["preserved"], ci_mut)
        self.assertIn("48", ci_mut["dropped_numbers"])
        self.assertIn("99", ci_mut["added_numbers"])
        self.assertEqual(ci_mut["dropped_citations"], [])
        self.assertEqual(ci_mut["added_citations"], [])
        ci_colon_add = lc.verify_rewrite_fidelity("Effect 95% CI [12, 48].", "Effect 95% CI: [12, 48].")
        self.assertTrue(ci_colon_add["preserved"], ci_colon_add)

        # Important #2: Markdown link / parenthesized URL followed immediately by --- or --
        self.assertIn("EM_DASH", {i["code"] for i in lc.check_punctuation("See [a](https://example.org/foo)---bar here.")})
        self.assertIn("PROSE_DOUBLE_HYPHEN", {i["code"] for i in lc.check_punctuation("See [a](https://example.org/foo)--bar here.")})
        self.assertIn("PROSE_DOUBLE_HYPHEN", {i["code"] for i in lc.check_punctuation("See (https://example.org/foo)--bar here.")})
        self.assertEqual(lc.check_punctuation("See https://en.wikipedia.org/wiki/Foo_(bar) and https://example.org/a--b here."), [])

        # Important #3: LaTeX % comments excluded from citation/placeholder extraction
        tex_commented = (
            "\\documentclass{article}\n\\begin{document}\n"
            "\\section{Results}\n"
            "% \\cite{oldghost} [CITATION NEEDED]\n"
            "Clean prose sentence without placeholders.\n"
            "\\end{document}\n"
        )
        tex_cites = lc.check_citations(tex_commented)
        self.assertEqual(tex_cites["UNVERIFIED_EXTERNAL"], [])
        self.assertEqual(tex_cites["FLAGGED_MISSING"], [])

        # Important #4: jars-quant ignores fenced code & quoted speech, accepts Greek beta, catches bold **p** and $p$
        jq_clean = (
            "# Study\n\n## Results\n\n"
            "Effect held (p = 0.004, \u03b2 = 0.24).\n\n"
            "```python\np = 0.004\n```\n\n"
            'Participant recalled "reading p = 0.004 in a flyer" yesterday.\n'
        )
        self.assertEqual(lc.check_venue_limits(jq_clean, "jars-quant"), [])
        jq_bold = "# Study\n\n## Results\n\nEffect held (**p** = 0.004) in treated schools.\n"
        self.assertIn("JARS_QUANT_MISSING_EFFECT_SIZE", {i["code"] for i in lc.check_venue_limits(jq_bold, "jars-quant")})
        jq_math = "# Study\n\n## Results\n\nEffect held ($p = 0.004$) in treated schools.\n"
        self.assertIn("JARS_QUANT_MISSING_EFFECT_SIZE", {i["code"] for i in lc.check_venue_limits(jq_math, "jars-quant")})

        # Important #5: FIDELITY_PVALUE_RE catches bold **p** and __p__ operator flips
        bold_flip = lc.verify_rewrite_fidelity("Effect held (**p** < 0.05).", "Effect held (**p** > 0.05).")
        self.assertFalse(bold_flip["preserved"], bold_flip)
        under_flip = lc.verify_rewrite_fidelity("Effect held (__p__ <= 0.01).", "Effect held (__p__ >= 0.01).")
        self.assertFalse(under_flip["preserved"], under_flip)

        # Important #7: 3+ author parenthetical APA and particle surnames (de Vries, van der Berg)
        drop_three = lc.verify_rewrite_fidelity(
            "In 2020, rates rose (Smith, Jones, & Lee, 2020).",
            "In 2020, rates rose across districts.",
        )
        self.assertFalse(drop_three["preserved"], drop_three)
        self.assertIn("smith:2020", drop_three["dropped_citations"])

        drop_particle = lc.verify_rewrite_fidelity(
            "In 2020, models converged (de Vries, 2020).",
            "In 2020, models converged rapidly.",
        )
        self.assertFalse(drop_particle["preserved"], drop_particle)
        self.assertIn("de vries:2020", drop_particle["dropped_citations"])

        keep_particle = lc.verify_rewrite_fidelity(
            "Models converged (de Vries, 2020).",
            "As de Vries (2020) showed, models converged.",
        )
        self.assertTrue(keep_particle["preserved"], keep_particle)

        # Important #8: Leading --- HR is not YAML frontmatter, and second H1 is not body prose
        leading_hr = "---\n\n# Real Title\n\nFirst paragraph explains context clearly.\n\n---\n\nSecond paragraph continues findings.\n"
        hr_sec = lc.extract_sections(leading_hr)
        self.assertEqual(hr_sec["title"], "Real Title")
        self.assertEqual(len(lc._extract_prose_paragraphs(leading_hr)), 2)

        two_h1 = "# Primary Title\n\nFirst body sentence explains drift.\n\n# Second Heading Here\n\nSecond body sentence reports readings.\n"
        two_h1_paras = lc._extract_prose_paragraphs(two_h1)
        self.assertFalse(any("Second Heading Here" in p["text"] for p in two_h1_paras), two_h1_paras)

        # Important #9: Empty col 2 on VERIFIED fails closed; duplicate [E#] obeys FLAGGED > UNVERIFIED > VERIFIED
        bad_ledger = (
            "## Evidence Ledger\n"
            "- [E1] Claim without source |   | VERIFIED\n"
            "- [E2] Conflicting claim | ref2024 | VERIFIED\n"
            "- [E2] Conflicting claim | ref2024 | FLAGGED_MISSING\n\n"
            "## Results\n"
            "See [E1] and [E2].\n"
        )
        led = lc.check_citations(bad_ledger)
        self.assertNotIn("E1", led["VERIFIED"])
        self.assertIn("E1", led["FLAGGED_MISSING"])
        self.assertNotIn("E2", led["VERIFIED"])
        self.assertIn("E2", led["FLAGGED_MISSING"])

        # Important #10: Standalone quoted sentence skips DICTION_THROAT_CLEARING
        quoted_throat = '# Interviews\n\n## Findings\n\n"It is important to note that clinics run short on nurses."\n'
        self.assertEqual(lc.check_diction(quoted_throat), [])
        unquoted_throat = "# Interviews\n\n## Findings\n\nIt is important to note that clinics run short on nurses.\n"
        self.assertIn("DICTION_THROAT_CLEARING", {i["code"] for i in lc.check_diction(unquoted_throat)})


if __name__ == "__main__":
    unittest.main()
