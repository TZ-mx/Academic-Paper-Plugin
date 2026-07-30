import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = REPO_ROOT / "plugins" / "academic-paper-agent"
SKILLS_ROOT = PLUGIN_ROOT / "skills"
EXPECTED_SKILLS = {
    "paper-intake",
    "paper-orchestrator",
    "paper-auditor",
    "song-paper",
    "nature-writing",
    "scientific-writing",
    "nature-citation",
    "nature-polishing",
    "nature-figure",
    "nature-reviewer",
}


def calculate_skill_hash(skill_directory: Path) -> str:
    digest = hashlib.sha256()
    files = sorted(
        path
        for path in skill_directory.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    )
    for path in files:
        relative = path.relative_to(skill_directory).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


class PluginPackageTests(unittest.TestCase):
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

    def test_public_license_files_exist(self) -> None:
        self.assertTrue((REPO_ROOT / "LICENSE").is_file())
        self.assertTrue((REPO_ROOT / "THIRD_PARTY_NOTICES.md").is_file())
        self.assertTrue((REPO_ROOT / "licenses" / "APACHE-2.0.txt").is_file())


if __name__ == "__main__":
    unittest.main()
