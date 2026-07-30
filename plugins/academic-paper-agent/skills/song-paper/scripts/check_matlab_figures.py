#!/usr/bin/env python3
"""检查实验结果图是否存在同名 Matlab 源代码。"""

import argparse
from pathlib import Path
import sys


FIG_EXTS = {".pdf", ".eps", ".png", ".tif", ".tiff", ".jpg", ".jpeg"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("latex_project_dir")
    parser.add_argument("--matlab-dir", default="matlabcode")
    parser.add_argument("--figures-dir", default="figures")
    args = parser.parse_args()

    root = Path(args.latex_project_dir).resolve()
    if not root.is_dir():
        raise NotADirectoryError(root)

    matlab_dir = root / args.matlab_dir
    figures_dir = root / args.figures_dir
    if not matlab_dir.is_dir():
        raise NotADirectoryError(matlab_dir)
    if not figures_dir.is_dir():
        raise NotADirectoryError(figures_dir)

    figure_files = [p for p in figures_dir.rglob("*") if p.suffix.lower() in FIG_EXTS]
    missing = []
    for fig in figure_files:
        matlab_file = matlab_dir / f"{fig.stem}.m"
        if not matlab_file.exists():
            missing.append((fig, matlab_file))

    if not missing:
        print("OK: every figure has same-named Matlab source")
        return 0

    print("Missing Matlab source files:")
    for fig, matlab_file in missing:
        print(f"- figure: {fig}")
        print(f"  expected: {matlab_file}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
