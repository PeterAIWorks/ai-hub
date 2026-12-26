#!/usr/bin/env python3
"""CLI entrypoint for the AI Video 4-stage pipeline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

WORKFLOW_DIR = Path(__file__).resolve().parent
if str(WORKFLOW_DIR) not in sys.path:
    sys.path.insert(0, str(WORKFLOW_DIR))

from common import AGENT_ROOT, load_env_file, read_json, read_text, write_json  # noqa: E402
from stage1_script import run_stage1  # noqa: E402
from stage2_images import run_stage2  # noqa: E402
from stage3_video import run_stage3  # noqa: E402
from stage4_jianying import run_stage4  # noqa: E402


STAGES = ("script", "images", "video", "jianying")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="AI Video：四步 AI 治愈系视频推文流水线。"
    )
    parser.add_argument(
        "--input",
        "-i",
        default=str(AGENT_ROOT / "examples" / "sample-brief.md"),
        help="故事 brief Markdown 路径",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=str(AGENT_ROOT / "examples" / "output"),
        help="输出目录",
    )
    parser.add_argument(
        "--stage",
        choices=("all",) + STAGES,
        default="all",
        help="运行全部阶段或单个阶段",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="本地样例模式：不调用付费接口，生成可验收的脚本、分镜、占位视频和剪映草稿",
    )
    parser.add_argument("--model", default=None, help="覆盖 OPENAI_MODEL")
    return parser


def _load_storyboard(output_dir: Path) -> dict:
    path = output_dir / "stage1" / "storyboard.json"
    if not path.is_file():
        raise FileNotFoundError(f"缺少 Stage 1 产物: {path}。请先运行 --stage script 或 --stage all。")
    return read_json(path)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    load_env_file()

    input_path = Path(args.input)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    wanted = STAGES if args.stage == "all" else (args.stage,)
    summary: dict = {"agent": "AI Video", "dry_run": args.dry_run, "stages": {}}

    try:
        if "script" in wanted:
            if not input_path.is_file():
                print(f"找不到输入文件: {input_path}", file=sys.stderr)
                return 2
            storyboard = run_stage1(
                read_text(input_path),
                output_dir,
                dry_run=args.dry_run,
                model=args.model,
            )
            summary["stages"]["script"] = {
                "title": storyboard.get("title"),
                "scenes": len(storyboard.get("scenes") or []),
                "storyboard": str(output_dir / "stage1" / "storyboard.json"),
            }
        else:
            storyboard = _load_storyboard(output_dir)

        if "images" in wanted:
            if "script" not in wanted:
                storyboard = _load_storyboard(output_dir)
            summary["stages"]["images"] = run_stage2(
                storyboard, output_dir, dry_run=args.dry_run
            )

        if "video" in wanted:
            if "script" not in wanted:
                storyboard = _load_storyboard(output_dir)
            summary["stages"]["video"] = run_stage3(
                storyboard, output_dir, dry_run=args.dry_run
            )

        if "jianying" in wanted:
            if "script" not in wanted:
                storyboard = _load_storyboard(output_dir)
            summary["stages"]["jianying"] = run_stage4(
                storyboard, output_dir, dry_run=args.dry_run
            )
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        print(f"AI Video 失败: {exc}", file=sys.stderr)
        return 1

    write_json(output_dir / "pipeline-summary.json", summary)
    print(f"AI Video 完成（stage={args.stage}, dry_run={args.dry_run}）")
    print(f"输出目录: {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
