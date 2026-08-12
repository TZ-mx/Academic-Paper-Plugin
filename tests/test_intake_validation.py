import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = REPO_ROOT / "plugins" / "academic-paper-plugin"
MODULE_PATH = PLUGIN_ROOT / "scripts" / "paper_plugin.py"
VALID_ROOT = REPO_ROOT / "tests" / "fixtures" / "valid-paper"
BLOCKED_ROOT = REPO_ROOT / "tests" / "fixtures" / "blocked-paper"
INCOMPLETE_ROOT = REPO_ROOT / "tests" / "fixtures" / "incomplete-paper"


def load_module():
    if not MODULE_PATH.exists():
        raise AssertionError(f"CLI 模块尚未实现：{MODULE_PATH}")
    spec = importlib.util.spec_from_file_location("paper_plugin", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("无法加载 paper_plugin 模块")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PaperInputParsingTests(unittest.TestCase):
    def test_incomplete_experiments_pass_draft_and_block_submission(self) -> None:
        module = load_module()
        document = module.parse_paper_input(INCOMPLETE_ROOT / "paper_input.md")

        draft_report = module.validate_paper_input(
            document,
            INCOMPLETE_ROOT,
            profile="draft",
        )
        submission_report = module.validate_paper_input(
            document,
            INCOMPLETE_ROOT,
            profile="submission",
        )

        self.assertFalse(draft_report.blocked)
        self.assertTrue(submission_report.blocked)
        self.assertIn(
            "SUBMISSION_EXPERIMENT_INCOMPLETE",
            {issue.code for issue in submission_report.issues},
        )

    def test_parse_front_matter_and_sections(self) -> None:
        module = load_module()

        document = module.parse_paper_input(VALID_ROOT / "paper_input.md")

        self.assertEqual("2.0", document.metadata["schema_version"])
        self.assertIn("7. 实验登记", document.sections)
        self.assertEqual("EXP-MAIN-001", document.tables["experiments"][0]["experiment_id"])

    def test_valid_fixture_has_no_blocking_issue(self) -> None:
        module = load_module()
        document = module.parse_paper_input(VALID_ROOT / "paper_input.md")

        report = module.validate_paper_input(
            document,
            VALID_ROOT,
            profile="submission",
        )

        self.assertFalse(report.blocked)
        self.assertEqual("pass", report.status)
        self.assertEqual([], [issue.code for issue in report.issues if issue.severity == "error"])

    def test_blocked_fixture_reports_structural_and_reference_errors(self) -> None:
        module = load_module()
        document = module.parse_paper_input(BLOCKED_ROOT / "paper_input.md")

        report = module.validate_paper_input(
            document,
            BLOCKED_ROOT,
            profile="submission",
        )
        codes = {issue.code for issue in report.issues}

        self.assertTrue(report.blocked)
        self.assertIn("INPUT_ID_DUPLICATE", codes)
        self.assertIn("INPUT_REFERENCE_DANGLING", codes)
        self.assertIn("INPUT_METRIC_DIRECTION_INVALID", codes)

    def test_invalid_metadata_status_is_rejected(self) -> None:
        module = load_module()
        document = module.parse_paper_input(VALID_ROOT / "paper_input.md")
        document.metadata["input_status"] = "finished"

        report = module.validate_paper_input(
            document,
            VALID_ROOT,
            profile="submission",
        )

        self.assertIn("INPUT_STATUS_INVALID", {issue.code for issue in report.issues})

    def test_verified_experiment_requires_existing_evidence_paths(self) -> None:
        module = load_module()
        document = module.parse_paper_input(BLOCKED_ROOT / "paper_input.md")

        report = module.validate_paper_input(
            document,
            BLOCKED_ROOT,
            profile="submission",
        )
        codes = {issue.code for issue in report.issues}

        self.assertIn("INPUT_VERIFIED_EVIDENCE_MISSING", codes)
        self.assertIn("INPUT_PATH_NOT_FOUND", codes)
        self.assertIn("INPUT_CONFLICT_UNRESOLVED", codes)

    def test_validation_outputs_include_machine_and_human_reports(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)
            document = module.parse_paper_input(paper_root / "paper_input.md")
            report = module.validate_paper_input(
                document,
                paper_root,
                profile="submission",
            )

            module.write_validation_outputs(report, paper_root)

            json_path = paper_root / ".paper-plugin" / "paper_input.validation.json"
            markdown_path = paper_root / ".paper-plugin" / "input_validation_report.md"
            self.assertTrue(json_path.is_file())
            self.assertTrue(markdown_path.is_file())
            payload = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual("pass", payload["status"])
            self.assertIn("# paper_input.md 输入校验报告", markdown_path.read_text(encoding="utf-8"))

    def test_submission_rejects_empty_empirical_registries(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)
            input_path = paper_root / "paper_input.md"
            prefixes = ("| MTH-", "| CONTRIB-", "| MET-", "| EXP-", "| CLM-", "| CONFIRM-")
            lines = input_path.read_text(encoding="utf-8").splitlines()
            input_path.write_text(
                "\n".join(line for line in lines if not line.startswith(prefixes)) + "\n",
                encoding="utf-8",
            )

            report = module.validate_paper_input(
                module.parse_paper_input(input_path),
                paper_root,
                profile="submission",
            )
            codes = {issue.code for issue in report.issues}

            self.assertTrue(report.blocked)
            self.assertIn("INPUT_EMPIRICAL_OBJECT_MISSING", codes)
            self.assertIn("INPUT_AUTHOR_CONFIRMATION_MISSING", codes)

    def test_unsupported_nonexperimental_paper_type_is_rejected(self) -> None:
        module = load_module()
        document = module.parse_paper_input(VALID_ROOT / "paper_input.md")
        document.metadata["paper_type"] = "humanities"

        report = module.validate_paper_input(document, VALID_ROOT, profile="submission")

        self.assertIn("INPUT_SCOPE_UNSUPPORTED", {issue.code for issue in report.issues})


if __name__ == "__main__":
    unittest.main()
