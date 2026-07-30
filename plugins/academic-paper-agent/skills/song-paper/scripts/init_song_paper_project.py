#!/usr/bin/env python3
"""初始化 song-paper 论文项目目录。"""

from pathlib import Path
import sys


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: init_song_paper_project.py <latex_project_dir>")
        return 2

    root = Path(sys.argv[1]).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Project directory does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    (root / "matlabcode").mkdir(exist_ok=True)
    (root / "figures").mkdir(exist_ok=True)
    ref = root / "ref.bib"
    if not ref.exists():
        ref.write_text("", encoding="utf-8")

    print(f"OK: {root}")
    print("created_or_verified: ref.bib, matlabcode, figures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
