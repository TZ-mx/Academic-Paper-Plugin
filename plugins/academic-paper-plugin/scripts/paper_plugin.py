import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from http.client import HTTPException
from urllib.parse import quote
from urllib.request import Request, urlopen
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


DEFAULT_REFERENCE_COUNT = 30

REQUIRED_METADATA = (
    "schema_version",
    "project_id",
    "working_title",
    "paper_root",
    "target_venue",
    "template_path",
    "paper_language",
    "paper_type",
    "target_length_words",
    "generated_by",
    "input_status",
    "readiness_level",
    "updated_at",
    "locked_at",
    "locked_hash",
)

REQUIRED_SECTIONS = (
    "1. 论文目标与投稿约束",
    "2. 研究问题与任务定义",
    "3. 术语、缩写与符号",
    "4. 方法模块",
    "5. 候选贡献点",
    "6. 指标定义",
    "7. 实验登记",
    "8. 主张登记",
    "9. 图像、视频与绘图素材",
    "10. 已有工作与检索计划",
    "11. 未知信息",
    "12. 禁止推断事项",
    "13. 实验完备性审查",
    "14. 待补实验清单",
    "15. 输入冲突与作者确认记录",
)

TABLE_SPECS = {
    "methods": ("4. 方法模块", "method_id"),
    "contributions": ("5. 候选贡献点", "contribution_id"),
    "metrics": ("6. 指标定义", "metric_id"),
    "experiments": ("7. 实验登记", "experiment_id"),
    "claims": ("8. 主张登记", "claim_id"),
    "assets": ("9. 图像、视频与绘图素材", "asset_id"),
    "citation_seeds": ("10. 已有工作与检索计划", "citation_seed_id"),
    "unknowns": ("11. 未知信息", "unknown_id"),
    "no_inference_rules": ("12. 禁止推断事项", "no_inference_id"),
    "readiness_reviews": ("13. 实验完备性审查", "review_id"),
    "supplement_backlog": ("14. 待补实验清单", "recommendation_id"),
    "conflicts": ("15. 输入冲突与作者确认记录", "conflict_id"),
    "confirmations": ("15. 输入冲突与作者确认记录", "confirmation_id"),
}

REQUIRED_TABLE_HEADERS = {
    "methods": {"method_id", "模块名称", "目的", "实现路径"},
    "contributions": {"contribution_id", "候选贡献", "状态", "关联主张"},
    "metrics": {"metric_id", "指标名称", "优劣方向", "计算来源"},
    "experiments": {
        "experiment_id",
        "实验名称",
        "类型",
        "研究目的",
        "状态",
        "配置路径",
        "原始结果路径",
        "结果生成脚本",
        "指标",
        "支持主张",
    },
    "claims": {"claim_id", "主张", "状态", "实验证据", "允许章节"},
    "unknowns": {"unknown_id", "未知内容", "阻断对象", "是否允许其他部分继续"},
    "readiness_reviews": {"review_id", "输入哈希", "结论", "生成时间"},
    "supplement_backlog": {"recommendation_id", "等级", "决策", "映射实验", "理由"},
    "conflicts": {"conflict_id", "对象", "状态", "采用值与理由", "确认时间"},
    "confirmations": {"confirmation_id", "确认内容", "确认者", "确认时间"},
}

ID_PATTERNS = {
    "method_id": re.compile(r"^MTH-[A-Z0-9][A-Z0-9-]*$"),
    "contribution_id": re.compile(r"^CONTRIB-[A-Z0-9][A-Z0-9-]*$"),
    "metric_id": re.compile(r"^MET-[A-Z0-9][A-Z0-9-]*$"),
    "experiment_id": re.compile(r"^EXP-[A-Z0-9][A-Z0-9-]*$"),
    "claim_id": re.compile(r"^CLM-[A-Z0-9][A-Z0-9-]*$"),
    "asset_id": re.compile(r"^AST-[A-Z0-9][A-Z0-9-]*$"),
    "citation_seed_id": re.compile(r"^CSEED-[A-Z0-9][A-Z0-9-]*$"),
    "unknown_id": re.compile(r"^UNK-[A-Z0-9][A-Z0-9-]*$"),
    "no_inference_id": re.compile(r"^NOINF-[A-Z0-9][A-Z0-9-]*$"),
    "review_id": re.compile(r"^REVIEW-[A-Z0-9][A-Z0-9-]*$"),
    "recommendation_id": re.compile(r"^EXPREC-[A-Z0-9][A-Z0-9-]*$"),
    "conflict_id": re.compile(r"^CONFLICT-[A-Z0-9][A-Z0-9-]*$"),
    "confirmation_id": re.compile(r"^CONFIRM-[A-Z0-9][A-Z0-9-]*$"),
}

REFERENCE_PATTERN = re.compile(
    r"\b(?:MTH|CONTRIB|MET|EXP|CLM|AST|CSEED|UNK|NOINF|REVIEW|EXPREC|"
    r"CONFLICT|CONFIRM)"
    r"-[A-Z0-9][A-Z0-9-]*\b"
)

MISSING_VALUES = {"", "无", "none", "null", "n/a", "na", "-"}
LOCAL_PATH_FIELDS = {
    "methods": ("实现路径",),
    "metrics": ("计算来源",),
    "assets": ("路径或来源",),
}
VERIFIED_EXPERIMENT_PATH_FIELDS = ("配置路径", "原始结果路径", "结果生成脚本")
BACKLOG_PATH = ".paper-plugin/supplement_experiment_backlog.json"
OPENING = ("title", "abstract", "introduction", "related_work")
WRITING_STAGES = (*OPENING, "method", "experiments", "discussion", "conclusion", "compliance")
TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "assets" / "latex-templates" / "ieee-journal"
TEMPLATE_FILES = ("IEEEtran.cls", "IEEEtran_test.bst", "ref.bib", "main.tex")
STAGE_ORDER = (
    "intake",
    "input_validation",
    "input_lock",
    "evidence_ledger",
    "citation_verification",
    "claim_ledger",
    "terminology_ledger",
    "story",
    "section_contracts",
    *OPENING,
    "figure_plan",
    "method",
    "experiments",
    "discussion",
    "conclusion",
    "compliance",
    "assembly",
    "polish",
    "latex_compile",
    "independent_review",
    "correction",
    "final_review",
    "delivery",
)
STAGE_OUTPUT_PATHS = {
    "evidence_ledger": (".paper-plugin/evidence_ledger.jsonl",),
    "citation_verification": (".paper-plugin/citation_ledger.jsonl",),
    "claim_ledger": (".paper-plugin/claim_ledger.jsonl",),
    "terminology_ledger": (".paper-plugin/terminology_ledger.json",),
    "story": (".paper-plugin/story.json",),
    "section_contracts": (".paper-plugin/section_contracts.json",),
    "figure_plan": (".paper-plugin/artifact_plan.json",),
    **{stage: ("main.tex",) for stage in WRITING_STAGES},
    "assembly": ("main.tex",),
    "polish": ("main.tex",),
    "latex_compile": (
        ".paper-plugin/builds/pre_review/main.pdf",
        ".paper-plugin/builds/pre_review/main.log",
    ),
    "independent_review": (".paper-plugin/independent_review_report.md",),
    "correction": (
        "main.tex",
        ".paper-plugin/correction_report.md",
    ),
    "final_review": (
        ".paper-plugin/final_audit_report.md",
        ".paper-plugin/final_audit_attestation.json",
        "main.tex",
        "ref.bib",
        "main.pdf",
        "main.log",
    ),
    "delivery": (".paper-plugin/delivery_manifest.json",),
}
STAGE_INPUT_COMPONENTS = {
    "evidence_ledger": {
        "methods",
        "contributions",
        "metrics",
        "experiments",
        "claims",
        "assets",
    },
    "claim_ledger": {"contributions", "experiments", "claims"},
    "terminology_ledger": {"terms", "methods", "metrics"},
    "citation_verification": {"claims", "citation_seeds"},
    "story": {"metadata", "contributions", "claims", "experiments"},
    "section_contracts": {"metadata", "contributions", "claims", "unknowns"},
    "figure_plan": {"methods", "experiments", "assets"},
    "method": {"metadata", "methods", "terms"},
    "experiments": {"experiments", "metrics", "claims"},
    "discussion": {"experiments", "claims", "no_inference_rules"},
    "related_work": {"methods", "claims", "citation_seeds"},
    "introduction": {"contributions", "claims", "experiments"},
    "abstract": {"contributions", "claims", "experiments"},
    "title": {"metadata", "contributions"},
    "conclusion": {"contributions", "claims", "experiments"},
    "compliance": {"metadata", "unknowns", "conflicts"},
    "assembly": {"metadata", "assets", "citation_seeds"},
    "polish": {
        "metadata",
        "methods",
        "contributions",
        "experiments",
        "claims",
        "citation_seeds",
    },
    "latex_compile": {"metadata", "assets"},
    "independent_review": {
        "methods",
        "contributions",
        "experiments",
        "claims",
        "citation_seeds",
    },
    "correction": {
        "methods",
        "contributions",
        "experiments",
        "claims",
        "citation_seeds",
    },
    "final_review": {
        "methods",
        "contributions",
        "experiments",
        "claims",
        "citation_seeds",
        "assets",
    },
    "delivery": {"metadata", "assets"},
}
# 任务输入、输出和适用边界限定整篇论文的证据和表述。
for _stage_id in STAGE_ORDER[3:]:
    STAGE_INPUT_COMPONENTS[_stage_id].add("task")
for _stage_id in ("evidence_ledger", "claim_ledger", "story", "section_contracts",
                  "experiments", "discussion", "independent_review", "correction"):
    STAGE_INPUT_COMPONENTS[_stage_id].update({"readiness_reviews", "supplement_backlog"})


@dataclass
class ValidationIssue:
    code: str
    message: str
    severity: str = "error"
    object_id: str | None = None
    field: str | None = None


@dataclass
class ValidationReport:
    status: str
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return any(issue.severity == "error" for issue in self.issues)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "blocked": self.blocked,
            "issues": [asdict(issue) for issue in self.issues],
        }


@dataclass
class PaperInputDocument:
    path: Path
    metadata: dict[str, Any]
    sections: dict[str, str]
    tables: dict[str, list[dict[str, str]]]
    table_headers: dict[str, list[str]]


class PaperInputError(ValueError):
    pass


class PaperPluginError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@contextmanager
def _project_lock(paper_root: Path):
    lock_directory = paper_root.resolve() / ".paper-plugin"
    lock_directory.mkdir(parents=True, exist_ok=True)
    lock_path = lock_directory / "controller.lock"
    handle = lock_path.open("a+b")
    handle.seek(0, 2)
    if handle.tell() == 0:
        handle.write(b"0")
        handle.flush()
    deadline = time.monotonic() + 10
    acquired = False
    try:
        while time.monotonic() < deadline:
            try:
                handle.seek(0)
                if platform.system() == "Windows":
                    import msvcrt

                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                acquired = True
                break
            except OSError:
                time.sleep(0.05)
        if not acquired:
            raise PaperPluginError(
                "STATE_LOCK_TIMEOUT",
                "另一个控制器进程正在修改项目状态",
            )
        yield
    finally:
        if acquired:
            handle.seek(0)
            if platform.system() == "Windows":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        handle.close()


@dataclass
class DoctorItem:
    name: str
    available: bool
    required: bool
    details: str


@dataclass
class DoctorReport:
    items: list[DoctorItem]

    @property
    def blocked(self) -> bool:
        return any(item.required and not item.available for item in self.items)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": "blocked" if self.blocked else "pass",
            "blocked": self.blocked,
            "items": [asdict(item) for item in self.items],
        }


@dataclass
class AuditReport:
    status: str
    issues: list[ValidationIssue] = field(default_factory=list)
    references: dict[str, Any] = field(default_factory=dict)

    @property
    def blocked(self) -> bool:
        return any(issue.severity == "error" for issue in self.issues)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "blocked": self.blocked,
            "issues": [asdict(issue) for issue in self.issues],
            "references": self.references,
        }


def _parse_scalar(value: str) -> Any:
    normalized = value.strip()
    if normalized == "null":
        return None
    if normalized.startswith('"') and normalized.endswith('"'):
        return json.loads(normalized)
    if re.fullmatch(r"-?\d+", normalized):
        return int(normalized)
    return normalized


