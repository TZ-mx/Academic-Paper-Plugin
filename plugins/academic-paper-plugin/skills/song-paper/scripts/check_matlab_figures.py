#!/usr/bin/env python3
"""检查指定的实验图导出是否有同名 MATLAB 源码。"""

import argparse
from pathlib import Path
import sys


FIG_EXTS = {".pdf", ".eps", ".png", ".tif", ".tiff", ".jpg", ".jpeg"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("latex_project_dir")
    parser.add_argument("--matlab-dir", default="matlabcode")
    parser.add_argument("--figures-dir", default="figures")
    parser.add_argument("--figure", action="append", help="相对于论文根目录的实验图，可重复指定")
    args = parser.parse_args()

    root = Path(args.latex_project_dir).resolve()
    if not root.is_dir():
        raise NotADirectoryError(root)

    matlab_dir = root / args.matlab_dir
    if not matlab_dir.is_dir():
        raise NotADirectoryError(matlab_dir)
    if args.figure:
        figure_files = [root / path for path in args.figure]
    else:
        figures_dir = root / args.figures_dir
        if not figures_dir.is_dir():
            raise NotADirectoryError(figures_dir)
        figure_files = sorted(
            path
            for path in figures_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in FIG_EXTS
        )
    if not figure_files:
        parser.error("未找到要检查的实验图")
    missing = []
    for fig in figure_files:
        if not fig.is_file() or fig.suffix.lower() not in FIG_EXTS:
            parser.error(f"实验图不存在或格式不受支持：{fig}")
        matlab_file = matlab_dir / f"{fig.stem}.m"
        if not matlab_file.is_file():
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
