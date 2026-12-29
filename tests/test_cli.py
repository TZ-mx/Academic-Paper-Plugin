import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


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
    spec = importlib.util.spec_from_file_location("paper_plugin_cli", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("无法加载 paper_plugin 模块")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class ReferenceChecks(unittest.TestCase):
    def test_cited_works_count_and_verification_are_independent(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            module.initialize_paper_project(root)
            document = module.parse_paper_input(root / "paper_input.md")
            self.assertEqual(30, document.metadata["target_reference_count"])
            (root / "main.tex").write_text(
                r"\cite{a,b}\citep[Sec. 2]{a} % \cite{ignored}", encoding="utf-8"
            )
            bib = root / "ref.bib"
            bib.write_text(
                "@article{a,title={Test A},doi={10.1234/a}}\n"
                "@inproceedings{b,title={Test B}}\n"
                "@article{unused,title={Test C}}\n", encoding="utf-8"
            )
            (root / "main.bbl").write_text(r"\bibitem{a}\bibitem[Author]{b}", encoding="utf-8")
            report, issues = module._reference_check(root, 24, formal=False)
            self.assertEqual([], issues)
            self.assertEqual(24, report["target_reference_count"])
            self.assertEqual(2, report["distinct_cited_works"])
            self.assertEqual(["unused"], report["uncited_keys"])
            self.assertEqual(["b"], report["without_doi"])
            ledger = root / ".paper-plugin" / "citation_ledger.jsonl"
            ledger.parent.mkdir(exist_ok=True)
            rows = [{
                "cite_key": key, "metadata_sha256": report["metadata_sha256"][key],
                "verification_url": url, "status": "verified", "verified_at": "2025-01-01",
                "uses": [{"claim": "Related Work", "support": "background", "location": "Abstract"}],
            } for key, url in (("a", "https://doi.org/10.1234/a"), ("b", "https://proceedings.example/b"))]
            ledger.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
            self.assertEqual([], module._reference_check(root, 30, formal=True)[1])
            bib.write_text(bib.read_text(encoding="utf-8").replace("Test A", "Changed"), encoding="utf-8")
            rows[0]["verification_url"] = "https://doi.org/10.1234/unrelated"
            ledger.write_text(json.dumps(rows[0]), encoding="utf-8")
            codes = {issue.code for issue in module._reference_check(root, 30, formal=True)[1]}
            self.assertEqual({"CITATION_RECORD_CHANGED", "CITATION_UNVERIFIED", "CITATION_DOI_MISMATCH"}, codes)

    def test_duplicate_doi_and_missing_key(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "main.tex").write_text(r"\cite{one,two,missing}", encoding="utf-8")
            (root / "ref.bib").write_text(
                "@article{one,title={Test A},doi={10.1234/abc}}\n"
                "@article{two,title={Test B},doi={https://doi.org/10.1234/ABC}}", encoding="utf-8"
            )
            report, errors = module._reference_check(root, 30, formal=False)
            self.assertEqual(1, report["distinct_cited_works"])
            self.assertEqual({"CITATION_KEY_MISSING", "CITATION_DUPLICATE_WORK"}, {i.code for i in errors})

    def test_metadata_only_is_never_verified(self) -> None:
        module = load_module()
        with patch.object(module, "urlopen") as query:
            query.return_value.__enter__.return_value.read.return_value = json.dumps({
                "message": {"DOI": "10.1234/a", "title": ["Test"],
                            "updated-by": [{"type": "retraction"}]}
            })
            rows = module._lookup_dois(["10.1234/A", "https://doi.org/10.1234/a", "invalid", "10.1234/b"])
        self.assertEqual(["metadata_only", "unresolved", "unresolved"], [row["status"] for row in rows])
        self.assertEqual("retraction", rows[0]["metadata"]["updated-by"][0]["type"])
        self.assertEqual(2, query.call_count)
        rows[0]["cite_key"] = "a"
        self.assertEqual("CITATION_EVIDENCE_MISSING", module._citation_record_issues(rows[:1])[0].code)
        self.assertTrue(module._citation_record_issues([{"cite_key": "a", "status": "verified"}]))


class DoctorAndAuditTests(unittest.TestCase):
    def test_submission_audit_rejects_every_demo_marker(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)
            (paper_root / "main.tex").write_text(
                "\\section{Experiments}\nTBD: EXP-MAIN-001\n",
                encoding="utf-8",
            )

            report = module.audit_project(paper_root, profile="submission")

            self.assertIn(
                "AUDIT_DEMO_MARKER_PRESENT",
                {issue.code for issue in report.issues},
            )

    def test_demo_manifest_rejects_numeric_placeholder_data(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            paper_root.mkdir()
            state_root = paper_root / ".paper-plugin"
            state_root.mkdir()
            (state_root / "demo_manifest.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "items": [
                            {
                                "demo_id": "DEMO-001",
                                "experiment_id": "EXP-MAIN-001",
                                "placeholder": 0.91,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            issues = module.audit_demo_manifest(paper_root)

            self.assertIn(
                "DEMO_NUMERIC_PLACEHOLDER_FORBIDDEN",
                {issue.code for issue in issues},
            )

    def test_empty_demo_manifest_is_rejected_by_runtime_schema(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)
            state_root = paper_root / ".paper-plugin"
            state_root.mkdir(exist_ok=True)
            (state_root / "demo_manifest.json").write_text("{}\n", encoding="utf-8")

            issues = module.audit_demo_manifest(paper_root)

            self.assertIn(
                "DEMO_MANIFEST_SCHEMA_INVALID",
                {issue.code for issue in issues},
            )

    def test_plugin_cli_is_the_only_runtime_entrypoint(self) -> None:
        scripts_root = MODULE_PATH.parent

        self.assertTrue(MODULE_PATH.is_file())
        self.assertFalse((scripts_root / "paper_agent.py").exists())

    def test_doctor_reports_all_required_capabilities(self) -> None:
        module = load_module()

        report = module.run_doctor(None)
        names = {item.name for item in report.items}

        self.assertEqual(
            {"python", "node", "latex", "matlab", "visio", "visio_plugin"},
            names,
        )
        for item in report.items:
            self.assertIsInstance(item.available, bool)
            self.assertIsInstance(item.required, bool)
            self.assertTrue(item.details)

    def test_doctor_requires_only_the_selected_figure_backend(self) -> None:
        module = load_module()

        with (
            patch.object(module, "_command_details", return_value=(False, "unavailable")),
            patch.object(module, "_detect_visio", return_value=(False, "unavailable")),
            patch.object(module, "_detect_visio_plugin", return_value=(False, "unavailable")),
        ):
            for stage, backend, required in (
                ("figure_plan", "tikz", {"python"}),
                ("method", "tikz", {"python", "latex"}),
                ("method", "visio", {"python", "visio", "visio_plugin"}),
                ("experiments", "tikz", {"python", "matlab"}),
            ):
                with self.subTest(stage=stage, backend=backend):
                    report = module.run_doctor(None, stage, backend)
                    self.assertEqual(required, {item.name for item in report.items if item.required})

    def test_audit_detects_untraceable_abstract_number_and_missing_matlab(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)
            (paper_root / "matlabcode" / "main_figure.m").unlink()
            (paper_root / "main.tex").write_text(
                "\\begin{abstract}\n"
                "The method improves Macro F1 by 9.9 percentage points.\n"
                "\\end{abstract}\n",
                encoding="utf-8",
            )

            report = module.audit_project(paper_root, profile="submission")
            codes = {issue.code for issue in report.issues}

            self.assertTrue(report.blocked)
            self.assertIn("AUDIT_ABSTRACT_CLAIM_UNTRACEABLE", codes)
            self.assertIn("AUDIT_MATLAB_SOURCE_MISSING", codes)
            self.assertTrue(
                (paper_root / ".paper-plugin" / "final_audit_report.md").is_file()
            )

    def test_audit_blocks_when_final_delivery_artifacts_are_missing(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)

            report = module.audit_project(paper_root, profile="submission")
            codes = {issue.code for issue in report.issues}
            missing_objects = {
                issue.object_id
                for issue in report.issues
                if issue.code == "AUDIT_REQUIRED_ARTIFACT_MISSING"
            }

            self.assertTrue(report.blocked)
            self.assertIn("AUDIT_INPUT_NOT_LOCKED", codes)
            self.assertIn(".paper-plugin/evidence_ledger.jsonl", missing_objects)
            self.assertIn(".paper-plugin/artifact_manifest.json", missing_objects)
            self.assertIn("main.tex", missing_objects)
            self.assertIn("ref.bib", missing_objects)
            self.assertIn("main.pdf", missing_objects)
            self.assertIn("main.log", missing_objects)
            self.assertIn(
                ".paper-plugin/independent_review_report.md",
                missing_objects,
            )

    def test_audit_rejects_noneditable_method_and_non_matlab_numeric_sources(
        self,
    ) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)
            state_root = paper_root / ".paper-plugin"
            state_root.mkdir(exist_ok=True)
            (state_root / "artifact_manifest.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "artifacts": [
                            {
                                "artifact_id": "FIG-METHOD-001",
                                "kind": "method_diagram",
                                "source_path": "figures/method.png",
                                "export_paths": ["figures/method.pdf"],
                                "latex_path": "figures/method.pdf",
                                "source_sha256": "missing",
                            },
                            {
                                "artifact_id": "FIG-RESULT-001",
                                "kind": "numeric_figure",
                                "source_path": "figures/result.py",
                                "export_paths": ["figures/result.pdf"],
                                "latex_path": "figures/result.pdf",
                                "source_sha256": "missing",
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )

            report = module.audit_project(paper_root, profile="submission")
            codes = {issue.code for issue in report.issues}

            self.assertIn("AUDIT_METHOD_SOURCE_INVALID", codes)
            self.assertIn("AUDIT_MATLAB_SOURCE_INVALID", codes)

    def test_artifact_audit_accepts_editable_method_matlab_and_latex_sources(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory)
            state_root = paper_root / ".paper-plugin"
            state_root.mkdir()
            artifacts = []
            for artifact_id, kind, source, export in (
                ("FIG-TIKZ", "method_diagram", "figures/method.tex", "figures/method.pdf"),
                ("FIG-VISIO", "method_diagram", "figures/architecture.vsdx", "figures/architecture.pdf"),
                ("FIG-SCENE", "qualitative_figure", "matlabcode/scene.m", "figures/scene.pdf"),
                ("FIG-NUMERIC", "numeric_figure", "matlabcode/results.m", "figures/results.pdf"),
                ("TABLE-RESULT", "latex_table", "tables/results.tex", None),
            ):
                source_path = paper_root / source
                source_path.parent.mkdir(parents=True, exist_ok=True)
                source_path.write_text(artifact_id, encoding="utf-8")
                artifact = {
                    "artifact_id": artifact_id,
                    "kind": kind,
                    "source_path": source,
                    "source_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
                    "latex_path": export or source,
                }
                if export is not None:
                    export_path = paper_root / export
                    export_path.write_bytes(b"verified export")
                    artifact["export_paths"] = [export]
                    artifact["export_sha256"] = {
                        export: hashlib.sha256(export_path.read_bytes()).hexdigest()
                    }
                artifacts.append(artifact)
            manifest = state_root / "artifact_manifest.json"
            manifest.write_text(json.dumps({"artifacts": artifacts}), encoding="utf-8")
            self.assertEqual([], module._audit_artifact_manifest(paper_root))

            scene = artifacts[2]
            scene["source_path"] = "matlabcode/other.m"
            (paper_root / scene["source_path"]).write_text("FIG-SCENE", encoding="utf-8")
            table = artifacts[4]
            table["latex_path"] = "figures/method.pdf"
            manifest.write_text(json.dumps({"artifacts": artifacts}), encoding="utf-8")
            codes = {issue.code for issue in module._audit_artifact_manifest(paper_root)}
            self.assertEqual(
                {"AUDIT_MATLAB_SOURCE_NAME_MISMATCH", "AUDIT_ARTIFACT_LATEX_MAPPING_INVALID"},
                codes,
            )

    def test_audit_detects_undefined_latex_references(self) -> None:
        module = load_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)
            (paper_root / "main.log").write_text(
                "LaTeX Warning: There were undefined references.\n",
                encoding="utf-8",
            )

            report = module.audit_project(paper_root, profile="submission")
            codes = {issue.code for issue in report.issues}

            self.assertIn("AUDIT_LATEX_UNDEFINED_REFERENCE", codes)


class CommandLineTests(unittest.TestCase):
    def test_inventory_mixed_inputs_are_deduplicated_and_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            notes = root / "方法 说明.md"
            notes.write_text("原始材料", encoding="utf-8")
            (root / "metrics.CSV").touch()
            (root / ".paper-plugin").mkdir()
            (root / ".paper-plugin" / "stale.json").touch()
            before = set(root.rglob("*"))
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(MODULE_PATH), "inventory", str(root), str(notes)],
                capture_output=True, encoding="utf-8", check=True,
            )
            report = json.loads(result.stdout)
            self.assertEqual("listed", report["status"])
            self.assertEqual([str(notes.resolve())], report["materials"]["notes"]["paths"])
            self.assertEqual(1, report["materials"]["records"]["count"])
            self.assertEqual(before, set(root.rglob("*")))
            self.assertEqual("原始材料", notes.read_text(encoding="utf-8"))

    def test_inventory_reports_missing_input_and_preserves_valid_candidates(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index in range(21):
                (root / f"{index}.json").touch()
            missing = root / "missing.csv"
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(MODULE_PATH), "inventory", str(root), str(missing)],
                capture_output=True, encoding="utf-8",
            )
            self.assertEqual(4, result.returncode)
            report = json.loads(result.stdout)
            self.assertEqual("partial", report["status"])
            self.assertEqual(str(missing), report["issues"][0]["path"])
            self.assertTrue(report["materials"]["records"]["more"])
            self.assertEqual(21, report["materials"]["records"]["count"])

    def _run(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(MODULE_PATH), *arguments],
            cwd=REPO_ROOT,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
        )

    def test_help_lists_supported_commands(self) -> None:
        result = self._run("--help")

        self.assertEqual(0, result.returncode)
        for command in ("init", "validate", "lock", "status", "advance", "doctor", "audit"):
            self.assertIn(command, result.stdout)

    def test_validate_returns_zero_for_valid_input(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)

            result = self._run(
                "validate",
                str(paper_root),
                "--profile",
                "submission",
            )

            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn('"status": "pass"', result.stdout)
            expected = load_module().canonical_input_hash(paper_root / "paper_input.md")
            self.assertEqual(expected, json.loads(result.stdout)["input_hash"])

    def test_validate_returns_gate_exit_code_for_blocked_input(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(BLOCKED_ROOT, paper_root)

            result = self._run(
                "validate",
                str(paper_root),
                "--profile",
                "submission",
            )

            self.assertEqual(3, result.returncode)
            self.assertIn('"status": "blocked"', result.stdout)

    def test_lock_command_initializes_run_state(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)

            result = self._run(
                "lock",
                str(paper_root),
                "--confirm",
                "--profile",
                "submission",
            )

            self.assertEqual(0, result.returncode, result.stderr)
            self.assertTrue((paper_root / ".paper-plugin" / "run_state.json").is_file())
            self.assertIn('"input_hash"', result.stdout)

    def test_advance_returns_file_exit_code_when_stage_output_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            paper_root = Path(temporary_directory) / "paper"
            shutil.copytree(VALID_ROOT, paper_root)
            lock_result = self._run(
                "lock",
                str(paper_root),
                "--confirm",
                "--profile",
                "submission",
            )
            self.assertEqual(0, lock_result.returncode, lock_result.stderr)

            result = self._run(
                "advance",
                str(paper_root),
                "--stage",
                "evidence_ledger",
            )

            self.assertEqual(4, result.returncode)
            self.assertIn("STATE_STAGE_OUTPUT_MISSING", result.stderr)


if __name__ == "__main__":
    unittest.main()
