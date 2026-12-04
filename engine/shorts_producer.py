# -*- coding: utf-8 -*-
"""
Standalone Shorts Producer
--------------------------
1. Generates energetic edge-tts voiceover + captures word-level timestamps.
2. Builds a Hormozi/CapCut-style active-word-highlighted .ass subtitle file.
3. Harvests multiple real-life B-roll clips via yt-dlp and cuts them dynamically.
4. Optionally mixes background music (if provided) and renders 1080x1920 MP4 via ffmpeg.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

import edge_tts

from engine.broll import download_broll_clip


def _get_audio_duration(audio_path: Path) -> float:
    """Measure audio duration via ffprobe, defaulting to 28.0s if unavailable."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return max(float(res.stdout.strip()), 5.0)
    except Exception:
        return 28.0


def _fmt_ass_time(sec: float) -> str:
    """Format seconds as H:MM:SS.cs for ASS subtitles."""
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _build_ass_subtitles(words: list[dict[str, Any]], out_ass: Path) -> bool:
    """Create bold, centered, active-word-highlighted ASS subtitles (3 words per chunk)."""
    if not words:
        return False

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,74,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,3,2,60,60,420,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: list[str] = []
    chunk_size = 3
    for i in range(0, len(words), chunk_size):
        chunk = words[i : i + chunk_size]
        for idx, w in enumerate(chunk):
            start = w["start"]
            end = chunk[idx + 1]["start"] if idx + 1 < len(chunk) else w["end"]
            if end <= start:
                end = start + 0.18
            parts = []
            for j, cw in enumerate(chunk):
                txt = cw["text"].replace("{", "").replace("}", "")
                if j == idx:
                    parts.append(f"{{\\c&H0000FFFF&\\fscx112\\fscy112}}{txt}{{\\c&H00FFFFFF&\\fscx100\\fscy100}}")
                else:
                    parts.append(txt)
            line = " ".join(parts)
            events.append(
                f"Dialogue: 0,{_fmt_ass_time(start)},{_fmt_ass_time(end)},Default,,0,0,0,,{line}"
            )

    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return True


async def _synthesize_with_words(
    text: str,
    out_mp3: Path,
    voice_name: str,
    rate: str = "+12%",
) -> list[dict[str, Any]]:
    """Generate edge-tts MP3 and collect word boundary timestamps."""
    communicate = edge_tts.Communicate(text=text, voice=voice_name, rate=rate)
    words: list[dict[str, Any]] = []
    with open(out_mp3, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000
                dur_s = chunk["duration"] / 10_000_000
                words.append({
                    "text": chunk["text"],
                    "start": start_s,
                    "end": start_s + dur_s,
                })
    return words


async def produce_standalone_short(
    story: dict[str, Any],
    outputs_dir: Path,
    voice_name: str = "tr-TR-AhmetNeural",
    slug: str = "short_output",
    bgm_path: Path | None = None,
) -> Path:
    """Render a vertical 1080x1920 MP4 Short with multi-clip B-roll and dynamic captions."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is not installed or not on PATH.")

    outputs_dir.mkdir(parents=True, exist_ok=True)
    safe_slug = "".join(c for c in slug if c.isalnum() or c in ("-", "_")) or "short_output"

    spoken_text = " ".join(
        str(story.get(k, "")).strip() for k in ("hook", "body", "debate", "loop_end")
    ).strip()

    audio_path = outputs_dir / f"{safe_slug}_voice.mp3"
    words = await _synthesize_with_words(spoken_text, audio_path, voice_name=voice_name)
    duration = _get_audio_duration(audio_path)

    ass_path = outputs_dir / f"{safe_slug}.ass"
    has_ass = _build_ass_subtitles(words, ass_path)

    # Harvest up to 3 distinct B-roll clips for dynamic pacing
    queries = [str(q) for q in (story.get("queries") or [story.get("title") or safe_slug])[:3]]
    clips: list[Path] = []
    for idx, q in enumerate(queries):
        clip = download_broll_clip(
            query=q,
            out_dir=outputs_dir / "broll",
            out_name=f"{safe_slug}_broll_{idx}",
        )
        if clip and clip.exists():
            clips.append(clip)

    # Concatenate normalized 1080x1920 clips if multiple were downloaded
    video_input: Path | None = None
    if clips:
        seg_dur = max(duration / len(clips), 2.5)
        norm_clips: list[Path] = []
        for idx, c in enumerate(clips):
            norm = outputs_dir / "broll" / f"{safe_slug}_norm_{idx}.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-stream_loop", "-1", "-i", str(c),
                    "-t", f"{seg_dur:.2f}",
                    "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1",
                    "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "22",
                    str(norm),
                ],
                check=False,
                capture_output=True,
            )
            if norm.exists():
                norm_clips.append(norm)

        if norm_clips:
            concat_txt = outputs_dir / "broll" / f"{safe_slug}_concat.txt"
            concat_txt.write_text(
                "\n".join(f"file '{p.as_posix()}'" for p in norm_clips),
                encoding="utf-8",
            )
            merged_v = outputs_dir / "broll" / f"{safe_slug}_merged.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(concat_txt), "-c", "copy", str(merged_v),
                ],
                check=False,
                capture_output=True,
            )
            if merged_v.exists():
                video_input = merged_v

    # Mix optional BGM if provided
    final_audio = audio_path
    if bgm_path and bgm_path.exists():
        mixed_mp3 = outputs_dir / f"{safe_slug}_mixed.mp3"
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(audio_path),
                "-stream_loop", "-1", "-i", str(bgm_path),
                "-filter_complex",
                "[1:a]volume=0.14[bgm];[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "[aout]",
                "-t", f"{duration:.2f}",
                str(mixed_mp3),
            ],
            check=False,
            capture_output=True,
        )
        if mixed_mp3.exists():
            final_audio = mixed_mp3

    final_mp4 = outputs_dir / f"{safe_slug}.mp4"
    vf_filter = "setsar=1"
    if has_ass and ass_path.exists():
        # Escape colons/backslashes for ffmpeg ass filter on Windows
        escaped_ass = ass_path.as_posix().replace(":", "\\:")
        vf_filter = f"ass='{escaped_ass}'"

    if video_input and video_input.exists():
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1", "-i", str(video_input),
            "-i", str(final_audio),
            "-t", f"{duration:.2f}",
            "-vf", vf_filter,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "fast", "-crf", "21",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            str(final_mp4),
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"color=c=0x111827:s=1080x1920:d={duration:.2f}",
            "-i", str(final_audio),
            "-vf", vf_filter,
            "-c:v", "libx264", "-preset", "fast",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            str(final_mp4),
        ]

    subprocess.run(cmd, check=True, capture_output=True)
    return final_mp4
