#!/usr/bin/env python3
"""Minimal OpenAI-compatible chat client using only the standard library."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any


class LLMError(RuntimeError):
    pass


def chat_complete(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    temperature: float = 0.4,
) -> str:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise LLMError(
            "未配置 OPENAI_API_KEY。请复制 .env.example 为 .env 并填写，或改用 --dry-run。"
        )

    base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model_name = model or os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    timeout = float(os.environ.get("OPENAI_TIMEOUT", "60"))

    payload: dict[str, Any] = {
        "model": model_name,
        "temperature": temperature,
        "messages": messages,
    }
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise LLMError(f"LLM HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise LLMError(f"LLM 请求失败: {exc}") from exc

    try:
        return body["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError(f"LLM 返回格式异常: {body}") from exc
