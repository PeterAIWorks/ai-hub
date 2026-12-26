#!/usr/bin/env python3
"""Stage 3: pluggable image-to-video adapters with local dry-run clips."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from checkpoint import is_done, mark_done
from common import env_float, env_int, fill_prompt, load_prompt, write_json, write_text


class VideoError(RuntimeError):
    pass


def compose_motion_prompt(scene: dict[str, Any]) -> str:
    _ = load_prompt("image_to_video_motion.md")
    template = (
        "{{CAMERA_MOTION}}. Gentle healing short-film motion, keep the 2D storybook "
        "illustration style, stable character identity, soft natural movement, "
        "no morphing, no extra limbs, no text."
    )
    return fill_prompt(template, {"CAMERA_MOTION": str(scene.get("camera_motion", "slow push-in"))})


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def render_placeholder_clip(
    image_path: Path,
    clip_path: Path,
    *,
    duration: float,
    width: int,
    height: int,
    fps: int,
) -> str:
    clip_path.parent.mkdir(parents=True, exist_ok=True)
    if ffmpeg_available():
        cmd = [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(image_path),
            "-t",
            f"{duration:.3f}",
            "-vf",
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,fps={fps},format=yuv420p",
            "-an",
            str(clip_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise VideoError(f"ffmpeg 生成占位视频失败: {proc.stderr[-800:]}")
        return "ffmpeg-placeholder"

    # Fallback: keep a playable still-sequence substitute next to a copied frame.
    fallback = clip_path.with_suffix(".png")
    shutil.copyfile(image_path, fallback)
    write_text(
        clip_path.with_suffix(".txt"),
        "ffmpeg 未安装，已保留静帧作为占位。安装 ffmpeg 后可生成 mp4。\n",
    )
    return "still-fallback"


def _http_json(url: str, payload: dict[str, Any] | None, api_key: str, method: str) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise VideoError(f"Video HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise VideoError(f"Video 请求失败: {exc}") from exc


def submit_and_poll_generic(
    *,
    image_path: Path,
    prompt: str,
    duration: float,
    dest: Path,
) -> None:
    api_key = os.environ.get("VIDEO_API_KEY", "").strip()
    submit_url = os.environ.get("VIDEO_SUBMIT_URL", "").strip()
    poll_url = os.environ.get("VIDEO_POLL_URL", "").strip()
    if not api_key or not submit_url or not poll_url:
        raise VideoError(
            "图生视频需要 VIDEO_API_KEY、VIDEO_SUBMIT_URL、VIDEO_POLL_URL。也可改用 --dry-run。"
        )

    image_b64 = __import__("base64").b64encode(image_path.read_bytes()).decode("ascii")
    submitted = _http_json(
        submit_url,
        {
            "image_base64": image_b64,
            "prompt": prompt,
            "duration_sec": duration,
        },
        api_key,
        "POST",
    )
    job_id = submitted.get("id") or submitted.get("job_id") or submitted.get("task_id")
    if not job_id:
        raise VideoError(f"提交接口未返回任务 id: {submitted}")

    interval = env_float("VIDEO_POLL_INTERVAL", 5.0)
    timeout = env_float("VIDEO_POLL_TIMEOUT", 300.0)
    deadline = time.time() + timeout
    status_url = poll_url.replace("{job_id}", str(job_id)).replace("{id}", str(job_id))
    while time.time() < deadline:
        status = _http_json(status_url, None, api_key, "GET")
        state = str(status.get("status") or status.get("state") or "").lower()
        if state in {"succeeded", "success", "completed", "done"}:
            video_url = status.get("video_url") or status.get("url") or (status.get("output") or {}).get("url")
            if not video_url:
                raise VideoError(f"任务完成但没有视频地址: {status}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(video_url, timeout=120) as response:
                dest.write_bytes(response.read())
            return
        if state in {"failed", "error", "canceled", "cancelled"}:
            raise VideoError(f"图生视频失败: {status}")
        time.sleep(interval)
    raise VideoError(f"图生视频轮询超时: {job_id}")


def run_stage3(
    storyboard: dict[str, Any],
    output_dir: Path,
    *,
    dry_run: bool,
) -> dict[str, Any]:
    stage_dir = output_dir / "stage3"
    clips_dir = stage_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = stage_dir / "checkpoint.json"
    frames_dir = output_dir / "stage2" / "frames"
    width = env_int("VIDEO_WIDTH", 720)
    height = env_int("VIDEO_HEIGHT", 1280)
    fps = env_int("VIDEO_FPS", 25)
    provider = "dry-run" if dry_run else os.environ.get("VIDEO_PROVIDER", "generic").strip()
    clips = []

    for scene in storyboard["scenes"]:
        scene_id = scene["id"]
        image_path = frames_dir / f"{scene_id}.png"
        if not image_path.is_file():
            raise VideoError(f"缺少分镜图: {image_path}。请先运行 Stage 2。")
        clip_path = clips_dir / f"{scene_id}.mp4"
        prompt = compose_motion_prompt(scene)
        duration = float(scene.get("duration_sec") or 4.0)

        if is_done(checkpoint_path, scene_id, clip_path if clip_path.exists() else None):
            clips.append(
                {
                    "id": scene_id,
                    "path": str(clip_path if clip_path.exists() else image_path),
                    "provider": provider,
                    "resumed": True,
                    "prompt": prompt,
                    "duration_sec": duration,
                }
            )
            continue

        if dry_run:
            mode = render_placeholder_clip(
                image_path,
                clip_path,
                duration=duration,
                width=width,
                height=height,
                fps=fps,
            )
            produced = clip_path if clip_path.exists() else image_path
        elif provider == "generic":
            submit_and_poll_generic(
                image_path=image_path,
                prompt=prompt,
                duration=duration,
                dest=clip_path,
            )
            mode = "generic"
            produced = clip_path
        else:
            raise VideoError(f"未知 VIDEO_PROVIDER: {provider}")

        mark_done(
            checkpoint_path,
            scene_id,
            {"path": str(produced), "provider": provider, "mode": mode},
        )
        clips.append(
            {
                "id": scene_id,
                "path": str(produced),
                "provider": provider,
                "mode": mode,
                "resumed": False,
                "prompt": prompt,
                "duration_sec": duration,
            }
        )

    result = {
        "stage": "video",
        "provider": provider,
        "clip_count": len(clips),
        "clips": clips,
        "checkpoint": str(checkpoint_path),
    }
    write_json(stage_dir / "manifest.json", result)
    return result
