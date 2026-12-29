import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = REPO_ROOT / "plugins" / "academic-paper-plugin"
SKILLS_ROOT = PLUGIN_ROOT / "skills"
IEEE_TEMPLATE_ROOT = (
    PLUGIN_ROOT / "assets" / "latex-templates" / "ieee-journal"
)
EXPECTED_SKILLS = {
    "paper-intake",
    "experiment-readiness-review",
    "paper-orchestrator",
    "paper-auditor",
    "method-system-figure",
    "song-paper",
    "academic-anti-defensive-writing",
    "nature-writing",
    "scientific-writing",
    "nature-citation",
    "nature-polishing",
    "nature-figure",
    "nature-reviewer",
}
TEXT_SUFFIXES = {".json", ".m", ".md", ".py", ".r", ".sty", ".tex", ".txt", ".yaml", ".yml"}


def calculate_skill_hash(skill_directory: Path) -> str:
    digest = hashlib.sha256()
    files = sorted(
        path
        for path in skill_directory.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    )
    for path in files:
        relative = path.relative_to(skill_directory).as_posix()
        content = path.read_bytes()
        if path.suffix.lower() in TEXT_SUFFIXES:
            content = content.removeprefix(b"\xef\xbb\xbf")
            content = content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(content)
        digest.update(b"\0")
    return digest.hexdigest()