def _parse_front_matter(text: str) -> tuple[dict[str, Any], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise PaperInputError("paper_input.md 缺少 YAML Front Matter 起始标记")
    try:
        end_index = next(
            index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"
        )
    except StopIteration as exc:
        raise PaperInputError("paper_input.md 缺少 YAML Front Matter 结束标记") from exc

    metadata: dict[str, Any] = {}
    for line in lines[1:end_index]:
        if not line.strip():
            continue
        if ":" not in line:
            raise PaperInputError(f"无法解析 Front Matter 行：{line}")
        key, value = line.split(":", maxsplit=1)
        normalized_key = key.strip()
        if not normalized_key:
            raise PaperInputError(f"Front Matter 字段名为空：{line}")
        if normalized_key in metadata:
            raise PaperInputError(f"Front Matter 字段重复：{normalized_key}")
        metadata[normalized_key] = _parse_scalar(value)
    return metadata, "\n".join(lines[end_index + 1 :])


def _parse_sections(body: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in body.splitlines():
        match = re.match(r"^# ([^#].*)$", line)
        if match:
            current = match.group(1).strip()
            if current in sections:
                raise PaperInputError(f"一级章节重复：{current}")
            sections[current] = []
            continue
        if current is not None:
            sections[current].append(line)
    return {name: "\n".join(lines).strip() for name, lines in sections.items()}


def _split_table_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def _parse_tables(section: str) -> list[list[dict[str, str]]]:
    lines = section.splitlines()
    tables: list[list[dict[str, str]]] = []
    index = 0
    while index < len(lines):
        if not lines[index].lstrip().startswith("|"):
            index += 1
            continue
        block: list[str] = []
        while index < len(lines) and lines[index].lstrip().startswith("|"):
            block.append(lines[index])
            index += 1
        if len(block) < 2:
            continue
        header = _split_table_row(block[0])
        separator = _split_table_row(block[1])
        if len(header) != len(separator) or not _is_separator_row(separator):
            continue
        rows: list[dict[str, str]] = []
        for line in block[2:]:
            cells = _split_table_row(line)
            if len(cells) != len(header):
                raise PaperInputError(f"Markdown 表格列数不一致：{line}")
            rows.append(dict(zip(header, cells)))
        tables.append(rows)
    return tables


def _find_named_table(section: str, id_field: str) -> tuple[list[dict[str, str]], list[str]]:
    for table in _parse_tables(section):
        if not table:
            continue
        if id_field in table[0]:
            return table, list(table[0])
    # 空表没有数据行，需要直接读取表头。
    lines = section.splitlines()
    for index in range(len(lines) - 1):
        if not lines[index].lstrip().startswith("|"):
            continue
        header = _split_table_row(lines[index])
        separator = _split_table_row(lines[index + 1])
        if id_field in header and len(header) == len(separator) and _is_separator_row(separator):
            return [], header
    return [], []


def parse_paper_input(path: Path) -> PaperInputDocument:
    normalized_path = path.resolve()
    try:
        text = normalized_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise PaperInputError("paper_input.md 不是有效 UTF-8 文件") from exc
    metadata, body = _parse_front_matter(text)
    sections = _parse_sections(body)
    tables: dict[str, list[dict[str, str]]] = {}
    table_headers: dict[str, list[str]] = {}
    for table_name, (section_name, id_field) in TABLE_SPECS.items():
        rows, headers = _find_named_table(sections.get(section_name, ""), id_field)
        tables[table_name] = rows
        table_headers[table_name] = headers
    return PaperInputDocument(
        path=normalized_path,
        metadata=metadata,
        sections=sections,
        tables=tables,
        table_headers=table_headers,
    )


def _issue(
    issues: list[ValidationIssue],
    code: str,
    message: str,
    object_id: str | None = None,
    field_name: str | None = None,
) -> None:
    issues.append(
        ValidationIssue(
            code=code,
            message=message,
            object_id=object_id,
            field=field_name,
        )
    )


def _validate_metadata(document: PaperInputDocument, issues: list[ValidationIssue]) -> None:
    for field_name in REQUIRED_METADATA:
        if field_name not in document.metadata:
            _issue(
                issues,
                "INPUT_REQUIRED_FIELD_MISSING",
                f"Front Matter 缺少必填字段：{field_name}",
                field_name=field_name,
            )
    if document.metadata.get("schema_version") != "2.0":
        _issue(
            issues,
            "INPUT_SCHEMA_VERSION_UNSUPPORTED",
            "当前仅支持 schema_version 2.0",
            field_name="schema_version",
        )
    if document.metadata.get("input_status") not in {
        "draft",
        "review_required",
        "confirmed",
        "locked",
    }:
        _issue(
            issues,
            "INPUT_STATUS_INVALID",
            "input_status 必须是 draft、review_required、confirmed 或 locked",
            field_name="input_status",
        )
    if document.metadata.get("readiness_level") not in {
        "planning",
        "draft_ready",
        "submission_ready",
    }:
        _issue(
            issues,
            "INPUT_READINESS_LEVEL_INVALID",
            "readiness_level 必须是 planning、draft_ready 或 submission_ready",
            field_name="readiness_level",
        )
    if document.metadata.get("paper_language") not in {"en", "zh-CN"}:
        _issue(
            issues,
            "INPUT_LANGUAGE_INVALID",
            "paper_language 必须是 en 或 zh-CN",
            field_name="paper_language",
        )
    if not re.fullmatch(r"PAPER-[A-Z0-9][A-Z0-9-]*", str(document.metadata.get("project_id", ""))):
        _issue(
            issues,
            "INPUT_PROJECT_ID_INVALID",
            "project_id 必须符合 PAPER-* 规则",
            field_name="project_id",
        )
    target_count = document.metadata.get("target_reference_count", DEFAULT_REFERENCE_COUNT)
    if type(target_count) is not int or target_count <= 0:
        _issue(issues, "INPUT_REFERENCE_COUNT_INVALID", "target_reference_count 必须是正整数",
               field_name="target_reference_count")
    target_length = document.metadata.get("target_length_words")
    if not isinstance(target_length, int) or isinstance(target_length, bool) or target_length <= 0:
        _issue(
            issues,
            "INPUT_TARGET_LENGTH_INVALID",
            "target_length_words 必须是正整数",
            field_name="target_length_words",
        )


def _validate_sections(document: PaperInputDocument, issues: list[ValidationIssue]) -> None:
    for section_name in REQUIRED_SECTIONS:
        if section_name not in document.sections:
            _issue(
                issues,
                "INPUT_REQUIRED_SECTION_MISSING",
                f"缺少固定章节：{section_name}",
                field_name=section_name,
            )


def _validate_table_contracts(
    document: PaperInputDocument,
    profile: str,
    issues: list[ValidationIssue],
) -> None:
    for table_name, required_headers in REQUIRED_TABLE_HEADERS.items():
        headers = set(document.table_headers.get(table_name, []))
        if not headers:
            _issue(
                issues,
                "INPUT_REQUIRED_TABLE_MISSING",
                f"缺少规范表格：{table_name}",
                field_name=table_name,
            )
            continue
        missing_headers = sorted(required_headers - headers)
        if missing_headers:
            _issue(
                issues,
                "INPUT_TABLE_HEADER_INVALID",
                f"表格 {table_name} 缺少列：{', '.join(missing_headers)}",
                field_name=table_name,
            )

    if profile == "planning":
        return
    for table_name in ("methods", "contributions", "metrics", "experiments", "claims"):
        if document.tables.get(table_name):
            continue
        _issue(
            issues,
            "INPUT_EMPIRICAL_OBJECT_MISSING",
            f"{profile} 配置要求至少登记一个 {table_name} 对象",
            field_name=table_name,
        )
    if not document.tables.get("confirmations"):
        _issue(
            issues,
            "INPUT_AUTHOR_CONFIRMATION_MISSING",
            "进入 Demo 或投稿流程前必须保留至少一条作者确认记录",
            field_name="confirmations",
        )


def _split_ids(value: str, prefix: str) -> set[str]:
    return {
        item
        for item in REFERENCE_PATTERN.findall(value or "")
        if item.startswith(prefix)
    }


def _validate_scope_eligibility(
    document: PaperInputDocument,
    profile: str,
    issues: list[ValidationIssue],
) -> None:
    unsupported_types = {
        "review",
        "systematic-review",
        "narrative-review",
        "humanities",
        "essay",
        "commentary",
        "theoretical-only",
    }
    paper_type = str(document.metadata.get("paper_type", "")).strip().lower()
    if paper_type in unsupported_types:
        _issue(
            issues,
            "INPUT_SCOPE_UNSUPPORTED",
            "当前版本仅支持具有可复核实验、计算、仿真或系统验证的理工科研究论文",
            field_name="paper_type",
        )
    if profile == "planning":
        return

    typed_fields = (
        ("methods", "支持主张", "CLM-"),
        ("methods", "验证实验", "EXP-"),
        ("contributions", "关联主张", "CLM-"),
        ("experiments", "指标", "MET-"),
        ("experiments", "支持主张", "CLM-"),
        ("claims", "实验证据", "EXP-"),
        ("claims", "文献证据", "CSEED-"),
    )
    for table_name, field_name, prefix in typed_fields:
        _, id_field = TABLE_SPECS[table_name]
        for row in document.tables[table_name]:
            for referenced_id in REFERENCE_PATTERN.findall(row.get(field_name, "")):
                if referenced_id.startswith(prefix):
                    continue
                _issue(
                    issues,
                    "INPUT_REFERENCE_TYPE_INVALID",
                    f"字段 {field_name} 只能引用 {prefix}*，不能引用 {referenced_id}",
                    object_id=row.get(id_field),
                    field_name=field_name,
                )

    active_experiments = [
        row for row in document.tables["experiments"]
        if row.get("状态") not in {"retired", "excluded", "superseded"}
    ]
    active_claims = [
        row for row in document.tables["claims"]
        if row.get("状态") not in {"retired", "withdrawn", "superseded"}
    ]
    if not active_experiments or not active_claims:
        _issue(
            issues,
            "INPUT_SCOPE_EMPIRICAL_VALIDATION_REQUIRED",
            "当前版本要求至少一个活动实验和一个活动主张",
            field_name="paper_type",
        )
        return

    experiment_ids = {row.get("experiment_id") for row in active_experiments}
    metric_ids = {row.get("metric_id") for row in document.tables["metrics"]}
    for experiment in active_experiments:
        for metric_id in _split_ids(experiment.get("指标", ""), "MET-"):
            if metric_id not in metric_ids:
                _issue(
                    issues,
                    "INPUT_REFERENCE_TYPE_INVALID",
                    f"实验指标必须引用 MET-*：{metric_id}",
                    object_id=experiment.get("experiment_id"),
                    field_name="指标",
                )
    for claim in active_claims:
        for experiment_id in _split_ids(claim.get("实验证据", ""), "EXP-"):
            if experiment_id not in experiment_ids:
                _issue(
                    issues,
                    "INPUT_REFERENCE_TYPE_INVALID",
                    f"实验主张必须引用活动 EXP-*：{experiment_id}",
                    object_id=claim.get("claim_id"),
                    field_name="实验证据",
                )

    if profile != "submission":
        return
    verified_main_ids = {
        row.get("experiment_id")
        for row in active_experiments
        if row.get("类型") == "main" and row.get("状态") == "verified"
    }
    if not verified_main_ids:
        _issue(
            issues,
            "SUBMISSION_MAIN_EXPERIMENT_REQUIRED",
            "投稿配置要求至少一个已验证的主实验",
            field_name="experiments",
        )
    supported_verified_claims = [
        row for row in active_claims
        if row.get("状态") == "verified"
        and _split_ids(row.get("实验证据", ""), "EXP-").intersection(verified_main_ids)
    ]
    if not supported_verified_claims:
        _issue(
            issues,
            "SUBMISSION_VERIFIED_CLAIM_REQUIRED",
            "投稿配置要求至少一个由已验证主实验支撑的 verified 主张",
            field_name="claims",
        )


def _collect_ids(
    document: PaperInputDocument, issues: list[ValidationIssue]
) -> tuple[set[str], dict[str, str]]:
    all_ids: set[str] = set()
    id_to_table: dict[str, str] = {}
    for table_name, (_, id_field) in TABLE_SPECS.items():
        pattern = ID_PATTERNS[id_field]
        for row in document.tables[table_name]:
            object_id = row.get(id_field, "").strip()
            if not pattern.fullmatch(object_id):
                _issue(
                    issues,
                    "INPUT_ID_INVALID",
                    f"{id_field} 格式无效：{object_id or '<empty>'}",
                    object_id=object_id or None,
                    field_name=id_field,
                )
                continue
            if object_id in all_ids:
                _issue(
                    issues,
                    "INPUT_ID_DUPLICATE",
                    f"ID 重复：{object_id}",
                    object_id=object_id,
                    field_name=id_field,
                )
                continue
            all_ids.add(object_id)
            id_to_table[object_id] = table_name
    return all_ids, id_to_table


def _validate_enums(document: PaperInputDocument, issues: list[ValidationIssue]) -> None:
    for row in document.tables["metrics"]:
        if row.get("优劣方向") not in {"higher_is_better", "lower_is_better"}:
            _issue(
                issues,
                "INPUT_METRIC_DIRECTION_INVALID",
                f"指标 {row.get('metric_id')} 的优劣方向无效",
                object_id=row.get("metric_id"),
                field_name="优劣方向",
            )
    for row in document.tables["experiments"]:
        if row.get("类型") not in {
            "main",
            "ablation",
            "generalization",
            "robustness",
            "complexity",
            "qualitative",
        }:
            _issue(
                issues,
                "INPUT_EXPERIMENT_TYPE_INVALID",
                f"实验 {row.get('experiment_id')} 的类型无效",
                object_id=row.get("experiment_id"),
                field_name="类型",
            )
        if row.get("状态") not in {
            "verified", "running", "failed", "placeholder", "retired", "excluded", "superseded"
        }:
            _issue(
                issues,
                "INPUT_EXPERIMENT_STATUS_INVALID",
                f"实验 {row.get('experiment_id')} 的状态无效",
                object_id=row.get("experiment_id"),
                field_name="状态",
            )
    for row in document.tables["claims"]:
        if row.get("状态") not in {
            "verified", "author-claim", "placeholder", "missing", "retired", "withdrawn", "superseded"
        }:
            _issue(
                issues,
                "INPUT_CLAIM_STATUS_INVALID",
                f"主张 {row.get('claim_id')} 的状态无效",
                object_id=row.get("claim_id"),
                field_name="状态",
            )
    for row in document.tables["conflicts"]:
        if row.get("状态") not in {"unresolved", "resolved"}:
            _issue(
                issues,
                "INPUT_CONFLICT_STATUS_INVALID",
                f"冲突 {row.get('conflict_id')} 的状态无效",
                object_id=row.get("conflict_id"),
                field_name="状态",
            )


def _validate_references(
    document: PaperInputDocument,
    all_ids: set[str],
    issues: list[ValidationIssue],
) -> None:
    for table_rows in document.tables.values():
        for row in table_rows:
            owner = next(
                (
                    value
                    for key, value in row.items()
                    if key.endswith("_id") and value
                ),
                None,
            )
            for field_name, value in row.items():
                for referenced_id in REFERENCE_PATTERN.findall(value):
                    if referenced_id not in all_ids:
                        _issue(
                            issues,
                            "INPUT_REFERENCE_DANGLING",
                            f"{owner or '输入对象'} 引用了不存在的 ID：{referenced_id}",
                            object_id=owner,
                            field_name=field_name,
                        )


def _is_missing_value(value: str) -> bool:
    normalized = value.strip().lower()
    return normalized in MISSING_VALUES or "UNK-" in value or normalized.startswith("unknown:")


def _split_path_values(value: str) -> list[str]:
    return [
        item.strip()
        for item in re.split(r"(?:<br\s*/?>|;)", value, flags=re.IGNORECASE)
        if item.strip()
    ]


def _is_remote_source(value: str) -> bool:
    return value.startswith(("https://", "http://", "doi:"))


def _resolve_input_path(value: str, paper_root: Path) -> Path:
    candidate = Path(value)
    if candidate.is_absolute():
        return candidate.resolve()
    return (paper_root / candidate).resolve()


def _validate_one_path(
    value: str,
    paper_root: Path,
    issues: list[ValidationIssue],
    object_id: str | None,
    field_name: str,
    require_file: bool = True,
) -> None:
    if _is_remote_source(value) or _is_missing_value(value):
        return
    resolved = _resolve_input_path(value, paper_root)
    if not resolved.exists():
        _issue(
            issues,
            "INPUT_PATH_NOT_FOUND",
            f"{object_id or '输入协议'} 的路径不存在：{value}",
            object_id=object_id,
            field_name=field_name,
        )
        return
    if require_file and not resolved.is_file():
        _issue(
            issues,
            "INPUT_PATH_NOT_FILE",
            f"{object_id or '输入协议'} 的路径必须是普通文件：{value}",
            object_id=object_id,
            field_name=field_name,
        )
        return
    if resolved != paper_root.resolve() and paper_root.resolve() not in resolved.parents:
        issues.append(
            ValidationIssue(
                code="INPUT_PATH_EXTERNAL",
                message=f"{object_id or '输入协议'} 使用项目外绝对路径：{value}",
                severity="warning",
                object_id=object_id,
                field=field_name,
            )
        )


def _validate_paths(
    document: PaperInputDocument,
    paper_root: Path,
    issues: list[ValidationIssue],
) -> None:
    declared_root = str(document.metadata.get("paper_root", ""))
    if declared_root and not _is_missing_value(declared_root):
        if _resolve_input_path(declared_root, paper_root) != paper_root.resolve():
            _issue(
                issues,
                "INPUT_PAPER_ROOT_MISMATCH",
                "metadata.paper_root 必须解析为当前论文项目根目录",
                object_id=str(document.metadata.get("project_id", "")) or None,
                field_name="paper_root",
            )
    template_path = str(document.metadata.get("template_path", ""))
    _validate_one_path(
        template_path,
        paper_root,
        issues,
        str(document.metadata.get("project_id", "")) or None,
        "template_path",
        require_file=True,
    )

    for table_name, fields in LOCAL_PATH_FIELDS.items():
        _, id_field = TABLE_SPECS[table_name]
        for row in document.tables[table_name]:
            object_id = row.get(id_field)
            for field_name in fields:
                value = row.get(field_name, "")
                for path_value in _split_path_values(value):
                    _validate_one_path(
                        path_value,
                        paper_root,
                        issues,
                        object_id,
                        field_name,
                    )

    for row in document.tables["experiments"]:
        object_id = row.get("experiment_id")
        for field_name in VERIFIED_EXPERIMENT_PATH_FIELDS:
            value = row.get(field_name, "")
            path_values = _split_path_values(value)
            if row.get("状态") == "verified":
                accessible = any(
                    not _is_remote_source(path_value)
                    and _resolve_input_path(path_value, paper_root).is_file()
                    for path_value in path_values
                    if not _is_missing_value(path_value)
                )
                if not accessible:
                    _issue(
                        issues,
                        "INPUT_VERIFIED_EVIDENCE_MISSING",
                        f"已验证实验 {object_id} 缺少可读取的{field_name}",
                        object_id=object_id,
                        field_name=field_name,
                    )
            for path_value in path_values:
                _validate_one_path(
                    path_value,
                    paper_root,
                    issues,
                    object_id,
                    field_name,
                )


def _validate_conflicts_and_unknowns(
    document: PaperInputDocument, profile: str, issues: list[ValidationIssue]
) -> None:
    for row in document.tables["conflicts"]:
        if row.get("状态") == "unresolved":
            _issue(
                issues,
                "INPUT_CONFLICT_UNRESOLVED",
                f"输入冲突尚未解决：{row.get('conflict_id')}",
                object_id=row.get("conflict_id"),
                field_name="状态",
            )
    for row in document.tables["unknowns"]:
        if profile == "submission":
            _issue(
                issues,
                "SUBMISSION_UNKNOWN_UNRESOLVED",
                f"投稿前必须解决未知项：{row.get('unknown_id')}",
                object_id=row.get("unknown_id"),
                field_name="未知内容",
            )
            continue
        if row.get("是否允许其他部分继续", "").strip().lower() == "no":
            _issue(
                issues,
                "INPUT_UNKNOWN_BLOCKING",
                f"未知项阻断正式流水线：{row.get('unknown_id')}",
                object_id=row.get("unknown_id"),
                field_name="是否允许其他部分继续",
            )


def _validate_readiness_profile(
    document: PaperInputDocument,
    profile: str,
    issues: list[ValidationIssue],
) -> None:
    if profile not in {"planning", "draft", "submission"}:
        raise PaperPluginError(
            "INPUT_VALIDATION_PROFILE_INVALID",
            f"未知校验配置：{profile}",
        )
    readiness_level = document.metadata.get("readiness_level")
    if profile == "planning":
        allowed_levels = {"planning", "draft_ready", "submission_ready"}
    elif profile == "draft":
        allowed_levels = {"draft_ready", "submission_ready"}
    else:
        allowed_levels = {"submission_ready"}
    if readiness_level not in allowed_levels:
        issues.append(
            ValidationIssue(
                code="INPUT_READINESS_GATE_NOT_MET",
                message=(
                    f"{profile} 配置不接受 readiness_level={readiness_level}"
                ),
                field="readiness_level",
            )
        )
    if profile != "submission":
        return
    for experiment in document.tables["experiments"]:
        if experiment.get("状态") in {"retired", "excluded", "superseded"}:
            continue
        if experiment.get("状态") != "verified":
            issues.append(
                ValidationIssue(
                    code="SUBMISSION_EXPERIMENT_INCOMPLETE",
                    message="投稿配置要求所有登记实验均为 verified",
                    object_id=experiment.get("experiment_id"),
                    field="状态",
                )
            )
    for claim in document.tables["claims"]:
        if claim.get("状态") in {"retired", "withdrawn", "superseded"}:
            continue
        if claim.get("状态") != "verified":
            issues.append(
                ValidationIssue(
                    code="SUBMISSION_CLAIM_UNVERIFIED",
                    message="投稿配置要求正式主张均为 verified",
                    object_id=claim.get("claim_id"),
                    field="状态",
                )
            )


def load_experiment_backlog(paper_root: Path) -> dict[str, Any]:
    backlog_path = paper_root.resolve() / BACKLOG_PATH
    if not backlog_path.is_file():
        raise PaperPluginError(
            "READINESS_BACKLOG_MISSING",
            f"缺少补实验账本：{backlog_path}",
        )
    try:
        payload = json.loads(backlog_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PaperPluginError(
            "READINESS_BACKLOG_INVALID",
            f"补实验账本不是有效 JSON：{backlog_path}",
        ) from exc
    if not isinstance(payload, dict):
        raise PaperPluginError(
            "READINESS_BACKLOG_INVALID",
            "补实验账本顶层必须是 JSON 对象",
        )
    return payload


def _json_schema_issues(
    payload: Any,
    schema_name: str,
    code: str,
    field_name: str,
) -> list[ValidationIssue]:
    schema_path = Path(__file__).resolve().parents[1] / "schemas" / schema_name
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    issues: list[ValidationIssue] = []
    for error in sorted(validator.iter_errors(payload), key=lambda item: list(item.path)):
        location = ".".join(str(item) for item in error.path) or "<root>"
        issues.append(
            ValidationIssue(
                code=code,
                message=f"{schema_name} 在 {location} 不符合 Schema：{error.message}",
                field=field_name,
            )
        )
    return issues


def _backlog_issue(
    issues: list[ValidationIssue],
    code: str,
    message: str,
    recommendation_id: str | None,
    severity: str = "error",
) -> None:
    issues.append(
        ValidationIssue(
            code=code,
            message=message,
            severity=severity,
            object_id=recommendation_id,
        )
    )


def validate_experiment_backlog(
    backlog: dict[str, Any],
    document: PaperInputDocument,
    profile: str,
) -> ValidationReport:
    if profile not in {"draft", "submission"}:
        raise PaperPluginError(
            "INPUT_VALIDATION_PROFILE_INVALID",
            f"未知校验配置：{profile}",
        )
    issues: list[ValidationIssue] = []
    issues.extend(
        _json_schema_issues(
            backlog,
            "supplement-experiment-backlog.schema.json",
            "READINESS_BACKLOG_SCHEMA_INVALID",
            "readiness_level",
        )
    )
    if backlog.get("schema_version") != "1.0":
        _backlog_issue(
            issues,
            "READINESS_BACKLOG_SCHEMA_INVALID",
            "补实验账本 schema_version 必须是 1.0",
            None,
        )
    expected_hash = canonical_input_hash(document.path)
    if backlog.get("input_hash") != expected_hash:
        _backlog_issue(
            issues,
            "READINESS_INPUT_HASH_MISMATCH",
            "补实验账本与当前 paper_input.md 不匹配",
            None,
        )
    recommendations = backlog.get("recommendations")
    if not isinstance(recommendations, list):
        _backlog_issue(
            issues,
            "READINESS_BACKLOG_SCHEMA_INVALID",
            "recommendations 必须是数组",
            None,
        )
        recommendations = []
    valid_experiments = {
        row.get("experiment_id") for row in document.tables["experiments"]
    }
    valid_contributions = {
        row.get("contribution_id") for row in document.tables["contributions"]
    }
    valid_claims = {row.get("claim_id") for row in document.tables["claims"]}
    markdown_backlog = {
        row.get("recommendation_id"): row
        for row in document.tables["supplement_backlog"]
    }
    json_backlog = {
        item.get("recommendation_id"): item
        for item in recommendations
        if isinstance(item, dict)
    }
    if set(markdown_backlog) != set(json_backlog):
        _backlog_issue(
            issues,
            "READINESS_LEDGER_PROJECTION_MISMATCH",
            "paper_input.md 第 14 节与 canonical supplement backlog 的建议集合不一致",
            None,
        )
    for recommendation_id in set(markdown_backlog).intersection(json_backlog):
        markdown_row = markdown_backlog[recommendation_id]
        json_row = json_backlog[recommendation_id]
        if (
            markdown_row.get("等级") != json_row.get("level")
            or markdown_row.get("决策") != json_row.get("decision")
            or markdown_row.get("映射实验") != (json_row.get("experiment_id") or "无")
        ):
            _backlog_issue(
                issues,
                "READINESS_LEDGER_PROJECTION_MISMATCH",
                "Markdown 待补实验投影与 canonical 决定不一致",
                recommendation_id,
            )
    covered_experiments: set[str] = set()
    covered_claims: set[str] = set()
    for recommendation in recommendations:
        if not isinstance(recommendation, dict):
            _backlog_issue(
                issues,
                "READINESS_BACKLOG_SCHEMA_INVALID",
                "recommendations 的每一项必须是对象",
                None,
            )
            continue
        recommendation_id = recommendation.get("recommendation_id")
        level = recommendation.get("level")
        decision = recommendation.get("decision")
        experiment_id = recommendation.get("experiment_id")
        if isinstance(experiment_id, str):
            covered_experiments.add(experiment_id)
        if not isinstance(recommendation_id, str) or not re.fullmatch(
            r"EXPREC-[A-Z0-9][A-Z0-9-]*",
            recommendation_id,
        ):
            _backlog_issue(
                issues,
                "READINESS_BACKLOG_SCHEMA_INVALID",
                "recommendation_id 不符合 EXPREC-* 规则",
                str(recommendation_id),
            )
        if level not in {"minimum", "recommended", "optional"}:
            _backlog_issue(
                issues,
                "READINESS_BACKLOG_SCHEMA_INVALID",
                "level 必须是 minimum、recommended 或 optional",
                recommendation_id,
            )
        if decision == "proposed":
            _backlog_issue(
                issues,
                "READINESS_DECISION_REQUIRED",
                "补实验建议仍等待作者决定",
                recommendation_id,
            )
        elif decision == "accepted":
            if experiment_id not in valid_experiments:
                _backlog_issue(
                    issues,
                    "READINESS_EXPERIMENT_MAPPING_MISSING",
                    "已接受建议必须映射到已登记 experiment_id",
                    recommendation_id,
                )
        elif decision == "deferred":
            severity = (
                "error"
                if profile == "submission" and level == "minimum"
                else "warning"
            )
            _backlog_issue(
                issues,
                "READINESS_MINIMUM_EXPERIMENT_DEFERRED",
                "最低补实验已暂缓" if level == "minimum" else "补实验已暂缓",
                recommendation_id,
                severity=severity,
            )
        elif decision == "rejected":
            severity = (
                "error"
                if profile == "submission" and level == "minimum"
                else "warning"
            )
            _backlog_issue(
                issues,
                "READINESS_RECOMMENDATION_REJECTED",
                "作者已拒绝补实验建议",
                recommendation_id,
                severity=severity,
            )
        elif decision == "resolved_by_scope_reduction":
            active_claim_ids = {
                row.get("claim_id")
                for row in document.tables["claims"]
                if row.get("状态") not in {"retired", "withdrawn", "superseded"}
            }
            unresolved_scope_claims = set(recommendation.get("claim_ids") or []).intersection(active_claim_ids)
            if unresolved_scope_claims:
                _backlog_issue(
                    issues,
                    "READINESS_SCOPE_REDUCTION_INCOMPLETE",
                    "scope reduction 仍引用活动主张，必须先撤回或缩小对应主张",
                    recommendation_id,
                )
        else:
            _backlog_issue(
                issues,
                "READINESS_DECISION_REQUIRED",
                "decision 必须是 proposed、accepted、deferred、rejected 或 resolved_by_scope_reduction",
                recommendation_id,
            )
        contribution_ids = recommendation.get("contribution_ids")
        claim_ids = recommendation.get("claim_ids")
        if not isinstance(contribution_ids, list) or not isinstance(claim_ids, list):
            _backlog_issue(
                issues,
                "READINESS_BACKLOG_SCHEMA_INVALID",
                "contribution_ids 和 claim_ids 必须是数组",
                recommendation_id,
            )
            contribution_ids = []
            claim_ids = []
        if not isinstance(recommendation.get("rationale"), str) or not recommendation.get("rationale", "").strip():
            _backlog_issue(
                issues,
                "READINESS_DECISION_RATIONALE_MISSING",
                "补实验决定必须保留理由",
                recommendation_id,
            )
        if not isinstance(recommendation.get("acceptance_criteria"), str) or not recommendation.get("acceptance_criteria", "").strip():
            _backlog_issue(
                issues,
                "READINESS_ACCEPTANCE_CRITERIA_MISSING",
                "补实验建议必须定义验收条件",
                recommendation_id,
            )
        for contribution_id in contribution_ids:
            if contribution_id not in valid_contributions:
                _backlog_issue(
                    issues,
                    "READINESS_CONTRIBUTION_MAPPING_MISSING",
                    f"贡献映射不存在：{contribution_id}",
                    recommendation_id,
                )
        for claim_id in claim_ids:
            covered_claims.add(str(claim_id))
            if claim_id not in valid_claims:
                _backlog_issue(
                    issues,
                    "READINESS_CLAIM_MAPPING_MISSING",
                    f"主张映射不存在：{claim_id}",
                    recommendation_id,
                )
    incomplete_experiments = {
        row.get("experiment_id")
        for row in document.tables["experiments"]
        if row.get("状态") not in {"verified", "retired", "excluded", "superseded"}
    }
    incomplete_claims = {
        row.get("claim_id")
        for row in document.tables["claims"]
        if row.get("状态") not in {"verified", "retired", "withdrawn", "superseded"}
    }
    for claim in document.tables["claims"]:
        if claim.get("claim_id") in covered_claims:
            covered_experiments.update(_split_ids(claim.get("实验证据", ""), "EXP-"))
    for experiment_id in sorted(incomplete_experiments - covered_experiments):
        _backlog_issue(
            issues,
            "READINESS_EXPERIMENT_NOT_REVIEWED",
            f"未完成实验没有对应的逐项决定：{experiment_id}",
            None,
        )
    for claim_id in sorted(incomplete_claims - covered_claims):
        _backlog_issue(
            issues,
            "READINESS_CLAIM_NOT_REVIEWED",
            f"未验证主张没有对应的逐项决定：{claim_id}",
            None,
        )
    status = "blocked" if any(issue.severity == "error" for issue in issues) else "pass"
    return ValidationReport(status=status, issues=issues)


def validate_paper_input(
    document: PaperInputDocument,
    paper_root: Path,
    profile: str,
) -> ValidationReport:
    issues: list[ValidationIssue] = []
    _validate_metadata(document, issues)
    _validate_sections(document, issues)
    _validate_table_contracts(document, profile, issues)
    all_ids, _ = _collect_ids(document, issues)
    _validate_enums(document, issues)
    _validate_references(document, all_ids, issues)
    _validate_paths(document, paper_root.resolve(), issues)
    _validate_conflicts_and_unknowns(document, profile, issues)
    _validate_scope_eligibility(document, profile, issues)
    _validate_readiness_profile(document, profile, issues)
    if profile != "planning" and document.metadata.get("readiness_level") in {
        "draft_ready",
        "submission_ready",
    }:
        try:
            backlog = load_experiment_backlog(paper_root)
        except PaperPluginError as exc:
            issues.append(
                ValidationIssue(
                    code=exc.code,
                    message=str(exc),
                    field="readiness_level",
                )
            )
        else:
            issues.extend(
                validate_experiment_backlog(
                    backlog,
                    document,
                    profile,
                ).issues
            )
    status = "blocked" if any(issue.severity == "error" for issue in issues) else "pass"
    return ValidationReport(status=status, issues=issues)


def write_validation_outputs(report: ValidationReport, paper_root: Path) -> None:
    state_directory = paper_root.resolve() / ".paper-plugin"
    state_directory.mkdir(parents=True, exist_ok=True)
    json_path = state_directory / "paper_input.validation.json"
    markdown_path = state_directory / "input_validation_report.md"

    json_path.write_text(
        json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    errors = [issue for issue in report.issues if issue.severity == "error"]
    warnings = [issue for issue in report.issues if issue.severity == "warning"]
    lines = [
        "# paper_input.md 输入校验报告",
        "",
        f"- 校验结论：`{report.status}`",
        f"- 阻断项：{len(errors)}",
        f"- 警告项：{len(warnings)}",
        "",
        "## 阻断项",
        "",
    ]
    if errors:
        for issue in errors:
            owner = f"；对象：`{issue.object_id}`" if issue.object_id else ""
            lines.append(f"- `{issue.code}`：{issue.message}{owner}")
    else:
        lines.append("- 无")

    lines.extend(["", "## 警告项", ""])
    if warnings:
        for issue in warnings:
            owner = f"；对象：`{issue.object_id}`" if issue.object_id else ""
            lines.append(f"- `{issue.code}`：{issue.message}{owner}")
    else:
        lines.append("- 无")

    lines.extend(
        [
            "",
            "## 下一步",
            "",
            "- 校验通过后由作者确认输入语义，再执行锁定。",
            "- 存在阻断项时，按错误代码和对象 ID 补充材料后重新校验。",
            "",
        ]
    )
    markdown_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


MATERIAL_TYPES = {
    "notes": {".md", ".markdown", ".txt", ".docx"},
    "manuscript": {".tex", ".bib", ".bst", ".cls"},
    "implementation": {".py", ".m", ".ipynb", ".r", ".cpp", ".sh"},
    "configuration": {".toml", ".yml", ".yaml", ".ini"},
    "records": {".csv", ".tsv", ".xlsx", ".xls", ".json", ".jsonl", ".log", ".mat", ".parquet"},
    "figures_and_media": {".pdf", ".vsdx", ".svg", ".png", ".jpg", ".jpeg", ".mp4"},
}


def inventory_materials(paths: list[Path]) -> dict[str, Any]:
    """只读列出候选材料。显式输入优先，目录扫描不跟随链接或读取文件内容。"""
    skip = {".git", ".venv", "venv", "node_modules", "__pycache__", ".paper-plugin"}
    groups = {key: [] for key in (*MATERIAL_TYPES, "protocol", "other")}
    issues: list[dict[str, str]] = []
    pending: list[Path] = []
    seen: set[Path] = set()
    inspected = 0
    truncated = False

    def collect(path: Path, explicit: bool) -> None:
        if path in seen:
            return
        if path.name == "paper_input.md":
            kind = "protocol"
        else:
            kind = next((k for k, ext in MATERIAL_TYPES.items() if path.suffix.lower() in ext), "other")
        if not explicit and kind == "other":
            return
        seen.add(path)
        groups[kind].append(str(path))

    for item in paths:
        try:
            path = item.resolve(strict=True)
            if path.is_file():
                collect(path, True)
            elif path.is_dir():
                pending.append(path)
            else:
                issues.append({"path": str(item), "reason": "仅支持普通文件或目录"})
        except (OSError, RuntimeError) as exc:
            issues.append({"path": str(item), "reason": str(exc)})

    # 先扫描各输入目录的上层，避免海量原始帧占用全部检索预算。
    visited: set[Path] = set()
    for folder in pending:
        if folder in visited:
            continue
        visited.add(folder)
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    if inspected >= 20000:
                        truncated = True
                        break
                    inspected += 1
                    if entry.name.startswith(".") or entry.name in skip or entry.is_symlink():
                        continue
                    if os.name == "nt" and entry.stat(follow_symlinks=False).st_file_attributes & 0x400:
                        continue  # Windows 目录联接或其他重解析点
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(Path(entry.path))
                    elif entry.is_file(follow_symlinks=False):
                        collect(Path(entry.path), False)
        except OSError as exc:
            issues.append({"path": str(folder), "reason": str(exc)})
        if truncated:
            break

    return {
        "status": "partial" if issues or truncated else "listed",
        "issues": issues,
        "scan_limit_reached": truncated,
        "materials": {
            key: {"count": len(files), "paths": files[:20], "more": len(files) > 20}
            for key, files in groups.items() if files
        },
    }


def prepare_manuscript(paper_root: Path) -> Path:
    """在指定目录准备唯一的 LaTeX 入口，局部写作不生成工作流文件。"""
    root = paper_root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    main = root / "main.tex"
    if main.is_file():
        return main
    candidates = []
    for folder in (root, root / "template"):
        for path in folder.glob("*.tex"):
            if path.is_file() and re.search(rb"(?m)^[ \t]*\\documentclass\b", path.read_bytes()):
                candidates.append(path)
    if len(candidates) == 1:
        return candidates[0]
    if candidates or any(root.glob("*.tex")) or any((root / "template").glob("*.tex")):
        raise PaperPluginError("TEMPLATE_AMBIGUOUS", "已有 LaTeX 源文件，请指定主文件，不创建第二份稿件")
    pending = []
    for name in TEMPLATE_FILES:
        source = TEMPLATE_DIR / name
        if not source.is_file():
            raise PaperPluginError("INPUT_TEMPLATE_MISSING", f"内置模板缺少文件：{source}")
        path = root / name
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise PaperPluginError("TEMPLATE_CONFLICT", f"模板目标路径已占用：{path}")
        if path.is_file():
            if name != "ref.bib" and source.read_bytes() != path.read_bytes():
                raise PaperPluginError("TEMPLATE_CONFLICT", f"保留已有模板文件，请确认版本：{path}")
            continue
        pending.append((source, path))
    for source, path in pending:
        with path.open("xb") as handle:
            handle.write(source.read_bytes())
    return main


def initialize_paper_project(paper_root: Path) -> Path:
    normalized_root = paper_root.resolve()
    normalized_root.mkdir(parents=True, exist_ok=True)
    target = normalized_root / "paper_input.md"
    if target.exists():
        raise PaperPluginError(
            "INPUT_ALREADY_EXISTS",
            f"目标文件已存在，拒绝覆盖：{target}",
        )
    template = Path(__file__).resolve().parents[1] / "assets" / "paper_input.template.md"
    if not template.is_file():
        raise PaperPluginError(
            "INPUT_TEMPLATE_MISSING",
            f"插件输入模板不存在：{template}",
        )
    main = prepare_manuscript(normalized_root)
    if main != normalized_root / "main.tex":
        raise PaperPluginError("TEMPLATE_ENTRY", f"已找到 {main}，局部写作沿用该入口。完整审计需以 main.tex 所在目录为根目录")
    with target.open("xb") as handle:
        handle.write(template.read_bytes())
    return target


def _canonical_input_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(
        r"(?m)^input_status:\s*.*$",
        'input_status: "canonical"',
        normalized,
        count=1,
    )
    normalized = re.sub(
        r"(?m)^locked_at:\s*.*$",
        "locked_at: null",
        normalized,
        count=1,
    )
    normalized = re.sub(
        r"(?m)^locked_hash:\s*.*$",
        "locked_hash: null",
        normalized,
        count=1,
    )
    return normalized.rstrip("\n") + "\n"


def canonical_input_hash(path: Path) -> str:
    canonical = _canonical_input_text(path)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _replace_front_matter_value(text: str, key: str, rendered_value: str) -> str:
    pattern = re.compile(rf"(?m)^{re.escape(key)}:\s*.*$")
    updated, count = pattern.subn(f"{key}: {rendered_value}", text, count=1)
    if count != 1:
        raise PaperPluginError(
            "INPUT_REQUIRED_FIELD_MISSING",
            f"无法更新缺失的 Front Matter 字段：{key}",
        )
    return updated


def _insert_front_matter_value(text: str, key: str, rendered_value: str) -> str:
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise PaperPluginError(
            "INPUT_FRONT_MATTER_MISSING",
            "缺少 YAML Front Matter",
        )
    closing_index = next(
        (
            index
            for index, line in enumerate(lines[1:], start=1)
            if line.strip() == "---"
        ),
        None,
    )
    if closing_index is None:
        raise PaperPluginError(
            "INPUT_FRONT_MATTER_UNCLOSED",
            "YAML Front Matter 未闭合",
        )
    if any(
        line.split(":", 1)[0].strip() == key
        for line in lines[1:closing_index]
        if ":" in line
    ):
        raise PaperPluginError("INPUT_FRONT_MATTER_KEY_EXISTS", key)
    lines.insert(closing_index, f"{key}: {rendered_value}{newline}")
    return "".join(lines)


def _atomic_write_text(path: Path, text: str) -> None:
    temporary_path = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    temporary_path.write_text(text, encoding="utf-8", newline="")
    temporary_path.replace(path)


def migrate_paper_input(path: Path, target_version: str) -> Path:
    document = parse_paper_input(path)
    if target_version != "2.0":
        raise PaperPluginError(
            "INPUT_MIGRATION_TARGET_UNSUPPORTED",
            target_version,
        )
    if document.metadata.get("schema_version") != "1.0":
        raise PaperPluginError(
            "INPUT_MIGRATION_SOURCE_UNSUPPORTED",
            "仅支持从 1.0 迁移",
        )
    text = path.read_text(encoding="utf-8")
    text = _replace_front_matter_value(text, "schema_version", '"2.0"')
    text = _insert_front_matter_value(text, "readiness_level", '"planning"')
    old_heading = "# 13. 输入冲突与作者确认记录"
    if old_heading not in text:
        raise PaperPluginError(
            "INPUT_MIGRATION_SECTION_MISSING",
            f"缺少迁移锚点：{old_heading}",
        )
    replacement = (
        "# 13. 实验完备性审查\n\n"
        "| review_id | 输入哈希 | 结论 | 最低缺口 | 生成时间 |\n"
        "| --- | --- | --- | --- | --- |\n\n"
        "# 14. 待补实验清单\n\n"
        "| recommendation_id | 等级 | 决策 | 映射实验 | 理由 |\n"
        "| --- | --- | --- | --- | --- |\n\n"
        "# 15. 输入冲突与作者确认记录"
    )
    text = text.replace(old_heading, replacement, 1)
    _atomic_write_text(path, text)
    return path


def lock_paper_input(path: Path, confirmed: bool, profile: str) -> str:
    if not confirmed:
        raise PaperPluginError(
            "INPUT_CONFIRMATION_REQUIRED",
            "锁定 paper_input.md 前必须由作者显式确认",
        )

    normalized_path = path.resolve()
    paper_root = normalized_path.parent
    document = parse_paper_input(normalized_path)
    report = validate_paper_input(document, paper_root, profile)
    write_validation_outputs(report, paper_root)
    if report.blocked:
        raise PaperPluginError(
            "INPUT_VALIDATION_BLOCKED",
            "paper_input.md 存在阻断项，不能锁定",
        )

    text = normalized_path.read_text(encoding="utf-8")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _replace_front_matter_value(text, "input_status", '"locked"')
    timestamp = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    text = _replace_front_matter_value(text, "locked_at", json.dumps(timestamp))
    text = _replace_front_matter_value(text, "locked_hash", "null")
    _atomic_write_text(normalized_path, text.rstrip("\n") + "\n")

    locked_hash = canonical_input_hash(normalized_path)
    text = normalized_path.read_text(encoding="utf-8")
    text = _replace_front_matter_value(
        text,
        "locked_hash",
        json.dumps(locked_hash),
    )
    _atomic_write_text(normalized_path, text.rstrip("\n") + "\n")

    state_directory = paper_root / ".paper-plugin"
    state_directory.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(normalized_path, state_directory / "input_snapshot.md")
    write_external_input_manifest(parse_paper_input(normalized_path), paper_root)
    return locked_hash


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def compute_input_component_hashes(
    document: PaperInputDocument,
) -> dict[str, str]:
    metadata = {
        key: value
        for key, value in document.metadata.items()
        if key
        not in {
            "input_status",
            "updated_at",
            "locked_at",
            "locked_hash",
        }
    }
    components: dict[str, Any] = {
        "metadata": {"fields": metadata, "constraints": document.sections.get(REQUIRED_SECTIONS[0], "")},
        "task": document.sections.get(REQUIRED_SECTIONS[1], ""),
        "terms": document.sections.get("3. 术语、缩写与符号", ""),
        "methods": document.tables["methods"],
        "contributions": document.tables["contributions"],
        "metrics": document.tables["metrics"],
        "experiments": document.tables["experiments"],
        "claims": document.tables["claims"],
        "assets": document.tables["assets"],
        "citation_seeds": {
            "records": document.tables["citation_seeds"],
            "target": document.metadata.get("target_reference_count", DEFAULT_REFERENCE_COUNT),
            "venue": document.metadata.get("target_venue"),
        },
        "unknowns": document.tables["unknowns"],
        "no_inference_rules": document.tables["no_inference_rules"],
        "readiness_reviews": document.tables["readiness_reviews"],
        "supplement_backlog": document.tables["supplement_backlog"],
        "conflicts": document.tables["conflicts"],
        "confirmations": document.tables["confirmations"],
    }
    hashes: dict[str, str] = {}
    for component_name, payload in components.items():
        encoded = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        hashes[component_name] = hashlib.sha256(encoded).hexdigest()
    return hashes


def _external_input_entries(
    document: PaperInputDocument,
    paper_root: Path,
) -> list[dict[str, Any]]:
    field_components = {
        ("supplement_backlog", "补实验账本"): "supplement_backlog",
        ("metadata", "template_path"): "metadata",
        ("methods", "实现路径"): "methods",
        ("metrics", "计算来源"): "metrics",
        ("assets", "路径或来源"): "assets",
        ("experiments", "配置路径"): "experiments",
        ("experiments", "原始结果路径"): "experiments",
        ("experiments", "结果生成脚本"): "experiments",
    }
    entries: list[dict[str, Any]] = []
    for (table_name, field_name), component in field_components.items():
        if table_name == "supplement_backlog":
            values = [(BACKLOG_PATH, None)]
        elif table_name == "metadata":
            value = str(document.metadata.get(field_name, ""))
            if _resolve_input_path(value, paper_root) == paper_root.resolve() / "main.tex":
                # 正在撰写的正文由章节哈希跟踪，模板依赖仍纳入外部输入锁。
                values = [
                    (path.name, None)
                    for path in sorted(paper_root.iterdir())
                    if path.suffix.lower() in {".cls", ".bst", ".sty"}
                ]
            else:
                values = [(value, None)]
        else:
            _, id_field = TABLE_SPECS[table_name]
            values = [
                (row.get(field_name, ""), row.get(id_field))
                for row in document.tables[table_name]
            ]
        for raw_value, object_id in values:
            for value in _split_path_values(raw_value):
                if _is_missing_value(value) or _is_remote_source(value):
                    continue
                resolved = _resolve_input_path(value, paper_root)
                if not resolved.is_file():
                    continue
                entries.append(
                    {
                        "component": component,
                        "object_id": object_id,
                        "field": field_name,
                        "declared_path": value,
                        "resolved_path": str(resolved),
                        "size": resolved.stat().st_size,
                        "sha256": hashlib.sha256(resolved.read_bytes()).hexdigest(),
                    }
                )
    return sorted(
        entries,
        key=lambda item: (item["component"], item["resolved_path"], item["field"]),
    )


def write_external_input_manifest(
    document: PaperInputDocument,
    paper_root: Path,
) -> dict[str, Any]:
    payload = {
        "schema_version": "1.0",
        "input_hash": canonical_input_hash(document.path),
        "generated_at": _utc_timestamp(),
        "files": _external_input_entries(document, paper_root.resolve()),
    }
    _write_json(
        paper_root.resolve() / ".paper-plugin" / "external_input_manifest.json",
        payload,
    )
    return payload


def _changed_external_components(
    document: PaperInputDocument,
    paper_root: Path,
    previous_entries: list[dict[str, Any]],
) -> tuple[set[str], list[str], list[dict[str, Any]]]:
    current_entries = _external_input_entries(document, paper_root.resolve())
    previous = {
        (item.get("component"), item.get("resolved_path"), item.get("field")): item
        for item in previous_entries
        if isinstance(item, dict)
    }
    current = {
        (item.get("component"), item.get("resolved_path"), item.get("field")): item
        for item in current_entries
    }
    changed_components: set[str] = set()
    changed_paths: list[str] = []
    # 旧项目可能尚未登记账本。文件本身缺失时也必须重新校验。
    if not (paper_root / BACKLOG_PATH).is_file():
        changed_components.add("supplement_backlog")
        changed_paths.append(BACKLOG_PATH)
    for key in set(previous).union(current):
        before = previous.get(key)
        after = current.get(key)
        if before and after and before.get("sha256") == after.get("sha256"):
            continue
        component = str((after or before or {}).get("component", "metadata"))
        changed_components.add(component)
        changed_paths.append(str((after or before or {}).get("declared_path", "")))
    return changed_components, sorted(set(changed_paths)), current_entries


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    temporary_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    temporary_path.replace(path)


def initialize_run_state(
    paper_root: Path,
    input_hash: str,
    profile: str,
) -> dict[str, Any]:
    normalized_root = paper_root.resolve()
    input_path = normalized_root / "paper_input.md"
    if not input_path.is_file():
        raise PaperPluginError(
            "INPUT_NOT_FOUND",
            f"论文目录缺少 paper_input.md：{input_path}",
        )
    document = parse_paper_input(input_path)
    if document.metadata.get("input_status") != "locked":
        raise PaperPluginError(
            "STATE_INPUT_NOT_LOCKED",
            "初始化运行状态前必须锁定 paper_input.md",
        )
    current_hash = canonical_input_hash(input_path)
    if current_hash != input_hash or document.metadata.get("locked_hash") != input_hash:
        raise PaperPluginError(
            "STATE_INPUT_HASH_MISMATCH",
            "paper_input.md 当前内容与锁定哈希不一致",
        )

    timestamp = _utc_timestamp()
    stages: dict[str, dict[str, Any]] = {}
    for stage_id in STAGE_ORDER:
        passed = stage_id in {"intake", "input_validation", "input_lock"}
        stages[stage_id] = {
            "status": "passed" if passed else "pending",
            "input_hash": input_hash,
            "output_hash": None,
            "started_at": timestamp if passed else None,
            "completed_at": timestamp if passed else None,
            "skill_versions": {},
            "review_result": None,
            "blocking_reason": None,
        }
    state: dict[str, Any] = {
        "schema_version": "2.0",
        "project_id": document.metadata.get("project_id"),
        "profile": profile,
        "input_hash": input_hash,
        "input_changed": False,
        "component_hashes": compute_input_component_hashes(document),
        "external_inputs": _external_input_entries(document, normalized_root),
        "changed_external_paths": [],
        "updated_at": timestamp,
        "stages": stages,
    }
    _write_json(normalized_root / ".paper-plugin" / "run_state.json", state)
    return state


def initialize_or_merge_run_state(
    paper_root: Path,
    input_hash: str,
    profile: str,
) -> dict[str, Any]:
    normalized_root = paper_root.resolve()
    state_path = normalized_root / ".paper-plugin" / "run_state.json"
    if not state_path.is_file():
        return initialize_run_state(normalized_root, input_hash, profile)

    previous_state = _load_run_state(normalized_root)
    document = parse_paper_input(normalized_root / "paper_input.md")
    current_hashes = compute_input_component_hashes(document)
    previous_hashes = previous_state.get("component_hashes", {})
    changed_components = {
        name
        for name, value in current_hashes.items()
        if previous_hashes.get(name) != value
    }
    external_components, changed_paths, current_entries = _changed_external_components(
        document,
        normalized_root,
        previous_state.get("external_inputs", []),
    )
    changed_components.update(external_components)
    profile_changed = previous_state.get("profile") != profile
    timestamp = _utc_timestamp()
    merged = initialize_run_state(normalized_root, input_hash, profile)
    if not profile_changed or (previous_state.get("profile") == "draft" and profile == "submission"):
        # 转正式稿时复核整稿及后续阶段。任何重锁均须重新审计和核验交付文件。
        first_recheck = "assembly" if profile_changed else "final_review"
        for stage_id in STAGE_ORDER[3:STAGE_ORDER.index(first_recheck)]:
            previous_stage = previous_state.get("stages", {}).get(stage_id, {})
            if previous_stage.get("status") != "passed":
                continue
            dependencies = STAGE_INPUT_COMPONENTS.get(stage_id, set())
            if dependencies.intersection(changed_components):
                merged["stages"][stage_id]["status"] = "stale"
                merged["stages"][stage_id]["blocking_reason"] = "相关输入或证据文件已变化"
                continue
            try:
                current_output_hash = _stage_output_hash(normalized_root, stage_id)
            except PaperPluginError:
                continue
            if current_output_hash != previous_stage.get("output_hash"):
                continue
            preserved = dict(previous_stage)
            preserved["input_hash"] = input_hash
            merged["stages"][stage_id] = preserved
    merged["input_changed"] = False
    merged["changed_components"] = sorted(changed_components)
    merged["changed_external_paths"] = changed_paths
    merged["component_hashes"] = current_hashes
    merged["external_inputs"] = current_entries
    merged["updated_at"] = timestamp
    _write_json(state_path, merged)
    return merged


def _load_run_state(paper_root: Path) -> dict[str, Any]:
    state_path = paper_root.resolve() / ".paper-plugin" / "run_state.json"
    if not state_path.is_file():
        raise PaperPluginError(
            "STATE_NOT_FOUND",
            f"运行状态不存在：{state_path}",
        )
    try:
        payload = json.loads(state_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PaperPluginError(
            "STATE_INVALID",
            f"运行状态不是有效 JSON：{state_path}",
        ) from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("stages"), dict):
        raise PaperPluginError(
            "STATE_INVALID",
            "run_state.json 缺少 stages 对象",
        )
    if payload.get("schema_version") != "2.0" or payload.get("profile") not in {"draft", "submission"}:
        raise PaperPluginError("STATE_INVALID", "run_state.json 的版本或 profile 无效")
    missing_stages = [stage_id for stage_id in STAGE_ORDER if stage_id not in payload["stages"]]
    if missing_stages:
        raise PaperPluginError(
            "STATE_INVALID",
            f"run_state.json 缺少阶段：{', '.join(missing_stages)}",
        )
    for stage_id in STAGE_ORDER:
        stage = payload["stages"][stage_id]
        if not isinstance(stage, dict) or stage.get("status") not in {"pending", "passed", "stale", "blocked"}:
            raise PaperPluginError("STATE_INVALID", f"阶段 {stage_id} 的状态结构无效")
    return payload


def _invalidate_changed_input(
    paper_root: Path, state: dict[str, Any], document: PaperInputDocument
) -> None:
    state["input_changed"] = True
    state["updated_at"] = _utc_timestamp()
    stages = state["stages"]
    stages["input_lock"]["status"] = "stale"
    stages["input_lock"]["blocking_reason"] = "paper_input.md 锁定状态或哈希失配"
    previous_hashes = state.get("component_hashes", {})
    current_hashes = compute_input_component_hashes(document)
    changed_components = {
        component_name
        for component_name, current_hash in current_hashes.items()
        if previous_hashes.get(component_name) != current_hash
    }
    state["changed_components"] = sorted(changed_components)
    # 保留上次锁定的摘要，重复查询和重新锁定都以已确认内容为比较基准。
    for stage_id in STAGE_ORDER[3:]:
        dependencies = STAGE_INPUT_COMPONENTS.get(stage_id, set())
        if not dependencies.intersection(changed_components):
            continue
        stage = stages[stage_id]
        stage["status"] = "stale" if stage["status"] in {"passed", "stale"} else "pending"
        stage["started_at"] = None
        stage["completed_at"] = None
        stage["output_hash"] = None
        stage["blocking_reason"] = "相关 paper_input.md 组件已变化"
    _write_json(paper_root.resolve() / ".paper-plugin" / "run_state.json", state)


def _invalidate_changed_external_inputs(
    paper_root: Path,
    state: dict[str, Any],
    document: PaperInputDocument,
) -> bool:
    changed_components, changed_paths, _ = _changed_external_components(
        document,
        paper_root.resolve(),
        state.get("external_inputs", []),
    )
    if not changed_components:
        return False
    state["input_changed"] = True
    state["changed_components"] = sorted(changed_components)
    state["changed_external_paths"] = changed_paths
    state["stages"]["input_lock"]["status"] = "stale"
    state["stages"]["input_lock"]["blocking_reason"] = "外部输入文件哈希已变化"
    for stage_id in STAGE_ORDER[3:]:
        if not STAGE_INPUT_COMPONENTS.get(stage_id, set()).intersection(changed_components):
            continue
        stage = state["stages"][stage_id]
        stage["status"] = "stale" if stage["status"] in {"passed", "stale"} else "pending"
        stage["output_hash"] = None
        stage["completed_at"] = None
        stage["blocking_reason"] = "相关外部输入文件已变化"
    state["updated_at"] = _utc_timestamp()
    _write_json(paper_root.resolve() / ".paper-plugin" / "run_state.json", state)
    return True


def _section_source(text: str, stage_id: str) -> str:
    """只定位正式流程的注释边界，不依赖期刊标题的具体措辞。"""
    start = f"% <paper-plugin:{stage_id}>"
    end = f"% </paper-plugin:{stage_id}>"
    if text.count(start) != 1 or text.count(end) != 1 or text.index(start) > text.index(end):
        raise PaperPluginError("STATE_STAGE_OUTPUT_MISSING", f"main.tex 缺少唯一有序的章节边界：{start} ... {end}")
    section = text.partition(start)[2].partition(end)[0].strip()
    if "<paper-plugin:" in section or "</paper-plugin:" in section:
        raise PaperPluginError("STATE_STAGE_OUTPUT_MISSING", f"main.tex 的章节边界重叠：{stage_id}")
    return section


def _check_written_section(paper_root: Path, stage_id: str) -> None:
    text = (paper_root / "main.tex").read_text(encoding="utf-8")
    section = _section_source(text, stage_id)
    sample = _section_source((TEMPLATE_DIR / "main.tex").read_text(encoding="utf-8"), stage_id)
    content = re.sub(r"(?m)^\s*%.*$", "", section)
    content = re.sub(r"\\(?:sub)*section\*?\{[^}]*\}|\\(?:begin|end)\{[^}]*\}", "", content)
    content = re.sub(r"\\(?:title|author)\s*\{\s*\}", "", content).strip()
    if (not content or section == sample or "NON-SUBMISSION PLACEHOLDER" in section
            or any(hint in section for hint in (
                "Replace this title", "Replace this paragraph", "Insert the verified main comparison",
                "Replace with verified rows", "First A. Author", "[Funding Agency]", "[Author Email]",
            ))):
        raise PaperPluginError("STATE_STAGE_GATE_FAILED", f"main.tex 的 {stage_id} 仍为空或含模板示例")


def _stage_output_hash(paper_root: Path, stage_id: str) -> str:
    output_paths = STAGE_OUTPUT_PATHS.get(stage_id, ())
    digest = hashlib.sha256()
    for relative_path in output_paths:
        output_path = paper_root.resolve() / Path(relative_path)
        if not output_path.is_file():
            raise PaperPluginError(
                "STATE_STAGE_OUTPUT_MISSING",
                f"阶段 {stage_id} 缺少规范产物：{relative_path}",
            )
        digest.update(relative_path.encode("utf-8"))
        digest.update(b"\0")
        if stage_id in WRITING_STAGES:
            section = _section_source(output_path.read_text(encoding="utf-8"), stage_id)
            digest.update(section.encode("utf-8"))
        else:
            digest.update(output_path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _invalidate_changed_stage_output(
    paper_root: Path,
    state: dict[str, Any],
    stage_id: str,
) -> None:
    stage_index = STAGE_ORDER.index(stage_id)
    stage = state["stages"][stage_id]
    stage["status"] = "stale"
    stage["blocking_reason"] = "阶段产物缺失或哈希变化"
    for downstream_id in STAGE_ORDER[stage_index + 1 :]:
        downstream = state["stages"][downstream_id]
        downstream["status"] = "pending"
        downstream["started_at"] = None
        downstream["completed_at"] = None
        downstream["output_hash"] = None
        downstream["blocking_reason"] = None
    state["updated_at"] = _utc_timestamp()
    _write_json(paper_root.resolve() / ".paper-plugin" / "run_state.json", state)


def _verify_passed_stage_outputs(
    paper_root: Path,
    state: dict[str, Any],
) -> None:
    for stage_id in STAGE_ORDER[3:]:
        stage = state["stages"][stage_id]
        if stage["status"] != "passed":
            continue
        expected_hash = stage.get("output_hash")
        current_hash: str | None = None
        try:
            current_hash = _stage_output_hash(paper_root, stage_id)
            if stage_id == "final_review" and _validate_audit_attestation(paper_root):
                current_hash = None
            if stage_id == "delivery":
                _validate_delivery_manifest(paper_root)
        except PaperPluginError as exc:
            if exc.code not in {"STATE_STAGE_OUTPUT_MISSING", "STATE_STAGE_GATE_FAILED"}:
                raise
            current_hash = None
        if current_hash is None:
            _invalidate_changed_stage_output(paper_root, state, stage_id)
            return
        if not expected_hash or current_hash != expected_hash:
            _invalidate_changed_stage_output(paper_root, state, stage_id)
            return


def _validate_jsonl_stage(path: Path, id_fields: tuple[str, ...]) -> None:
    valid_rows = 0
    seen_ids: set[str] = set()
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                f"{path.name} 第 {line_number} 行不是有效 JSON",
            ) from exc
        if not isinstance(row, dict):
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                f"{path.name} 第 {line_number} 行必须是 JSON 对象",
            )
        object_id = next((row.get(field) for field in id_fields if row.get(field)), None)
        if not isinstance(object_id, str):
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                f"{path.name} 第 {line_number} 行缺少稳定 ID",
            )
        if object_id in seen_ids:
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                f"{path.name} 存在重复 ID：{object_id}",
            )
        seen_ids.add(object_id)
        valid_rows += 1
    if valid_rows == 0:
        raise PaperPluginError(
            "STATE_STAGE_GATE_FAILED",
            f"{path.name} 不得为空",
        )


def _review_records(paper_root: Path, stage: str) -> dict[str, str]:
    """只对完整稿检查审阅记录，评审结论和修订质量由审稿人判断。"""
    path = paper_root / STAGE_OUTPUT_PATHS[stage][-1]
    review = stage == "independent_review"
    empty = {"no findings", "无问题"} if review else {"no changes", "无修改"}
    allowed = {"major", "blocker", "minor"} if review else {"resolved", "addressed", "open", "deferred"}
    records: dict[str, str] = {}
    none_declared = False
    for line in path.read_text(encoding="utf-8").splitlines():
        line = re.sub(r"^[-*]\s+", "", line.strip())
        if line.rstrip(".。").lower() in empty:
            none_declared = True
        elif line.startswith("REV-"):
            match = re.fullmatch(r"(REV-\d+)\s+\[([a-z]+)\]\s+(.+)", line)
            if not match or match[2] not in allowed or match[1] in records:
                raise PaperPluginError("STATE_STAGE_GATE_FAILED", f"{path.name} 的问题编号重复或格式错误：{line}")
            records[match[1]] = match[2]
    if bool(records) == none_declared:
        raise PaperPluginError("STATE_STAGE_GATE_FAILED", f"{path.name} 须列明 REV-* 记录或明确声明 {sorted(empty)[0]}")
    return records


def _check_review(paper_root: Path, stage: str) -> None:
    findings = _review_records(paper_root, "independent_review")
    if stage == "independent_review":
        return
    decisions = _review_records(paper_root, "correction")
    mismatch = findings.keys() ^ decisions.keys()
    if mismatch:
        raise PaperPluginError("STATE_STAGE_GATE_FAILED", "审阅与修订编号不一致：" + ", ".join(sorted(mismatch)))
    for key, severity in findings.items():
        if severity in {"major", "blocker"} and decisions[key] in {"open", "deferred"}:
            raise PaperPluginError("STATE_STAGE_GATE_FAILED", f"重要审稿意见仍未解决：{key}")


def _validate_delivery_manifest(paper_root: Path) -> None:
    manifest_path = paper_root.resolve() / ".paper-plugin" / "delivery_manifest.json"
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PaperPluginError(
            "STATE_STAGE_GATE_FAILED",
            "delivery_manifest.json 不是有效 JSON",
        ) from exc
    files = payload.get("files") if isinstance(payload, dict) else None
    if not isinstance(files, list) or not files:
        raise PaperPluginError(
            "STATE_STAGE_GATE_FAILED",
            "delivery_manifest.json 必须枚举非空 files",
        )
    errors = _check_file_set(paper_root, files, delivery=True)
    if errors:
        raise PaperPluginError("STATE_STAGE_GATE_FAILED", errors[0])


def write_delivery_manifest(paper_root: Path) -> Path:
    """枚举本地复核材料，不打包或上传原始研究数据。"""
    root = paper_root.resolve()
    state = get_run_status(root)
    if state.get("input_changed") or state["stages"]["final_review"]["status"] != "passed":
        raise PaperPluginError("STATE_UPSTREAM_NOT_PASSED", "请先通过最新的投稿审计和 final_review")
    _enforce_stage_specific_gate(root, "final_review")
    path = root / ".paper-plugin/delivery_manifest.json"
    files = _file_records(root, delivery=True)
    _write_json(path, {"schema_version": "1.0", "project_id": state["project_id"], "files": files})
    return path


def _enforce_stage_specific_gate(paper_root: Path, stage_id: str) -> None:
    for relative_path in STAGE_OUTPUT_PATHS.get(stage_id, ()):
        output_path = paper_root.resolve() / relative_path
        if output_path.stat().st_size == 0:
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                f"阶段 {stage_id} 的产物为空：{relative_path}",
            )
    if stage_id in WRITING_STAGES:
        _check_written_section(paper_root, stage_id)
    if stage_id in {"independent_review", "correction"}:
        _check_review(paper_root, stage_id)
    if stage_id == "assembly":
        text = (paper_root / "main.tex").read_text(encoding="utf-8")
        if "Replace these terms" in text or "Replace this sentence" in text:
            raise PaperPluginError("STATE_STAGE_GATE_FAILED", "请先清理关键词和致谢占位内容")
    if stage_id == "evidence_ledger":
        _validate_jsonl_stage(
            paper_root.resolve() / ".paper-plugin" / "evidence_ledger.jsonl",
            ("evidence_id", "experiment_id"),
        )
    if stage_id == "claim_ledger":
        _validate_jsonl_stage(
            paper_root.resolve() / ".paper-plugin" / "claim_ledger.jsonl",
            ("claim_id",),
        )
    if stage_id == "citation_verification":
        ledger = paper_root.resolve() / ".paper-plugin" / "citation_ledger.jsonl"
        _validate_jsonl_stage(ledger, ("citation_id", "cite_key"))
        problems = _citation_record_issues(_read_jsonl_objects(ledger))
        if problems:
            first = problems[0]
            raise PaperPluginError("STATE_STAGE_GATE_FAILED", f"{first.object_id}: {first.message}")
    if stage_id == "figure_plan":
        plan_path = paper_root.resolve() / ".paper-plugin" / "artifact_plan.json"
        try:
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise PaperPluginError("STATE_STAGE_GATE_FAILED", "artifact_plan.json 不是有效 JSON") from exc
        artifacts = plan.get("artifacts") if isinstance(plan, dict) else None
        if not isinstance(artifacts, list) or not artifacts:
            raise PaperPluginError("STATE_STAGE_GATE_FAILED", "artifact_plan.json 必须登记非空 artifacts")
    if stage_id in {"story", "terminology_ledger", "section_contracts"}:
        output_path = paper_root.resolve() / STAGE_OUTPUT_PATHS[stage_id][0]
        try:
            payload = json.loads(output_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise PaperPluginError("STATE_STAGE_GATE_FAILED", f"{output_path.name} 不是有效 JSON") from exc
        if not isinstance(payload, dict) or not payload:
            raise PaperPluginError("STATE_STAGE_GATE_FAILED", f"{output_path.name} 必须是非空 JSON 对象")
    if stage_id == "latex_compile":
        pdf_path = paper_root.resolve() / ".paper-plugin" / "builds" / "pre_review" / "main.pdf"
        if not pdf_path.read_bytes().startswith(b"%PDF-"):
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                "LaTeX 编译产物不是有效 PDF",
            )
        latex_issues = _audit_latex_log(
            paper_root.resolve(),
            ".paper-plugin/builds/pre_review/main.log",
        )
        if latex_issues:
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                f"LaTeX 编译门禁失败：{latex_issues[0].code}",
            )
    if stage_id == "final_review":
        state = _load_run_state(paper_root.resolve())
        if state.get("profile") != "submission":
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                "final_review 仅允许 submission profile",
            )
        report_path = paper_root.resolve() / ".paper-plugin" / "final_audit_report.md"
        report_text = report_path.read_text(encoding="utf-8")
        if "- 审计结论：`pass`" not in report_text:
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                "final_review 只能使用结论为 pass 的最新审计报告",
            )
        attestation_errors = _validate_audit_attestation(paper_root.resolve())
        if attestation_errors:
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                f"最终审计已过期或配置不匹配：{attestation_errors[0]}",
            )
    if stage_id == "delivery":
        attestation_errors = _validate_audit_attestation(paper_root.resolve())
        if attestation_errors:
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                f"交付前最终审计已失效：{attestation_errors[0]}",
            )
        _validate_delivery_manifest(paper_root.resolve())


