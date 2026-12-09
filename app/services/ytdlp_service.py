"""yt-dlp wrapper service for YouTube, TikTok, and Instagram analysis and downloading."""

from __future__ import annotations

import asyncio
from functools import lru_cache
from pathlib import Path
import shutil
import tempfile
from typing import Any

import imageio_ffmpeg
import yt_dlp

from app.utils import format_bytes, format_duration, sanitize_filename

TARGET_HEIGHTS = (2160, 1440, 1080, 720, 480, 360)


@lru_cache(maxsize=1)
def get_ffmpeg_path() -> str | None:
    """Return path to bundled FFmpeg executable via imageio-ffmpeg or system PATH."""
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    try:
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        return exe if exe and Path(exe).exists() else None
    except Exception:
        return None


def _pick_preview_url(raw_formats: list[dict[str, Any]]) -> str | None:
    """Select the best progressive MP4 stream URL suitable for inline browser preview."""
    progressive_mp4: list[dict[str, Any]] = []
    for fmt in raw_formats:
        url = fmt.get("url")
        if not url:
            continue
        vcodec = fmt.get("vcodec")
        acodec = fmt.get("acodec")
        ext = fmt.get("ext")
        if vcodec not in (None, "none") and acodec not in (None, "none") and ext == "mp4":
            progressive_mp4.append(fmt)

    if not progressive_mp4:
        return None

    # Prefer up to 720p for snappy inline preview
    under_720 = [f for f in progressive_mp4 if (f.get("height") or 0) <= 720]
    pool = under_720 or progressive_mp4
    best = max(pool, key=lambda f: (f.get("height") or 0, f.get("tbr") or 0))
    return best.get("url")


def _build_format_options(raw_formats: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build normalized downloadable format options (MP4 qualities + MP3 audio)."""
    options: list[dict[str, Any]] = [
        {
            "id": "best_mp4",
            "format_id": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "label": "MP4 Kualitas Terbaik",
            "quality": "Terbaik",
            "ext": "mp4",
            "audio_only": False,
            "size_formatted": "-",
        }
    ]

    height_sizes: dict[int, int] = {}
    for fmt in raw_formats:
        vcodec = fmt.get("vcodec")
        height = fmt.get("height")
        if vcodec in (None, "none") or not height:
            continue
        h = int(height)
        fsize = fmt.get("filesize") or fmt.get("filesize_approx") or 0
        if h not in height_sizes or fsize > height_sizes[h]:
            height_sizes[h] = int(fsize)

    matched_heights = [h for h in TARGET_HEIGHTS if h in height_sizes]
    if not matched_heights and height_sizes:
        # Handle vertical/non-standard resolutions (e.g. TikTok/Reels 576p, 1024p)
        matched_heights = sorted(height_sizes.keys(), reverse=True)[:4]

    for h in matched_heights:
        est_size = height_sizes.get(h) or None
        options.append(
            {
                "id": f"mp4_{h}p",
                "format_id": f"bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/best[height<={h}][ext=mp4]/best[height<={h}]",
                "label": f"MP4 {h}p",
                "quality": f"{h}p",
                "ext": "mp4",
                "audio_only": False,
                "size_formatted": format_bytes(est_size) if est_size else "-",
            }
        )

    options.append(
        {
            "id": "audio_mp3",
            "format_id": "bestaudio/best",
            "label": "Audio MP3",
            "quality": "MP3",
            "ext": "mp3",
            "audio_only": True,
            "size_formatted": "-",
        }
    )
    return options


def _extract_info_sync(url: str) -> dict[str, Any]:
    """Run yt-dlp metadata extraction synchronously."""
    ydl_opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if not info:
            raise ValueError("Tidak dapat mengambil informasi media dari tautan ini.")
        if info.get("_type") == "playlist" and info.get("entries"):
            first_entry = next((e for e in info["entries"] if e), None)
            if first_entry:
                info = first_entry
        return ydl.sanitize_info(info)


async def analyze_media(url: str, platform: str) -> dict[str, Any]:
    """Analyze a YouTube, TikTok, or Instagram URL and return normalized metadata + formats."""
    info = await asyncio.to_thread(_extract_info_sync, url)
    raw_formats = info.get("formats") or []
    duration = info.get("duration")

    return {
        "platform": platform,
        "title": info.get("title") or "Media Tanpa Judul",
        "uploader": info.get("uploader") or info.get("channel") or info.get("creator") or "-",
        "duration": duration,
        "duration_formatted": format_duration(duration),
        "thumbnail": info.get("thumbnail"),
        "webpage_url": info.get("webpage_url") or url,
        "preview_url": _pick_preview_url(raw_formats),
        "formats": _build_format_options(raw_formats),
    }


def download_media(
    url: str,
    format_id: str = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
    audio_only: bool = False,
) -> tuple[Path, str, Path]:
    """Download media into a temporary directory and return (file_path, filename, temp_dir)."""
    temp_dir = Path(tempfile.mkdtemp(prefix="dl_"))
    ffmpeg_path = get_ffmpeg_path()

    ydl_opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "format": format_id or ("bestaudio/best" if audio_only else "best"),
        "outtmpl": str(temp_dir / "%(title).120s.%(ext)s"),
        "retries": 3,
    }
    if ffmpeg_path:
        ydl_opts["ffmpeg_location"] = ffmpeg_path

    if audio_only:
        ydl_opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ]
    else:
        ydl_opts["merge_output_format"] = "mp4"

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if info and info.get("_type") == "playlist" and info.get("entries"):
                info = next((e for e in info["entries"] if e), info)

        files = [
            p
            for p in temp_dir.iterdir()
            if p.is_file() and not p.name.endswith((".part", ".ytdl", ".temp"))
        ]
        if not files:
            raise RuntimeError("File hasil unduhan tidak ditemukan setelah proses selesai.")

        target_file = max(files, key=lambda p: p.stat().st_size)
        raw_title = (info or {}).get("title") or target_file.stem
        ext = target_file.suffix.lstrip(".") or ("mp3" if audio_only else "mp4")
        clean_name = sanitize_filename(f"{raw_title}.{ext}", fallback=f"media.{ext}")
        return target_file, clean_name, temp_dir
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
