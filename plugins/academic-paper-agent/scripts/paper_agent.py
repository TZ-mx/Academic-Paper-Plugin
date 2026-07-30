import hashlib
import json
import re
import shutil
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
    "13. 输入冲突与作者确认记录",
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
    "conflicts": ("13. 输入冲突与作者确认记录", "conflict_id"),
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
    "conflict_id": re.compile(r"^CONFLICT-[A-Z0-9][A-Z0-9-]*$"),
}

REFERENCE_PATTERN = re.compile(
    r"\b(?:MTH|CONTRIB|MET|EXP|CLM|AST|CSEED|UNK|NOINF|CONFLICT)"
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


class PaperAgentError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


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
    if document.metadata.get("schema_version") != "1.0":
        _issue(
            issues,
            "INPUT_SCHEMA_VERSION_UNSUPPORTED",
            "当前仅支持 schema_version 1.0",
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


def validate_paper_input(
    document: PaperInputDocument, paper_root: Path
) -> ValidationReport:
    issues: list[ValidationIssue] = []
    _validate_metadata(document, issues)
    _validate_sections(document, issues)
    all_ids, _ = _collect_ids(document, issues)
    _validate_enums(document, issues)
    _validate_references(document, all_ids, issues)
    _validate_paths(document, paper_root.resolve(), issues)
    _validate_conflicts_and_unknowns(document, issues)
    status = "blocked" if any(issue.severity == "error" for issue in issues) else "pass"
    return ValidationReport(status=status, issues=issues)


def write_validation_outputs(report: ValidationReport, paper_root: Path) -> None:
    state_directory = paper_root.resolve() / ".paper-agent"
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
        raise PaperAgentError(
            "INPUT_ALREADY_EXISTS",
            f"目标文件已存在，拒绝覆盖：{target}",
        )
    template = Path(__file__).resolve().parents[1] / "assets" / "paper_input.template.md"
    if not template.is_file():
        raise PaperAgentError(
            "INPUT_TEMPLATE_MISSING",
            f"插件输入模板不存在：{template}",
        )
    shutil.copyfile(template, target)
    return target


def _canonical_input_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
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
        raise PaperAgentError(
            "INPUT_REQUIRED_FIELD_MISSING",
            f"无法更新缺失的 Front Matter 字段：{key}",
        )
    return updated


def lock_paper_input(path: Path, confirmed: bool) -> str:
    if not confirmed:
        raise PaperAgentError(
            "INPUT_CONFIRMATION_REQUIRED",
            "锁定 paper_input.md 前必须由作者显式确认",
        )

    normalized_path = path.resolve()
    paper_root = normalized_path.parent
    document = parse_paper_input(normalized_path)
    report = validate_paper_input(document, paper_root)
    write_validation_outputs(report, paper_root)
    if report.blocked:
        raise PaperAgentError(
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

    state_directory = paper_root / ".paper-agent"
    state_directory.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(normalized_path, state_directory / "input_snapshot.md")
    return locked_hash


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    temporary_path.replace(path)


def initialize_run_state(paper_root: Path, input_hash: str) -> dict[str, Any]:
    normalized_root = paper_root.resolve()
    input_path = normalized_root / "paper_input.md"
    if not input_path.is_file():
        raise PaperAgentError(
            "INPUT_NOT_FOUND",
            f"论文目录缺少 paper_input.md：{input_path}",
        )
    document = parse_paper_input(input_path)
    if document.metadata.get("input_status") != "locked":
        raise PaperAgentError(
            "STATE_INPUT_NOT_LOCKED",
            "初始化运行状态前必须锁定 paper_input.md",
        )
    current_hash = canonical_input_hash(input_path)
    if current_hash != input_hash or document.metadata.get("locked_hash") != input_hash:
        raise PaperAgentError(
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
        "schema_version": "1.0",
        "project_id": document.metadata.get("project_id"),
        "input_hash": input_hash,
        "input_changed": False,
        "updated_at": timestamp,
        "stages": stages,
    }
    _write_json(normalized_root / ".paper-agent" / "run_state.json", state)
    return state


def _load_run_state(paper_root: Path) -> dict[str, Any]:
    state_path = paper_root.resolve() / ".paper-agent" / "run_state.json"
    if not state_path.is_file():
        raise PaperAgentError(
            "STATE_NOT_FOUND",
            f"运行状态不存在：{state_path}",
        )
    try:
        payload = json.loads(state_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PaperAgentError(
            "STATE_INVALID",
            f"运行状态不是有效 JSON：{state_path}",
        ) from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("stages"), dict):
        raise PaperAgentError(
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
    for stage_id in STAGE_ORDER[3:]:
        stages[stage_id]["status"] = "pending"
        stages[stage_id]["started_at"] = None
        stages[stage_id]["completed_at"] = None
        stages[stage_id]["output_hash"] = None
        stages[stage_id]["blocking_reason"] = None
    _write_json(paper_root.resolve() / ".paper-agent" / "run_state.json", state)


def get_run_status(paper_root: Path) -> dict[str, Any]:
    normalized_root = paper_root.resolve()
    state = _load_run_state(normalized_root)
    input_path = normalized_root / "paper_input.md"
    current_hash = canonical_input_hash(input_path)
    if current_hash != state.get("input_hash"):
        _invalidate_changed_input(normalized_root, state)
    return state


def advance_stage(paper_root: Path, stage_id: str) -> dict[str, Any]:
    normalized_root = paper_root.resolve()
    state = _load_run_state(normalized_root)
    if stage_id not in STAGE_ORDER:
        raise PaperAgentError(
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
        raise PaperAgentError(
            "STATE_INPUT_HASH_MISMATCH",
            "paper_input.md 已变化，必须重新校验和锁定",
        )

    stage_index = STAGE_ORDER.index(stage_id)
    upstream = STAGE_ORDER[:stage_index]
    unpassed = [
        upstream_id
        for upstream_id in upstream
        if state["stages"][upstream_id]["status"] != "passed"
    ]
    if unpassed:
        raise PaperAgentError(
            "STATE_UPSTREAM_NOT_PASSED",
            f"阶段 {stage_id} 的上游尚未通过：{', '.join(unpassed)}",
        )

    stage = state["stages"][stage_id]
    if stage["status"] == "passed":
        return state
    timestamp = _utc_timestamp()
    stage["status"] = "passed"
    stage["started_at"] = stage["started_at"] or timestamp
    stage["completed_at"] = timestamp
    stage["blocking_reason"] = None
    state["updated_at"] = timestamp
    _write_json(normalized_root / ".paper-agent" / "run_state.json", state)
    return state
