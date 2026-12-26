import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "agents" / "ai-video" / "workflow" / "run.py"
SAMPLE = ROOT / "agents" / "ai-video" / "examples" / "sample-brief.md"


def _run(output: Path, stage: str = "all") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(CLI),
            "--input",
            str(SAMPLE),
            "--output",
            str(output),
            "--stage",
            stage,
            "--dry-run",
        ],
        check=False,
        capture_output=True,
        text=True,
    )


def test_ai_video_dry_run_all_stages(tmp_path: Path) -> None:
    output = tmp_path / "video-out"
    proc = _run(output, "all")
    assert proc.returncode == 0, proc.stderr + proc.stdout

    storyboard = json.loads(
        (output / "stage1" / "storyboard.json").read_text(encoding="utf-8")
    )
    scenes = storyboard["scenes"]
    assert 5 <= len(scenes) <= 7
    assert storyboard["style_bible"]
    for scene in scenes:
        assert scene["narration"]
        assert scene["duration_sec"] > 0
        assert scene["illustration_prompt"]
        assert scene["camera_motion"]
        assert scene["subtitle"]["text"]
        assert scene["subtitle"]["end"] > scene["subtitle"]["start"]

    frames = list((output / "stage2" / "frames").glob("s*.png"))
    assert len(frames) == len(scenes)
    assert (output / "stage2" / "prompt-pack.md").is_file()
    assert (output / "stage2" / "checkpoint.json").is_file()
    prompt_pack = (output / "stage2" / "prompt-pack.md").read_text(encoding="utf-8")
    assert "Midjourney" in prompt_pack
    assert "即梦" in prompt_pack

    clips_dir = output / "stage3" / "clips"
    clip_files = list(clips_dir.glob("s*.mp4")) + list(clips_dir.glob("s*.png"))
    assert len({path.stem for path in clip_files}) == len(scenes)
    assert (output / "stage3" / "checkpoint.json").is_file()

    srt = (output / "stage4" / "subtitles.srt").read_text(encoding="utf-8")
    assert "-->" in srt
    assert scenes[0]["narration"] in srt
    assert (output / "stage4" / "voiceover.wav").is_file()

    draft = output / "stage4" / "jianying_draft"
    content = json.loads((draft / "draft_content.json").read_text(encoding="utf-8"))
    meta = json.loads((draft / "draft_meta_info.json").read_text(encoding="utf-8"))
    manifest = json.loads((draft / "asset_manifest.json").read_text(encoding="utf-8"))
    assert content["tracks"]
    assert content["materials"]["videos"]
    assert meta["draft_name"]
    assert len(manifest["assets"]) == len(scenes)
    assert (draft / "IMPORT.md").is_file()
    assert (output / "pipeline-summary.json").is_file()


def test_ai_video_stage2_resume(tmp_path: Path) -> None:
    output = tmp_path / "video-resume"
    first = _run(output, "all")
    assert first.returncode == 0, first.stderr
    checkpoint = json.loads(
        (output / "stage2" / "checkpoint.json").read_text(encoding="utf-8")
    )
    completed_before = set(checkpoint["completed"])
    second = _run(output, "images")
    assert second.returncode == 0, second.stderr
    manifest = json.loads((output / "stage2" / "manifest.json").read_text(encoding="utf-8"))
    assert completed_before
    assert all(frame["resumed"] for frame in manifest["frames"])
