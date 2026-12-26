#!/usr/bin/env python3
"""Resumable checkpoint helpers for Stage 2 / Stage 3."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from common import read_json, write_json


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_checkpoint(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"completed": {}, "updated_at": None}
    data = read_json(path)
    if not isinstance(data, dict):
        return {"completed": {}, "updated_at": None}
    data.setdefault("completed", {})
    return data


def mark_done(path: Path, item_id: str, meta: dict[str, Any] | None = None) -> dict[str, Any]:
    data = load_checkpoint(path)
    record = {"finished_at": utc_now()}
    if meta:
        record.update(meta)
    data["completed"][item_id] = record
    data["updated_at"] = utc_now()
    write_json(path, data)
    return data


def is_done(path: Path, item_id: str, expected_file: Path | None = None) -> bool:
    data = load_checkpoint(path)
    if item_id not in data.get("completed", {}):
        return False
    if expected_file is not None and not expected_file.is_file():
        return False
    return True
