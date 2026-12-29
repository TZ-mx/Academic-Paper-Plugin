#!/usr/bin/env python3
"""初始化 song-paper 论文项目目录。"""

from pathlib import Path
import sys


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: init_song_paper_project.py <latex_project_dir>")
        return 2

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
    from paper_plugin import prepare_manuscript

    entry = prepare_manuscript(Path(sys.argv[1]))
    root = entry.parent
    (root / "matlabcode").mkdir(exist_ok=True)
    (root / "figures").mkdir(exist_ok=True)
    print(f"OK: {entry}")
    print("created_or_verified: matlabcode, figures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
