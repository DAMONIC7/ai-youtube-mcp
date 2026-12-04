# -*- coding: utf-8 -*-
"""Standalone B-Roll search and 1080p clip downloader using yt-dlp and ffmpeg."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

GAME_BLACKLIST = {
    "forza", "horizon", "motorsport", "assetto", "corsa", "gta", "beamng",
    "gran turismo", "gt7", "need for speed", "nfs", "gameplay", "game",
    "simulator", "sim", "ps5", "ps4", "xbox", "pc ultra", "steering wheel",
    "logitech", "thrustmaster", "mod", "mods", "roblox", "minecraft",
    "animation", "blender", "unreal", "3d render", "the crew", "fh5", "fh4",
    "carx", "drift racing online", "mobile", "android", "ios",
}


def _is_real_video(info: dict) -> bool:
    """Filter out gameplay/simulation videos and extreme durations."""
    title = (info.get("title") or "").lower()
    desc = (info.get("description") or "").lower()[:400]
    tags = " ".join(info.get("tags") or []).lower()
    uploader = (info.get("uploader") or "").lower()
    combined = f"{title} {desc} {tags} {uploader}"

    for bad in GAME_BLACKLIST:
        if bad in combined:
            return False

    dur = info.get("duration") or 0
    return 10 <= dur <= 1800


def find_real_video_url(query: str) -> str | None:
    """Search YouTube via yt-dlp and return the first non-gameplay video URL."""
    clean_q = f"{query} -forza -assetto -gta -beamng -gameplay"
    cmd = [
        "yt-dlp",
        f"ytsearch5:{clean_q}",
        "--dump-json",
        "--flat-playlist",
        "--no-warnings",
        "--quiet",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    for line in res.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            info = json.loads(line)
        except json.JSONDecodeError:
            continue
        if _is_real_video(info):
            return info.get("webpage_url") or info.get("url")
    return None


def download_broll_clip(
    query: str,
    out_dir: Path,
    out_name: str = "broll_clip",
    time_range: str = "*00:12-00:22",
) -> Path | None:
    """Download a trimmed 1080p MP4 clip for the given search query."""
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_name = "".join(c for c in out_name if c.isalnum() or c in ("-", "_")) or "broll_clip"
    out_path = out_dir / f"{safe_name}.mp4"

    url = find_real_video_url(query)
    if not url:
        return None

    cmd = [
        "yt-dlp",
        url,
        "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best",
        "--download-sections", time_range,
        "--force-keyframes-at-cuts",
        "--merge-output-format", "mp4",
        "-o", str(out_path),
        "--no-warnings",
        "--quiet",
    ]
    subprocess.run(cmd, check=False)
    return out_path if out_path.exists() else None
