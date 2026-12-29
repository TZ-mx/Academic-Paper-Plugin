import argparse
import hashlib
import json
from pathlib import Path


SKILL_METADATA = {
    "academic-anti-defensive-writing": {
        "version": "1.0.1",
        "source": "https://github.com/TZ-mx/Academic-Paper-Plugin",
        "license": "MIT",
    },
    "method-system-figure": {
        "version": "0.5.0",
        "source": "https://github.com/TZ-mx/Academic-Paper-Plugin",
        "license": "MIT",
    },
    "experiment-readiness-review": {
        "version": "0.8.0",
        "source": "https://github.com/TZ-mx/Academic-Paper-Plugin",
        "license": "MIT",
    },
    "paper-intake": {
        "version": "0.8.0",
        "source": "https://github.com/TZ-mx/Academic-Paper-Plugin",
        "license": "MIT",
    },
    "paper-orchestrator": {
        "version": "0.8.1",
        "source": "https://github.com/TZ-mx/Academic-Paper-Plugin",
        "license": "MIT",
    },
    "paper-auditor": {
        "version": "0.8.1",
        "source": "https://github.com/TZ-mx/Academic-Paper-Plugin",
        "license": "MIT",
    },
    "song-paper": {
        "version": "2026.12.29.2",
        "source": "Mingxin Song personal skill",
        "license": "MIT",
    },
    "nature-writing": {
        "version": "1.5.0+paper.6",
        "source": "https://github.com/Yuan1z0825/nature-skills",
        "license": "Apache-2.0",
    },
    "nature-citation": {
        "version": "2.1.0",
        "source": "https://github.com/Yuan1z0825/nature-skills",
        "license": "Apache-2.0",
    },
    "nature-polishing": {
        "version": "6.6.0+paper.6",
        "source": "https://github.com/Yuan1z0825/nature-skills",
        "license": "Apache-2.0",
    },
    "nature-figure": {
        "version": "2.8.0-runtime-subset",
        "source": "https://github.com/Yuan1z0825/nature-skills",
        "license": "Apache-2.0",
    },
    "nature-reviewer": {
        "version": "1.5.0",
        "source": "https://github.com/Yuan1z0825/nature-skills",
        "license": "Apache-2.0",
    },
    "scientific-writing": {
        "version": "2026.12.29",
        "source": "https://github.com/K-Dense-AI/scientific-agent-skills",
        "license": "MIT",
    },
}
TEXT_SUFFIXES = {".json", ".m", ".md", ".py", ".r", ".sty", ".tex", ".txt", ".yaml", ".yml"}


def list_skill_files(skill_directory: Path) -> list[Path]:
    return sorted(
        path
        for path in skill_directory.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and path.suffix != ".pyc"
    )


def calculate_skill_hash(skill_directory: Path) -> str:
    digest = hashlib.sha256()
    for path in list_skill_files(skill_directory):
        relative = path.relative_to(skill_directory).as_posix()
        content = path.read_bytes()
        if path.suffix.lower() in TEXT_SUFFIXES:
            content = content.removeprefix(b"\xef\xbb\xbf")
            content = content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(content)
        digest.update(b"\0")
    return digest.hexdigest()


def build_lock(skills_root: Path) -> dict[str, object]:
    entries: list[dict[str, object]] = []
    for name in sorted(SKILL_METADATA):
        directory = skills_root / name
        if not (directory / "SKILL.md").is_file():
            raise FileNotFoundError(f"缺少必须 Skill：{name}")
        files = list_skill_files(directory)
        entries.append(
            {
                "name": name,
                **SKILL_METADATA[name],
                "file_count": len(files),
                "sha256": calculate_skill_hash(directory),
            }
        )
    return {
        "schema_version": "1.0",
        "hash_algorithm": "sha256(path\\0normalized-content\\0)",
        "skills": entries,
    }


def render_lock(payload: dict[str, object]) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="生成或检查 Skill 依赖锁")
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    skills_root = repo_root / "plugins" / "academic-paper-plugin" / "skills"
    lock_path = skills_root / "skill-lock.json"
    expected = render_lock(build_lock(skills_root))

    if arguments.check:
        if not lock_path.is_file() or lock_path.read_text(encoding="utf-8") != expected:
            print("skill-lock.json is stale")
            return 1
        print("skill-lock.json is current")
        return 0

    lock_path.write_text(expected, encoding="utf-8", newline="\n")
    print(f"Wrote {lock_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
