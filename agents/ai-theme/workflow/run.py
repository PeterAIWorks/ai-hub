#!/usr/bin/env python3
"""CLI entrypoint for AI Theme."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

WORKFLOW_DIR = Path(__file__).resolve().parent
if str(WORKFLOW_DIR) not in sys.path:
    sys.path.insert(0, str(WORKFLOW_DIR))

from common import AGENT_ROOT, load_env_file, parse_note, read_text  # noqa: E402
from theme_engine import (  # noqa: E402
    build_dry_run_package,
    build_live_package,
    write_package,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="AI Theme：把 builder 原始笔记变成 X 主帖、三段自回复和信息图 brief。"
    )
    parser.add_argument(
        "--input",
        "-i",
        default=str(AGENT_ROOT / "examples" / "sample-note.md"),
        help="原始笔记 Markdown 路径",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=str(AGENT_ROOT / "examples" / "output"),
        help="输出目录",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="不调用外部 API，使用本地规则生成结构化结果",
    )
    parser.add_argument("--model", default=None, help="覆盖 OPENAI_MODEL")
    parser.add_argument(
        "--print-json",
        action="store_true",
        help="同时把 package.json 打印到标准输出",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    load_env_file()

    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"找不到输入文件: {input_path}", file=sys.stderr)
        return 2

    note_text = read_text(input_path)
    if args.dry_run:
        package = build_dry_run_package(parse_note(note_text))
    else:
        package = build_live_package(note_text, model=args.model)

    output_dir = Path(args.output)
    paths = write_package(output_dir, package)

    print(f"AI Theme 完成（mode={package['mode']}）")
    print(f"主帖: {paths['main_post']}")
    print(f"评论串: {paths['thread']}")
    print(f"视觉 brief: {paths['visual_json']}")
    print(f"打包结果: {paths['package_json']}")
    if args.print_json:
        print(json.dumps(package, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
