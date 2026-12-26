#!/usr/bin/env python3
"""AI Theme engine: polish a builder note into a post, thread, and visual brief."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from common import (
    extract_json_object,
    fill_prompt,
    load_prompt,
    parse_note,
    write_json,
    write_text,
)
from llm_client import chat_complete


def _clip(text: str, limit: int) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def build_dry_run_package(note: dict[str, Any]) -> dict[str, Any]:
    title = note["title"]
    takeaways = note["takeaways"]
    first = takeaways[0]
    second = takeaways[1] if len(takeaways) > 1 else "把步骤拆开，主帖只留结论"
    third = takeaways[2] if len(takeaways) > 2 else "主帖负责钩子，细节放到自回复"
    fourth = takeaways[3] if len(takeaways) > 3 else "配图用信息图，突出一个结论"

    main_post = "\n".join(
        [
            title,
            "",
            "把原始笔记收成一条可发布的主题帖，我现在固定这样做：",
            "",
            f"• {_clip(first, 42)}",
            f"• {_clip(second, 42)}",
            f"• {_clip(third, 42)}",
            "",
            "完整拆解放在下面 3 条自回复里，需要的可以直接收藏。",
        ]
    )

    replies = [
        {
            "index": 1,
            "role": "problem",
            "text": "\n".join(
                [
                    "1/3 先说原来卡在哪。",
                    "",
                    f"主题是「{title}」。",
                    f"旧做法最耗时的地方是：{_clip(first, 48)}",
                    "笔记写得很全，直接发出去却缺少钩子和阅读节奏。",
                ]
            ),
        },
        {
            "index": 2,
            "role": "method",
            "text": "\n".join(
                [
                    "2/3 我现在固定用这 3 步：",
                    "",
                    f"① 先保留原始事实：{_clip(first, 40)}",
                    f"② 主帖只写结论和收益：{_clip(second, 40)}",
                    f"③ 细节拆进自回复，并补一张信息图：{_clip(third, 40)}",
                ]
            ),
        },
        {
            "index": 3,
            "role": "result",
            "text": "\n".join(
                [
                    "3/3 这样做之后，分享成本明显下降。",
                    "",
                    f"读者先看到结论，再按需展开：{_clip(fourth, 42)}",
                    "这套结构适合日常 builder 记录、工作流复盘和工具试用。",
                    "你现在发主题帖时，最耗时的是起标题、拆步骤，还是做配图？",
                ]
            ),
        },
    ]

    visual = {
        "title": title,
        "format": "1080x1350 竖版信息图",
        "audience": "builder / 独立开发者",
        "layout": ["顶部一句钩子", "中部三步方法", "底部一个可执行结论"],
        "palette": ["#0F172A", "#38BDF8", "#F8FAFC", "#FBBF24"],
        "typography": "标题粗黑体，正文简洁无衬线，留白充足",
        "must_include": [_clip(item, 28) for item in takeaways[:3]],
        "avoid": ["大段原文", "超过 5 种颜色", "无法核验的精确数据"],
        "image_prompt": (
            "Vertical 1080x1350 infographic poster, clean editorial layout, "
            "dark navy background, cyan accent, generous whitespace. "
            f"Headline: {title}. Three numbered steps derived from a builder workflow. "
            "Minimal icons, high readability, no photorealistic clutter, "
            "Chinese title with short labels, poster-ready composition."
        ),
        "alt_text": f"信息图：{title}。展示三步方法与一个结论，适合作为主题帖配图。",
        "source_takeaways": takeaways,
    }

    return {
        "agent": "AI Theme",
        "mode": "dry-run",
        "title": title,
        "main_post": main_post,
        "replies": replies,
        "visual_brief": visual,
    }


def build_live_package(note_text: str, model: str | None = None) -> dict[str, Any]:
    note = parse_note(note_text)
    main_prompt = fill_prompt(load_prompt("main_post_polisher.md"), {"NOTE": note_text})
    main_post = chat_complete(
        [
            {"role": "system", "content": "你是克制、具体的中文 X 内容编辑。"},
            {"role": "user", "content": main_prompt},
        ],
        model=model,
    )

    thread_prompt = fill_prompt(
        load_prompt("comment_thread_generator.md"),
        {"NOTE": note_text, "MAIN_POST": main_post},
    )
    thread_raw = chat_complete(
        [
            {"role": "system", "content": "只输出合法 JSON。"},
            {"role": "user", "content": thread_prompt},
        ],
        model=model,
    )
    thread_data = extract_json_object(thread_raw)
    replies = thread_data.get("replies")
    if not isinstance(replies, list) or len(replies) != 3:
        raise ValueError("评论串生成结果必须包含恰好 3 条 replies")

    visual_prompt = fill_prompt(
        load_prompt("infographic_prompt_generator.md"),
        {"NOTE": note_text, "MAIN_POST": main_post},
    )
    visual_raw = chat_complete(
        [
            {"role": "system", "content": "只输出合法 JSON。"},
            {"role": "user", "content": visual_prompt},
        ],
        model=model,
    )
    visual = extract_json_object(visual_raw)

    return {
        "agent": "AI Theme",
        "mode": "live",
        "title": note["title"],
        "main_post": main_post.strip(),
        "replies": replies,
        "visual_brief": visual,
    }


def render_thread_markdown(package: dict[str, Any]) -> str:
    lines = ["# 自回复评论串", ""]
    for reply in package["replies"]:
        lines.append(f"## 回复 {reply.get('index', '')} · {reply.get('role', '')}")
        lines.append("")
        lines.append(str(reply.get("text", "")).strip())
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_visual_markdown(brief: dict[str, Any]) -> str:
    layout = brief.get("layout") or []
    palette = brief.get("palette") or []
    must_include = brief.get("must_include") or []
    avoid = brief.get("avoid") or []
    lines = [
        f"# {brief.get('title', '视觉 brief')}",
        "",
        f"- 画幅：{brief.get('format', '')}",
        f"- 受众：{brief.get('audience', '')}",
        f"- 字体：{brief.get('typography', '')}",
        "",
        "## 构图",
        "",
    ]
    lines.extend(f"- {item}" for item in layout)
    lines.extend(["", "## 配色", ""])
    lines.extend(f"- `{item}`" for item in palette)
    lines.extend(["", "## 必须出现", ""])
    lines.extend(f"- {item}" for item in must_include)
    lines.extend(["", "## 避免", ""])
    lines.extend(f"- {item}" for item in avoid)
    lines.extend(
        [
            "",
            "## 图像提示词",
            "",
            str(brief.get("image_prompt", "")).strip(),
            "",
            "## 替代文本",
            "",
            str(brief.get("alt_text", "")).strip(),
            "",
        ]
    )
    return "\n".join(lines)


def render_package_markdown(package: dict[str, Any]) -> str:
    lines = [
        f"# {package.get('title', 'AI Theme 输出')}",
        "",
        f"- 智能体：{package.get('agent')}",
        f"- 模式：{package.get('mode')}",
        "",
        "## 主帖",
        "",
        package["main_post"].strip(),
        "",
        "## 自回复",
        "",
    ]
    for reply in package["replies"]:
        lines.append(f"### {reply.get('index')}. {reply.get('role')}")
        lines.append("")
        lines.append(str(reply.get("text", "")).strip())
        lines.append("")
    lines.extend(
        [
            "## 视觉提示词",
            "",
            str(package["visual_brief"].get("image_prompt", "")).strip(),
            "",
        ]
    )
    return "\n".join(lines)


def write_package(output_dir: Path, package: dict[str, Any]) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "main_post": output_dir / "main-post.md",
        "thread": output_dir / "thread.md",
        "visual_json": output_dir / "visual-brief.json",
        "visual_md": output_dir / "visual-brief.md",
        "package_json": output_dir / "package.json",
        "package_md": output_dir / "package.md",
    }
    write_text(paths["main_post"], package["main_post"].strip() + "\n")
    write_text(paths["thread"], render_thread_markdown(package))
    write_json(paths["visual_json"], package["visual_brief"])
    write_text(paths["visual_md"], render_visual_markdown(package["visual_brief"]))
    write_json(paths["package_json"], package)
    write_text(paths["package_md"], render_package_markdown(package))
    return {key: str(path) for key, path in paths.items()}