class PluginPackageTests(unittest.TestCase):
    def test_bundled_ieee_template_is_sanitized_and_complete(self) -> None:
        required_files = {
            "main.tex",
            "ref.bib",
            "IEEEtran.cls",
            "IEEEtran_test.bst",
            "README.md",
        }
        actual_files = {
            path.name for path in IEEE_TEMPLATE_ROOT.iterdir() if path.is_file()
        }

        self.assertEqual(required_files, actual_files)
        main_tex = (IEEE_TEMPLATE_ROOT / "main.tex").read_text(encoding="utf-8")
        self.assertLess(len(main_tex), 15_000)
        self.assertIn(r"\documentclass[journal]{IEEEtran}", main_tex)
        self.assertIn("NON-SUBMISSION PLACEHOLDER", main_tex)
        self.assertIn(r"\bibliographystyle{IEEEtran_test}", main_tex)
        self.assertIn("Replace this title", main_tex)
        self.assertEqual(3, main_tex.count(r"\thanks{"))
        self.assertIn(r"\IEEEmembership{Member, IEEE}", main_tex)
        for placeholder in (
            "Funding Agency",
            "Corresponding Author",
            "Institution",
            "Author Email",
            "Data Repository",
            "Code Repository",
        ):
            self.assertIn(placeholder, main_tex)
        self.assertNotIn(r"\cite{", main_tex)
        self.assertNotRegex(main_tex, r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
        self.assertNotRegex(main_tex, r"(?i:https?://|doi\s*[:=])")
        self.assertNotRegex(
            main_tex,
            r"(?i:\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b)",
        )
        self.assertNotRegex(main_tex, r"\b\d+\.\d+\b")
        self.assertNotRegex(
            main_tex,
            (
                r"(?i:\b(?:accuracy|precision|recall|f1(?:-score)?|auc|"
                r"error|latency|throughput)\s*(?:=|is|was|of)\s*\d)"
            ),
        )
        self.assertNotRegex(main_tex, r"\b\d+(?:\.\d+)?\\?%")
        self.assertNotRegex(main_tex, r"\d")
        self.assertIn("NON-SUBMISSION PLACEHOLDER", main_tex)
        self.assertFalse((IEEE_TEMPLATE_ROOT / "fig1.png").exists())
        self.assertEqual(
            "",
            (IEEE_TEMPLATE_ROOT / "ref.bib").read_text(encoding="utf-8"),
        )
        notices = (REPO_ROOT / "THIRD_PARTY_NOTICES.md").read_text(
            encoding="utf-8"
        )
        bibliography = (IEEE_TEMPLATE_ROOT / "IEEEtran_test.bst").read_text(encoding="utf-8")
        self.assertNotRegex(bibliography, r"(?m)^X\s*$")
        self.assertIn("IEEEtran", notices)
        self.assertIn("LaTeX Project Public License 1.3", notices)

    def test_bundled_ieee_template_workflow_is_documented(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        english_readme = (REPO_ROOT / "README.en.md").read_text(
            encoding="utf-8"
        )
        intake = (SKILLS_ROOT / "paper-intake" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        orchestrator = (
            SKILLS_ROOT / "paper-orchestrator" / "SKILL.md"
        ).read_text(encoding="utf-8")

        for content in (readme, english_readme, intake, orchestrator):
            self.assertIn("assets/latex-templates/ieee-journal", content)
            self.assertIn("<paper-root>/template/", content)
        for content in (readme, english_readme):
            self.assertIn(r"\IEEEmembership", content)
            self.assertIn(r"\thanks", content)
        for category in (
            "基金与通讯作者",
            "单位与联系方式",
            "数据与代码可用性",
        ):
            self.assertIn(category, readme)
        for category in (
            "funding",
            "correspondence",
            "affiliation",
            "contact details",
            "data and code availability",
        ):
            self.assertIn(category, english_readme)
        self.assertIn("其他期刊", readme)
        self.assertIn("official template", english_readme)
        for content in (intake, orchestrator):
            self.assertIn('prepare "<paper-root>"', content)
            self.assertIn("main.tex", content)
            self.assertIn("opening batch", content)
        self.assertIn("--stage opening", orchestrator)

    def test_release_metadata_uses_plugin_name_and_dual_install_docs(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        build = (REPO_ROOT / "scripts" / "build-release.ps1").read_text(
            encoding="utf-8"
        )

        self.assertIn("Academic-Paper-Plugin-$($manifest.version).zip", build)
        self.assertIn(r".\install.ps1 -Target Codex", readme)
        self.assertIn(r".\install.ps1 -Target Claude", readme)
        self.assertIn("experiment-readiness-review", readme)
        self.assertIn("禁止任何预测数值", readme)
    def test_dual_host_manifests_share_plugin_identity(self) -> None:
        codex = json.loads(
            (PLUGIN_ROOT / ".codex-plugin" / "plugin.json").read_text(
                encoding="utf-8"
            )
        )
        claude = json.loads(
            (PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text(
                encoding="utf-8"
            )
        )
        claude_marketplace = json.loads(
            (REPO_ROOT / ".claude-plugin" / "marketplace.json").read_text(
                encoding="utf-8"
            )
        )

        self.assertEqual("academic-paper-plugin", codex["name"])
        self.assertEqual(codex["name"], claude["name"])
        self.assertEqual(codex["version"], claude["version"])
        self.assertEqual(
            "./plugins/academic-paper-plugin",
            claude_marketplace["plugins"][0]["source"],
        )

    def test_public_release_entrypoints_exist(self) -> None:
        required_files = (
            "README.md",
            "README.en.md",
            "install.ps1",
            "scripts/verify-package.ps1",
            "scripts/build-release.ps1",
            ".github/workflows/test.yml",
        )

        for relative_path in required_files:
            self.assertTrue(
                (REPO_ROOT / relative_path).is_file(),
                f"缺少公开发布文件：{relative_path}",
            )

    def test_readme_documents_installation_and_prerequisites(self) -> None:
        readme_path = REPO_ROOT / "README.md"
        self.assertTrue(readme_path.is_file(), "缺少 README.md")
        content = readme_path.read_text(encoding="utf-8")
        required_text = (
            "https://github.com/TZ-mx/Visio-Illustrator",
            r".\install.ps1",
            "npx --yes @openai/codex@latest",
            "Python 3.11",
            "Node.js 22",
            "TeX Live",
            "MATLAB",
            "Microsoft Visio",
            "paper_input.md",
        )

        for text in required_text:
            self.assertIn(text, content, f"README 缺少安装说明：{text}")

    def test_package_verifier_accepts_current_source_tree(self) -> None:
        verifier = REPO_ROOT / "scripts" / "verify-package.ps1"
        self.assertTrue(verifier.is_file(), "缺少 verify-package.ps1")

        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(verifier),
                "-SkipTests",
            ],
            cwd=REPO_ROOT,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
        )

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("Package verification passed", result.stdout)

    def test_installer_check_only_accepts_current_environment(self) -> None:
        installer = REPO_ROOT / "install.ps1"
        self.assertTrue(installer.is_file(), "缺少 install.ps1")

        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(installer),
                "-Target",
                "Codex",
                "-CheckOnly",
            ],
            cwd=REPO_ROOT,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
        )

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("Preflight check passed", result.stdout)

    def test_all_required_skills_are_bundled(self) -> None:
        actual = {
            path.name
            for path in SKILLS_ROOT.iterdir()
            if path.is_dir() and (path / "SKILL.md").is_file()
        }

        self.assertEqual(EXPECTED_SKILLS, actual)

    def test_skill_lock_matches_bundled_contents(self) -> None:
        lock_path = SKILLS_ROOT / "skill-lock.json"
        self.assertTrue(lock_path.is_file(), "缺少 skill-lock.json")
        payload = json.loads(lock_path.read_text(encoding="utf-8"))
        entries = {entry["name"]: entry for entry in payload["skills"]}

        self.assertEqual(EXPECTED_SKILLS, set(entries))
        for name, entry in entries.items():
            directory = SKILLS_ROOT / name
            file_count = sum(path.is_file() for path in directory.rglob("*"))
            self.assertEqual(file_count, entry["file_count"])
            self.assertEqual(calculate_skill_hash(directory), entry["sha256"])

    def test_skill_hash_is_stable_across_text_line_endings(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            skill_directory = Path(temporary_directory) / "skill"
            skill_directory.mkdir()
            skill_path = skill_directory / "SKILL.md"
            skill_path.write_bytes(b"line one\nline two\n")
            lf_hash = calculate_skill_hash(skill_directory)
            skill_path.write_bytes(b"line one\r\nline two\r\n")
            crlf_hash = calculate_skill_hash(skill_directory)

            self.assertEqual(lf_hash, crlf_hash)

    def test_skill_lock_generator_confirms_current_lock(self) -> None:
        generator = REPO_ROOT / "scripts" / "generate-skill-lock.py"
        self.assertTrue(generator.is_file())

        result = subprocess.run(
            [sys.executable, str(generator), "--check"],
            cwd=REPO_ROOT,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
        )

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("skill-lock.json is current", result.stdout)

    def test_skill_frontmatter_and_references_have_no_scaffold_placeholders(self) -> None:
        placeholder_pattern = re.compile(r"\[(?:TODO|TBD)[^\]]*\]", re.IGNORECASE)
        for name in EXPECTED_SKILLS:
            skill_path = SKILLS_ROOT / name / "SKILL.md"
            content = skill_path.read_text(encoding="utf-8")
            self.assertIsNone(
                placeholder_pattern.search(content),
                f"{name} 仍包含 scaffold 占位符",
            )
            self.assertTrue(content.startswith("---\nname:"))

    def test_nature_figure_runtime_subset_has_no_removed_demo_reference(self) -> None:
        skill_root = SKILLS_ROOT / "nature-figure"
        self.assertFalse((skill_root / "assets").exists())
        self.assertFalse((skill_root / "references" / "demos.md").exists())
        manifest = (skill_root / "manifest.yaml").read_text(encoding="utf-8")
        self.assertNotIn("references/demos.md", manifest)

    def test_controller_skills_define_parallel_draft_safety(self) -> None:
        orchestrator = (
            SKILLS_ROOT / "paper-orchestrator" / "SKILL.md"
        ).read_text(encoding="utf-8")
        auditor = (SKILLS_ROOT / "paper-auditor" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        intake = (SKILLS_ROOT / "paper-intake" / "SKILL.md").read_text(
            encoding="utf-8"
        )

        for required in (
            "experiment-readiness-review",
            "TBD: EXP-*",
            "DEMO_ONLY",
            'validate "<paper-root>" --profile submission',
            'lock "<paper-root>" --confirm --profile submission',
            'delivery-manifest "<paper-root>"',
        ):
            self.assertIn(required, orchestrator)
        self.assertIn(
            'paper_plugin.py" audit "<paper-root>" --profile submission',
            auditor,
        )
        self.assertIn("fifteen top-level sections", intake)

    def test_public_license_files_exist(self) -> None:
        self.assertTrue((REPO_ROOT / "LICENSE").is_file())
        self.assertTrue((REPO_ROOT / "THIRD_PARTY_NOTICES.md").is_file())
        self.assertTrue((REPO_ROOT / "licenses" / "APACHE-2.0.txt").is_file())
        self.assertTrue((PLUGIN_ROOT / "LICENSE").is_file())
        self.assertTrue((PLUGIN_ROOT / "THIRD_PARTY_NOTICES.md").is_file())

    def test_shared_writing_contracts_and_python_requirements_are_packaged(self) -> None:
        shared_root = SKILLS_ROOT / "_shared" / "core"
        for name in (
            "reader-workflow.md",
            "paper-type-taxonomy.md",
            "ethics.md",
            "terminology-ledger.md",
        ):
            self.assertTrue((shared_root / name).is_file())
        requirements = (PLUGIN_ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("jsonschema", requirements)


if __name__ == "__main__":
    unittest.main()
