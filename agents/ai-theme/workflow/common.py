#!/usr/bin/env python3
"""Shared helpers for AI Theme: env loading, note parsing, IO."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any


AGENT_ROOT = Path(__file__).resolve().parents[1]
PROMPTS_DIR = AGENT_ROOT / "prompts"


def load_env_file(path: Path | None = None) -> None:
    """Load KEY=VALUE pairs from a local .env file without overriding existing env."""
    env_path = path or (AGENT_ROOT / ".env")
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_prompt(name: str) -> str:
    path = PROMPTS_DIR / name
    if not path.is_file():
        raise FileNotFoundError(f"找不到提示词模板: {path}")
    return read_text(path)


def fill_prompt(template: str, mapping: dict[str, str]) -> str:
    rendered = template
    for key, value in mapping.items():
        rendered = rendered.replace("{{" + key + "}}", value)
    return rendered


def parse_note(markdown: str) -> dict[str, Any]:
    """Extract title, bullets, and paragraphs from a builder note."""
    lines = [line.rstrip() for line in markdown.replace("\r\n", "\n").split("\n")]
    title = ""
    bullets: list[str] = []
    paragraphs: list[str] = []
    buf: list[str] = []

    def flush_paragraph() -> None:
        text = " ".join(part.strip() for part in buf if part.strip()).strip()
        buf.clear()
        if text:
            paragraphs.append(text)

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush_paragraph()
            continue
        heading = re.match(r"^#{1,6}\s+(.*)$", stripped)
        if heading:
            flush_paragraph()
            if not title:
                title = heading.group(1).strip()
            continue
        bullet = re.match(r"^[-*+]\s+(.*)$", stripped) or re.match(
            r"^\d+[.)]\s+(.*)$", stripped
        )
        if bullet:
            flush_paragraph()
            bullets.append(bullet.group(1).strip())
            continue
        buf.append(stripped)
    flush_paragraph()

    if not title:
        title = paragraphs[0][:40] if paragraphs else "未命名主题"

    takeaways = bullets[:]
    if not takeaways:
        takeaways = paragraphs[1:4] if len(paragraphs) > 1 else paragraphs[:3]
    if not takeaways:
        takeaways = [title]

    return {
        "title": title,
        "bullets": bullets,
        "paragraphs": paragraphs,
        "takeaways": takeaways,
        "raw": markdown.strip(),
    }


def extract_json_object(text: str) -> dict[str, Any]:
    """Parse a JSON object from model output, including fenced blocks."""
    stripped = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, re.DOTALL)
    candidate = fenced.group(1) if fenced else stripped
    try:
        data = json.loads(candidate)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start >= 0 and end > start:
        data = json.loads(candidate[start : end + 1])
        if isinstance(data, dict):
            return data
    raise ValueError("模型输出中没有可解析的 JSON 对象")