def _check_run_lock(paper_root: Path, state: dict[str, Any]) -> str | None:
    input_path = paper_root / "paper_input.md"
    document = parse_paper_input(input_path)
    expected_hash = state.get("input_hash")
    if (
        document.metadata.get("input_status") != "locked"
        or document.metadata.get("locked_hash") != expected_hash
        or canonical_input_hash(input_path) != expected_hash
    ):
        _invalidate_changed_input(paper_root, state, document)
        return "STATE_INPUT_HASH_MISMATCH"
    if _invalidate_changed_external_inputs(paper_root, state, document):
        return "STATE_EXTERNAL_INPUT_CHANGED"
    if state["stages"]["input_lock"]["status"] != "passed":
        return "STATE_INPUT_NOT_LOCKED"
    return None


def get_run_status(paper_root: Path) -> dict[str, Any]:
    normalized_root = paper_root.resolve()
    state = _load_run_state(normalized_root)
    if _check_run_lock(normalized_root, state) is None:
        _verify_passed_stage_outputs(normalized_root, state)
    return state


def _brief_status(root: Path, state: dict[str, Any]) -> dict[str, Any]:
    stages = state["stages"]
    pending = [key for key in STAGE_ORDER if stages[key]["status"] != "passed"]
    stage = pending[0] if pending else None
    action = "complete" if stage is None else "check_outputs"
    if stage == "input_lock":
        action = "review_changes_and_relock"
    elif stage == "final_review":
        action = "audit_submission" if state["profile"] == "submission" else "confirm_submission_lock"
    elif stage == "delivery":
        action = "verify_delivery_manifest"
    outputs = STAGE_OUTPUT_PATHS.get(stage, ())
    return {
        "profile": state["profile"], "next_stage": stage, "action": action,
        "blocking_reason": stages[stage].get("blocking_reason") if stage else None,
        "stale_stages": [key for key in pending if stages[key]["status"] == "stale"],
        "required_outputs": list(outputs),
        "missing_outputs": [name for name in outputs if not (root / name).is_file()],
        "changed_components": state.get("changed_components", []),
        "changed_external_paths": state.get("changed_external_paths", []),
    }


