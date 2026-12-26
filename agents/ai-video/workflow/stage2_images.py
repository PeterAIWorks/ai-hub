#!/usr/bin/env python3
"""Stage 2: batch 2D keyframe generation with pluggable providers."""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from checkpoint import is_done, mark_done
from common import env_int, fill_prompt, load_prompt, write_json, write_text
from png_writer import render_storybook_frame


class ImageError(RuntimeError):
    pass


def compose_keyframe_prompt(storyboard: dict[str, Any], scene: dict[str, Any]) -> str:
    template = (
        "{{STYLE_BIBLE}}\n\n"
        "Scene {{SCENE_ID}}: {{ILLUSTRATION_PROMPT}}\n\n"
        "Camera: {{CAMERA_MOTION}}\n"
        "Consistent character design, 2D storybook illustration, soft lighting, "
        "vertical 9:16 composition, no text, no watermark."
    )
    # Keep the prompt file as the human-facing spec; runtime uses the same fields.
    _ = load_prompt("keyframe_illustration.md")
    return fill_prompt(
        template,
        {
            "STYLE_BIBLE": str(storyboard.get("style_bible", "")).strip(),
            "SCENE_ID": str(scene.get("id", "")),
            "ILLUSTRATION_PROMPT": str(scene.get("illustration_prompt", "")).strip(),
            "CAMERA_MOTION": str(scene.get("camera_motion", "")).strip(),
        },
    )


def export_prompt_pack(storyboard: dict[str, Any], output_dir: Path) -> Path:
    lines = [
        f"# Prompt pack · {storyboard.get('title', 'AI Video')}",
        "",
        "将下列提示词粘贴到 Midjourney 或即梦。每条对应一个分镜。",
        "",
    ]
    pack = []
    for scene in storyboard["scenes"]:
        prompt = compose_keyframe_prompt(storyboard, scene)
        item = {
            "id": scene["id"],
            "openai_or_generic": prompt,
            "midjourney": prompt.replace("\n", " ") + " --ar 9:16 --stylize 150 --v 6",
            "jimeng": (
                f"{prompt}\n竖构图，2D 绘本插画，角色外形与前序分镜保持一致，"
                "柔和光线，画面中不要出现文字和水印。"
            ),
        }
        pack.append(item)
        lines.extend(
            [
                f"## {scene['id']}",
                "",
                "### Midjourney",
                "",
                "```text",
                item["midjourney"],
                "```",
                "",
                "### 即梦",
                "",
                "```text",
                item["jimeng"],
                "```",
                "",
            ]
        )
    pack_path = output_dir / "prompt-pack.md"
    write_text(pack_path, "\n".join(lines))
    write_json(output_dir / "prompt-pack.json", pack)
    return pack_path


def _download(url: str, dest: Path, timeout: float = 60) -> None:
    with urllib.request.urlopen(url, timeout=timeout) as response:
        dest.write_bytes(response.read())


def generate_openai_image(prompt: str, dest: Path) -> None:
    api_key = (
        os.environ.get("IMAGE_API_KEY", "").strip()
        or os.environ.get("OPENAI_API_KEY", "").strip()
    )
    if not api_key:
        raise ImageError("未配置 IMAGE_API_KEY / OPENAI_API_KEY，无法调用出图接口。")
    base_url = (
        os.environ.get("IMAGE_BASE_URL")
        or os.environ.get("OPENAI_BASE_URL")
        or "https://api.openai.com/v1"
    ).rstrip("/")
    model = os.environ.get("IMAGE_MODEL", "dall-e-3")
    size = os.environ.get("IMAGE_SIZE", "1024x1792")
    payload = {
        "model": model,
        "prompt": prompt,
        "size": size,
        "n": 1,
        "response_format": "b64_json",
    }
    request = urllib.request.Request(
        f"{base_url}/images/generations",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise ImageError(f"Images HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise ImageError(f"Images 请求失败: {exc}") from exc

    data = (body.get("data") or [{}])[0]
    dest.parent.mkdir(parents=True, exist_ok=True)
    if data.get("b64_json"):
        dest.write_bytes(base64.b64decode(data["b64_json"]))
        return
    if data.get("url"):
        _download(data["url"], dest)
        return
    raise ImageError(f"出图接口未返回图片数据: {body}")


def run_stage2(
    storyboard: dict[str, Any],
    output_dir: Path,
    *,
    dry_run: bool,
) -> dict[str, Any]:
    stage_dir = output_dir / "stage2"
    frames_dir = stage_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = stage_dir / "checkpoint.json"
    export_prompt_pack(storyboard, stage_dir)

    width = env_int("VIDEO_WIDTH", 720)
    height = env_int("VIDEO_HEIGHT", 1280)
    provider = "dry-run" if dry_run else os.environ.get("IMAGE_PROVIDER", "openai").strip()
    scenes = storyboard["scenes"]
    manifest = []

    for index, scene in enumerate(scenes):
        scene_id = scene["id"]
        frame_path = frames_dir / f"{scene_id}.png"
        prompt = compose_keyframe_prompt(storyboard, scene)
        if is_done(checkpoint_path, scene_id, frame_path):
            manifest.append(
                {
                    "id": scene_id,
                    "path": str(frame_path),
                    "provider": provider,
                    "resumed": True,
                    "prompt": prompt,
                }
            )
            continue

        if dry_run or provider == "prompt-pack":
            render_storybook_frame(
                frame_path,
                width=width,
                height=height,
                scene_index=index,
                scene_count=len(scenes),
            )
        elif provider == "openai":
            generate_openai_image(prompt, frame_path)
        else:
            raise ImageError(f"未知 IMAGE_PROVIDER: {provider}")

        mark_done(
            checkpoint_path,
            scene_id,
            {"path": str(frame_path), "provider": provider},
        )
        manifest.append(
            {
                "id": scene_id,
                "path": str(frame_path),
                "provider": provider,
                "resumed": False,
                "prompt": prompt,
            }
        )

    result = {
        "stage": "images",
        "provider": provider,
        "frame_count": len(manifest),
        "frames": manifest,
        "checkpoint": str(checkpoint_path),
    }
    write_json(stage_dir / "manifest.json", result)
    return result
