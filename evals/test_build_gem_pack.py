import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_gem_pack as bgp  # noqa: E402
import literary_check as lc  # noqa: E402


class TestGeminiCompilerAndManifests(unittest.TestCase):
    def test_build_gem_pack_meets_budget_web_safety_and_ref_indexing(self):
        gem_text, pack_text = bgp.build_gem_pack(ROOT)
        self.assertIn("GENERATED - DO NOT EDIT", gem_text)
        self.assertIn("GENERATED - DO NOT EDIT", pack_text)
        self.assertEqual(bgp.MAX_GEM_INSTRUCTIONS_CHARS, 7000)
        self.assertLessEqual(len(gem_text), 6500, f"Gem instructions exceed 6,500-char target: {len(gem_text)} chars")
        self.assertLessEqual(len(pack_text), 45000, f"Knowledge pack exceeds 45,000-char ceiling: {len(pack_text)} chars")
        self.assertIn("[UNVERIFIED - WEB/OFFLINE]", gem_text)
        self.assertIn("draft.folio-01.md", gem_text)
        self.assertIn("[REF:PROSE]", gem_text)

        for forbidden in (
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
        ):
            self.assertNotIn(forbidden, gem_text, f"Forbidden token '{forbidden}' leaked into gem-instructions.md")

        for forbidden_pack in ("scripts/", "literary_check.py", "research/sources/", "WEB_SWAP:"):
            self.assertNotIn(forbidden_pack, pack_text, f"Forbidden token '{forbidden_pack}' leaked into knowledge pack")

        pack_lines = pack_text.splitlines()
        fenced = lc._paired_fence_lines(pack_lines)
        h1_lines = [ln for idx, ln in enumerate(pack_lines) if idx not in fenced and ln.startswith("# ")]
        self.assertEqual(len(h1_lines), 1, f"Expected exactly 1 H1 header in knowledge pack, found: {h1_lines}")

        for ref_id in ("[REF:PROSE]", "[REF:NAT-SCI]", "[REF:SOC-SCI]", "[REF:GENRES]", "[REF:QC]"):
            self.assertTrue(
                any(ln.startswith(f"## {ref_id} ") for ln in pack_lines),
                f"Expected hoisted H2 header '## {ref_id} ...' in knowledge pack",
            )
            self.assertNotIn(ref_id, [ln.strip() for ln in pack_lines], f"Duplicate standalone {ref_id} line left in pack")

        # Zero em/en dashes or prose double-hyphens in compiled outputs
        self.assertEqual(lc.check_punctuation(gem_text), [])
        self.assertEqual(lc.check_punctuation(pack_text), [])

    def test_heading_demotion_skips_fenced_code_and_caps_at_h6(self):
        sample = (
            "# Title One\n\n"
            "[REF:PROSE]\n\n"
            "###### Deep Heading\n\n"
            "```python\n"
            "# python comment should stay single hash\n"
            "```\n"
        )
        demoted = bgp._demote_reference_markdown(sample, "[REF:PROSE]")
        self.assertIn("## [REF:PROSE] Title One", demoted)
        self.assertNotIn("\n[REF:PROSE]\n", demoted)
        self.assertIn("###### Deep Heading", demoted)
        self.assertNotIn("####### Deep Heading", demoted)
        self.assertIn("# python comment should stay single hash", demoted)

    def test_compiler_rejects_leaks_and_unmatched_skill_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            mirror = pathlib.Path(tmp) / "repo"
            mirror.mkdir()
            shutil.copy2(ROOT / "SKILL.md", mirror / "SKILL.md")
            shutil.copytree(ROOT / "references", mirror / "references")

            # Injecting research/sources/ leak into a reference must fail build
            ref = mirror / "references" / "prose-craft.md"
            ref.write_text(ref.read_text(encoding="utf-8") + "\nSee research/sources/secret.pdf\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                bgp.build_gem_pack(mirror)

            # Restoring reference and breaking a WEB_SWAP marker must fail build loudly
            shutil.copy2(ROOT / "references" / "prose-craft.md", ref)
            skill = mirror / "SKILL.md"
            skill.write_text(
                skill.read_text(encoding="utf-8").replace("WEB_SWAP:phase3:start", "WEB_SWAP:broken:start"),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                bgp.build_gem_pack(mirror)

            # Duplicate WEB_SWAP start tag must fail loudly rather than swallowing text
            shutil.copy2(ROOT / "SKILL.md", skill)
            dup_text = skill.read_text(encoding="utf-8").replace(
                "[//]: # (WEB_SWAP:routing:start)",
                "[//]: # (WEB_SWAP:routing:start)\nLeaked block\n[//]: # (WEB_SWAP:routing:start)",
                1,
            )
            skill.write_text(dup_text, encoding="utf-8")
            with self.assertRaises(ValueError):
                bgp.build_gem_pack(mirror)

    def test_dist_files_exist_and_check_mode_catches_stale_drift(self):
        gem_path = ROOT / "dist" / "gemini-web" / "gem-instructions.md"
        pack_path = ROOT / "dist" / "gemini-web" / "literary-knowledge-pack.md"
        self.assertTrue(gem_path.is_file(), "dist/gemini-web/gem-instructions.md missing")
        self.assertTrue(pack_path.is_file(), "dist/gemini-web/literary-knowledge-pack.md missing")

        fresh = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_gem_pack.py"), "--check"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(fresh.returncode, 0, fresh.stderr + fresh.stdout)

        # Stale drift check inside an isolated temp copy
        with tempfile.TemporaryDirectory() as tmp:
            mirror = pathlib.Path(tmp) / "repo"
            mirror.mkdir()
            shutil.copy2(ROOT / "SKILL.md", mirror / "SKILL.md")
            shutil.copytree(ROOT / "references", mirror / "references")
            self.assertEqual(bgp.write_or_check(mirror, check_only=False), 0)
            self.assertEqual(bgp.write_or_check(mirror, check_only=True), 0)
            stale_file = mirror / "dist" / "gemini-web" / "gem-instructions.md"
            stale_file.write_text(stale_file.read_text(encoding="utf-8") + "\nManual drift\n", encoding="utf-8")
            self.assertNotEqual(bgp.write_or_check(mirror, check_only=True), 0)

    def test_platform_manifests_and_readme_parity_and_dash_hygiene(self):
        removed_manifests = [
            ROOT / "plugin.json",
            ROOT / ".claude-plugin" / "plugin.json",
            ROOT / ".codex-plugin" / "plugin.json",
        ]
        for mp in removed_manifests:
            self.assertFalse(mp.exists(), f"Invalid root manifest must be removed for v0.0.1: {mp}")

        gitattributes = ROOT / ".gitattributes"
        self.assertTrue(gitattributes.is_file(), ".gitattributes missing")
        ga_text = gitattributes.read_text(encoding="utf-8")
        for pattern in ("research/", "docs/", "evals/", "concepts_brief.md", "*.pdf"):
            self.assertIn(f"{pattern} export-ignore", ga_text, f"Missing export-ignore for {pattern}")

        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("*.folio-[0-9][0-9]*.*", gitignore)

        evals_data = json.loads((ROOT / "evals" / "evals.json").read_text(encoding="utf-8"))
        self.assertEqual(evals_data.get("version"), "0.0.1")

        license_file = ROOT / "LICENSE"
        self.assertTrue(license_file.is_file(), "LICENSE missing")
        license_text = license_file.read_text(encoding="utf-8")
        self.assertIn("Apache License", license_text)
        self.assertIn("TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION", license_text)
        self.assertIn("Grant of Copyright License", license_text)
        self.assertEqual(lc.check_punctuation(license_text), [])

        notice_text = (ROOT / "NOTICE").read_text(encoding="utf-8")
        self.assertIn("research/sources/", notice_text)
        self.assertEqual(lc.check_punctuation(notice_text), [])

        changelog = ROOT / "CHANGELOG.md"
        self.assertTrue(changelog.is_file(), "CHANGELOG.md missing")
        changelog_text = changelog.read_text(encoding="utf-8")
        self.assertIn("## [0.0.1]", changelog_text)
        self.assertNotIn("plugin.json", changelog_text)
        self.assertEqual(lc.check_punctuation(changelog_text), [])

        readme = ROOT / "README.md"
        self.assertTrue(readme.is_file(), "README.md missing")
        readme_text = readme.read_text(encoding="utf-8")
        self.assertIn("v0.0.1", readme_text)
        self.assertNotIn("D:\\GitHub Projects", readme_text)
        self.assertNotIn("cp -R /path/to/Literary", readme_text)
        self.assertNotIn("plugin.json", readme_text)
        for harness in ("Claude Code", "Codex", "Antigravity", "Gemini CLI", "Gemini Web App"):
            self.assertIn(harness, readme_text, f"Missing setup section for {harness} in README.md")
        for token in (
            "`grade`",
            "`tune`",
            "`rewrite`",
            ".docx",
            ".folio-01",
            "Smoke Test",
            "--venue",
            "nhb,jars-quant",
            "This novel study delves into an intricate realm; we conducted an analysis of 18 stations and proved first-ever warming (p = 0.004).",
        ):
            self.assertIn(token, readme_text, f"Missing researcher onboarding section '{token}' in README.md")
        self.assertEqual(lc.check_punctuation(readme_text), [])


if __name__ == "__main__":
    unittest.main()