def advance_stage(paper_root: Path, stage_id: str) -> dict[str, Any]:
    normalized_root = paper_root.resolve()
    state = _load_run_state(normalized_root)
    if stage_id != "opening" and stage_id not in STAGE_ORDER:
        raise PaperPluginError(
            "STATE_STAGE_UNKNOWN",
            f"未知阶段：{stage_id}",
        )

    lock_error = _check_run_lock(normalized_root, state)
    if lock_error:
        reason = state["stages"]["input_lock"]["blocking_reason"]
        raise PaperPluginError(lock_error, f"{reason}，请审核差异并重新校验和锁定")

    group = OPENING if stage_id == "opening" else (stage_id,)
    upstream = STAGE_ORDER[:STAGE_ORDER.index(group[0])]
    stages = state["stages"]
    # 仅在进入润色或审后修订时，允许经检查的正文与前一版不同。
    if (stage_id in {"polish", "correction"} and stages[stage_id]["status"] != "passed"
            and all(stages[key]["status"] == "passed" for key in upstream)):
        for key in upstream:
            if key in WRITING_STAGES or key in {"assembly", "polish"}:
                current = _stage_output_hash(normalized_root, key)
                _enforce_stage_specific_gate(normalized_root, key)
                stages[key]["output_hash"] = current
    _verify_passed_stage_outputs(normalized_root, state)
    unpassed = [key for key in upstream if stages[key]["status"] != "passed"]
    if unpassed:
        raise PaperPluginError(
            "STATE_UPSTREAM_NOT_PASSED",
            f"阶段 {stage_id} 的上游尚未通过：{', '.join(unpassed)}",
        )
    if all(stages[key]["status"] == "passed" for key in group):
        return state
    timestamp = _utc_timestamp()
    for key in group:
        stage = stages[key]
        if stage["status"] == "passed":
            continue
        output_hash = _stage_output_hash(normalized_root, key)
        _enforce_stage_specific_gate(normalized_root, key)
        stage["status"] = "passed"
        stage["output_hash"] = output_hash
        stage["started_at"] = stage["started_at"] or timestamp
        stage["completed_at"] = timestamp
        stage["blocking_reason"] = None
    state["updated_at"] = timestamp
    _write_json(normalized_root / ".paper-plugin" / "run_state.json", state)
    return state


