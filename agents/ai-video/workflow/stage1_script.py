#!/usr/bin/env python3
"""Stage 1: healing story script and scene-by-scene storyboard JSON."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from common import extract_json_object, fill_prompt, load_prompt, parse_brief, write_json, write_text
from llm_client import chat_complete


STYLE_BIBLE = (
    "Consistent 2D storybook illustration, warm pastel palette, soft gouache texture, "
    "the same orange tabby cat with cream chest and round amber eyes, cozy window-side interior, "
    "gentle cinematic lighting, vertical composition, no text, no watermark."
)


def _stamp_subtitles(scenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cursor = 0.0
    stamped: list[dict[str, Any]] = []
    for index, scene in enumerate(scenes, start=1):
        duration = float(scene.get("duration_sec") or 4.0)
        narration = str(scene.get("narration") or "").strip()
        item = dict(scene)
        item["id"] = str(scene.get("id") or f"s{index:02d}")
        item["duration_sec"] = duration
        item["narration"] = narration
        item["subtitle"] = {
            "start": round(cursor, 3),
            "end": round(cursor + duration, 3),
            "text": narration,
        }
        stamped.append(item)
        cursor += duration
    return stamped


def build_dry_run_storyboard(brief_text: str) -> dict[str, Any]:
    brief = parse_brief(brief_text)
    title = brief["title"]
    raw_scenes = [
        {
            "id": "s01",
            "narration": "雨还在下。橘猫坐在窗台，听水珠敲玻璃。",
            "duration_sec": 4.0,
            "illustration_prompt": (
                "orange tabby cat sitting on a wooden windowsill, rain streaks on glass, "
                "quiet indoor dusk, warm lamp glow"
            ),
            "camera_motion": "slow push-in",
        },
        {
            "id": "s02",
            "narration": "雨丝慢慢变疏，窗边只剩轻轻的滴答声。",
            "duration_sec": 4.0,
            "illustration_prompt": (
                "same orange tabby cat watching thinning rain, droplets sliding down the window, "
                "soft blue-gray light turning warmer"
            ),
            "camera_motion": "gentle pan right",
        },
        {
            "id": "s03",
            "narration": "第一缕阳光落进来，湿漉漉的石板开始发亮。",
            "duration_sec": 4.5,
            "illustration_prompt": (
                "sunlight breaking through clouds onto wet stone tiles outside the window, "
                "orange tabby cat lifting its head, golden rim light"
            ),
            "camera_motion": "slow push-in",
        },
        {
            "id": "s04",
            "narration": "屋檐还在滴水，一滴，又一滴，像把安静还给院子。",
            "duration_sec": 4.0,
            "illustration_prompt": (
                "close view of eaves dripping water into a small puddle, orange tabby cat paws "
                "on the windowsill, sparkling droplets"
            ),
            "camera_motion": "subtle character motion",
        },
        {
            "id": "s05",
            "narration": "它慢慢走下窗台，把一片落叶推回花盆边。",
            "duration_sec": 5.0,
            "illustration_prompt": (
                "orange tabby cat stepping down from the windowsill, gently pushing a fallen leaf "
                "back beside a flower pot, wet courtyard stones"
            ),
            "camera_motion": "gentle pan left",
        },
        {
            "id": "s06",
            "narration": "雨停之后，世界很小，也刚刚好。",
            "duration_sec": 4.5,
            "illustration_prompt": (
                "orange tabby cat sitting beside the flower pot after rain, calm courtyard, "
                "warm evening light, peaceful ending frame"
            ),
            "camera_motion": "slow pull-back",
        },
    ]
    scenes = _stamp_subtitles(raw_scenes)
    total = round(sum(float(scene["duration_sec"]) for scene in scenes), 3)
    return {
        "agent": "AI Video",
        "stage": "script",
        "mode": "dry-run",
        "title": title,
        "logline": "雨停之后，一只橘猫把院子里的安静一点点找回来。",
        "style_bible": STYLE_BIBLE,
        "aspect_ratio": "9:16",
        "total_duration_sec": total,
        "brief": brief["raw"],
        "scenes": scenes,
    }


def build_live_storyboard(brief_text: str, model: str | None = None) -> dict[str, Any]:
    prompt = fill_prompt(load_prompt("healing_script_storyboard.md"), {"BRIEF": brief_text})
    raw = chat_complete(
        [
            {"role": "system", "content": "只输出合法 JSON 分镜。"},
            {"role": "user", "content": prompt},
        ],
        model=model,
    )
    data = extract_json_object(raw)
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("分镜 JSON 缺少 scenes")
    data["scenes"] = _stamp_subtitles(scenes)
    data["agent"] = "AI Video"
    data["stage"] = "script"
    data["mode"] = "live"
    data["total_duration_sec"] = round(
        sum(float(scene["duration_sec"]) for scene in data["scenes"]), 3
    )
    data.setdefault("style_bible", STYLE_BIBLE)
    data.setdefault("aspect_ratio", "9:16")
    data.setdefault("title", parse_brief(brief_text)["title"])
    return data


def render_script_markdown(storyboard: dict[str, Any]) -> str:
    lines = [
        f"# {storyboard.get('title', '治愈系脚本')}",
        "",
        str(storyboard.get("logline", "")).strip(),
        "",
        f"- 模式：{storyboard.get('mode')}",
        f"- 画幅：{storyboard.get('aspect_ratio')}",
        f"- 总时长：{storyboard.get('total_duration_sec')} 秒",
        "",
        "## 风格圣经",
        "",
        str(storyboard.get("style_bible", "")).strip(),
        "",
        "## 分镜",
        "",
    ]
    for scene in storyboard["scenes"]:
        subtitle = scene.get("subtitle") or {}
        lines.extend(
            [
                f"### {scene.get('id')} · {scene.get('duration_sec')}s",
                "",
                f"- 旁白：{scene.get('narration')}",
                f"- 镜头：{scene.get('camera_motion')}",
                f"- 字幕：{subtitle.get('start')} → {subtitle.get('end')}",
                f"- 插画：{scene.get('illustration_prompt')}",
                "",
            ]
        )
    return "\n".join(lines)


def run_stage1(
    brief_text: str,
    output_dir: Path,
    *,
    dry_run: bool,
    model: str | None = None,
) -> dict[str, Any]:
    storyboard = (
        build_dry_run_storyboard(brief_text)
        if dry_run
        else build_live_storyboard(brief_text, model=model)
    )
    stage_dir = output_dir / "stage1"
    write_json(stage_dir / "storyboard.json", storyboard)
    write_text(stage_dir / "script.md", render_script_markdown(storyboard))
    return storyboard
