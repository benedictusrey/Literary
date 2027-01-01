import importlib.util
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "evals" / "fixtures"
sys.path.insert(0, str(ROOT / "scripts"))

import build_gem_pack as bgp  # noqa: E402
import literary_check as lc  # noqa: E402


class TestFullPaperBenchmark(unittest.TestCase):
    FOLDER = ROOT / "benchmarks" / "wood-imaging"

    def test_wood_imaging_rewrite_holds_the_release_baseline(self):
        spec = importlib.util.spec_from_file_location("wood_score", self.FOLDER / "score.py")
        score = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(score)
        if not (score.BEFORE.is_file() and score.AFTER.is_file()):
            self.skipTest("the manuscripts are not distributed: see benchmarks/wood-imaging/README.md")
        before = score.BEFORE.read_text(encoding="utf-8")
        after = score.AFTER.read_text(encoding="utf-8")
        old, new, limits = score.measure(before), score.measure(after), score.journal(after)
        self.assertEqual((old["style_errors"], old["passing_dimensions"], old["hotspots"], old["words"]), (8, 0, 45, 8273))
        self.assertEqual((new["style_errors"], new["passing_dimensions"], new["hotspots"], new["words"]), (0, 4, 0, 3628))
        self.assertEqual(score.failures(new, score.fidelity(before, after), limits), [])
        broken = after.replace("0.8462", "0.8642")
        self.assertIn("numbers_lost", score.failures(new, score.fidelity(before, broken), limits))

    def test_licensed_manuscripts_stay_out_of_git(self):
        rules = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("benchmarks/*.pdf", rules)
        self.assertIn("benchmarks/wood-imaging/local/", rules)