def _command_details(command: str, version_argument: str) -> tuple[bool, str]:
    executable = shutil.which(command)
    if executable is None:
        return False, f"未找到命令：{command}"
    try:
        completed = subprocess.run(
            [executable, version_argument],
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
            timeout=15,
        )
    except subprocess.TimeoutExpired:
        available, details = False, f"命令版本探测超时：{executable}"
    except OSError as exc:
        available, details = False, f"命令无法启动：{exc}"
    else:
        output = (completed.stdout or completed.stderr).strip().splitlines()
        details = output[0] if output else executable
        available = completed.returncode == 0
    return available, details


def _detect_visio() -> tuple[bool, str]:
    if platform.system() != "Windows":
        return False, "Microsoft Visio COM 仅支持 Windows"
    available = False
    details = "未注册 Visio.Application COM 类"
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CLASSES_ROOT,
            r"Visio.Application\CLSID",
        ) as key:
            clsid, _ = winreg.QueryValueEx(key, None)
        available = True
        details = f"已注册 Visio.Application：{clsid}"
    except OSError:
        available = False
    return available, details


def _detect_visio_plugin() -> tuple[bool, str]:
    home = Path.home()
    personal = home / "plugins" / "visio-scientific-illustrator"
    cache_root = home / ".codex" / "plugins" / "cache"
    cached = (
        list(cache_root.glob("*/visio-scientific-illustrator/*"))
        if cache_root.is_dir()
        else []
    )
    if personal.is_dir():
        return True, f"已发现本地插件：{personal}"
    if cached:
        return True, f"已发现 Codex 插件缓存：{cached[-1]}"
    return False, "未发现 Visio Scientific Illustrator 插件"


def run_doctor(
    paper_root: Path | None,
    stage: str = "planning",
    method_backend: str = "tikz",
) -> DoctorReport:
    python_available = sys.version_info >= (3, 11)
    node_available, node_details = _command_details("node", "--version")
    latex_available, latex_details = _command_details("pdflatex", "--version")
    # 列出可选工具时避免启动 MATLAB，实验阶段再验证命令可用性。
    if stage == "experiments":
        matlab_available, matlab_details = _command_details("matlab", "-help")
    else:
        matlab = shutil.which("matlab")
        matlab_available = matlab is not None
        matlab_details = f"仅检查路径：{matlab}" if matlab else "未找到 MATLAB"
    visio_available, visio_details = _detect_visio()
    visio_plugin_available, visio_plugin_details = _detect_visio_plugin()
    requires_visio = stage == "method" and method_backend == "visio"
    requires_latex = stage in {"latex_compile", "final_review", "delivery"} or (
        stage == "method" and method_backend == "tikz"
    )

    python_details = (
        f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    )
    if paper_root is not None and not paper_root.resolve().is_dir():
        python_available = False
        python_details = f"论文目录不存在：{paper_root.resolve()}"

    return DoctorReport(
        items=[
            DoctorItem("python", python_available, True, python_details),
            DoctorItem("node", node_available, False, node_details),
            DoctorItem("latex", latex_available, requires_latex, latex_details),
            DoctorItem("matlab", matlab_available, stage == "experiments", matlab_details),
            DoctorItem("visio", visio_available, requires_visio, visio_details),
            DoctorItem(
                "visio_plugin",
                visio_plugin_available,
                requires_visio,
                visio_plugin_details,
            ),
        ]
    )


def _write_audit_report(report: AuditReport, paper_root: Path, profile: str) -> Path:
    report_name = "demo_audit_report.md" if profile == "demo" else "final_audit_report.md"
    output_path = paper_root.resolve() / ".paper-plugin" / report_name
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 自动论文独立审计报告",
        "",
        f"- 审计结论：`{report.status}`",
        f"- 阻断项：{sum(issue.severity == 'error' for issue in report.issues)}",
        f"- 警告项：{sum(issue.severity == 'warning' for issue in report.issues)}",
        "",
        "## 问题清单",
        "",
    ]
    if "distinct_cited_works" in report.references:
        actual = report.references["distinct_cited_works"]
        target = report.references["target_reference_count"]
        lines.insert(5, f"- 正文去重引文：{actual} 篇，规划目标 {target} 篇。程序检查记录一致性，原文依据由审阅者核实。")
    if report.issues:
        for issue in report.issues:
            owner = f"；对象：`{issue.object_id}`" if issue.object_id else ""
            lines.append(f"- `{issue.code}`：{issue.message}{owner}")
    else:
        lines.append("- 无")
    lines.extend(
        [
            "",
            "审计阶段不直接修改论文。修正后必须重新执行独立审计。",
            "",
        ]
    )
    output_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return output_path


def _artifact_files(root: Path) -> dict[Path, str]:
    """正式图表须在稿件目录内留有可交付副本，外部原始数据只登记来源。"""
    manifest = root / ".paper-plugin/artifact_manifest.json"
    try:
        payload = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PaperPluginError("STATE_STAGE_GATE_FAILED", "请检查图表清单 artifact_manifest.json") from exc
    rows = payload.get("artifacts") if isinstance(payload, dict) else None
    if not isinstance(rows, list) or not rows:
        raise PaperPluginError("STATE_STAGE_GATE_FAILED", "图表清单缺少 artifacts")
    files: dict[Path, str] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise PaperPluginError("STATE_STAGE_GATE_FAILED", "图表清单条目格式无效")
        exports = row.get("export_paths")
        if row.get("kind") == "latex_table" and exports is None:
            exports = []
        if not isinstance(exports, list):
            raise PaperPluginError("STATE_STAGE_GATE_FAILED", "图表清单的 export_paths 应为数组")
        for value in [row.get("source_path"), *exports, row.get("latex_path")]:
            if not isinstance(value, str) or not value.strip():
                raise PaperPluginError("STATE_STAGE_GATE_FAILED", "图表清单中存在空路径")
            path = _resolve_input_path(value, root)
            if not path.is_relative_to(root) or not path.is_file():
                raise PaperPluginError("STATE_STAGE_GATE_FAILED", f"请在论文目录内登记图表副本：{value}")
            files[path] = "artifact_source" if value == row.get("source_path") else "artifact_export"
    return files


