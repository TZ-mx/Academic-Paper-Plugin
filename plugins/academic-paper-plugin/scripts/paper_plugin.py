import argparse
import hashlib
import json
import platform
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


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
}

REFERENCE_PATTERN = re.compile(
    r"\b(?:MTH|CONTRIB|MET|EXP|CLM|AST|CSEED|UNK|NOINF|REVIEW|EXPREC|"
    r"CONFLICT)"
    r"-[A-Z0-9][A-Z0-9-]*\b"
)

MISSING_VALUES = {"", "无", "none", "null", "n/a", "na", "-"}
LOCAL_PATH_FIELDS = {
    "methods": ("实现路径",),
    "metrics": ("计算来源",),
    "assets": ("路径或来源",),
}
VERIFIED_EXPERIMENT_PATH_FIELDS = ("配置路径", "原始结果路径", "结果生成脚本")
STAGE_ORDER = (
    "intake",
    "input_validation",
    "input_lock",
    "evidence_ledger",
    "claim_ledger",
    "story",
    "figure_plan",
    "method",
    "experiments",
    "related_work",
    "introduction",
    "abstract",
    "title",
    "conclusion",
    "polish",
    "latex_compile",
    "independent_review",
    "correction",
    "final_review",
    "delivery",
)
STAGE_OUTPUT_PATHS = {
    "evidence_ledger": (".paper-plugin/evidence_ledger.jsonl",),
    "claim_ledger": (".paper-plugin/claim_ledger.jsonl",),
    "story": (".paper-plugin/story.md",),
    "figure_plan": (
        ".paper-plugin/figure_plan.md",
        ".paper-plugin/artifact_manifest.json",
    ),
    "method": (".paper-plugin/sections/method.tex",),
    "experiments": (".paper-plugin/sections/experiments.tex",),
    "related_work": (".paper-plugin/sections/related_work.tex",),
    "introduction": (".paper-plugin/sections/introduction.tex",),
    "abstract": (".paper-plugin/sections/abstract.tex",),
    "title": (".paper-plugin/sections/title.tex",),
    "conclusion": (".paper-plugin/sections/conclusion.tex",),
    "polish": (".paper-plugin/manuscript_pre_review.tex",),
    "latex_compile": (
        ".paper-plugin/builds/pre_review/main.pdf",
        ".paper-plugin/builds/pre_review/main.log",
    ),
    "independent_review": (".paper-plugin/independent_review_report.md",),
    "correction": (
        ".paper-plugin/manuscript_corrected.tex",
        ".paper-plugin/correction_report.md",
    ),
    "final_review": (
        ".paper-plugin/final_audit_report.md",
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
    "story": {"metadata", "contributions", "claims", "experiments"},
    "figure_plan": {"methods", "experiments", "assets"},
    "method": {"metadata", "methods", "terms"},
    "experiments": {"experiments", "metrics", "claims"},
    "related_work": {"methods", "claims", "citation_seeds"},
    "introduction": {"contributions", "claims", "experiments"},
    "abstract": {"contributions", "claims", "experiments"},
    "title": {"metadata", "contributions"},
    "conclusion": {"contributions", "claims", "experiments"},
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


class PaperInputError(ValueError):
    pass


class PaperPluginError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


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

    @property
    def blocked(self) -> bool:
        return any(issue.severity == "error" for issue in self.issues)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "blocked": self.blocked,
            "issues": [asdict(issue) for issue in self.issues],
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


def _find_named_table(section: str, id_field: str) -> list[dict[str, str]]:
    for table in _parse_tables(section):
        if not table:
            continue
        if id_field in table[0]:
            return table
    # 空表没有数据行，需要直接读取表头。
    lines = section.splitlines()
    for index in range(len(lines) - 1):
        if not lines[index].lstrip().startswith("|"):
            continue
        header = _split_table_row(lines[index])
        separator = _split_table_row(lines[index + 1])
        if id_field in header and _is_separator_row(separator):
            return []
    return []


def parse_paper_input(path: Path) -> PaperInputDocument:
    normalized_path = path.resolve()
    try:
        text = normalized_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise PaperInputError("paper_input.md 不是有效 UTF-8 文件") from exc
    metadata, body = _parse_front_matter(text)
    sections = _parse_sections(body)
    tables: dict[str, list[dict[str, str]]] = {}
    for table_name, (section_name, id_field) in TABLE_SPECS.items():
        tables[table_name] = _find_named_table(sections.get(section_name, ""), id_field)
    return PaperInputDocument(
        path=normalized_path,
        metadata=metadata,
        sections=sections,
        tables=tables,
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


def _validate_sections(document: PaperInputDocument, issues: list[ValidationIssue]) -> None:
    for section_name in REQUIRED_SECTIONS:
        if section_name not in document.sections:
            _issue(
                issues,
                "INPUT_REQUIRED_SECTION_MISSING",
                f"缺少固定章节：{section_name}",
                field_name=section_name,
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
        if row.get("状态") not in {"verified", "running", "failed", "placeholder"}:
            _issue(
                issues,
                "INPUT_EXPERIMENT_STATUS_INVALID",
                f"实验 {row.get('experiment_id')} 的状态无效",
                object_id=row.get("experiment_id"),
                field_name="状态",
            )
    for row in document.tables["claims"]:
        if row.get("状态") not in {
            "verified",
            "author-claim",
            "placeholder",
            "missing",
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
    if Path(value).is_absolute() and paper_root.resolve() not in resolved.parents:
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
    template_path = str(document.metadata.get("template_path", ""))
    _validate_one_path(
        template_path,
        paper_root,
        issues,
        str(document.metadata.get("project_id", "")) or None,
        "template_path",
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
                    _is_remote_source(path_value)
                    or _resolve_input_path(path_value, paper_root).exists()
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
    document: PaperInputDocument, issues: list[ValidationIssue]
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
    backlog_path = (
        paper_root.resolve()
        / ".paper-plugin"
        / "supplement_experiment_backlog.json"
    )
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
        else:
            _backlog_issue(
                issues,
                "READINESS_DECISION_REQUIRED",
                "decision 必须是 proposed、accepted、deferred 或 rejected",
                recommendation_id,
            )
        for contribution_id in recommendation.get("contribution_ids", []):
            if contribution_id not in valid_contributions:
                _backlog_issue(
                    issues,
                    "READINESS_CONTRIBUTION_MAPPING_MISSING",
                    f"贡献映射不存在：{contribution_id}",
                    recommendation_id,
                )
        for claim_id in recommendation.get("claim_ids", []):
            if claim_id not in valid_claims:
                _backlog_issue(
                    issues,
                    "READINESS_CLAIM_MAPPING_MISSING",
                    f"主张映射不存在：{claim_id}",
                    recommendation_id,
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
    all_ids, _ = _collect_ids(document, issues)
    _validate_enums(document, issues)
    _validate_references(document, all_ids, issues)
    _validate_paths(document, paper_root.resolve(), issues)
    _validate_conflicts_and_unknowns(document, issues)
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
    shutil.copyfile(template, target)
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
    temporary_path = path.with_suffix(path.suffix + ".tmp")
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
    normalized_path.write_text(
        text.rstrip("\n") + "\n",
        encoding="utf-8",
        newline="\n",
    )

    locked_hash = canonical_input_hash(normalized_path)
    text = normalized_path.read_text(encoding="utf-8")
    text = _replace_front_matter_value(
        text,
        "locked_hash",
        json.dumps(locked_hash),
    )
    normalized_path.write_text(
        text.rstrip("\n") + "\n",
        encoding="utf-8",
        newline="\n",
    )

    state_directory = paper_root / ".paper-plugin"
    state_directory.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(normalized_path, state_directory / "input_snapshot.md")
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
        "metadata": metadata,
        "terms": document.sections.get("3. 术语、缩写与符号", ""),
        "methods": document.tables["methods"],
        "contributions": document.tables["contributions"],
        "metrics": document.tables["metrics"],
        "experiments": document.tables["experiments"],
        "claims": document.tables["claims"],
        "assets": document.tables["assets"],
        "citation_seeds": document.tables["citation_seeds"],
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


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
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
        "updated_at": timestamp,
        "stages": stages,
    }
    _write_json(normalized_root / ".paper-plugin" / "run_state.json", state)
    return state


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
    return payload


def _invalidate_changed_input(
    paper_root: Path, state: dict[str, Any]
) -> None:
    state["input_changed"] = True
    state["updated_at"] = _utc_timestamp()
    stages = state["stages"]
    stages["input_lock"]["status"] = "stale"
    stages["input_lock"]["blocking_reason"] = "paper_input.md 锁定哈希失配"
    document = parse_paper_input(paper_root.resolve() / "paper_input.md")
    previous_hashes = state.get("component_hashes", {})
    current_hashes = compute_input_component_hashes(document)
    changed_components = {
        component_name
        for component_name, current_hash in current_hashes.items()
        if previous_hashes.get(component_name) != current_hash
    }
    state["changed_components"] = sorted(changed_components)
    state["component_hashes"] = current_hashes
    for stage_id in STAGE_ORDER[3:]:
        dependencies = STAGE_INPUT_COMPONENTS.get(stage_id, set())
        if not dependencies.intersection(changed_components):
            continue
        stage = stages[stage_id]
        stage["status"] = "stale" if stage["status"] == "passed" else "pending"
        stage["started_at"] = None
        stage["completed_at"] = None
        stage["output_hash"] = None
        stage["blocking_reason"] = "相关 paper_input.md 组件已变化"
    _write_json(paper_root.resolve() / ".paper-plugin" / "run_state.json", state)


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
        except PaperPluginError as exc:
            if exc.code != "STATE_STAGE_OUTPUT_MISSING":
                raise
        if current_hash is None:
            _invalidate_changed_stage_output(paper_root, state, stage_id)
            return
        if not expected_hash or current_hash != expected_hash:
            _invalidate_changed_stage_output(paper_root, state, stage_id)
            return


def _enforce_stage_specific_gate(paper_root: Path, stage_id: str) -> None:
    if stage_id == "latex_compile":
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
        report_path = paper_root.resolve() / ".paper-plugin" / "final_audit_report.md"
        report_text = report_path.read_text(encoding="utf-8")
        if "- 审计结论：`pass`" not in report_text:
            raise PaperPluginError(
                "STATE_STAGE_GATE_FAILED",
                "final_review 只能使用结论为 pass 的最新审计报告",
            )


def get_run_status(paper_root: Path) -> dict[str, Any]:
    normalized_root = paper_root.resolve()
    state = _load_run_state(normalized_root)
    input_path = normalized_root / "paper_input.md"
    current_hash = canonical_input_hash(input_path)
    if current_hash != state.get("input_hash"):
        _invalidate_changed_input(normalized_root, state)
        return state
    _verify_passed_stage_outputs(normalized_root, state)
    return state


def advance_stage(paper_root: Path, stage_id: str) -> dict[str, Any]:
    normalized_root = paper_root.resolve()
    state = _load_run_state(normalized_root)
    if stage_id not in STAGE_ORDER:
        raise PaperPluginError(
            "STATE_STAGE_UNKNOWN",
            f"未知阶段：{stage_id}",
        )

    input_path = normalized_root / "paper_input.md"
    document = parse_paper_input(input_path)
    current_hash = canonical_input_hash(input_path)
    expected_hash = state.get("input_hash")
    if (
        current_hash != expected_hash
        or document.metadata.get("locked_hash") != expected_hash
        or document.metadata.get("input_status") != "locked"
    ):
        _invalidate_changed_input(normalized_root, state)
        raise PaperPluginError(
            "STATE_INPUT_HASH_MISMATCH",
            "paper_input.md 已变化，必须重新校验和锁定",
        )

    _verify_passed_stage_outputs(normalized_root, state)
    stage_index = STAGE_ORDER.index(stage_id)
    upstream = STAGE_ORDER[:stage_index]
    unpassed = [
        upstream_id
        for upstream_id in upstream
        if state["stages"][upstream_id]["status"] != "passed"
    ]
    if unpassed:
        raise PaperPluginError(
            "STATE_UPSTREAM_NOT_PASSED",
            f"阶段 {stage_id} 的上游尚未通过：{', '.join(unpassed)}",
        )

    stage = state["stages"][stage_id]
    if stage["status"] == "passed":
        return state
    output_hash = _stage_output_hash(normalized_root, stage_id)
    _enforce_stage_specific_gate(normalized_root, stage_id)
    timestamp = _utc_timestamp()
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
    completed = subprocess.run(
        [executable, version_argument],
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
        timeout=15,
    )
    output = (completed.stdout or completed.stderr).strip().splitlines()
    details = output[0] if output else executable
    return completed.returncode == 0, details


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


def run_doctor(paper_root: Path | None) -> DoctorReport:
    python_available = sys.version_info >= (3, 11)
    node_available, node_details = _command_details("node", "--version")
    latex_available, latex_details = _command_details("pdflatex", "--version")
    matlab_available, matlab_details = _command_details("matlab", "-help")
    visio_available, visio_details = _detect_visio()
    visio_plugin_available, visio_plugin_details = _detect_visio_plugin()

    python_details = (
        f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    )
    if paper_root is not None and not paper_root.resolve().is_dir():
        python_available = False
        python_details = f"论文目录不存在：{paper_root.resolve()}"

    return DoctorReport(
        items=[
            DoctorItem("python", python_available, True, python_details),
            DoctorItem("node", node_available, True, node_details),
            DoctorItem("latex", latex_available, True, latex_details),
            DoctorItem("matlab", matlab_available, True, matlab_details),
            DoctorItem("visio", visio_available, True, visio_details),
            DoctorItem(
                "visio_plugin",
                visio_plugin_available,
                True,
                visio_plugin_details,
            ),
        ]
    )


def _write_audit_report(report: AuditReport, paper_root: Path) -> None:
    output_path = paper_root.resolve() / ".paper-plugin" / "final_audit_report.md"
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


def _extract_abstract(tex_text: str) -> str:
    match = re.search(
        r"\\begin\{abstract\}(.*?)\\end\{abstract\}",
        tex_text,
        flags=re.DOTALL,
    )
    return match.group(1) if match else ""


def _extract_numbers(text: str) -> set[str]:
    return set(re.findall(r"(?<![A-Za-z])\d+(?:\.\d+)?", text))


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
    return issues


def _audit_required_artifacts(paper_root: Path) -> list[ValidationIssue]:
    required_artifacts = (
        ".paper-plugin/input_snapshot.md",
        ".paper-plugin/run_state.json",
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
        if artifact_path.is_file():
            continue
        issues.append(
            ValidationIssue(
                code="AUDIT_REQUIRED_ARTIFACT_MISSING",
                message=f"最终审计缺少必需产物：{relative_path}",
                object_id=relative_path,
                field="delivery",
            )
        )
    return issues


def _audit_latex_log(
    paper_root: Path,
    relative_path: str = "main.log",
) -> list[ValidationIssue]:
    log_path = paper_root / Path(relative_path)
    if not log_path.is_file():
        return []

    log_text = log_path.read_text(encoding="utf-8", errors="replace")
    blocking_patterns = (
        ("AUDIT_LATEX_FATAL_ERROR", r"(?m)^! (?:LaTeX|Package|Class) Error:"),
        ("AUDIT_LATEX_UNDEFINED_CONTROL", r"Undefined control sequence"),
        ("AUDIT_LATEX_UNDEFINED_REFERENCE", r"There were undefined references"),
        ("AUDIT_LATEX_UNDEFINED_CITATION", r"Citation [`'][^`']+[`'] .* undefined"),
        ("AUDIT_LATEX_MISSING_BIBLIOGRAPHY", r"No file .*\.bbl\."),
        ("AUDIT_LATEX_EMERGENCY_STOP", r"Emergency stop"),
        ("AUDIT_LATEX_FATAL_STOP", r"Fatal error occurred"),
    )
    issues: list[ValidationIssue] = []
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
        if kind == "method_diagram" and source_path.suffix.lower() != ".vsdx":
            issues.append(
                ValidationIssue(
                    code="AUDIT_VISIO_SOURCE_INVALID",
                    message="正式方法图的可编辑源文件必须是 VSDX",
                    object_id=artifact_id,
                    field="source_path",
                )
            )
        if kind == "numeric_figure" and source_path.suffix.lower() != ".m":
            issues.append(
                ValidationIssue(
                    code="AUDIT_MATLAB_SOURCE_INVALID",
                    message="实验数值图的生成源文件必须是 MATLAB .m 文件",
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

        export_values = artifact.get("export_paths")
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

        latex_value = artifact.get("latex_path")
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
    return issues


def _contains_numeric_json_value(value: Any) -> bool:
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, (int, float)):
        return True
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
        placeholder_payload = {
            key: value
            for key, value in item.items()
            if key not in {"demo_id", "experiment_id"}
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
        r"TBD:\s*EXP-|DEMO_ONLY|\[\[DEMO|\\DemoPlaceholder",
        flags=re.IGNORECASE,
    )
    allowed_suffixes = {".tex", ".md", ".json", ".csv", ".tsv", ".m"}
    issues: list[ValidationIssue] = []
    for path in paper_root.resolve().rglob("*"):
        if not path.is_file() or path.suffix.lower() not in allowed_suffixes:
            continue
        if ".git" in path.parts:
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


def initialize_demo_workspace(paper_root: Path) -> Path:
    normalized_root = paper_root.resolve()
    document = parse_paper_input(normalized_root / "paper_input.md")
    items = []
    for experiment in document.tables["experiments"]:
        if experiment.get("状态") == "verified":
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
    return manifest_path


def audit_project(paper_root: Path, profile: str) -> AuditReport:
    normalized_root = paper_root.resolve()
    input_path = normalized_root / "paper_input.md"
    document = parse_paper_input(input_path)
    issues: list[ValidationIssue] = []

    if profile == "demo":
        validation = validate_paper_input(document, normalized_root, "draft")
        issues.extend(
            issue for issue in validation.issues if issue.severity == "error"
        )
        issues.extend(audit_demo_manifest(normalized_root))
        status = (
            "blocked"
            if any(issue.severity == "error" for issue in issues)
            else "pass"
        )
        report = AuditReport(status=status, issues=issues)
        _write_audit_report(report, normalized_root)
        return report
    if profile != "submission":
        raise PaperPluginError(
            "AUDIT_PROFILE_INVALID",
            f"未知审计配置：{profile}",
        )
    issues.extend(_audit_input_lock(document, input_path))
    issues.extend(_audit_required_artifacts(normalized_root))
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
        abstract = _extract_abstract(main_tex.read_text(encoding="utf-8"))
        abstract_numbers = _extract_numbers(abstract)
        claim_numbers: set[str] = set()
        for claim in document.tables["claims"]:
            claim_numbers.update(_extract_numbers(claim.get("关键数值", "")))
        for number in sorted(abstract_numbers - claim_numbers):
            issues.append(
                ValidationIssue(
                    code="AUDIT_ABSTRACT_CLAIM_UNTRACEABLE",
                    message=f"Abstract 数值无法回溯到主张账本：{number}",
                    field="Abstract",
                )
            )

    issues.extend(_audit_artifact_manifest(normalized_root))
    issues.extend(_audit_latex_log(normalized_root))
    issues.extend(_audit_demo_markers(normalized_root))
    status = "blocked" if any(issue.severity == "error" for issue in issues) else "pass"
    report = AuditReport(status=status, issues=issues)
    _write_audit_report(report, normalized_root)
    return report


def _build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="paper-plugin",
        description="Academic Paper Plugin 的确定性输入、状态与审计工具",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="初始化 paper_input.md")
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

    advance_parser = subparsers.add_parser("advance", help="将指定阶段标记为通过")
    advance_parser.add_argument("paper_root", type=Path)
    advance_parser.add_argument("--stage", required=True)

    doctor_parser = subparsers.add_parser("doctor", help="检查本机前置条件")
    doctor_parser.add_argument("paper_root", type=Path, nargs="?")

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
    return parser


def _print_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _run_command(arguments: argparse.Namespace) -> int:
    command = arguments.command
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
        _print_json(report.to_dict())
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
        state = initialize_run_state(
            arguments.paper_root,
            locked_hash,
            arguments.profile,
        )
        _print_json({"status": "locked", "input_hash": locked_hash, "state": state})
        return 0
    if command == "status":
        _print_json(get_run_status(arguments.paper_root))
        return 0
    if command == "advance":
        _print_json(advance_stage(arguments.paper_root, arguments.stage))
        return 0
    if command == "doctor":
        report = run_doctor(arguments.paper_root)
        _print_json(report.to_dict())
        return 3 if report.blocked else 0
    if command == "audit":
        report = audit_project(arguments.paper_root, arguments.profile)
        _print_json(report.to_dict())
        return 3 if report.blocked else 0
    if command == "demo-init":
        manifest_path = initialize_demo_workspace(arguments.paper_root)
        _print_json({"status": "created", "path": str(manifest_path)})
        return 0
    raise PaperPluginError("COMMAND_UNKNOWN", f"未知命令：{command}")


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = _build_argument_parser()
    arguments = parser.parse_args(argv)
    exit_code = 0
    try:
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
