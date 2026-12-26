#!/usr/bin/env python3
"""Write simple 2D storybook-style PNG keyframes using only the standard library."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path


def _chunk(tag: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def write_png(path: Path, width: int, height: int, pixels: bytes) -> None:
    if len(pixels) != width * height * 3:
        raise ValueError("RGB pixel buffer size mismatch")
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(pixels[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(
        b"IDAT", zlib.compress(bytes(raw), 9)
    ) + _chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _lerp(a: int, b: int, t: float) -> int:
    return int(a + (b - a) * t)


def _mix(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (_lerp(c1[0], c2[0], t), _lerp(c1[1], c2[1], t), _lerp(c1[2], c2[2], t))


def render_storybook_frame(
    path: Path,
    *,
    width: int,
    height: int,
    scene_index: int,
    scene_count: int,
) -> None:
    palettes = [
        ((46, 62, 92), (232, 196, 154), (214, 122, 74)),
        ((58, 84, 112), (236, 210, 170), (196, 132, 86)),
        ((92, 132, 156), (244, 220, 176), (232, 168, 92)),
        ((120, 156, 168), (246, 226, 186), (120, 156, 110)),
        ((138, 164, 150), (248, 230, 190), (196, 112, 78)),
        ((154, 170, 142), (250, 234, 198), (168, 96, 70)),
        ((166, 176, 150), (252, 238, 206), (140, 88, 64)),
    ]
    sky_top, sky_bot, accent = palettes[scene_index % len(palettes)]
    pixels = bytearray(width * height * 3)
    horizon = int(height * 0.62)
    sun_x = int(width * (0.28 + 0.08 * scene_index))
    sun_y = int(height * (0.22 + 0.02 * (scene_index % 3)))
    sun_r = int(min(width, height) * 0.08)
    cat_x = int(width * 0.50)
    cat_y = int(height * (0.58 - 0.01 * scene_index))
    cat_r = int(min(width, height) * 0.07)

    for y in range(height):
        t = y / max(height - 1, 1)
        sky = _mix(sky_top, sky_bot, min(t / 0.62, 1.0))
        ground = _mix((92, 122, 86), (64, 90, 70), (y - horizon) / max(height - horizon, 1))
        for x in range(width):
            if y < horizon:
                color = sky
            else:
                color = ground
            dx = x - sun_x
            dy = y - sun_y
            if dx * dx + dy * dy <= sun_r * sun_r and scene_index >= 2:
                color = (255, 214, 120)
            cx = x - cat_x
            cy = y - cat_y
            if cx * cx + cy * cy <= cat_r * cat_r:
                color = accent
            ear = cat_r * 0.45
            if (x - (cat_x - int(cat_r * 0.45))) ** 2 + (y - (cat_y - cat_r)) ** 2 <= ear * ear:
                color = accent
            if (x - (cat_x + int(cat_r * 0.45))) ** 2 + (y - (cat_y - cat_r)) ** 2 <= ear * ear:
                color = accent
            idx = (y * width + x) * 3
            pixels[idx : idx + 3] = bytes(color)

    write_png(path, width, height, bytes(pixels))