def _file_records(root: Path, delivery: bool = False) -> list[dict[str, Any]]:
    """从已知产物和登记图表推导集合，清单不包含自身或可变运行状态。"""
    paths = _artifact_files(root)
    for path in root.iterdir():
        if path.suffix.lower() in {".cls", ".bst", ".sty"} and path.is_file():
            paths[path] = "template"
    for name in ("paper_input.md", ".paper-plugin/input_snapshot.md",
                 ".paper-plugin/external_input_manifest.json", ".paper-plugin/artifact_manifest.json",
                 BACKLOG_PATH):
        paths[root / name] = "protocol"
    for stage, outputs in STAGE_OUTPUT_PATHS.items():
        if stage == "delivery":
            continue
        for name in outputs:
            if not delivery and name.endswith("/final_audit_attestation.json"):
                continue
            paths[root / name] = stage
    if (root / "main.bbl").is_file():
        paths[root / "main.bbl"] = "bibliography"
    for name in ("main.tex", "ref.bib", "main.log", "main.pdf"):
        paths[root / name] = "manuscript"
    records = []
    for path, origin in sorted(paths.items(), key=lambda item: item[0].as_posix()):
        if not path.resolve().is_relative_to(root) or not path.is_file():
            raise PaperPluginError("STATE_STAGE_GATE_FAILED", f"缺少项目内文件：{path.name}")
        records.append({"path": path.relative_to(root).as_posix(), "origin": origin,
                        "kind": path.suffix.lstrip("."), "size": path.stat().st_size,
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    return records


def _check_file_set(root: Path, files: Any, delivery: bool = False) -> list[str]:
    # 只读取从本项目推导出的路径，不直接读取清单中任意指定的文件。
    expected = {item["path"]: item for item in _file_records(root.resolve(), delivery)}
    if not isinstance(files, list):
        return ["文件清单缺失"]
    errors = []
    for item in files:
        name = item.get("path") if isinstance(item, dict) else None
        if not isinstance(name, str) or name not in expected:
            errors.append(f"重复或未登记的文件路径：{name}")
        elif item != expected.pop(name):
            errors.append(f"文件内容或记录已变化：{name}")
    if expected:
        errors.append("清单遗漏：" + ", ".join(sorted(expected)))
    return errors


def _write_audit_attestation(paper_root: Path) -> Path:
    normalized_root = paper_root.resolve()
    state = _load_run_state(normalized_root)
    payload = {
        "schema_version": "1.0",
        "audit_profile": "submission",
        "project_id": state.get("project_id"),
        "input_hash": canonical_input_hash(normalized_root / "paper_input.md"),
        "state_profile": state.get("profile"),
        "generated_at": _utc_timestamp(),
        "auditor_version": "0.8.0",
        "files": _file_records(normalized_root),
    }
    output_path = normalized_root / ".paper-plugin" / "final_audit_attestation.json"
    _write_json(output_path, payload)
    return output_path


def _validate_audit_attestation(paper_root: Path) -> list[str]:
    normalized_root = paper_root.resolve()
    attestation_path = normalized_root / ".paper-plugin" / "final_audit_attestation.json"
    if not attestation_path.is_file():
        return ["缺少 final_audit_attestation.json"]
    try:
        payload = json.loads(attestation_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        payload = None
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ["审计凭证格式无效"]
    state = _load_run_state(normalized_root)
    if payload.get("project_id") != state.get("project_id") or state.get("profile") != "submission":
        errors.append("受审项目或投稿配置已变化")
    if payload.get("audit_profile") != "submission":
        errors.append("审计配置不是 submission")
    if payload.get("state_profile") != "submission":
        errors.append("运行状态配置不是 submission")
    if payload.get("input_hash") != canonical_input_hash(normalized_root / "paper_input.md"):
        errors.append("输入哈希已变化")
    try:
        errors.extend(_check_file_set(normalized_root, payload.get("files")))
    except PaperPluginError as exc:
        errors.append(str(exc))
    return errors


def _extract_abstract(tex_text: str) -> str:
    match = re.search(
        r"\\begin\{abstract\}(.*?)\\end\{abstract\}",
        tex_text,
        flags=re.DOTALL,
    )
    return match.group(1) if match else ""


def _extract_numbers(text: str) -> set[str]:
    # 排除编号、引用键及模型名中的数字，保留正文中的量值。
    text = REFERENCE_PATTERN.sub(" ", text)
    text = re.sub(r"\\(?:[a-zA-Z]*cite[a-zA-Z]*|label|ref|eqref)\*?(?:\[[^\]]*\]){0,2}\{[^{}]*\}", " ", text)
    return set(re.findall(r"(?<![A-Za-z0-9_])\d+(?:\.\d+)?", text))


def _abstract_claim_numbers(claims: list[dict[str, str]]) -> set[str]:
    numbers: set[str] = set()
    for claim in claims:
        if claim.get("状态") != "verified":
            continue
        scope = claim.get("允许章节", "").casefold()
        sections = {s.strip() for s in re.split(r"[,，;；、/]|<br\s*/?>", scope)}
        if sections.intersection({"abstract", "摘要", "全文", "all", "all sections"}):
            numbers.update(_extract_numbers(claim.get("关键数值", "")))
    return numbers


def _audit_input_lock(
    document: PaperInputDocument,
    input_path: Path,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if document.metadata.get("input_status") != "locked":
        issues.append(
            ValidationIssue(
                code="AUDIT_INPUT_NOT_LOCKED",
                message="最终审计前必须由作者确认并锁定 paper_input.md",
                object_id="paper_input.md",
                field="input_status",
            )
        )
        return issues

    expected_hash = document.metadata.get("locked_hash")
    current_hash = canonical_input_hash(input_path)
    if not expected_hash or expected_hash != current_hash:
        issues.append(
            ValidationIssue(
                code="AUDIT_INPUT_HASH_MISMATCH",
                message="paper_input.md 当前内容与锁定哈希不一致",
                object_id="paper_input.md",
                field="locked_hash",
            )
        )
    snapshot_path = input_path.parent / ".paper-plugin" / "input_snapshot.md"
    if not snapshot_path.is_file() or canonical_input_hash(snapshot_path) != current_hash:
        issues.append(
            ValidationIssue(
                code="AUDIT_INPUT_SNAPSHOT_MISMATCH",
                message="锁定快照缺失或与当前输入不一致",
                object_id=".paper-plugin/input_snapshot.md",
                field="locked_hash",
            )
        )
    return issues


def _audit_required_artifacts(paper_root: Path) -> list[ValidationIssue]:
    required_artifacts = (
        ".paper-plugin/input_snapshot.md",
        ".paper-plugin/run_state.json",
        ".paper-plugin/external_input_manifest.json",
        ".paper-plugin/evidence_ledger.jsonl",
        ".paper-plugin/claim_ledger.jsonl",
        ".paper-plugin/citation_ledger.jsonl",
        ".paper-plugin/terminology_ledger.json",
        ".paper-plugin/section_contracts.json",
        ".paper-plugin/artifact_manifest.json",
        ".paper-plugin/independent_review_report.md",
        "main.tex",
        "ref.bib",
        "main.pdf",
        "main.log",
    )
    issues: list[ValidationIssue] = []
    for relative_path in required_artifacts:
        artifact_path = paper_root / Path(relative_path)
        if not artifact_path.is_file():
            issues.append(
                ValidationIssue(
                    code="AUDIT_REQUIRED_ARTIFACT_MISSING",
                    message=f"最终审计缺少必需产物：{relative_path}",
                    object_id=relative_path,
                    field="delivery",
                )
            )
            continue
        if artifact_path.stat().st_size == 0:
            issues.append(
                ValidationIssue(
                    code="AUDIT_REQUIRED_ARTIFACT_EMPTY",
                    message=f"最终审计产物为空：{relative_path}",
                    object_id=relative_path,
                    field="delivery",
                )
            )
            continue
        if artifact_path.suffix == ".jsonl":
            valid_rows = 0
            for line_number, line in enumerate(artifact_path.read_text(encoding="utf-8").splitlines(), start=1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    row = None
                if not isinstance(row, dict):
                    issues.append(
                        ValidationIssue(
                            code="AUDIT_LEDGER_INVALID",
                            message=f"账本 {relative_path} 第 {line_number} 行不是 JSON 对象",
                            object_id=relative_path,
                            field="ledger",
                        )
                    )
                else:
                    valid_rows += 1
            if valid_rows == 0:
                issues.append(
                    ValidationIssue(
                        code="AUDIT_LEDGER_EMPTY",
                        message=f"账本没有有效条目：{relative_path}",
                        object_id=relative_path,
                        field="ledger",
                    )
                )
    pdf_path = paper_root / "main.pdf"
    if pdf_path.is_file() and not pdf_path.read_bytes().startswith(b"%PDF-"):
        issues.append(
            ValidationIssue(
                code="AUDIT_PDF_INVALID",
                message="main.pdf 不是有效 PDF 文件",
                object_id="main.pdf",
                field="latex_compile",
            )
        )
    return issues


def _read_jsonl_objects(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.is_file():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _audit_run_state_ready(paper_root: Path) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    try:
        state = _load_run_state(paper_root.resolve())
    except PaperPluginError as exc:
        issues.append(ValidationIssue(code=exc.code, message=str(exc), field="run_state"))
    if issues:
        return issues
    for stage_id in STAGE_ORDER[: STAGE_ORDER.index("final_review")]:
        if state["stages"][stage_id].get("status") == "passed":
            continue
        issues.append(
            ValidationIssue(
                code="AUDIT_STAGE_NOT_PASSED",
                message=f"最终审计前阶段尚未通过：{stage_id}",
                object_id=stage_id,
                field="run_state",
            )
        )
    if not issues:
        try:
            _check_review(paper_root, "correction")
        except PaperPluginError as exc:
            _issue(issues, "AUDIT_REVIEW_UNRESOLVED", str(exc), None, "correction")
    return issues


def _normalize_doi(value: str) -> str:
    raw = re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "", value.strip(), flags=re.I)
    return raw.replace(r"\_", "_").replace(r"\%", "%").casefold()


def _lookup_dois(values: list[str]) -> list[dict[str, Any]]:
    """逐条查询公开标识符，仅返回元数据，原文依据由引文审查环节确认。"""
    results: list[dict[str, Any]] = []
    for doi in dict.fromkeys(_normalize_doi(v) for v in values):
        row: dict[str, Any] = {"doi": doi, "status": "unresolved"}
        results.append(row)
        if not re.fullmatch(r"10\.[0-9]{4,9}/\S+", doi):
            row["error"] = "DOI 格式无效"
            continue
        url = "https://api.crossref.org/works/" + quote(doi, safe="")
        row["url"] = url
        request = Request(url, headers={"User-Agent": "Academic-Paper-Plugin (https://github.com/TZ-mx/Academic-Paper-Plugin)"})
        try:
            with urlopen(request, timeout=15) as response:
                item = json.load(response)["message"]
            if (not isinstance(item, dict) or str(item.get("DOI", "")).casefold() != doi
                    or not item.get("title")):
                row["error"] = "返回的 DOI 或题名缺失或不匹配"
                continue
            row["status"] = "metadata_only"
            row["retrieved_at"] = _utc_timestamp()
            raw = json.dumps(item, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            row["source_sha256"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            row["metadata"] = {
                field: item[field]
                for field in ("title", "subtitle", "author", "container-title", "type", "issued",
                              "published-print", "published-online", "volume", "issue", "page",
                              "article-number", "updated-by", "update-to", "relation")
                if field in item
            }
        except (OSError, ValueError, KeyError, TypeError, HTTPException) as exc:
            row["error"] = str(exc)
    return results


def _citation_record_issues(rows: list[dict[str, Any]]) -> list[ValidationIssue]:
    """核对引文记录是否可追溯。此处不判断来源是否支持具体科学结论。"""
    issues: list[ValidationIssue] = []
    keys: set[str] = set()
    for index, row in enumerate(rows, 1):
        key = row.get("cite_key")
        if not isinstance(key, str) or not key.strip() or key in keys:
            _issue(issues, "CITATION_KEY_INVALID", f"引文记录第 {index} 行缺少唯一 cite_key", field_name="citation_ledger")
            continue
        keys.add(key)
        invalid = []
        if row.get("status") != "verified":
            invalid.append("status")
        if not re.fullmatch(r"https?://[\w.-]+\.[\w-]+/[^\s]+", str(row.get("verification_url", "")), re.I):
            invalid.append("verification_url")
        try:
            checked = date.fromisoformat(str(row.get("verified_at", "")))
        except ValueError:
            invalid.append("verified_at")
        else:
            if checked > date.today():
                invalid.append("verified_at")
        if not isinstance(row.get("metadata_sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", row["metadata_sha256"]):
            invalid.append("metadata_sha256")
        uses = row.get("uses")
        if not isinstance(uses, list) or not uses or any(
            not isinstance(use, dict)
            or not all(isinstance(use.get(k), str) and use[k].strip() for k in ("claim", "location"))
            or use.get("support") not in ("direct", "partial", "background", "limiting")
            for use in uses
        ):
            invalid.append("uses")
        if invalid:
            _issue(issues, "CITATION_EVIDENCE_MISSING", "请补核引文依据：" + ", ".join(invalid), key, "citation_ledger")
    return issues


def _reference_check(
    root: Path, target: int, *, formal: bool
) -> tuple[dict[str, Any], list[ValidationIssue]]:
    """核对单文件稿件、BibTeX 条目及正式引文账本，数量只用于规划。"""
    try:
        from bibtexparser import loads
        from bibtexparser.bibdatabase import UndefinedString
        from bibtexparser.bparser import BibTexParser
    except ImportError as exc:
        raise PaperPluginError("CITATION_DEPENDENCY_MISSING", "请按插件 requirements.txt 安装 bibtexparser") from exc

    issues: list[ValidationIssue] = []
    bib = root / "ref.bib"
    main = root / "main.tex"
    summary: dict[str, Any] = {
        "target_reference_count": target,
        "checked": "ledger_consistency" if formal else "local_bibliography",
    }
    if not main.is_file() or not bib.is_file():
        _issue(issues, "CITATION_SOURCE_MISSING", "引文核查需要 main.tex 和 ref.bib")
        return summary, issues
    try:
        entries = loads(bib.read_text(encoding="utf-8-sig"),
                        parser=BibTexParser(ignore_nonstandard_types=False, common_strings=True)).entries
    except (UndefinedString, ValueError, KeyError) as exc:
        _issue(issues, "CITATION_BIB_INVALID", f"无法解析 ref.bib：{exc}")
    if issues:
        return summary, issues
    records: dict[str, dict[str, str]] = {}
    hashes: dict[str, str] = {}
    for entry in entries:
        key = entry["ID"]
        if key in records:
            _issue(issues, "CITATION_DUPLICATE_KEY", "ref.bib 有重复引用键", key)
        records[key] = entry
        data = json.dumps(entry, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        hashes[key] = hashlib.sha256(data.encode("utf-8")).hexdigest()
    tex = re.sub(r"(?<!\\)%[^\n]*", "", main.read_text(encoding="utf-8"))
    groups = re.findall(
        r"\\(?:cite(?:p|t|alp|alt|author|year|num)?|parencite|textcite|autocite|footcite|supercite)\*?\s*(?:\[[^\]]*\]\s*){0,2}\{([^{}]+)\}",
        tex, flags=re.I,
    )
    cited = {k.strip() for group in groups for k in group.split(",") if k.strip()}
    bbl = root / "main.bbl"
    if bbl.is_file():
        rendered = re.findall(r"\\(?:bibitem(?:\s*\[[^\]]*\])?|entry)\s*\{([^{}]+)\}", bbl.read_text(encoding="utf-8"))
        if len(rendered) != len(set(rendered)):
            _issue(issues, "CITATION_PRINTED_DUPLICATE", "编译后的文献表含重复键，请核对 main.bbl")
        if set(rendered) != cited:
            _issue(issues, "CITATION_PRINTED_MISMATCH", "正文与编译文献表差异：" + ", ".join(sorted(set(rendered) ^ cited)))
    elif formal:
        issues.append(ValidationIssue("CITATION_PRINTED_UNCHECKED", "缺少 main.bbl，请人工复核编译后的文献表", "warning"))
    if re.search(r"\\nocite\s*\{", tex):
        issues.append(ValidationIssue("CITATION_UNCITED", r"请核对 \nocite 引入的未引用条目，不计入正文引用数", "warning"))
    if re.search(r"\\(?:include|input)\s*\{", tex):
        issues.append(ValidationIssue("CITATION_SCOPE", "只统计 main.tex 内的直接引用，分文件稿件需核对各子文件", "warning"))
    if formal and not cited:
        _issue(issues, "CITATION_NONE", "未识别到正文引用，请核对实际入口及引用命令")
    for key in sorted(cited - records.keys()):
        _issue(issues, "CITATION_KEY_MISSING", "ref.bib 缺少正文引用", key)
    work_keys: dict[str, str] = {}
    titles: dict[str, str] = {}
    for key in sorted(cited & records.keys()):
        entry = records[key]
        doi = _normalize_doi(entry.get("doi", ""))
        if doi and not re.fullmatch(r"10\.[0-9]{4,9}/\S+", doi):
            _issue(issues, "CITATION_DOI_FORMAT", "DOI 格式无效", key)
        title = re.sub(r"[\W_]+", "", entry.get("title", "").casefold())
        if not title:
            _issue(issues, "CITATION_TITLE_MISSING", "缺少可供核对的题名", key)
        if title in titles:
            issues.append(ValidationIssue("CITATION_TITLE_MATCH", f"题名与 {titles[title]} 相同，请核对版本", "warning", key))
        titles[title] = key
        identity = doi or (title + "|" + entry.get("author", "").casefold() + "|" + entry.get("year", ""))
        if identity in work_keys:
            _issue(issues, "CITATION_DUPLICATE_WORK", f"与 {work_keys[identity]} 的 DOI 或题名、作者和年份相同", key)
        work_keys[identity] = key
    summary.update({
        "distinct_cited_works": len(work_keys),
        "without_doi": sorted(k for k in cited & records.keys() if not records[k].get("doi")),
        "uncited_keys": sorted(records.keys() - cited),
        "compiled_list_checked": bbl.is_file(),
    })
    if not formal:
        summary["metadata_sha256"] = hashes
        return summary, issues
    path = root / ".paper-plugin" / "citation_ledger.jsonl"
    if not path.is_file():
        _issue(issues, "CITATION_LEDGER_MISSING", "缺少正式引文核验记录")
        return summary, issues
    try:
        _validate_jsonl_stage(path, ("citation_id", "cite_key"))
    except PaperPluginError as exc:
        _issue(issues, "CITATION_LEDGER_INVALID", str(exc))
    else:
        rows = _read_jsonl_objects(path)
        issues.extend(_citation_record_issues(rows))
        ledger = {r["cite_key"]: r for r in rows if isinstance(r.get("cite_key"), str)}
        for key in sorted(cited & records.keys()):
            if key not in ledger:
                _issue(issues, "CITATION_UNVERIFIED", "正文引用缺少核验记录", key)
                continue
            if hashes[key] != ledger[key].get("metadata_sha256"):
                _issue(issues, "CITATION_RECORD_CHANGED", "BibTeX 条目与已核验版本不同，请复核", key)
            url = str(ledger[key].get("verification_url", ""))
            if re.match(r"https?://(?:dx\.)?doi\.org/", url, re.I):
                if _normalize_doi(url) != _normalize_doi(records[key].get("doi", "")):
                    _issue(issues, "CITATION_DOI_MISMATCH", "DOI 链接与文献条目不匹配", key)
    return summary, issues


def _audit_ledgers(
    paper_root: Path,
    document: PaperInputDocument,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    evidence_rows = _read_jsonl_objects(paper_root / ".paper-plugin" / "evidence_ledger.jsonl")
    claim_rows = _read_jsonl_objects(paper_root / ".paper-plugin" / "claim_ledger.jsonl")
    citation_rows = _read_jsonl_objects(paper_root / ".paper-plugin" / "citation_ledger.jsonl")
    cited_claims = {
        use["claim"].strip()
        for citation in citation_rows
        if citation.get("status") == "verified" and isinstance(citation.get("uses"), list)
        for use in citation["uses"]
        if isinstance(use, dict) and isinstance(use.get("claim"), str)
    }
    evidence_ids: set[str] = set()
    verified_evidence: dict[str, tuple[str, str]] = {}
    experiments = {row.get("experiment_id"): row for row in document.tables["experiments"]}
    claims = {row.get("claim_id"): row for row in document.tables["claims"]}
    valid_metrics = {row.get("metric_id") for row in document.tables["metrics"]}
    for row in evidence_rows:
        evidence_id = row.get("evidence_id")
        experiment_id = row.get("experiment_id")
        metric_id = row.get("metric_id")
        if not isinstance(evidence_id, str) or not re.fullmatch(r"EVD-[A-Z0-9][A-Z0-9-]*", evidence_id):
            issues.append(ValidationIssue("AUDIT_EVIDENCE_ID_INVALID", "证据条目缺少有效 EVD-*", field="evidence_ledger"))
            continue
        if evidence_id in evidence_ids:
            issues.append(ValidationIssue("AUDIT_EVIDENCE_ID_DUPLICATE", "证据 ID 重复", object_id=evidence_id, field="evidence_ledger"))
        evidence_ids.add(evidence_id)
        if (not isinstance(experiment_id, str) or experiment_id not in experiments
                or not isinstance(metric_id, str) or metric_id not in valid_metrics
                or metric_id not in _split_ids(experiments[experiment_id].get("指标", ""), "MET-")):
            _issue(issues, "AUDIT_EVIDENCE_LINK_INVALID", "证据指标必须属于该实验登记的指标", evidence_id, "evidence_ledger")
            continue
        experiment = experiments[experiment_id]
        source_value = row.get("source_path")
        expected_hash = row.get("source_sha256")
        if not isinstance(source_value, str) or not isinstance(expected_hash, str):
            issues.append(ValidationIssue("AUDIT_EVIDENCE_SOURCE_MISSING", "证据缺少 source_path 或 source_sha256", object_id=evidence_id, field="evidence_ledger"))
            continue
        source_path = _resolve_input_path(source_value, paper_root)
        registered_paths = {
            _resolve_input_path(path, paper_root)
            for path in _split_path_values(experiment.get("原始结果路径", ""))
            if not _is_missing_value(path) and not _is_remote_source(path)
        }
        if not source_path.is_file():
            issues.append(ValidationIssue("AUDIT_EVIDENCE_SOURCE_MISSING", f"证据源文件不存在：{source_value}", object_id=evidence_id, field="evidence_ledger"))
        elif source_path not in registered_paths:
            _issue(issues, "AUDIT_EVIDENCE_SOURCE_UNREGISTERED", f"{experiment_id} 未登记原始结果 {source_value}", evidence_id, "evidence_ledger")
        elif hashlib.sha256(source_path.read_bytes()).hexdigest() != expected_hash:
            issues.append(ValidationIssue("AUDIT_EVIDENCE_HASH_MISMATCH", f"证据源哈希不匹配：{source_value}", object_id=evidence_id, field="evidence_ledger"))
        elif experiment.get("状态") == "verified" and row.get("status") == "verified":
            verified_evidence[evidence_id] = (experiment_id, metric_id)
    evidence_experiments = {exp_id for exp_id, _ in verified_evidence.values()}
    for experiment in document.tables["experiments"]:
        if experiment.get("状态") == "verified" and experiment.get("experiment_id") not in evidence_experiments:
            issues.append(ValidationIssue("AUDIT_VERIFIED_EXPERIMENT_UNMAPPED", "已核验实验缺少有效的 verified 证据条目", object_id=experiment.get("experiment_id"), field="evidence_ledger"))

    claim_ids_seen: set[str] = set()
    for row in claim_rows:
        claim_id = row.get("claim_id")
        if not isinstance(claim_id, str) or claim_id not in claims:
            issues.append(ValidationIssue("AUDIT_CLAIM_LEDGER_ID_INVALID", "claim ledger 引用了未登记主张", object_id=str(claim_id), field="claim_ledger"))
            continue
        if claim_id in claim_ids_seen:
            _issue(issues, "AUDIT_CLAIM_ID_DUPLICATE", "主张 ID 重复", claim_id, "claim_ledger")
            continue
        claim_ids_seen.add(claim_id)
        claim = claims[claim_id]
        if claim.get("状态") != "verified":
            continue
        if "status" in row and row["status"] != "verified":
            _issue(issues, "AUDIT_CLAIM_STATUS_MISMATCH", "主张账本与已核验的登记状态不一致", claim_id, "claim_ledger")
        required_experiments = _split_ids(claim.get("实验证据", ""), "EXP-")
        linked_evidence = row.get("evidence_ids", [])
        if not isinstance(linked_evidence, list) or any(
            not isinstance(key, str) or key not in verified_evidence for key in linked_evidence
        ):
            _issue(issues, "AUDIT_CLAIM_EVIDENCE_INVALID", "正式主张仅可关联已核验的 evidence_ids", claim_id, "claim_ledger")
            continue
        if not required_experiments:
            # 文献主张由引文账本中的具体用途支撑，无需虚构实验。
            if linked_evidence or claim_id not in cited_claims or claim.get("类型") == "experiment":
                _issue(issues, "AUDIT_CLAIM_EVIDENCE_INVALID", "请登记实验证据，或在已核验文献的 uses 中标明该文献主张", claim_id, "claim_ledger")
            continue
        linked_pairs = {verified_evidence[key] for key in linked_evidence}
        if {exp for exp, _ in linked_pairs} != required_experiments:
            _issue(issues, "AUDIT_CLAIM_EVIDENCE_INVALID", "证据关联的实验与主张登记的实验证据不一致", claim_id, "claim_ledger")
        required_metrics = _split_ids(claim.get("关键数值", ""), "MET-")
        if not required_metrics.issubset({metric for _, metric in linked_pairs}):
            _issue(issues, "AUDIT_CLAIM_METRIC_MISSING", "证据未覆盖主张关键数值中标明的指标", claim_id, "claim_ledger")
    for claim in document.tables["claims"]:
        if claim.get("状态") == "verified" and claim.get("claim_id") not in claim_ids_seen:
            issues.append(ValidationIssue("AUDIT_VERIFIED_CLAIM_UNMAPPED", "verified 主张没有 claim ledger 条目", object_id=claim.get("claim_id"), field="claim_ledger"))
    return issues


def _audit_latex_log(
    paper_root: Path,
    relative_path: str = "main.log",
) -> list[ValidationIssue]:
    log_path = paper_root / Path(relative_path)
    if not log_path.is_file():
        return []

    log_text = log_path.read_text(encoding="utf-8", errors="replace")
    issues: list[ValidationIssue] = []
    pdf = log_path.with_suffix(".pdf")
    success = re.search(
        r"Output written on\s+.*?main\.pdf\s+\((\d+)\s+pages?(?:,\s+(\d+)\s+bytes)?\)",
        log_text, re.IGNORECASE,
    )
    if not success or not int(success[1]):
        _issue(issues, "AUDIT_LATEX_OUTPUT_MISSING", "日志未记录成功生成 main.pdf", relative_path, "latex_compile")
    elif pdf.is_file():
        if success[2] and int(success[2]) != pdf.stat().st_size:
            _issue(issues, "AUDIT_LATEX_OUTPUT_MISMATCH", "PDF 字节数与编译日志不符", relative_path, "latex_compile")
        inputs = [paper_root / name for name in ("main.tex", "ref.bib", "main.bbl")]
        inputs.extend(p for p in paper_root.iterdir() if p.suffix.lower() in {".cls", ".sty", ".bst"})
        if (paper_root / ".paper-plugin/artifact_manifest.json").is_file():
            try:
                inputs.extend(p for p in _artifact_files(paper_root.resolve()) if p.suffix.lower() not in {".m", ".vsdx"})
            except PaperPluginError as exc:
                _issue(issues, "AUDIT_ARTIFACT_PATH_INVALID", str(exc), relative_path, "artifacts")
        built_at = min(pdf.stat().st_mtime_ns, log_path.stat().st_mtime_ns)
        changed = [p.name for p in inputs if p.is_file() and p.stat().st_mtime_ns > built_at]
        if changed:
            _issue(issues, "AUDIT_LATEX_BUILD_STALE", "以下文件已更新，请重新编译：" + ", ".join(changed),
                   relative_path, "latex_compile")
    blocking_patterns = (
        ("AUDIT_LATEX_GENERIC_ERROR", r"(?m)^!\s+"),
        ("AUDIT_LATEX_FATAL_ERROR", r"(?m)^! (?:LaTeX|Package|Class) Error:"),
        ("AUDIT_LATEX_UNDEFINED_CONTROL", r"Undefined control sequence"),
        ("AUDIT_LATEX_UNDEFINED_REFERENCE", r"There were undefined references"),
        ("AUDIT_LATEX_UNDEFINED_CITATION", r"Citation [`'][^`']+[`'] .* undefined"),
        ("AUDIT_LATEX_MISSING_BIBLIOGRAPHY", r"No file .*\.bbl\."),
        ("AUDIT_LATEX_EMERGENCY_STOP", r"Emergency stop"),
        ("AUDIT_LATEX_FATAL_STOP", r"Fatal error occurred"),
        ("AUDIT_LATEX_RERUN_REQUIRED", r"Rerun to get cross-references right"),
    )
    for code, pattern in blocking_patterns:
        if not re.search(pattern, log_text, flags=re.IGNORECASE):
            continue
        issues.append(
            ValidationIssue(
                code=code,
                message=f"LaTeX 编译日志包含阻断错误：{pattern}",
                object_id=relative_path,
                field="latex_compile",
            )
        )
    return issues


def _audit_artifact_manifest(paper_root: Path) -> list[ValidationIssue]:
    manifest_path = paper_root / ".paper-plugin" / "artifact_manifest.json"
    if not manifest_path.is_file():
        return []
    payload: Any = None
    invalid_json = False
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        invalid_json = True
    if invalid_json:
        return [
            ValidationIssue(
                code="AUDIT_ARTIFACT_MANIFEST_INVALID",
                message="artifact_manifest.json 不是有效 JSON",
                object_id=".paper-plugin/artifact_manifest.json",
                field="artifacts",
            )
        ]

    artifacts = payload.get("artifacts") if isinstance(payload, dict) else None
    if not isinstance(artifacts, list):
        return [
            ValidationIssue(
                code="AUDIT_ARTIFACT_MANIFEST_INVALID",
                message="artifact_manifest.json 缺少 artifacts 数组",
                object_id=".paper-plugin/artifact_manifest.json",
                field="artifacts",
            )
        ]

    issues: list[ValidationIssue] = []
    if not artifacts:
        issues.append(
            ValidationIssue(
                code="AUDIT_ARTIFACT_MANIFEST_EMPTY",
                message="artifact_manifest.json 必须登记至少一个正式图表产物",
                object_id=".paper-plugin/artifact_manifest.json",
                field="artifacts",
            )
        )
    seen_ids: set[str] = set()
    for index, artifact in enumerate(artifacts):
        if not isinstance(artifact, dict):
            issues.append(
                ValidationIssue(
                    code="AUDIT_ARTIFACT_ENTRY_INVALID",
                    message=f"artifacts[{index}] 必须是对象",
                    object_id=f"artifacts[{index}]",
                    field="artifacts",
                )
            )
            continue
        artifact_id = str(artifact.get("artifact_id") or f"artifacts[{index}]")
        kind = artifact.get("kind")
        if not re.fullmatch(r"(?:FIG|TABLE)-[A-Z0-9][A-Z0-9-]*", artifact_id):
            issues.append(
                ValidationIssue(
                    code="AUDIT_ARTIFACT_ID_INVALID",
                    message="artifact_id 必须符合 FIG-* 或 TABLE-* 规则",
                    object_id=artifact_id,
                    field="artifact_id",
                )
            )
        if artifact_id in seen_ids:
            issues.append(
                ValidationIssue(
                    code="AUDIT_ARTIFACT_ID_DUPLICATE",
                    message="artifact_id 重复",
                    object_id=artifact_id,
                    field="artifact_id",
                )
            )
        seen_ids.add(artifact_id)
        if kind not in ("method_diagram", "numeric_figure", "qualitative_figure", "latex_table"):
            issues.append(
                ValidationIssue(
                    code="AUDIT_ARTIFACT_KIND_INVALID",
                    message="kind 必须是 method_diagram、numeric_figure、qualitative_figure 或 latex_table",
                    object_id=artifact_id,
                    field="kind",
                )
            )
        source_value = artifact.get("source_path")
        if not isinstance(source_value, str) or not source_value.strip():
            issues.append(
                ValidationIssue(
                    code="AUDIT_ARTIFACT_SOURCE_MISSING",
                    message="正式图表缺少 source_path",
                    object_id=artifact_id,
                    field="source_path",
                )
            )
            continue

        source_path = _resolve_input_path(source_value, paper_root)
        suffix = source_path.suffix.lower()
        if kind == "method_diagram" and suffix not in {".tex", ".vsdx"}:
            issues.append(
                ValidationIssue(
                    code="AUDIT_METHOD_SOURCE_INVALID",
                    message="正式方法图须提供可编辑的 TikZ .tex 或 Visio .vsdx 源文件",
                    object_id=artifact_id,
                    field="source_path",
                )
            )
        matlab_figure = kind in ("numeric_figure", "qualitative_figure")
        if matlab_figure and suffix != ".m":
            issues.append(
                ValidationIssue(
                    code="AUDIT_MATLAB_SOURCE_INVALID",
                    message="实验图的生成源文件必须是 MATLAB .m 文件",
                    object_id=artifact_id,
                    field="source_path",
                )
            )
        if kind == "latex_table" and suffix != ".tex":
            issues.append(
                ValidationIssue(
                    code="AUDIT_LATEX_TABLE_SOURCE_INVALID",
                    message="正式表格须提供 LaTeX .tex 源文件",
                    object_id=artifact_id,
                    field="source_path",
                )
            )
        if not source_path.is_file():
            issues.append(
                ValidationIssue(
                    code="AUDIT_ARTIFACT_SOURCE_MISSING",
                    message=f"图表源文件不存在：{source_value}",
                    object_id=artifact_id,
                    field="source_path",
                )
            )
        else:
            expected_hash = artifact.get("source_sha256")
            actual_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
            if not isinstance(expected_hash, str) or not expected_hash:
                issues.append(
                    ValidationIssue(
                        code="AUDIT_ARTIFACT_HASH_MISSING",
                        message="图表源文件缺少 source_sha256",
                        object_id=artifact_id,
                        field="source_sha256",
                    )
                )
            elif expected_hash.lower() != actual_hash:
                issues.append(
                    ValidationIssue(
                        code="AUDIT_ARTIFACT_HASH_MISMATCH",
                        message=f"图表源文件哈希不匹配：{source_value}",
                        object_id=artifact_id,
                        field="source_sha256",
                    )
                )

        latex_value = artifact.get("latex_path")
        export_values = artifact.get("export_paths")
        if kind == "latex_table" and export_values in (None, []):
            if (
                not isinstance(latex_value, str)
                or not latex_value.strip()
                or _resolve_input_path(latex_value, paper_root) != source_path
            ):
                issues.append(
                    ValidationIssue(
                        code="AUDIT_ARTIFACT_LATEX_MAPPING_INVALID",
                        message="直接引用的 LaTeX 表格须以自身 .tex 源文件作为 latex_path",
                        object_id=artifact_id,
                        field="latex_path",
                    )
                )
            continue
        if not isinstance(export_values, list) or not export_values:
            issues.append(
                ValidationIssue(
                    code="AUDIT_ARTIFACT_EXPORT_MISSING",
                    message="正式图表缺少 export_paths",
                    object_id=artifact_id,
                    field="export_paths",
                )
            )
            export_values = []
        for export_value in export_values:
            if not isinstance(export_value, str):
                issues.append(
                    ValidationIssue(
                        code="AUDIT_ARTIFACT_ENTRY_INVALID",
                        message="export_paths 只能包含字符串路径",
                        object_id=artifact_id,
                        field="export_paths",
                    )
                )
                continue
            if not _resolve_input_path(export_value, paper_root).is_file():
                issues.append(
                    ValidationIssue(
                        code="AUDIT_ARTIFACT_EXPORT_MISSING",
                        message=f"图表导出文件不存在：{export_value}",
                        object_id=artifact_id,
                        field="export_paths",
                    )
                )
        export_hashes = artifact.get("export_sha256")
        if not isinstance(export_hashes, dict):
            issues.append(
                ValidationIssue(
                    code="AUDIT_ARTIFACT_EXPORT_HASH_MISSING",
                    message="正式图表必须为每个导出文件登记 export_sha256",
                    object_id=artifact_id,
                    field="export_sha256",
                )
            )
        else:
            for export_value in export_values:
                if not isinstance(export_value, str):
                    continue
                export_path = _resolve_input_path(export_value, paper_root)
                if export_path.is_file():
                    actual_export_hash = hashlib.sha256(export_path.read_bytes()).hexdigest()
                    if export_hashes.get(export_value) != actual_export_hash:
                        issues.append(
                            ValidationIssue(
                                code="AUDIT_ARTIFACT_EXPORT_HASH_MISMATCH",
                                message=f"导出文件哈希不匹配：{export_value}",
                                object_id=artifact_id,
                                field="export_sha256",
                            )
                        )

        if not isinstance(latex_value, str) or not latex_value:
            issues.append(
                ValidationIssue(
                    code="AUDIT_ARTIFACT_LATEX_MAPPING_MISSING",
                    message="正式图表缺少 latex_path",
                    object_id=artifact_id,
                    field="latex_path",
                )
            )
        elif latex_value not in export_values:
            issues.append(
                ValidationIssue(
                    code="AUDIT_ARTIFACT_LATEX_MAPPING_INVALID",
                    message="latex_path 必须对应 export_paths 中的正式导出文件",
                    object_id=artifact_id,
                    field="latex_path",
                )
            )
        elif matlab_figure and suffix == ".m" and (
            _resolve_input_path(latex_value, paper_root).stem.lower()
            != source_path.stem.lower()
        ):
            issues.append(
                ValidationIssue(
                    code="AUDIT_MATLAB_SOURCE_NAME_MISMATCH",
                    message="论文引用的实验图与 MATLAB .m 文件应同名",
                    object_id=artifact_id,
                    field="latex_path",
                )
            )
    return issues


def _contains_numeric_json_value(value: Any) -> bool:
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        return bool(re.search(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?%?", value))
    if isinstance(value, list):
        return any(_contains_numeric_json_value(item) for item in value)
    if isinstance(value, dict):
        return any(_contains_numeric_json_value(item) for item in value.values())
    return False


def audit_demo_manifest(paper_root: Path) -> list[ValidationIssue]:
    manifest_path = paper_root.resolve() / ".paper-plugin" / "demo_manifest.json"
    if not manifest_path.is_file():
        return [
            ValidationIssue(
                code="DEMO_MANIFEST_MISSING",
                message="Demo 稿缺少 demo_manifest.json",
                object_id=".paper-plugin/demo_manifest.json",
                field="demo",
            )
        ]
    issues: list[ValidationIssue] = []
    payload: Any = None
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        issues.append(
            ValidationIssue(
                code="DEMO_MANIFEST_INVALID",
                message="demo_manifest.json 不是有效 JSON",
                object_id=".paper-plugin/demo_manifest.json",
                field="demo",
            )
        )
    if not isinstance(payload, dict):
        if not issues:
            issues.append(
                ValidationIssue(
                    code="DEMO_MANIFEST_INVALID",
                    message="demo_manifest.json 顶层必须是 JSON 对象",
                    object_id=".paper-plugin/demo_manifest.json",
                    field="demo",
                )
            )
        return issues
    issues.extend(
        _json_schema_issues(
            payload,
            "demo-manifest.schema.json",
            "DEMO_MANIFEST_SCHEMA_INVALID",
            "demo",
        )
    )
    input_path = paper_root.resolve() / "paper_input.md"
    if not input_path.is_file():
        issues.append(
            ValidationIssue(
                code="DEMO_INPUT_MISSING",
                message="Demo 审计缺少 paper_input.md",
                object_id="paper_input.md",
                field="input_hash",
            )
        )
    elif payload.get("input_hash") != canonical_input_hash(input_path):
        issues.append(
            ValidationIssue(
                code="DEMO_INPUT_HASH_MISMATCH",
                message="Demo 清单与当前 paper_input.md 不匹配",
                object_id=".paper-plugin/demo_manifest.json",
                field="input_hash",
            )
        )
    if input_path.is_file():
        document = parse_paper_input(input_path)
        expected_experiments = {
            row.get("experiment_id")
            for row in document.tables["experiments"]
            if row.get("状态") not in {"verified", "retired", "excluded", "superseded"}
        }
        manifest_experiments = {
            item.get("experiment_id")
            for item in payload.get("items", [])
            if isinstance(item, dict)
        }
        if manifest_experiments != expected_experiments:
            issues.append(
                ValidationIssue(
                    code="DEMO_EXPERIMENT_COVERAGE_MISMATCH",
                    message="Demo 清单必须逐项覆盖所有未完成实验，且不得包含额外实验",
                    field="items",
                )
            )
    for item in payload.get("items", []):
        if not isinstance(item, dict):
            issues.append(
                ValidationIssue(
                    code="DEMO_MANIFEST_INVALID",
                    message="Demo 条目必须是 JSON 对象",
                    field="demo",
                )
            )
            continue
        safe_placeholder = isinstance(item.get("placeholder"), str) and bool(
            re.fullmatch(r"TBD: EXP-[A-Z0-9][A-Z0-9-]*", item["placeholder"])
        )
        placeholder_payload = {
            key: value
            for key, value in item.items()
            if key not in {"demo_id", "experiment_id", "status"}
            and not (key == "placeholder" and safe_placeholder)
        }
        if _contains_numeric_json_value(placeholder_payload):
            issues.append(
                ValidationIssue(
                    code="DEMO_NUMERIC_PLACEHOLDER_FORBIDDEN",
                    message="Demo 条目不得包含数值型占位数据",
                    object_id=str(item.get("demo_id")),
                    field="demo",
                )
            )
    return issues


def _audit_demo_markers(paper_root: Path) -> list[ValidationIssue]:
    marker_pattern = re.compile(
        r"TBD:\s*EXP-|DEMO\\?_ONLY|\[\[DEMO|\\DemoPlaceholder|demo-watermark",
        flags=re.IGNORECASE,
    )
    issues: list[ValidationIssue] = []
    root = paper_root.resolve()
    if any((root / ".paper-plugin" / name).exists() for name in ("demo_manifest.json", "demo-watermark.tex")):
        _issue(issues, "AUDIT_DEMO_ACTIVE", "请先核验正式结果并归档活动 Demo", None, "submission")
    # 范围限于当前稿件和图表，历史审阅意见及原始数据可能正好在讨论旧占位符。
    paths = {root / "main.tex", root / ".paper-plugin/artifact_manifest.json"}
    if (root / ".paper-plugin/artifact_manifest.json").is_file():
        try:
            paths.update(_artifact_files(root))
        except PaperPluginError as exc:
            _issue(issues, "AUDIT_ARTIFACT_PATH_INVALID", str(exc), None, "artifacts")
    for path in sorted(paths):
        if not path.is_file() or path.suffix.lower() not in {".tex", ".json", ".m"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if marker_pattern.search(text):
            issues.append(
                ValidationIssue(
                    code="AUDIT_DEMO_MARKER_PRESENT",
                    message="投稿产物中仍包含 Demo 标记",
                    object_id=path.relative_to(paper_root.resolve()).as_posix(),
                    field="submission",
                )
            )
    return issues


def _audit_demo_manuscript(paper_root: Path) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    watermark_path = paper_root.resolve() / ".paper-plugin" / "demo-watermark.tex"
    watermark_text = watermark_path.read_text(encoding="utf-8", errors="replace") if watermark_path.is_file() else ""
    if not re.search(r"DEMO\\?_ONLY", watermark_text):
        issues.append(
            ValidationIssue(
                code="DEMO_WATERMARK_MISSING",
                message="Demo 工作区缺少确定性水印文件",
                object_id=".paper-plugin/demo-watermark.tex",
                field="demo",
            )
        )
    main_tex = paper_root.resolve() / "main.tex"
    if not main_tex.is_file():
        _issue(issues, "DEMO_MANUSCRIPT_MISSING", "缺少结构稿 main.tex", "main.tex", "demo")
        return issues
    text = re.sub(r"(?<!\\)%[^\n]*", "", main_tex.read_text(encoding="utf-8"))
    preamble, start, body = text.partition(r"\begin{document}")
    body, end, _ = body.partition(r"\end{document}")
    if not start or not end:
        _issue(issues, "DEMO_MANUSCRIPT_INVALID", "请提供完整的 LaTeX 结构稿", "main.tex", "demo")
    if not re.search(r"\\input\s*\{\s*(?:\./)?\.paper-plugin/demo-watermark(?:\.tex)?\s*\}", preamble):
        _issue(issues, "DEMO_WATERMARK_NOT_INCLUDED", "请在导言区引入 Demo 水印", "main.tex", "demo")
    document = parse_paper_input(paper_root / "paper_input.md")
    pending = {row["experiment_id"] for row in document.tables["experiments"]
               if row.get("状态") not in {"verified", "retired", "excluded", "superseded"}}
    if set(re.findall(r"TBD:\s*(EXP-[A-Z0-9-]+)", body)) != pending:
        _issue(issues, "DEMO_PLACEHOLDERS_MISMATCH", "正文占位符须逐项对应未完成实验", "main.tex", "demo")
    body = re.sub(r"\\(?:includegraphics|setlength|vspace|hspace)\*?(?:\[[^\]]*\])?\{[^{}]*\}", "", body)
    if re.search(r"(?<![\w.-])(?:\d+\.\d+|\d+\s*(?:\\%|percent\b))", body, re.I):
        _issue(issues, "DEMO_QUANTITATIVE_ASSERTION_FORBIDDEN",
               "请核对结构稿的量化陈述，待定结果仅用 TBD: EXP-* 占位", "main.tex", "demo")
    return issues


def initialize_demo_workspace(paper_root: Path) -> Path:
    normalized_root = paper_root.resolve()
    document = parse_paper_input(normalized_root / "paper_input.md")
    state = get_run_status(normalized_root)
    if state["stages"]["input_lock"]["status"] != "passed" or state.get("profile") != "draft":
        raise PaperPluginError(
            "DEMO_LOCKED_DRAFT_REQUIRED",
            "初始化 Demo 前必须使用 draft profile 锁定输入",
        )
    items = []
    for experiment in document.tables["experiments"]:
        if experiment.get("状态") in {"verified", "retired", "excluded", "superseded"}:
            continue
        experiment_id = experiment.get("experiment_id")
        items.append(
            {
                "demo_id": f"DEMO-{experiment_id}",
                "experiment_id": experiment_id,
                "placeholder": f"TBD: {experiment_id}",
                "status": "structure_only",
            }
        )
    if not items:
        raise PaperPluginError(
            "DEMO_NOT_REQUIRED",
            "所有活动实验均已验证，不应创建 Demo 稿",
        )
    manifest_path = normalized_root / ".paper-plugin" / "demo_manifest.json"
    _write_json(
        manifest_path,
        {
            "schema_version": "1.0",
            "input_hash": canonical_input_hash(normalized_root / "paper_input.md"),
            "watermark": "DEMO_ONLY — NOT FOR SUBMISSION",
            "items": items,
        },
    )
    watermark_source = Path(__file__).resolve().parents[1] / "assets" / "demo-watermark.tex"
    watermark_target = normalized_root / ".paper-plugin" / "demo-watermark.tex"
    shutil.copyfile(watermark_source, watermark_target)
    return manifest_path


def finalize_demo_workspace(paper_root: Path) -> Path:
    normalized_root = paper_root.resolve()
    manifest_path = normalized_root / ".paper-plugin" / "demo_manifest.json"
    if not manifest_path.is_file():
        raise PaperPluginError("DEMO_MANIFEST_MISSING", "没有可转正的 Demo 清单")
    document = parse_paper_input(normalized_root / "paper_input.md")
    incomplete = [
        row.get("experiment_id")
        for row in document.tables["experiments"]
        if row.get("状态") not in {"verified", "retired", "excluded", "superseded"}
    ]
    if incomplete:
        raise PaperPluginError(
            "DEMO_RESULTS_INCOMPLETE",
            f"仍有未验证实验，不能转正：{', '.join(incomplete)}",
        )
    history_directory = normalized_root / ".paper-plugin" / "history"
    history_directory.mkdir(parents=True, exist_ok=True)
    archived = history_directory / f"demo_manifest.{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    manifest_path.replace(archived)
    watermark_path = normalized_root / ".paper-plugin" / "demo-watermark.tex"
    if watermark_path.is_file():
        watermark_path.replace(history_directory / watermark_path.name)
    return archived


def audit_project(paper_root: Path, profile: str) -> AuditReport:
    normalized_root = paper_root.resolve()
    input_path = normalized_root / "paper_input.md"
    document = parse_paper_input(input_path)
    issues: list[ValidationIssue] = []

    if profile == "demo":
        validation = validate_paper_input(document, normalized_root, "draft")
        try:
            state = get_run_status(normalized_root)
        except PaperPluginError as exc:
            _issue(issues, exc.code, str(exc), None, "run_state")
        else:
            if state["profile"] != "draft" or state["stages"]["input_lock"]["status"] != "passed":
                _issue(issues, "DEMO_LOCKED_DRAFT_REQUIRED", "请检查草稿锁和外部证据", None, "run_state")
        issues.extend(
            issue for issue in validation.issues if issue.severity == "error"
        )
        issues.extend(audit_demo_manifest(normalized_root))
        issues.extend(_audit_demo_manuscript(normalized_root))
        status = (
            "blocked"
            if any(issue.severity == "error" for issue in issues)
            else "pass"
        )
        report = AuditReport(status=status, issues=issues)
        _write_audit_report(report, normalized_root, "demo")
        return report
    if profile != "submission":
        raise PaperPluginError(
            "AUDIT_PROFILE_INVALID",
            f"未知审计配置：{profile}",
        )
    try:
        state = _load_run_state(normalized_root)
    except PaperPluginError as exc:
        issues.append(
            ValidationIssue(code=exc.code, message=str(exc), field="run_state")
        )
    else:
        if state.get("profile") != "submission":
            issues.append(
                ValidationIssue(
                    code="AUDIT_PROFILE_MISMATCH",
                    message="投稿审计要求 run_state.profile=submission",
                    field="profile",
                )
            )
        lock_issue = _check_run_lock(normalized_root, state)
        if lock_issue is None:
            _verify_passed_stage_outputs(normalized_root, state)
        elif lock_issue == "STATE_EXTERNAL_INPUT_CHANGED":
            issues.append(
                ValidationIssue(
                    code="AUDIT_EXTERNAL_INPUT_CHANGED",
                    message="原始数据、配置、脚本或模板内容在锁定后发生变化",
                    field="external_inputs",
                )
            )
    issues.extend(_audit_input_lock(document, input_path))
    issues.extend(_audit_required_artifacts(normalized_root))
    issues.extend(_audit_run_state_ready(normalized_root))
    issues.extend(_audit_ledgers(normalized_root, document))
    references, citation_issues = _reference_check(
        normalized_root, document.metadata.get("target_reference_count", DEFAULT_REFERENCE_COUNT), formal=True
    )
    issues.extend(citation_issues)
    validation = validate_paper_input(document, normalized_root, profile)
    for issue in validation.issues:
        if issue.severity == "error":
            issues.append(
                ValidationIssue(
                    code="AUDIT_INPUT_INVALID",
                    message=f"{issue.code}：{issue.message}",
                    object_id=issue.object_id,
                    field=issue.field,
                )
            )

    for experiment in document.tables["experiments"]:
        script_value = experiment.get("结果生成脚本", "")
        if experiment.get("状态") != "verified":
            continue
        for script_path in _split_path_values(script_value):
            if _is_missing_value(script_path):
                continue
            resolved = _resolve_input_path(script_path, normalized_root)
            if resolved.suffix.lower() == ".m" and not resolved.is_file():
                issues.append(
                    ValidationIssue(
                        code="AUDIT_MATLAB_SOURCE_MISSING",
                        message=f"实验图缺少 MATLAB 源码：{script_path}",
                        object_id=experiment.get("experiment_id"),
                        field="结果生成脚本",
                    )
                )

    for claim in document.tables["claims"]:
        if claim.get("状态") != "verified" and claim.get("允许章节") not in {
            "",
            "无",
        }:
            issues.append(
                ValidationIssue(
                    code="AUDIT_UNVERIFIED_CLAIM_IN_FORMAL_SCOPE",
                    message="未验证主张被允许进入正式章节",
                    object_id=claim.get("claim_id"),
                    field="允许章节",
                )
            )

    main_tex = normalized_root / "main.tex"
    if main_tex.is_file():
        abstract = _extract_abstract(re.sub(r"(?<!\\)%[^\n]*", "", main_tex.read_text(encoding="utf-8")))
        abstract_numbers = _extract_numbers(abstract)
        claim_numbers = _abstract_claim_numbers(document.tables["claims"])
        for number in sorted(abstract_numbers - claim_numbers):
            issues.append(
                ValidationIssue(
                    code="AUDIT_ABSTRACT_CLAIM_UNTRACEABLE",
                    message=f"Abstract 数值无法回溯到主张账本：{number}",
                    field="Abstract",
                )
            )

    issues.extend(_audit_artifact_manifest(normalized_root))
    if not issues or all(issue.severity != "error" for issue in issues):
        plan = json.loads((normalized_root / ".paper-plugin/artifact_plan.json").read_text(encoding="utf-8"))
        actual = json.loads((normalized_root / ".paper-plugin/artifact_manifest.json").read_text(encoding="utf-8"))
        planned = [(row.get("artifact_id"), row.get("kind")) for row in plan["artifacts"] if isinstance(row, dict)]
        produced = [(row["artifact_id"], row["kind"]) for row in actual["artifacts"]]
        if len(planned) != len(plan["artifacts"]) or sorted(planned, key=str) != sorted(produced, key=str):
            _issue(issues, "AUDIT_ARTIFACT_PLAN_MISMATCH", "实际图表与计划的编号或类型不一致，请核对图表变更")
    issues.extend(_audit_latex_log(normalized_root))
    issues.extend(_audit_demo_markers(normalized_root))
    status = "blocked" if any(issue.severity == "error" for issue in issues) else "pass"
    report = AuditReport(status=status, issues=issues, references=references)
    _write_audit_report(report, normalized_root, "submission")
    if report.status == "pass":
        _write_audit_attestation(normalized_root)
    return report


def _build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="paper-plugin",
        description="Academic Paper Plugin 的确定性输入、状态与审计工具",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    inventory_parser = subparsers.add_parser("inventory", help="只读列出项目目录或文件中的候选论文材料")
    inventory_parser.add_argument("paths", type=Path, nargs="+")

    prepare_parser = subparsers.add_parser("prepare", help="仅准备或复用 LaTeX 入口，省略目录时使用当前项目根目录")
    prepare_parser.add_argument("paper_root", type=Path, nargs="?", default=Path.cwd())
    init_parser = subparsers.add_parser("init", help="先准备 LaTeX，再初始化正式流程的 paper_input.md")
    init_parser.add_argument("paper_root", type=Path)

    validate_parser = subparsers.add_parser("validate", help="校验 paper_input.md")
    validate_parser.add_argument("paper_root", type=Path)
    validate_parser.add_argument(
        "--profile",
        choices=("planning", "draft", "submission"),
        required=True,
    )

    migrate_parser = subparsers.add_parser(
        "migrate-input",
        help="显式迁移 paper_input.md 协议版本",
    )
    migrate_parser.add_argument("paper_root", type=Path)
    migrate_parser.add_argument("--to", required=True)
    migrate_parser.add_argument("--confirm", action="store_true")

    lock_parser = subparsers.add_parser("lock", help="确认并锁定 paper_input.md")
    lock_parser.add_argument("paper_root", type=Path)
    lock_parser.add_argument("--confirm", action="store_true")
    lock_parser.add_argument(
        "--profile",
        choices=("draft", "submission"),
        required=True,
    )

    status_parser = subparsers.add_parser("status", help="读取论文运行状态")
    status_parser.add_argument("paper_root", type=Path)
    status_parser.add_argument("--brief", action="store_true", help="只显示下一步、失效阶段和缺失产物")
    delivery_parser = subparsers.add_parser("delivery-manifest", help="按通过审计的项目文件生成本地交付清单")
    delivery_parser.add_argument("paper_root", type=Path)

    advance_parser = subparsers.add_parser("advance", help="将指定阶段标记为通过")
    advance_parser.add_argument("paper_root", type=Path)
    advance_parser.add_argument("--stage", required=True, help="指定单个阶段，或使用 opening 一次核对题目、摘要、引言和相关工作")

    doctor_parser = subparsers.add_parser("doctor", help="检查本机前置条件")
    doctor_parser.add_argument("paper_root", type=Path, nargs="?")
    doctor_parser.add_argument(
        "--stage",
        choices=("planning", "figure_plan", "method", "experiments", "latex_compile", "final_review", "delivery"),
        default="planning",
    )
    doctor_parser.add_argument(
        "--method-backend",
        choices=("tikz", "visio"),
        default="tikz",
        help="方法制图阶段使用的可编辑图源",
    )

    lookup_parser = subparsers.add_parser("lookup-doi", help="通过 Crossref 查询 DOI 元数据与更正撤稿线索")
    lookup_parser.add_argument("dois", nargs="+", help="DOI 或 doi.org 链接")
    references_parser = subparsers.add_parser("references", help="只读检查 main.tex 和 ref.bib 的引用一致性")
    references_parser.add_argument("paper_root", type=Path)
    references_parser.add_argument("--target", type=int, help="本次规划目标，默认采用项目设置或 30")
    references_parser.add_argument("--ledger", action="store_true", help="核对正式引文账本和条目哈希")
    audit_parser = subparsers.add_parser("audit", help="独立审计论文项目")
    audit_parser.add_argument("paper_root", type=Path)
    audit_parser.add_argument(
        "--profile",
        choices=("demo", "submission"),
        required=True,
    )
    demo_parser = subparsers.add_parser(
        "demo-init",
        help="初始化零数值 Demo 稿清单",
    )
    demo_parser.add_argument("paper_root", type=Path)
    demo_finalize_parser = subparsers.add_parser(
        "demo-finalize",
        help="在真实结果全部验证后归档 Demo 清单和水印",
    )
    demo_finalize_parser.add_argument("paper_root", type=Path)
    return parser


def _print_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _run_command(arguments: argparse.Namespace) -> int:
    command = arguments.command
    if command == "inventory":
        inventory = inventory_materials(arguments.paths)
        _print_json(inventory)
        return 4 if inventory["issues"] else 0
    if command == "prepare":
        entry = prepare_manuscript(arguments.paper_root)
        _print_json({"status": "ready", "entry": str(entry), "opening": list(OPENING)})
        return 0
    if command == "init":
        created = initialize_paper_project(arguments.paper_root)
        _print_json({"status": "created", "path": str(created)})
        return 0
    if command == "validate":
        document = parse_paper_input(arguments.paper_root / "paper_input.md")
        report = validate_paper_input(
            document,
            arguments.paper_root,
            arguments.profile,
        )
        write_validation_outputs(report, arguments.paper_root)
        _print_json({**report.to_dict(), "input_hash": canonical_input_hash(document.path)})
        return 3 if report.blocked else 0
    if command == "migrate-input":
        if not arguments.confirm:
            raise PaperPluginError(
                "INPUT_MIGRATION_CONFIRMATION_REQUIRED",
                "迁移 paper_input.md 前必须显式传入 --confirm",
            )
        migrated_path = migrate_paper_input(
            arguments.paper_root / "paper_input.md",
            target_version=arguments.to,
        )
        _print_json({"status": "migrated", "path": str(migrated_path)})
        return 0
    if command == "lock":
        locked_hash = lock_paper_input(
            arguments.paper_root / "paper_input.md",
            confirmed=arguments.confirm,
            profile=arguments.profile,
        )
        state = initialize_or_merge_run_state(
            arguments.paper_root,
            locked_hash,
            arguments.profile,
        )
        _print_json({"status": "locked", "input_hash": locked_hash, "state": state})
        return 0
    if command == "status":
        state = get_run_status(arguments.paper_root)
        _print_json(_brief_status(arguments.paper_root, state) if arguments.brief else state)
        return 0
    if command == "delivery-manifest":
        path = write_delivery_manifest(arguments.paper_root)
        _print_json({"status": "created", "path": str(path)})
        return 0
    if command == "advance":
        _print_json(advance_stage(arguments.paper_root, arguments.stage))
        return 0
    if command == "doctor":
        report = run_doctor(arguments.paper_root, arguments.stage, arguments.method_backend)
        _print_json(report.to_dict())
        return 3 if report.blocked else 0
    if command == "lookup-doi":
        records = _lookup_dois(arguments.dois)
        _print_json({"records": records})
        return 3 if any(item["status"] == "unresolved" for item in records) else 0
    if command == "references":
        root = arguments.paper_root.resolve()
        protocol = root / "paper_input.md"
        target = arguments.target
        if target is None:
            metadata = parse_paper_input(protocol).metadata if protocol.is_file() else {}
            target = metadata.get("target_reference_count", DEFAULT_REFERENCE_COUNT)
        if type(target) is not int or target <= 0:
            raise PaperPluginError("INPUT_REFERENCE_COUNT_INVALID", "参考文献规划目标必须是正整数")
        summary, issues = _reference_check(root, target, formal=arguments.ledger)
        _print_json({**summary, "issues": [asdict(issue) for issue in issues]})
        return 3 if any(issue.severity == "error" for issue in issues) else 0
    if command == "audit":
        report = audit_project(arguments.paper_root, arguments.profile)
        _print_json(report.to_dict())
        return 3 if report.blocked else 0
    if command == "demo-init":
        manifest_path = initialize_demo_workspace(arguments.paper_root)
        _print_json({"status": "created", "path": str(manifest_path)})
        return 0
    if command == "demo-finalize":
        archived_path = finalize_demo_workspace(arguments.paper_root)
        _print_json({"status": "archived", "path": str(archived_path)})
        return 0
    raise PaperPluginError("COMMAND_UNKNOWN", f"未知命令：{command}")


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = _build_argument_parser()
    arguments = parser.parse_args(argv)
    exit_code = 0
    try:
        locked_commands = {
            "validate",
            "migrate-input",
            "lock",
            "status",
            "delivery-manifest",
            "advance",
            "audit",
            "demo-init",
            "demo-finalize",
        }
        if arguments.command in locked_commands:
            with _project_lock(arguments.paper_root):
                exit_code = _run_command(arguments)
        else:
            exit_code = _run_command(arguments)
    except PaperPluginError as exc:
        print(
            json.dumps(
                {"status": "error", "code": exc.code, "message": str(exc)},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        if exc.code == "STATE_STAGE_OUTPUT_MISSING":
            exit_code = 4
        elif exc.code.startswith("STATE_"):
            exit_code = 5
        elif exc.code in {"INPUT_TEMPLATE_MISSING", "INPUT_NOT_FOUND"}:
            exit_code = 4
        elif exc.code in {
            "INPUT_ALREADY_EXISTS",
            "INPUT_CONFIRMATION_REQUIRED",
            "INPUT_VALIDATION_BLOCKED",
        }:
            exit_code = 3
        else:
            exit_code = 2
    except PaperInputError as exc:
        print(
            json.dumps(
                {"status": "error", "code": "INPUT_PARSE_ERROR", "message": str(exc)},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        exit_code = 2
    except FileNotFoundError as exc:
        print(
            json.dumps(
                {"status": "error", "code": "FILE_NOT_FOUND", "message": str(exc)},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        exit_code = 4
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
