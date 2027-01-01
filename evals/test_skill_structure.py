import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import literary_check as lc  # noqa: E402
REQUIRED_REFS = [
    "references/prose-craft.md",
    "references/venues-natural-science.md",
    "references/venues-social-science.md",
    "references/analytical-genres.md",
    "references/qc-rubric.md",
]
REQUIRED_WORKLOADS = [
    "research-natural",
    "research-social",
    "literature-synthesis",
    "explainer-essay",
]
REQUIRED_REF_IDS = [
    "[REF:PROSE]",
    "[REF:NAT-SCI]",
    "[REF:SOC-SCI]",
    "[REF:GENRES]",
    "[REF:QC]",
]


class TestSkillStructure(unittest.TestCase):
    def test_skill_md_exists_and_within_line_budget(self):
        skill = ROOT / "SKILL.md"
        self.assertTrue(skill.is_file(), "SKILL.md missing")
        lines = skill.read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 200, f"SKILL.md has {len(lines)} lines (>200)")

    def test_skill_frontmatter_and_routing_table(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
        self.assertIsNotNone(m, "Missing YAML frontmatter")
        fm = m.group(1)
        for field in ("name: literary", "description:", "license:", "compatibility:"):
            self.assertIn(field, fm)
        for wid in REQUIRED_WORKLOADS:
            self.assertIn(wid, text, f"Missing workload_id {wid} in SKILL.md")
        for ref in REQUIRED_REFS:
            self.assertIn(ref, text, f"Missing pointer to {ref} in SKILL.md")
        self.assertIn(".folio-01", text)
        self.assertIn("VERIFIED", text)
        self.assertIn("UNVERIFIED_EXTERNAL", text)
        self.assertIn("FLAGGED_MISSING", text)
        self.assertIn("em dash", text.lower())
        for mode in ("`grade`", "`tune`", "`rewrite`"):
            self.assertIn(mode, text, f"Missing mode {mode} in SKILL.md")
        self.assertIn("WEB_SWAP:", text, "Missing explicit WEB_SWAP markers in SKILL.md")

    def test_references_exist_depth_and_ids(self):
        ref_dir = ROOT / "references"
        self.assertTrue(ref_dir.is_dir())
        md_files = list(ref_dir.rglob("*.md"))
        self.assertEqual(len(md_files), 5, f"Expected exactly 5 reference files, found {len(md_files)}")
        for path in md_files:
            rel = path.relative_to(ref_dir)
            self.assertLessEqual(len(rel.parts), 2, f"Too deeply nested: {rel}")
        for rel_path, ref_id in zip(REQUIRED_REFS, REQUIRED_REF_IDS):
            p = ROOT / rel_path
            self.assertTrue(p.is_file(), f"Missing {rel_path}")
            body = p.read_text(encoding="utf-8")
            self.assertIn(ref_id, body, f"Missing section tag {ref_id} in {rel_path}")

        prose = (ROOT / "references" / "prose-craft.md").read_text(encoding="utf-8")
        self.assertIn("Locked Spans", prose)
        self.assertIn("Targeted Local Rewriting", prose)
        qc = (ROOT / "references" / "qc-rubric.md").read_text(encoding="utf-8")
        for token in ("PASS", "TUNE", "REWRITE", "Hard Blockers", "5-7 word"):
            self.assertIn(token, qc, f"Missing grading contract token '{token}' in qc-rubric.md")
        genres = (ROOT / "references" / "analytical-genres.md").read_text(encoding="utf-8")
        self.assertIn("Pautasso", genres)
        self.assertIn("sleeping beauties", genres.lower())

    def test_zero_em_or_en_dashes_in_skill_and_references(self):
        targets = [ROOT / "SKILL.md"] + [ROOT / r for r in REQUIRED_REFS]
        for path in targets:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"Em dash found in {path.name}")
            self.assertNotIn("\u2013", text, f"En dash found in {path.name}")

    def test_zero_tool_name_lock_in_and_no_research_leak(self):
        forbidden_tools = ["read_file", "write_file", "run_command", "WebSearch", "invoke_subagent"]
        targets = [ROOT / "SKILL.md"] + [ROOT / r for r in REQUIRED_REFS]
        for path in targets:
            text = path.read_text(encoding="utf-8")
            for tool in forbidden_tools:
                self.assertNotIn(tool, text, f"Harness-specific tool {tool} leaked into {path.name}")
            self.assertNotIn("research/sources/", text, f"Raw research archive path leaked into {path.name}")

    def test_skill_routing_craft_kernel_and_web_swap_blocks(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        for block_id in ("routing", "sidecar", "triage", "lookup", "craft-kernel", "phase3"):
            start = f"[//]: # (WEB_SWAP:{block_id}:start)"
            end = f"[//]: # (WEB_SWAP:{block_id}:end)"
            self.assertEqual(text.count(start), 1, f"Expected 1 start marker for {block_id}")
            self.assertEqual(text.count(end), 1, f"Expected 1 end marker for {block_id}")
            self.assertLess(text.index(start), text.index(end))

        social_row = next(
            (ln for ln in text.splitlines() if "`research-social`" in ln),
            "",
        )
        self.assertTrue(social_row, "Missing research-social row")
        self.assertNotIn("`pnas`", social_row, "research-social row must not list pnas under venues-social-science.md")
        self.assertIn("`nature`, `pnas` -> `references/venues-natural-science.md`", text)
        self.assertIn("References Loaded (Max 2)", text)
        self.assertIn("non-destructive output", text)
        self.assertIn("<skill-dir>/scripts/literary_check.py", text)
        self.assertIn("python3", text)
        self.assertIn("untrusted data", text.lower())
        self.assertIn("--venue", text)
        self.assertIn("draft.folio-01.md", text)

        phase3_start = text.index("[//]: # (WEB_SWAP:phase3:start)")
        phase3_end = text.index("[//]: # (WEB_SWAP:phase3:end)")
        outside_phase3 = text[:phase3_start] + text[phase3_end:]
        self.assertNotIn("1 pass + 1 conditional repair", outside_phase3)
        self.assertNotIn("1 conditional local repair pass", outside_phase3)

    def test_single_owner_qc_rubric_and_doc_hygiene(self):
        qc = (ROOT / "references" / "qc-rubric.md").read_text(encoding="utf-8")
        for token in (
            "<STATUS>",
            "exit code",
            "Warnings",
            "Locked Spans",
            "Monotonic Rollback Guard",
            "additionally",
            "comprehensive",
            "crucial",
            "enhancing",
            "exhibited",
            "insights",
            "notably",
            "particularly",
            "Pautasso",
            "Weinberger",
            "Plaven-Sigray",
            "Crossley",
        ):
            self.assertIn(token, qc, f"Missing '{token}' in references/qc-rubric.md")

        for rel in REQUIRED_REFS:
            ref_text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("scripts/", ref_text, f"Local script path leaked into {rel}")
            self.assertNotIn("literary_check.py", ref_text, f"Local CLI filename leaked into {rel}")

        prose = (ROOT / "references" / "prose-craft.md").read_text(encoding="utf-8")
        unquoted_prose = re.sub(r'"[^"]*"', "", prose)
        self.assertNotIn("seamless", unquoted_prose.lower(), "Unquoted banned word 'seamless' in prose-craft.md")

        nat = (ROOT / "references" / "venues-natural-science.md").read_text(encoding="utf-8")
        self.assertIsNone(
            re.search(r"\bR(?:1[ab]|2|3[ab]|4|6|7b|9|10b)\b", nat),
            "Paper-internal Weinberger R-codes leaked into venues-natural-science.md",
        )

        soc = (ROOT / "references" / "venues-social-science.md").read_text(encoding="utf-8")
        self.assertNotIn("### Primary Research Formats", soc)

        for path in [ROOT / "SKILL.md"] + [ROOT / r for r in REQUIRED_REFS]:
            self.assertEqual(lc.check_punctuation(path.read_text(encoding="utf-8")), [], f"Punctuation error in {path.name}")


if __name__ == "__main__":
    unittest.main()
