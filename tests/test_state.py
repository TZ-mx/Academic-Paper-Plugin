import hashlib
import importlib.util
import json
import shutil
import subprocess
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


def load_module():
    spec = importlib.util.spec_from_file_location("paper_plugin_state", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("无法加载 paper_plugin 模块")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class RunStateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.paper_root = Path(self.temporary_directory.name) / "paper"
        shutil.copytree(VALID_ROOT, self.paper_root)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def _lock_and_initialize(self, module):
        locked_hash = module.lock_paper_input(
            self.paper_root / "paper_input.md",
            confirmed=True,
            profile="submission",
        )
        return module.initialize_run_state(
            self.paper_root,
            locked_hash,
            profile="submission",
        )

    def test_prepare_is_idempotent_and_preserves_author_files(self) -> None:
        module = load_module()
        root = self.paper_root.parent / "新建稿件"
        entry = module.prepare_manuscript(root)
        self.assertEqual(set(module.TEMPLATE_FILES), {path.name for path in root.iterdir()})
        entry.write_text("Existing manuscript.", encoding="utf-8")
        bibliography = root / "ref.bib"
        bibliography.write_text("Existing references.", encoding="utf-8")
        self.assertEqual(entry, module.prepare_manuscript(root))
        module.initialize_paper_project(root)
        self.assertEqual("Existing manuscript.", entry.read_text(encoding="utf-8"))
        self.assertEqual("Existing references.", bibliography.read_text(encoding="utf-8"))
        self.assertEqual("main.tex", module.parse_paper_input(root / "paper_input.md").metadata["template_path"])

    def test_prepare_detects_ambiguous_entry_before_copying(self) -> None:
        module = load_module()
        self.assertEqual((self.paper_root / "template/main.tex").resolve(), module.prepare_manuscript(self.paper_root))
        (self.paper_root / "author.tex").write_text(r"\documentclass{article}", encoding="utf-8")
        with self.assertRaises(module.PaperPluginError) as error:
            module.prepare_manuscript(self.paper_root)
        self.assertEqual("TEMPLATE_AMBIGUOUS", error.exception.code)
        self.assertFalse((self.paper_root / "main.tex").exists())

    def test_opening_advances_together_and_hashes_only_its_sections(self) -> None:
        module = load_module()
        main = self.paper_root / "main.tex"
        shutil.copyfile(module.TEMPLATE_DIR / "main.tex", main)
        protocol = self.paper_root / "paper_input.md"
        protocol.write_text(protocol.read_text(encoding="utf-8").replace(
            '"template/main.tex"', '"main.tex"'
        ), encoding="utf-8")
        backlog = self.paper_root / ".paper-plugin/supplement_experiment_backlog.json"
        data = json.loads(backlog.read_text(encoding="utf-8"))
        self.assertEqual([], data["recommendations"])
        data["input_hash"] = module.canonical_input_hash(protocol)
        backlog.write_text(json.dumps(data), encoding="utf-8")
        self._lock_and_initialize(module)
        for key in module.STAGE_ORDER[3:module.STAGE_ORDER.index("title")]:
            path = self.paper_root / module.STAGE_OUTPUT_PATHS[key][0]
            record = {"claim_id": "CLM-A", "evidence_id": "EVD-A", "status": "verified"}
            if key == "citation_verification":
                record.update({
                    "cite_key": "CITE-A",
                    "verification_url": "https://doi.org/10.1145/3310194",
                    "verified_at": "2025-01-01",
                    "metadata_sha256": "a" * 64,
                    "uses": [{"claim": "Related Work", "location": "Abstract", "support": "background"}],
                })
            path.write_text(json.dumps(record), encoding="utf-8")
            module.advance_stage(self.paper_root, key)
        text = main.read_text(encoding="utf-8")
        for key, value in (
            ("title", r"\title{A verified title}"),
            ("abstract", r"\begin{abstract}Summary.\end{abstract}"),
            ("introduction", r"\section{Introduction}Problem and scope."),
        ):
            text = text.replace(module._section_source(text, key), value)
        main.write_text(text, encoding="utf-8")
        with self.assertRaises(module.PaperPluginError) as error:
            module.advance_stage(self.paper_root, "opening")
        self.assertEqual("STATE_STAGE_GATE_FAILED", error.exception.code)
        self.assertEqual("pending", module.get_run_status(self.paper_root)["stages"]["title"]["status"])
        text = text.replace(module._section_source(text, "related_work"), r"\section{Related Work}Evidence.")
        main.write_text(text, encoding="utf-8")
        module.advance_stage(self.paper_root, "opening")
        text = text.replace(module._section_source(text, "method"), r"\section{Method}Procedure.")
        main.write_text(text, encoding="utf-8")
        state = module.get_run_status(self.paper_root)
        self.assertTrue(all(state["stages"][key]["status"] == "passed" for key in module.OPENING))
        self.assertEqual("pending", state["stages"]["method"]["status"])
        main.write_text(text.replace("Summary.", "Updated."), encoding="utf-8")
        state = module.get_run_status(self.paper_root)
        self.assertEqual("passed", state["stages"]["title"]["status"])
        self.assertEqual("stale", state["stages"]["abstract"]["status"])

    def test_demo_requires_live_watermark_and_pending_placeholders(self) -> None:
        module = load_module()
        root = self.paper_root.parent / "demo"
        shutil.copytree(VALID_ROOT.parent / "incomplete-paper", root)
        digest = module.lock_paper_input(root / "paper_input.md", True, "draft")
        module.initialize_run_state(root, digest, "draft")
        module.initialize_demo_workspace(root)
        self.assertTrue(module.audit_project(root, "demo").blocked)
        tex = (r"\documentclass{article}" "\n" r"\input{.paper-plugin/demo-watermark.tex}" "\n"
               r"\begin{document}TBD: EXP-MAIN-001\end{document}")
        for case in (tex.replace(r"\input", r"%\input"), tex.replace("001", "002"),
                     tex.replace("TBD:", r"Accuracy reached 90\%. TBD:")):
            (root / "main.tex").write_text(case, encoding="utf-8")
            self.assertTrue(module.audit_project(root, "demo").blocked)
        (root / "main.tex").write_text(tex, encoding="utf-8")
        report = module.audit_project(root, "demo")
        self.assertEqual("pass", report.status, report.issues)
        with self.assertRaises(module.PaperPluginError):
            module.finalize_demo_workspace(root)

    def test_review_closure_and_build_proof(self) -> None:
        module = load_module()
        root = self.paper_root
        self._lock_and_initialize(module)
        review = root / ".paper-plugin/independent_review_report.md"
        changes = root / ".paper-plugin/correction_report.md"
        review.write_text("x", encoding="utf-8")
        with self.assertRaises(module.PaperPluginError):
            module._check_review(root, "independent_review")
        review.write_text("REV-1 [major] Abstract lacks a unit.", encoding="utf-8")
        for line in ("No changes", "REV-2 [resolved] Updated.", "REV-1 [open] Still missing."):
            changes.write_text(line, encoding="utf-8")
            with self.assertRaises(module.PaperPluginError):
                module._check_review(root, "correction")
        review.write_text("无问题", encoding="utf-8")
        changes.write_text("无修改", encoding="utf-8")
        module._check_review(root, "correction")
        (root / "main.log").write_text("oops", encoding="utf-8")
        self.assertIn("AUDIT_LATEX_OUTPUT_MISSING", {issue.code for issue in module._audit_latex_log(root)})

    @unittest.skipUnless(shutil.which("pdflatex") and shutil.which("bibtex"), "需要 TeX Live 和 BibTeX")
    def test_submission_from_draft_through_delivery(self) -> None:
        module = load_module()
        root = self.paper_root
        work = root / ".paper-plugin"
        protocol = root / "paper_input.md"
        for name in module.TEMPLATE_FILES:
            shutil.copyfile(module.TEMPLATE_DIR / name, root / name)
        protocol.write_text(protocol.read_text(encoding="utf-8").replace(
            '"template/main.tex"', '"main.tex"'), encoding="utf-8")
        backlog = root / module.BACKLOG_PATH
        data = json.loads(backlog.read_text(encoding="utf-8"))
        data["input_hash"] = module.canonical_input_hash(protocol)
        backlog.write_text(json.dumps(data), encoding="utf-8")

        def lock(profile):
            digest = module.lock_paper_input(protocol, confirmed=True, profile=profile)
            return module.initialize_or_merge_run_state(root, digest, profile)

        def write(name, record):
            (work / name).write_text(json.dumps(record), encoding="utf-8")

        def advance(key):
            return module.advance_stage(root, key)

        def compile_paper():
            latex = ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"]
            for command in (latex, ["bibtex", "main"], latex, latex):
                run = subprocess.run(command, cwd=root, capture_output=True, timeout=60)
                self.assertEqual(0, run.returncode, run.stdout[-1500:])

        state = lock("draft")
        self.assertEqual("evidence_ledger", module._brief_status(root, state)["next_stage"])
        write("evidence_ledger.jsonl", {
            "evidence_id": "EVD-1", "experiment_id": "EXP-MAIN-001", "metric_id": "MET-F1-MACRO",
            "status": "verified", "source_path": "results/main.json",
            "source_sha256": hashlib.sha256((root / "results/main.json").read_bytes()).hexdigest(),
        })
        advance("evidence_ledger")
        state = lock("submission")
        self.assertEqual("passed", state["stages"]["evidence_ledger"]["status"])
        (root / "ref.bib").write_text(
            "@article{fixture,author={A. Example},title={Test fixture},journal={Test},year={2024}}\n",
            encoding="utf-8")
        bib, _ = module._reference_check(root, 30, formal=False)
        write("citation_ledger.jsonl", {
            "cite_key": "fixture", "status": "verified", "verification_url": "https://example.org/fixture",
            "verified_at": "2025-01-01", "metadata_sha256": bib["metadata_sha256"]["fixture"],
            "uses": [{"claim": "CLM-001", "location": "Section I", "support": "background"}],
        })
        advance("citation_verification")
        write("claim_ledger.jsonl", {"claim_id": "CLM-001", "evidence_ids": ["EVD-1"]})
        advance("claim_ledger")
        document = module.parse_paper_input(protocol)
        self.assertEqual([], module._audit_ledgers(root, document))
        document.tables["claims"][0]["实验证据"] = "EXP-OTHER"
        document.tables["claims"][0]["允许章节"] = "Experiments"
        self.assertIn("AUDIT_CLAIM_EVIDENCE_INVALID", {i.code for i in module._audit_ledgers(root, document)})
        self.assertNotIn("2.4", module._abstract_claim_numbers(document.tables["claims"]))
        for key in ("terminology_ledger", "story", "section_contracts"):
            write(key + ".json", {"scope": "EXP-MAIN-001"})
            advance(key)
        main = root / "main.tex"
        text = main.read_text(encoding="utf-8")
        for key, value in {
            "title": r"\title{A Workflow Test}", "compliance": r"\author{A. Example}",
            "abstract": r"\begin{abstract}Macro F1 improved by 2.4 points.\end{abstract}",
            "introduction": r"\section{Introduction}Problem.", "related_work": r"\section{Related Work}\cite{fixture}.",
            "method": r"\section{Method}Procedure.", "experiments": r"\section{Results}\input{table.tex}",
            "discussion": r"\section{Discussion}Scope.", "conclusion": r"\section{Conclusion}Summary.",
        }.items():
            text = text.replace(module._section_source(text, key), value)
        main.write_text(text.replace("Replace these terms", "Sensing").replace("Replace this sentence", "Test"),
                        encoding="utf-8")
        advance("opening")
        table = root / "table.tex"
        table.write_text(r"\begin{tabular}{lr}Macro F1 & 81.25\end{tabular}", encoding="utf-8")
        artifact = {"artifact_id": "TABLE-1", "kind": "latex_table"}
        write("artifact_plan.json", {"artifacts": [artifact]})
        artifact.update(source_path="table.tex", latex_path="table.tex",
                        source_sha256=hashlib.sha256(table.read_bytes()).hexdigest())
        write("artifact_manifest.json", {"artifacts": [artifact]})
        for key in module.STAGE_ORDER[module.STAGE_ORDER.index("figure_plan"):module.STAGE_ORDER.index("latex_compile")]:
            advance(key)
        compile_paper()
        snapshots = work / "builds/pre_review"
        snapshots.mkdir(parents=True)
        for name in ("main.pdf", "main.log"):
            shutil.copy2(root / name, snapshots / name)
        advance("latex_compile")
        (work / "independent_review_report.md").write_text(
            "REV-1 [major] Abstract lacks a unit.", encoding="utf-8")
        advance("independent_review")
        main.write_text(main.read_text(encoding="utf-8").replace("2.4 points", "2.4 percentage points"), encoding="utf-8")
        (work / "correction_report.md").write_text(
            "REV-1 [resolved] Checked percentage points against the result table.", encoding="utf-8")
        advance("correction")
        self.assertIn("AUDIT_LATEX_BUILD_STALE", {i.code for i in module.audit_project(root, "submission").issues})
        compile_paper()
        for attempt in range(2):
            report = module.audit_project(root, "submission")
            self.assertEqual("pass", report.status, report.issues)
            advance("final_review")
            manifest = module.write_delivery_manifest(root)
            files = json.loads(manifest.read_text(encoding="utf-8"))["files"]
            self.assertIn("table.tex", [item["path"] for item in files])
            if attempt == 0:
                write(manifest.name, {"files": files[:1]})
                with self.assertRaises(module.PaperPluginError):
                    advance("delivery")
                module.write_delivery_manifest(root)
            state = advance("delivery")
            self.assertEqual("complete", module._brief_status(root, state)["action"])
        table.write_text("Changed after audit", encoding="utf-8")
        state = module.get_run_status(root)
        self.assertEqual("stale", state["stages"]["final_review"]["status"])
        self.assertEqual("pending", state["stages"]["delivery"]["status"])

    def test_initialize_marks_input_stages_passed(self) -> None:
        module = load_module()

        state = self._lock_and_initialize(module)

        self.assertEqual("passed", state["stages"]["intake"]["status"])
        self.assertEqual("passed", state["stages"]["input_validation"]["status"])
        self.assertEqual("passed", state["stages"]["input_lock"]["status"])
        self.assertEqual("pending", state["stages"]["evidence_ledger"]["status"])
        self.assertTrue((self.paper_root / ".paper-plugin" / "run_state.json").is_file())

    def test_unknown_stage_is_rejected(self) -> None:
        module = load_module()
        self._lock_and_initialize(module)

        with self.assertRaises(module.PaperPluginError) as context:
            module.advance_stage(self.paper_root, "invented-stage")

        self.assertEqual("STATE_STAGE_UNKNOWN", context.exception.code)

    def test_stage_cannot_skip_unpassed_upstream(self) -> None:
        module = load_module()
        self._lock_and_initialize(module)

        with self.assertRaises(module.PaperPluginError) as context:
            module.advance_stage(self.paper_root, "method")

        self.assertEqual("STATE_UPSTREAM_NOT_PASSED", context.exception.code)

    def test_stage_cannot_advance_without_required_output(self) -> None:
        module = load_module()
        self._lock_and_initialize(module)

        with self.assertRaises(module.PaperPluginError) as context:
            module.advance_stage(self.paper_root, "evidence_ledger")

        self.assertEqual("STATE_STAGE_OUTPUT_MISSING", context.exception.code)

    def test_stage_advances_and_records_output_hash(self) -> None:
        module = load_module()
        self._lock_and_initialize(module)
        ledger_path = self.paper_root / ".paper-plugin" / "evidence_ledger.jsonl"
        ledger_path.write_text(
            '{"evidence_id":"EVD-001","status":"verified"}\n',
            encoding="utf-8",
        )

        state = module.advance_stage(self.paper_root, "evidence_ledger")

        self.assertEqual("passed", state["stages"]["evidence_ledger"]["status"])
        self.assertRegex(
            state["stages"]["evidence_ledger"]["output_hash"],
            r"^[0-9a-f]{64}$",
        )

    def test_changed_stage_output_invalidates_that_stage_and_downstream(self) -> None:
        module = load_module()
        self._lock_and_initialize(module)
        ledger_path = self.paper_root / ".paper-plugin" / "evidence_ledger.jsonl"
        ledger_path.write_text(
            '{"evidence_id":"EVD-001","status":"verified"}\n',
            encoding="utf-8",
        )
        module.advance_stage(self.paper_root, "evidence_ledger")
        ledger_path.write_text(
            '{"evidence_id":"EVD-001","status":"changed"}\n',
            encoding="utf-8",
        )

        state = module.get_run_status(self.paper_root)

        self.assertEqual("stale", state["stages"]["evidence_ledger"]["status"])
        self.assertEqual(
            "阶段产物缺失或哈希变化",
            state["stages"]["evidence_ledger"]["blocking_reason"],
        )
        self.assertEqual("pending", state["stages"]["claim_ledger"]["status"])

    def test_modified_locked_input_invalidates_downstream_and_blocks_advance(self) -> None:
        module = load_module()
        self._lock_and_initialize(module)
        input_path = self.paper_root / "paper_input.md"
        input_path.write_text(
            input_path.read_text(encoding="utf-8") + "\n作者修改\n",
            encoding="utf-8",
        )

        with self.assertRaises(module.PaperPluginError) as context:
            module.advance_stage(self.paper_root, "evidence_ledger")

        self.assertEqual("STATE_INPUT_HASH_MISMATCH", context.exception.code)
        state = json.loads(
            (self.paper_root / ".paper-plugin" / "run_state.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual("stale", state["stages"]["input_lock"]["status"])
        self.assertEqual("pending", state["stages"]["evidence_ledger"]["status"])

    def test_experiment_update_keeps_method_stage_passed(self) -> None:
        module = load_module()
        state = self._lock_and_initialize(module)
        state["stages"]["method"]["status"] = "passed"
        state["stages"]["experiments"]["status"] = "passed"
        module._write_json(
            self.paper_root / ".paper-plugin" / "run_state.json",
            state,
        )
        input_path = self.paper_root / "paper_input.md"
        text = input_path.read_text(encoding="utf-8")
        input_path.write_text(
            text.replace("results/main.json", "results/main-v2.json"),
            encoding="utf-8",
        )

        refreshed = module.get_run_status(self.paper_root)

        self.assertEqual("passed", refreshed["stages"]["method"]["status"])
        self.assertEqual("stale", refreshed["stages"]["experiments"]["status"])
        self.assertEqual("pending", refreshed["stages"]["abstract"]["status"])

    def test_same_path_result_replacement_invalidates_and_relock_preserves_method(self) -> None:
        module = load_module()
        state = self._lock_and_initialize(module)
        method_path = self.paper_root / "main.tex"
        method_path.write_text(
            "% <paper-plugin:method>\nVerified method section.\n% </paper-plugin:method>\n",
            encoding="utf-8",
        )
        state["stages"]["method"]["status"] = "passed"
        state["stages"]["method"]["output_hash"] = module._stage_output_hash(
            self.paper_root,
            "method",
        )
        module._write_json(self.paper_root / ".paper-plugin" / "run_state.json", state)
        result_path = self.paper_root / "results" / "main.json"
        result_path.write_text('{"macro_f1": 0.99}\n', encoding="utf-8")

        stale = module.get_run_status(self.paper_root)

        self.assertTrue(stale["input_changed"])
        self.assertIn("results/main.json", stale["changed_external_paths"])
        self.assertEqual("passed", stale["stages"]["method"]["status"])

        locked_hash = module.lock_paper_input(
            self.paper_root / "paper_input.md",
            confirmed=True,
            profile="submission",
        )
        merged = module.initialize_or_merge_run_state(
            self.paper_root,
            locked_hash,
            profile="submission",
        )

        self.assertEqual("passed", merged["stages"]["method"]["status"])
        self.assertIn("experiments", merged["changed_components"])


if __name__ == "__main__":
    unittest.main()
