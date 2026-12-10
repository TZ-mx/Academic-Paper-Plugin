import importlib.util
import json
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
INCOMPLETE_ROOT = REPO_ROOT / "tests" / "fixtures" / "incomplete-paper"


def load_module():
    spec = importlib.util.spec_from_file_location("paper_plugin_readiness", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("无法加载 paper_plugin 模块")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class ExperimentReadinessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.module = load_module()
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.paper_root = Path(self.temporary_directory.name) / "paper"
        shutil.copytree(INCOMPLETE_ROOT, self.paper_root)
        self.document = self.module.parse_paper_input(
            self.paper_root / "paper_input.md"
        )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def _write_backlog(self, recommendations: list[dict[str, object]]) -> None:
        state_root = self.paper_root / ".paper-plugin"
        state_root.mkdir(exist_ok=True)
        payload = {
            "schema_version": "1.0",
            "input_hash": self.module.canonical_input_hash(
                self.paper_root / "paper_input.md"
            ),
            "recommendations": recommendations,
        }
        (state_root / "supplement_experiment_backlog.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    def test_confirmed_recommendation_maps_to_registered_experiment(self) -> None:
        self._write_backlog(
            [
                {
                    "recommendation_id": "EXPREC-MIN-001",
                    "level": "minimum",
                    "decision": "accepted",
                    "experiment_id": "EXP-MAIN-001",
                    "contribution_ids": ["CONTRIB-001"],
                    "claim_ids": ["CLM-001"],
                    "rationale": "验证主要贡献",
                    "acceptance_criteria": "完成预登记统计方案",
                }
            ]
        )

        backlog = self.module.load_experiment_backlog(self.paper_root)
        report = self.module.validate_experiment_backlog(
            backlog,
            self.document,
            profile="draft",
        )

        self.assertFalse(report.blocked)
        self.assertEqual(
            "EXP-MAIN-001",
            backlog["recommendations"][0]["experiment_id"],
        )

    def test_proposed_decision_blocks_draft(self) -> None:
        self._write_backlog(
            [
                {
                    "recommendation_id": "EXPREC-MIN-001",
                    "level": "minimum",
                    "decision": "proposed",
                    "experiment_id": None,
                    "contribution_ids": ["CONTRIB-001"],
                    "claim_ids": ["CLM-001"],
                    "rationale": "等待作者确认",
                    "acceptance_criteria": "待确认",
                }
            ]
        )

        report = self.module.validate_experiment_backlog(
            self.module.load_experiment_backlog(self.paper_root),
            self.document,
            profile="draft",
        )

        self.assertTrue(report.blocked)
        self.assertIn(
            "READINESS_DECISION_REQUIRED",
            {issue.code for issue in report.issues},
        )

    def test_minimum_deferred_blocks_only_submission(self) -> None:
        self.document.tables["supplement_backlog"][0]["决策"] = "deferred"
        self.document.tables["supplement_backlog"][0]["映射实验"] = "无"
        self._write_backlog(
            [
                {
                    "recommendation_id": "EXPREC-MIN-001",
                    "level": "minimum",
                    "decision": "deferred",
                    "experiment_id": None,
                    "contribution_ids": ["CONTRIB-001"],
                    "claim_ids": ["CLM-001"],
                    "rationale": "暂缓",
                    "acceptance_criteria": "补实验后确认",
                }
            ]
        )
        backlog = self.module.load_experiment_backlog(self.paper_root)

        draft = self.module.validate_experiment_backlog(
            backlog,
            self.document,
            profile="draft",
        )
        submission = self.module.validate_experiment_backlog(
            backlog,
            self.document,
            profile="submission",
        )

        self.assertFalse(draft.blocked)
        self.assertTrue(submission.blocked)


if __name__ == "__main__":
    unittest.main()
