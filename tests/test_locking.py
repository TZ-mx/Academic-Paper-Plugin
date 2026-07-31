import hashlib
import importlib.util
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    REPO_ROOT
    / "plugins"
    / "academic-paper-plugin"
    / "scripts"
    / "paper_plugin.py"
)
VALID_ROOT = REPO_ROOT / "tests" / "fixtures" / "valid-paper"
BLOCKED_ROOT = REPO_ROOT / "tests" / "fixtures" / "blocked-paper"


def load_module():
    spec = importlib.util.spec_from_file_location("paper_plugin_locking", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("无法加载 paper_plugin 模块")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class PaperInputLockingTests(unittest.TestCase):
    def test_init_creates_template_without_overwriting_existing_input(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory)

            created = module.initialize_paper_project(paper_root)

            self.assertTrue(created.is_file())
            original_hash = hashlib.sha256(created.read_bytes()).hexdigest()
            with self.assertRaises(module.PaperPluginError) as context:
                module.initialize_paper_project(paper_root)
            self.assertEqual("INPUT_ALREADY_EXISTS", context.exception.code)
            self.assertEqual(original_hash, hashlib.sha256(created.read_bytes()).hexdigest())

    def test_initialized_template_accepts_planning_validation(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            input_path = module.initialize_paper_project(paper_root)
            document = module.parse_paper_input(input_path)

            report = module.validate_paper_input(
                document,
                paper_root,
                profile="planning",
            )

            self.assertNotIn(
                "INPUT_READINESS_GATE_NOT_MET",
                {issue.code for issue in report.issues},
            )

    def test_lock_requires_explicit_confirmation(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)

            with self.assertRaises(module.PaperPluginError) as context:
                module.lock_paper_input(
                    paper_root / "paper_input.md",
                    confirmed=False,
                    profile="submission",
                )

            self.assertEqual("INPUT_CONFIRMATION_REQUIRED", context.exception.code)

    def test_blocked_input_cannot_be_locked(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(BLOCKED_ROOT, paper_root)

            with self.assertRaises(module.PaperPluginError) as context:
                module.lock_paper_input(
                    paper_root / "paper_input.md",
                    confirmed=True,
                    profile="submission",
                )

            self.assertEqual("INPUT_VALIDATION_BLOCKED", context.exception.code)

    def test_canonical_hash_ignores_line_endings_and_lock_metadata(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            source = (VALID_ROOT / "paper_input.md").read_text(encoding="utf-8")
            first = directory / "first.md"
            second = directory / "second.md"
            first.write_text(
                source.replace("input_status: \"review_required\"", "input_status: \"locked\"")
                .replace("locked_at: null", "locked_at: \"2026-07-30T10:00:00Z\"")
                .replace("locked_hash: null", 'locked_hash: "first"'),
                encoding="utf-8",
                newline="\n",
            )
            second.write_text(
                source.replace("input_status: \"review_required\"", "input_status: \"locked\"")
                .replace("locked_at: null", "locked_at: \"2026-07-31T10:00:00Z\"")
                .replace("locked_hash: null", 'locked_hash: "second"')
                .replace("\n", "\r\n"),
                encoding="utf-8",
                newline="",
            )

            self.assertEqual(
                module.canonical_input_hash(first),
                module.canonical_input_hash(second),
            )

    def test_lock_writes_hash_and_snapshot(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)
            input_path = paper_root / "paper_input.md"

            locked_hash = module.lock_paper_input(
                input_path,
                confirmed=True,
                profile="submission",
            )

            document = module.parse_paper_input(input_path)
            self.assertEqual("locked", document.metadata["input_status"])
            self.assertEqual(locked_hash, document.metadata["locked_hash"])
            self.assertEqual(locked_hash, module.canonical_input_hash(input_path))
            snapshot = paper_root / ".paper-plugin" / "input_snapshot.md"
            self.assertEqual(input_path.read_bytes(), snapshot.read_bytes())


if __name__ == "__main__":
    unittest.main()
