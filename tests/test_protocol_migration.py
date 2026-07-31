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
V1_ROOT = REPO_ROOT / "tests" / "fixtures" / "v1-paper"


def load_module():
    spec = importlib.util.spec_from_file_location("paper_plugin_migration", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("无法加载 paper_plugin 模块")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class PaperInputMigrationTests(unittest.TestCase):
    def test_migrate_v1_adds_readiness_and_review_sections(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(V1_ROOT, paper_root)
            input_path = paper_root / "paper_input.md"

            module.migrate_paper_input(input_path, target_version="2.0")
            document = module.parse_paper_input(input_path)

            self.assertEqual("2.0", document.metadata["schema_version"])
            self.assertEqual("planning", document.metadata["readiness_level"])
            self.assertIn("13. 实验完备性审查", document.sections)
            self.assertIn("14. 待补实验清单", document.sections)
            self.assertIn("15. 输入冲突与作者确认记录", document.sections)

    def test_migration_rejects_non_v1_source(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "paper_input.md"
            input_path.write_text(
                "---\nschema_version: \"2.0\"\n---\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(
                module.PaperPluginError,
                "仅支持从 1.0 迁移",
            ):
                module.migrate_paper_input(input_path, target_version="2.0")


if __name__ == "__main__":
    unittest.main()
