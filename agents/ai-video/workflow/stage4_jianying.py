#!/usr/bin/env python3
"""Stage 4: SRT, optional TTS hook, and Jianying draft bundle."""

from __future__ import annotations

import json
import os
import shutil
import urllib.error
import urllib.request
import uuid
import wave
from pathlib import Path
from typing import Any

from common import env_int, write_json, write_text


class JianyingError(RuntimeError):
    pass


def _srt_timestamp(seconds: float) -> str:
    millis = int(round(seconds * 1000))
    hours, rem = divmod(millis, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def build_srt(storyboard: dict[str, Any]) -> str:
    blocks = []
    for index, scene in enumerate(storyboard["scenes"], start=1):
        subtitle = scene.get("subtitle") or {}
        start = float(subtitle.get("start") or 0.0)
        end = float(subtitle.get("end") or start + float(scene.get("duration_sec") or 4.0))
        text = str(subtitle.get("text") or scene.get("narration") or "").strip()
        blocks.append(f"{index}\n{_srt_timestamp(start)} --> {_srt_timestamp(end)}\n{text}\n")
    return "\n".join(blocks).rstrip() + "\n"


def write_silent_wav(path: Path, duration_sec: float, sample_rate: int = 24000) -> None:
    frames = max(int(duration_sec * sample_rate), 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(b"\x00\x00" * frames)


def synthesize_tts(text: str, dest: Path) -> str:
    provider = os.environ.get("TTS_PROVIDER", "none").strip().lower()
    if provider in {"", "none"}:
        return "skipped"
    if provider != "openai":
        raise JianyingError(f"未知 TTS_PROVIDER: {provider}")

    api_key = (
        os.environ.get("TTS_API_KEY", "").strip()
        or os.environ.get("OPENAI_API_KEY", "").strip()
    )
    if not api_key:
        raise JianyingError("TTS_PROVIDER=openai 时需要 TTS_API_KEY 或 OPENAI_API_KEY。")
    base_url = (
        os.environ.get("TTS_BASE_URL")
        or os.environ.get("OPENAI_BASE_URL")
        or "https://api.openai.com/v1"
    ).rstrip("/")
    payload = {
        "model": os.environ.get("TTS_MODEL", "tts-1"),
        "voice": os.environ.get("TTS_VOICE", "alloy"),
        "input": text,
        "response_format": "wav",
    }
    request = urllib.request.Request(
        f"{base_url}/audio/speech",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(response.read())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise JianyingError(f"TTS HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise JianyingError(f"TTS 请求失败: {exc}") from exc
    return "openai"


def _us(seconds: float) -> int:
    return int(round(seconds * 1_000_000))


def build_jianying_draft(
    storyboard: dict[str, Any],
    output_dir: Path,
    assets: list[dict[str, Any]],
    voiceover_name: str | None,
) -> dict[str, Any]:
    width = env_int("VIDEO_WIDTH", 720)
    height = env_int("VIDEO_HEIGHT", 1280)
    fps = env_int("VIDEO_FPS", 25)
    draft_id = str(uuid.uuid4()).upper()
    total = float(storyboard.get("total_duration_sec") or 0.0)

    videos = []
    video_segments = []
    texts = []
    text_segments = []
    cursor = 0.0

    for asset in assets:
        scene = next(item for item in storyboard["scenes"] if item["id"] == asset["id"])
        duration = float(scene.get("duration_sec") or 4.0)
        material_id = str(uuid.uuid4()).upper()
        videos.append(
            {
                "id": material_id,
                "type": "video" if str(asset["file"]).endswith(".mp4") else "photo",
                "path": asset["relative_path"],
                "duration": _us(duration),
                "width": width,
                "height": height,
            }
        )
        video_segments.append(
            {
                "id": str(uuid.uuid4()).upper(),
                "material_id": material_id,
                "target_timerange": {"start": _us(cursor), "duration": _us(duration)},
                "source_timerange": {"start": 0, "duration": _us(duration)},
            }
        )
        text_id = str(uuid.uuid4()).upper()
        texts.append(
            {
                "id": text_id,
                "content": scene.get("narration", ""),
                "type": "subtitle",
            }
        )
        text_segments.append(
            {
                "id": str(uuid.uuid4()).upper(),
                "material_id": text_id,
                "target_timerange": {"start": _us(cursor), "duration": _us(duration)},
            }
        )
        cursor += duration

    audios = []
    audio_segments = []
    if voiceover_name:
        audio_id = str(uuid.uuid4()).upper()
        audios.append(
            {
                "id": audio_id,
                "type": "extract_music",
                "path": f"assets/{voiceover_name}",
                "duration": _us(total),
            }
        )
        audio_segments.append(
            {
                "id": str(uuid.uuid4()).upper(),
                "material_id": audio_id,
                "target_timerange": {"start": 0, "duration": _us(total)},
                "source_timerange": {"start": 0, "duration": _us(total)},
            }
        )

    draft_content = {
        "id": draft_id,
        "name": storyboard.get("title", "AI Video"),
        "duration": _us(total),
        "fps": fps,
        "canvas_config": {"width": width, "height": height, "ratio": "9:16"},
        "materials": {
            "videos": videos,
            "audios": audios,
            "texts": texts,
        },
        "tracks": [
            {"id": str(uuid.uuid4()).upper(), "type": "video", "segments": video_segments},
            {"id": str(uuid.uuid4()).upper(), "type": "text", "segments": text_segments},
            {"id": str(uuid.uuid4()).upper(), "type": "audio", "segments": audio_segments},
        ],
    }
    draft_meta = {
        "draft_id": draft_id,
        "draft_name": storyboard.get("title", "AI Video"),
        "draft_fold_path": str(output_dir),
        "tm_duration": _us(total),
        "tm_draft_create": 0,
        "tm_draft_modified": 0,
        "draft_root_path": str(output_dir.parent),
    }
    return {"content": draft_content, "meta": draft_meta}


def run_stage4(
    storyboard: dict[str, Any],
    output_dir: Path,
    *,
    dry_run: bool,
) -> dict[str, Any]:
    stage_dir = output_dir / "stage4"
    draft_dir = stage_dir / "jianying_draft"
    assets_dir = draft_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    srt_text = build_srt(storyboard)
    srt_path = stage_dir / "subtitles.srt"
    write_text(srt_path, srt_text)
    shutil.copyfile(srt_path, draft_dir / "subtitles.srt")

    narration = " ".join(str(scene.get("narration", "")).strip() for scene in storyboard["scenes"])
    voice_path = stage_dir / "voiceover.wav"
    tts_mode = "dry-run-silence"
    if dry_run or os.environ.get("TTS_PROVIDER", "none").strip().lower() in {"", "none"}:
        write_silent_wav(voice_path, float(storyboard.get("total_duration_sec") or 1.0))
        if not dry_run:
            tts_mode = "silence-placeholder"
    else:
        tts_mode = synthesize_tts(narration, voice_path)
    shutil.copyfile(voice_path, assets_dir / "voiceover.wav")

    clips_dir = output_dir / "stage3" / "clips"
    frames_dir = output_dir / "stage2" / "frames"
    assets_manifest = []
    for scene in storyboard["scenes"]:
        scene_id = scene["id"]
        source = clips_dir / f"{scene_id}.mp4"
        if not source.is_file():
            source = frames_dir / f"{scene_id}.png"
        if not source.is_file():
            raise JianyingError(f"缺少 Stage 2/3 素材: {scene_id}")
        dest = assets_dir / source.name
        shutil.copyfile(source, dest)
        assets_manifest.append(
            {
                "id": scene_id,
                "file": dest.name,
                "relative_path": f"assets/{dest.name}",
                "source": str(source),
            }
        )

    draft = build_jianying_draft(
        storyboard,
        draft_dir,
        assets_manifest,
        "voiceover.wav",
    )
    write_json(draft_dir / "draft_content.json", draft["content"])
    write_json(draft_dir / "draft_meta_info.json", draft["meta"])
    write_json(
        draft_dir / "asset_manifest.json",
        {
            "title": storyboard.get("title"),
            "assets": assets_manifest,
            "subtitles": "subtitles.srt",
            "voiceover": "assets/voiceover.wav",
            "tts_mode": tts_mode,
        },
    )
    write_text(
        draft_dir / "IMPORT.md",
        "\n".join(
            [
                "# 剪映专业版导入说明",
                "",
                "1. 打开剪映专业版，进入草稿目录。",
                "2. 将整个 `jianying_draft` 文件夹复制到剪映草稿根目录。",
                "3. 若当前版本未自动识别该草稿，可新建项目后按 `asset_manifest.json` 导入 `assets/` 中的片段，再导入 `subtitles.srt`。",
                "4. `draft_content.json` 与 `draft_meta_info.json` 记录了轨道、时长和素材路径，便于二次开发或手工对齐。",
                "",
            ]
        ),
    )

    result = {
        "stage": "jianying",
        "srt": str(srt_path),
        "voiceover": str(voice_path),
        "tts_mode": tts_mode,
        "draft_dir": str(draft_dir),
    }
    write_json(stage_dir / "manifest.json", result)
    return result