class TestGoldenBeforeAfterEvals(unittest.TestCase):
    def test_evals_manifest_covers_all_modes_workloads_and_existing_files(self):
        manifest_path = ROOT / "evals" / "evals.json"
        self.assertTrue(manifest_path.is_file(), "evals/evals.json missing")
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(data.get("skill_name"), "literary")
        evals = data.get("evals", [])
        self.assertEqual(len(evals), 8, f"Expected 8 eval cases, found {len(evals)}")

        modes = set()
        workloads = set()
        for entry in evals:
            mode = entry.get("mode")
            self.assertIsInstance(mode, str, f"Entry {entry.get('id')} must declare a singular string 'mode'")
            modes.add(mode)
            workloads.add(entry.get("workload_id"))
            for key in ("before_file", "after_file", "bib_file", "notes_file"):
                val = entry.get(key)
                if val is not None:
                    self.assertTrue((ROOT / val).is_file(), f"Missing file referenced by eval {entry.get('id')}: {val}")

        self.assertEqual(modes, {"grade", "tune", "rewrite"})
        self.assertEqual(
            workloads,
            {"research-natural", "research-social", "literature-synthesis", "explainer-essay"},
        )

    def test_case1_pnas_natural_science_before_fails_after_passes(self):
        bib = FIXTURES / "case1_refs.bib"
        before_text = (FIXTURES / "case1_pnas_before.md").read_text(encoding="utf-8")
        after_text = (FIXTURES / "case1_pnas_after.md").read_text(encoding="utf-8")

        before = lc.audit_manuscript(before_text, venue="pnas", bib_path=bib)
        self.assertFalse(before["passed"])
        err_codes = {e["code"] for e in before["errors"]}
        warn_codes = {w["code"] for w in before["warnings"]}
        self.assertIn("PNAS_ABSTRACT_TOO_LONG", err_codes)
        self.assertIn("PNAS_SIGNIFICANCE_MISSING", err_codes)
        self.assertIn("PNAS_NOVELTY_CLAIM", err_codes)
        self.assertIn("EM_DASH", err_codes)
        self.assertIn("CITATION_FLAGGED_MISSING", err_codes)
        self.assertIn("CADENCE_MONOTONOUS_LENGTH", warn_codes)

        after = lc.audit_manuscript(after_text, venue="pnas", bib_path=bib)
        self.assertTrue(after["passed"], after)
        self.assertEqual(after["warnings"], [], after["warnings"])
        self.assertGreaterEqual(len(after["citations"]["VERIFIED"]), 2)
        self.assertLessEqual(after["metrics"]["significance_words"], 120)
        self.assertLessEqual(after["metrics"]["summary_words"], 250)
        self.assertLess(after["metrics"]["title_chars"], 135)
        # PNAS abstract must not use bare [@key] shorthand
        sec = lc.extract_sections(after_text)
        self.assertNotIn("[@", sec["summary"])
        bib_raw = bib.read_text(encoding="utf-8").lower()
        self.assertNotIn("kinesin", bib_raw)
        self.assertNotIn("six degrees", after_text.lower())

    def test_case2_nhb_quant_social_science_before_fails_after_passes(self):
        before_text = (FIXTURES / "case2_nhb_quant_before.md").read_text(encoding="utf-8")
        after_text = (FIXTURES / "case2_nhb_quant_after.md").read_text(encoding="utf-8")

        before_dual = lc.audit_manuscript(before_text, venue="nhb,jars-quant")
        self.assertFalse(before_dual["passed"])
        err_codes = {e["code"] for e in before_dual["errors"]}
        self.assertIn("NHB_ABSTRACT_TOO_LONG", err_codes)
        self.assertIn("NHB_ABSTRACT_REFERENCED", err_codes)
        self.assertIn("NHB_DISCUSSION_SUBHEADING", err_codes)
        self.assertIn("JARS_QUANT_MISSING_EFFECT_SIZE", err_codes)

        # Case 2 tests non-fabrication + NHB unheaded Introduction after ## Abstract
        self.assertEqual(lc.check_punctuation(after_text), [])
        self.assertEqual(lc.check_venue_limits(after_text, "nhb,jars-quant"), [])
        self.assertEqual(lc.check_cadence(after_text), [])
        graded = lc.grade_manuscript(after_text, venue="nhb,jars-quant")
        self.assertTrue(graded["metrics"]["unheaded_intro_inferred"])
        self.assertTrue(len(graded["hard_blockers"]) >= 1)
        self.assertTrue(
            all(b["code"] == "CITATION_FLAGGED_MISSING" and "DATA NEEDED" in b["message"] for b in graded["hard_blockers"]),
            graded["hard_blockers"],
        )
        self.assertNotIn("cohen", after_text.lower())
        self.assertNotIn("9.2", after_text)

    def test_case3_jars_qual_social_science_before_fails_after_passes(self):
        before_text = (FIXTURES / "case3_jars_qual_before.md").read_text(encoding="utf-8")
        notes_text = (FIXTURES / "case3_jars_qual_notes.md").read_text(encoding="utf-8")
        after_text = (FIXTURES / "case3_jars_qual_after.md").read_text(encoding="utf-8")

        before = lc.audit_manuscript(before_text, venue="jars-qual")
        self.assertFalse(before["passed"])
        err_codes = {e["code"] for e in before["errors"]}
        self.assertIn("JARS_QUAL_QUANT_JARGON", err_codes)
        self.assertIn("JARS_QUAL_MISSING_REFLEXIVITY", err_codes)
        self.assertIn("JARS_QUAL_MISSING_TRANSFERABILITY", err_codes)
        self.assertIn("EM_DASH", err_codes)

        self.assertIn("64 minutes", notes_text)
        self.assertIn("Participant 4", notes_text)
        self.assertIn("member checks", notes_text)

        after = lc.audit_manuscript(after_text, venue="jars-qual")
        self.assertTrue(after["passed"], after)
        self.assertEqual(after["warnings"], [], after["warnings"])

    def test_case4_gemini_web_offline_explainer_before_fails_after_passes(self):
        before_text = (FIXTURES / "case4_web_explainer_before.md").read_text(encoding="utf-8")
        after_text = (FIXTURES / "case4_web_explainer_after.md").read_text(encoding="utf-8")

        before = lc.audit_manuscript(before_text, venue="comment")
        self.assertFalse(before["passed"])
        self.assertIn("EM_DASH", {e["code"] for e in before["errors"]})
        self.assertIn("EN_DASH", {e["code"] for e in before["errors"]})
        self.assertIn("CADENCE_REPEATED_OPENER", {w["code"] for w in before["warnings"]})

        after = lc.audit_manuscript(after_text, venue="comment")
        self.assertTrue(after["passed"], after)
        self.assertEqual(after["warnings"], [], after["warnings"])
        self.assertIn("## Items Requiring Author Verification", after_text)
        self.assertIn("manual estimate", after_text.lower())
        self.assertIn("UNVERIFIED - WEB/OFFLINE", after["citations"]["UNVERIFIED_EXTERNAL"])

    def test_case5_nature_rewrite_before_fails_after_passes(self):
        before_text = (FIXTURES / "case5_nature_before.md").read_text(encoding="utf-8")
        after_text = (FIXTURES / "case5_nature_after.md").read_text(encoding="utf-8")

        before = lc.audit_manuscript(before_text, venue="nature")
        self.assertFalse(before["passed"])
        err_codes = {e["code"] for e in before["errors"]}
        self.assertIn("NATURE_TITLE_TOO_LONG", err_codes)
        self.assertIn("NATURE_SUMMARY_TOO_LONG", err_codes)
        self.assertIn("NATURE_SUBHEADING_TOO_LONG", err_codes)
        self.assertIn("EM_DASH", err_codes)

        # The draft names no data repository, so the only open item must be an explicit request for it
        self.assertEqual(lc.check_venue_limits(after_text, "nature"), [])
        self.assertEqual(lc.audit_manuscript(after_text, venue="nature")["warnings"], [])
        graded = lc.grade_manuscript(after_text, venue="nature")
        self.assertEqual(len(graded["hard_blockers"]), 1, graded["hard_blockers"])
        self.assertIn("DATA NEEDED: data repository", graded["hard_blockers"][0]["message"])
        self.assertEqual(graded["dimensions"]["punctuation"], "PASS")
        self.assertEqual(graded["dimensions"]["diction"], "PASS")
        self.assertEqual(graded["dimensions"]["local_flow"], "PASS")

    def test_case6_prisma_literature_synthesis_before_fails_after_passes(self):
        before_text = (FIXTURES / "case6_prisma_before.md").read_text(encoding="utf-8")
        after_text = (FIXTURES / "case6_prisma_after.md").read_text(encoding="utf-8")

        before = lc.audit_manuscript(before_text, venue="prisma")
        self.assertFalse(before["passed"])
        err_codes = {e["code"] for e in before["errors"]}
        self.assertIn("PRISMA_TITLE_MISSING_LABEL", err_codes)
        self.assertIn("PRISMA_MISSING_CORE_ELEMENT", err_codes)

        self.assertIn("risk-of-bias", after_text.lower())
        self.assertNotIn("risk of bias", after_text.lower())
        self.assertEqual(lc.check_punctuation(after_text), [])
        self.assertEqual(lc.check_venue_limits(after_text, "prisma"), [])
        self.assertEqual(lc.check_cadence(after_text), [])
        after_cites = lc.check_citations(after_text)
        self.assertTrue(any("DATA NEEDED" in x for x in after_cites["FLAGGED_MISSING"]))

    def test_case7_tune_local_fidelity_and_case8_readonly_grade(self):
        before_path = FIXTURES / "case7_tune_before.md"
        after_path = FIXTURES / "case7_tune_after.md"
        before_text = before_path.read_text(encoding="utf-8")
        after_text = after_path.read_text(encoding="utf-8")

        # Case 7: tune mode fixes Hard Blocker + 3 hotspot paragraphs while leaving 2 clean paragraphs verbatim
        before_grade = lc.grade_manuscript(before_text, venue="general")
        self.assertFalse(before_grade["ready_to_ship"])
        self.assertGreaterEqual(len(before_grade["hard_blockers"]), 1)
        self.assertGreaterEqual(before_grade["total_hotspots"], 3)

        after_grade = lc.grade_manuscript(after_text, venue="general")
        self.assertTrue(after_grade["ready_to_ship"], after_grade["hard_blockers"])
        self.assertEqual(after_grade["total_hotspots"], 0, after_grade["hotspots"])

        before_paras = lc._extract_prose_paragraphs(before_text)
        after_paras = lc._extract_prose_paragraphs(after_text)
        self.assertEqual(len(before_paras), 5)
        self.assertEqual(before_paras[0]["text"], after_paras[0]["text"])
        self.assertEqual(before_paras[4]["text"], after_paras[4]["text"])

        fidelity = lc.verify_rewrite_fidelity(before_text, after_text)
        self.assertTrue(fidelity["preserved"], fidelity)

        # Case 8: read-only CLI grade on case7_tune_before.md
        with tempfile.TemporaryDirectory() as tmp:
            work = pathlib.Path(tmp)
            copy_in = work / "case7_tune_before.md"
            shutil.copy2(before_path, copy_in)
            orig_bytes = copy_in.read_bytes()
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "literary_check.py"), "grade", str(copy_in)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 1)
            self.assertLess(proc.stdout.index("BLOCKER ("), proc.stdout.index("punctuation:"))
            anchors = re.findall(r'L\d+\s+"([^"]+)"', proc.stdout)
            self.assertGreaterEqual(len(anchors), 3, proc.stdout)
            for anchor in anchors:
                words = anchor.rstrip(".").split()
                self.assertGreaterEqual(len(words), 5, anchor)
                self.assertLessEqual(len(words), 7, anchor)
            self.assertEqual(copy_in.read_bytes(), orig_bytes)
            self.assertEqual([p.name for p in work.iterdir()], ["case7_tune_before.md"])

    def test_golden_after_fixtures_grade_cleanly_and_preserve_verbatim_quotes(self):
        pairs = [
            ("case1_pnas_after.md", "pnas", FIXTURES / "case1_refs.bib", True),
            ("case2_nhb_quant_after.md", "nhb,jars-quant", None, False),
            ("case3_jars_qual_after.md", "jars-qual", None, True),
            ("case4_web_explainer_after.md", "comment", None, True),
            ("case5_nature_after.md", "nature", None, False),
            ("case6_prisma_after.md", "prisma", None, False),
            ("case7_tune_after.md", "general", None, True),
        ]
        for fname, venue, bib, expect_ready in pairs:
            text = (FIXTURES / fname).read_text(encoding="utf-8")
            graded = lc.grade_manuscript(text, venue=venue, bib_path=bib)
            self.assertEqual(graded["dimensions"]["punctuation"], "PASS", fname)
            self.assertEqual(graded["dimensions"]["diction"], "PASS", f"{fname}: {graded['hotspots']}")
            self.assertEqual(graded["dimensions"]["local_flow"], "PASS", f"{fname}: {graded['hotspots']}")
            if expect_ready:
                self.assertTrue(graded["ready_to_ship"], f"{fname}: {graded['hard_blockers']}")

        q_before = (FIXTURES / "case3_jars_qual_before.md").read_text(encoding="utf-8")
        q_after = (FIXTURES / "case3_jars_qual_after.md").read_text(encoding="utf-8")
        fidelity = lc.verify_rewrite_fidelity(q_before, q_after)
        self.assertEqual(fidelity["dropped_quotes"], [], fidelity)

    def test_readme_smoke_test_matches_engine(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        m = re.search(r"do not edit yet\):\s*(.+?)\"\s*$", readme, re.MULTILINE)
        self.assertIsNotNone(m, "Could not locate 30-second smoke test string in README.md")
        smoke_text = m.group(1).strip()  # type: ignore[union-attr]
        graded = lc.grade_manuscript(smoke_text, venue="pnas")
        blocker_codes = {b["code"] for b in graded["hard_blockers"]}
        hotspot_codes = {h["code"] for h in graded["hotspots"]}
        self.assertIn("PNAS_NOVELTY_CLAIM", blocker_codes)
        self.assertIn("PNAS_SIGNIFICANCE_MISSING", blocker_codes)
        self.assertIn("LLM_STYLE_CLICHE", hotspot_codes)
        self.assertIn("DICTION_NOMINALIZATION", hotspot_codes)

    def test_readme_and_skill_cli_commands_place_flags_before_double_dash(self):
        for doc_name in ("README.md", "SKILL.md"):
            text = (ROOT / doc_name).read_text(encoding="utf-8")
            for idx, line in enumerate(text.splitlines(), start=1):
                commands = re.findall(r"`([^`]+)`", line)
                if not commands and "literary_check.py" in line:
                    commands = [line]
                for cmd in commands:
                    if " -- " in cmd and any(sub in cmd for sub in ("literary_check.py", "save-sidecar", "diff-check")):
                        after_sep = cmd.split(" -- ", 1)[1]
                        for flag in ("--venue", "--bib", "--input", "--out-dir"):
                            self.assertNotIn(
                                flag,
                                after_sep,
                                f"{doc_name}:{idx} places '{flag}' after '--' (argparse rejects trailing flags): {cmd}",
                            )
        skill_text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("diff-check -- ", skill_text)

        cli = [sys.executable, str(ROOT / "scripts" / "literary_check.py")]
        with tempfile.TemporaryDirectory() as tmp:
            work = pathlib.Path(tmp)
            src = work / "paper.md"
            draft = work / "draft.md"
            shutil.copy2(FIXTURES / "case1_pnas_after.md", src)
            shutil.copy2(FIXTURES / "case1_pnas_after.md", draft)

            g = subprocess.run(
                cli + ["grade", "--venue", "pnas", "--bib", str(FIXTURES / "case1_refs.bib"), "--", str(src)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(g.returncode, 0, g.stderr + g.stdout)

            a = subprocess.run(
                cli + ["audit", "--venue", "nhb,jars-quant", "--", str(FIXTURES / "case2_nhb_quant_before.md")],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(a.returncode, 1, a.stderr + a.stdout)

            d = subprocess.run(
                cli + ["diff-check", "--", str(FIXTURES / "case7_tune_before.md"), str(FIXTURES / "case7_tune_after.md")],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(d.returncode, 0, d.stderr + d.stdout)

            s = subprocess.run(
                cli + ["save-sidecar", "--input", str(draft), "--", str(src)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(s.returncode, 0, s.stderr + s.stdout)
            self.assertTrue((work / "paper.folio-01.md").is_file())

    def test_end_to_end_non_destructive_sidecar_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = pathlib.Path(tmp)
            src = work / "manuscript.md"
            shutil.copy2(FIXTURES / "case1_pnas_before.md", src)
            orig_bytes = src.read_bytes()
            revised = (FIXTURES / "case1_pnas_after.md").read_text(encoding="utf-8")

            saved = lc.write_sidecar_atomic(src, revised)
            sidecar = pathlib.Path(saved["sidecar_path"])
            self.assertEqual(sidecar.name, "manuscript.folio-01.md")
            self.assertEqual(src.read_bytes(), orig_bytes, "Original manuscript was mutated!")
            self.assertEqual(sidecar.read_text(encoding="utf-8"), revised)

    def test_repository_wide_zero_em_or_en_dashes_and_fresh_gem_pack(self):
        self.assertEqual(bgp.write_or_check(ROOT, check_only=True), 0)
        prose_exts = {".md", ".txt", ".tex"}
        code_exts = {".py", ".json"}
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            ext = path.suffix.lower()
            if ext not in (prose_exts | code_exts):
                continue
            parts = set(path.relative_to(ROOT).parts)
            if parts & {".git", ".superpowers", "__pycache__"}:
                continue
            original = ROOT / "benchmarks" / "wood-imaging" / "local" / "before.md"  # published wording, kept as is
            if path == original or (path.parent == FIXTURES and path.name.endswith("_before.md")):
                continue
            raw = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", raw, f"Em dash U+2014 leaked into {path.relative_to(ROOT)}")
            self.assertNotIn("\u2013", raw, f"En dash U+2013 leaked into {path.relative_to(ROOT)}")
            if ext in prose_exts:
                punct = lc.check_punctuation(raw)
                self.assertEqual(punct, [], f"Punctuation error in {path.relative_to(ROOT)}: {punct}")


if __name__ == "__main__":
    unittest.main()
