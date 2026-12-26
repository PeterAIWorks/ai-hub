import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "agents" / "ai-theme" / "workflow" / "run.py"
SAMPLE = ROOT / "agents" / "ai-theme" / "examples" / "sample-note.md"


def test_ai_theme_dry_run_end_to_end(tmp_path: Path) -> None:
    output = tmp_path / "theme-out"
    proc = subprocess.run(
        [
            sys.executable,
            str(CLI),
            "--input",
            str(SAMPLE),
            "--output",
            str(output),
            "--dry-run",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr

    main_post = (output / "main-post.md").read_text(encoding="utf-8")
    thread = (output / "thread.md").read_text(encoding="utf-8")
    visual = json.loads((output / "visual-brief.json").read_text(encoding="utf-8"))
    package = json.loads((output / "package.json").read_text(encoding="utf-8"))

    assert "AI Theme" in main_post or "工作流" in main_post
    assert main_post.strip()
    assert thread.count("## 回复") == 3
    assert len(package["replies"]) == 3
    assert [reply["role"] for reply in package["replies"]] == [
        "problem",
        "method",
        "result",
    ]
    assert visual["image_prompt"]
    assert visual["layout"]
    assert (output / "visual-brief.md").is_file()
    assert (output / "package.md").is_file()
