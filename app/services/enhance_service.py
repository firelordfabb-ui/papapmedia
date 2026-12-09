"""FFmpeg & Pillow services for HD Video upscaling, HD Photo upscaling, and Anti-Compression social transcoding."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
from typing import Any

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from app.services.ytdlp_service import get_ffmpeg_path

RESOLUTION_MAP: dict[str, int] = {
    "1080p": 1080,
    "1440p": 1440,
    "2160p": 2160,
}

PRESET_FILTERS: dict[str, str] = {
    "hd_sharp": "hqdn3d=1.5:1.5:0:0,unsharp=5:5:0.8:3:3:0.4",
    "vivid": "hqdn3d=2:1.5:0:0,unsharp=5:5:1.0:3:3:0.5,eq=contrast=1.06:saturation=1.12:brightness=0.01",
    "denoise": "hqdn3d=4:3:0:0,unsharp=3:3:0.5",
}

MAX_PHOTO_DIMENSION = int(os.getenv("MAX_PHOTO_DIMENSION", "4096"))
_FFMPEG_THREADS = os.getenv("FFMPEG_THREADS", "1")

SOCIAL_VIDEO_SPECS: dict[str, dict[str, Any]] = {
    "instagram": {
        "short_side": 1080,
        "profile": "high",
        "level": "4.2",
        "fps": 30,
        "crf": "17",
        "maxrate": "8M",
        "bufsize": "16M",
        "audio_bitrate": "192k",
        "audio_rate": "48000",
    },
    "tiktok": {
        "short_side": 1080,
        "profile": "high",
        "level": "4.2",
        "fps": None,
        "crf": "17",
        "maxrate": "12M",
        "bufsize": "24M",
        "audio_bitrate": "192k",
        "audio_rate": "48000",
    },
    "whatsapp": {
        "short_side": 1080,
        "profile": "main",
        "level": "4.0",
        "fps": 30,
        "crf": "18",
        "maxrate": "4.5M",
        "bufsize": "9M",
        "audio_bitrate": "128k",
        "audio_rate": "44100",
    },
    "facebook": {
        "short_side": 1080,
        "profile": "high",
        "level": "4.2",
        "fps": 30,
        "crf": "17",
        "maxrate": "8M",
        "bufsize": "16M",
        "audio_bitrate": "192k",
        "audio_rate": "48000",
    },
}

SOCIAL_PHOTO_SPECS: dict[str, dict[str, Any]] = {
    "instagram": {"max_width": 1080, "max_long": None, "quality": 95},
    "tiktok": {"max_width": 1080, "max_long": None, "quality": 95},
    "whatsapp": {"max_width": None, "max_long": 2048, "quality": 93},
    "facebook": {"max_width": None, "max_long": 2048, "quality": 95},
}


def _run_ffmpeg(cmd: list[str], output_path: Path, err_prefix: str) -> Path:
    """Execute an FFmpeg command and validate non-empty output."""
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not output_path.exists() or output_path.stat().st_size == 0:
        err_lines = [line.strip() for line in (proc.stderr or "").splitlines() if line.strip()]
        summary = " | ".join(err_lines[-4:]) if err_lines else "FFmpeg gagal memproses media."
        raise RuntimeError(f"{err_prefix}: {summary}")
    return output_path


def _normalize_image_mode(img: Image.Image, target_format: str) -> Image.Image:
    """Convert Pillow image mode cleanly for PNG or JPEG saving."""
    if target_format == "jpg":
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            rgba = img.convert("RGBA")
            bg = Image.new("RGB", rgba.size, (255, 255, 255))
            bg.paste(rgba, mask=rgba.split()[3])
            return bg
        return img.convert("RGB")

    if img.mode == "P":
        return img.convert("RGBA" if "transparency" in img.info else "RGB")
    if img.mode not in ("RGB", "RGBA", "L"):
        return img.convert("RGB")
    return img


def enhance_video(
    input_path: Path,
    output_path: Path,
    resolution: str = "1080p",
    preset: str = "hd_sharp",
    target_fps: str = "original",
    hdr_mode: str = "sdr",
) -> Path:
    """Upscale and sharpen a video file to crisp H.264 SDR or 10-bit HEVC HDR10+ MP4."""
    if resolution not in RESOLUTION_MAP:
        raise ValueError(f"Resolusi tidak didukung: {resolution}")
    if preset not in PRESET_FILTERS:
        raise ValueError(f"Preset peningkatan tidak didukung: {preset}")
    if target_fps not in ("original", "60"):
        raise ValueError(f"FPS tidak didukung: {target_fps}")
    if hdr_mode not in ("sdr", "hdr10plus"):
        raise ValueError(f"Mode HDR tidak didukung: {hdr_mode}")

    ffmpeg_path = get_ffmpeg_path()
    if not ffmpeg_path:
        raise RuntimeError("FFmpeg tidak ditemukan di server.")

    target_px = RESOLUTION_MAP[resolution]
    scale_filter = (
        f"scale='if(gte(iw,ih),-2,{target_px})':'if(gte(iw,ih),{target_px},-2)':flags=lanczos"
    )
    vf = f"{scale_filter},{PRESET_FILTERS[preset]}"
    if target_fps == "60":
        vf = f"{vf},fps=60"

    if hdr_mode == "hdr10plus":
        vf = f"{vf},eq=contrast=1.08:saturation=1.14:gamma=1.04,format=yuv420p10le"
        video_codec_args = [
            "-c:v",
            "libx265",
            "-profile:v",
            "main10",
            "-pix_fmt",
            "yuv420p10le",
            "-crf",
            "18",
            "-preset",
            "ultrafast",
            "-tag:v",
            "hvc1",
            "-color_primaries",
            "bt2020",
            "-color_trc",
            "smpte2084",
            "-colorspace",
            "bt2020nc",
            "-x265-params",
            (
                "hdr-opt=1:repeat-headers=1:colorprim=bt2020:transfer=smpte2084:"
                "colormatrix=bt2020nc:master-display=G(13250,34500)B(7500,3000)"
                "R(34000,16000)WP(15635,16450)L(10000000,1):max-cll=1000,400:"
                "frame-threads=1:pools=1:rc-lookahead=8:ref=1:bframes=1"
            ),
        ]
    else:
        video_codec_args = [
            "-c:v",
            "libx264",
            "-crf",
            "18",
            "-preset",
            "veryfast",
            "-x264-params",
            "rc-lookahead=10:sync-lookahead=0:ref=1:bframes=2:threads=1",
            "-pix_fmt",
            "yuv420p",
        ]

    cmd = [
        ffmpeg_path,
        "-y",
        "-threads",
        _FFMPEG_THREADS,
        "-filter_threads",
        "1",
        "-i",
        str(input_path),
        "-map",
        "0:v:0",
        "-map",
        "0:a?",
        "-vf",
        vf,
        *video_codec_args,
        "-max_muxing_queue_size",
        "256",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(output_path),
    ]
    return _run_ffmpeg(cmd, output_path, "Gagal memproses video HD")


def enhance_photo(
    input_path: Path,
    output_path: Path,
    scale: int = 2,
    preset: str = "hd_sharp",
    output_format: str = "png",
) -> tuple[Path, int, int]:
    """Upscale and sharpen a photo using Pillow Lanczos resampling with EXIF orientation fix."""
    if scale not in (2, 3, 4):
        raise ValueError("Skala foto harus 2, 3, atau 4.")
    if preset not in ("hd_sharp", "vivid", "denoise"):
        raise ValueError(f"Preset foto tidak didukung: {preset}")
    fmt = output_format.lower()
    if fmt not in ("png", "jpg"):
        raise ValueError("Format output harus png atau jpg.")

    with Image.open(input_path) as opened:
        img = ImageOps.exif_transpose(opened)
        img = _normalize_image_mode(img, fmt)

        w, h = img.size
        target_w = w * scale
        target_h = h * scale
        max_side = max(target_w, target_h)
        if max_side > MAX_PHOTO_DIMENSION:
            ratio = MAX_PHOTO_DIMENSION / float(max_side)
            target_w = max(1, int(round(target_w * ratio)))
            target_h = max(1, int(round(target_h * ratio)))

        if preset == "denoise":
            img = img.filter(ImageFilter.MedianFilter(size=3))
            img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
            img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=100, threshold=4))
        elif preset == "vivid":
            img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
            img = img.filter(ImageFilter.UnsharpMask(radius=1.8, percent=155, threshold=2))
            img = ImageEnhance.Contrast(img).enhance(1.08)
            img = ImageEnhance.Color(img).enhance(1.14)
            img = ImageEnhance.Sharpness(img).enhance(1.12)
        else:
            img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
            img = img.filter(ImageFilter.UnsharpMask(radius=1.6, percent=135, threshold=3))
            img = ImageEnhance.Contrast(img).enhance(1.04)

        if fmt == "jpg":
            img.save(output_path, format="JPEG", quality=98, subsampling=0, optimize=True)
        else:
            img.save(output_path, format="PNG", optimize=True)

        return output_path, img.size[0], img.size[1]


def transcode_social_video(
    input_path: Path,
    output_path: Path,
    platform: str = "instagram",
    strength: str = "balanced",
) -> Path:
    """Transcode video to platform-tuned H.264 MP4 specs to resist social re-compression blur."""
    key = platform.lower()
    if key not in SOCIAL_VIDEO_SPECS:
        raise ValueError(f"Platform sosmed tidak didukung: {platform}")
    if strength not in ("balanced", "sharp"):
        raise ValueError(f"Mode ketajaman tidak didukung: {strength}")

    ffmpeg_path = get_ffmpeg_path()
    if not ffmpeg_path:
        raise RuntimeError("FFmpeg tidak ditemukan di server.")

    spec = SOCIAL_VIDEO_SPECS[key]
    short_px = spec["short_side"]
    scale_expr = f"scale='if(gte(iw,ih),-2,{short_px})':'if(gte(iw,ih),{short_px},-2)':flags=lanczos"
    tone_filter = (
        "unsharp=5:5:1.15:3:3:0.5,eq=contrast=1.05:saturation=1.08"
        if strength == "sharp"
        else "unsharp=5:5:0.75:3:3:0.35,eq=contrast=1.03:saturation=1.05"
    )
    vf = f"{scale_expr},{tone_filter}"
    if spec["fps"]:
        vf = f"{vf},fps={spec['fps']}"

    cmd = [
        ffmpeg_path,
        "-y",
        "-threads",
        _FFMPEG_THREADS,
        "-filter_threads",
        "1",
        "-i",
        str(input_path),
        "-map",
        "0:v:0",
        "-map",
        "0:a?",
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        spec["crf"],
        "-maxrate",
        spec["maxrate"],
        "-bufsize",
        spec["bufsize"],
        "-profile:v",
        spec["profile"],
        "-level:v",
        spec["level"],
        "-g",
        "60",
        "-keyint_min",
        "30",
        "-sc_threshold",
        "0",
        "-bf",
        "2",
        "-x264-params",
        "aq-mode=3:aq-strength=0.9:deblock=-1,-1:ref=2:rc-lookahead=12:sync-lookahead=0:threads=1",
        "-pix_fmt",
        "yuv420p",
        "-color_range",
        "tv",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-max_muxing_queue_size",
        "256",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        spec["audio_bitrate"],
        "-ar",
        spec["audio_rate"],
        str(output_path),
    ]
    return _run_ffmpeg(cmd, output_path, f"Gagal transcode video untuk {key}")


def transcode_social_photo(
    input_path: Path,
    output_path: Path,
    platform: str = "instagram",
    strength: str = "balanced",
) -> tuple[Path, int, int]:
    """Transcode photo to optimal dimensions, sharpening, and 4:4:4 JPEG for social uploads."""
    key = platform.lower()
    if key not in SOCIAL_PHOTO_SPECS:
        raise ValueError(f"Platform sosmed tidak didukung: {platform}")
    if strength not in ("balanced", "sharp"):
        raise ValueError(f"Mode ketajaman tidak didukung: {strength}")

    spec = SOCIAL_PHOTO_SPECS[key]
    with Image.open(input_path) as opened:
        img = ImageOps.exif_transpose(opened)
        img = _normalize_image_mode(img, "jpg")

        w, h = img.size
        target_w, target_h = w, h

        max_width = spec.get("max_width")
        max_long = spec.get("max_long")
        if max_width and w > max_width:
            ratio = max_width / float(w)
            target_w = max_width
            target_h = max(1, int(round(h * ratio)))
        elif max_long and max(w, h) > max_long:
            ratio = max_long / float(max(w, h))
            target_w = max(1, int(round(w * ratio)))
            target_h = max(1, int(round(h * ratio)))

        if (target_w, target_h) != (w, h):
            img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)

        if strength == "sharp":
            img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=155, threshold=2))
            img = ImageEnhance.Contrast(img).enhance(1.05)
            img = ImageEnhance.Color(img).enhance(1.06)
        else:
            img = img.filter(ImageFilter.UnsharpMask(radius=1.0, percent=115, threshold=2))
            img = ImageEnhance.Contrast(img).enhance(1.03)

        img.save(
            output_path,
            format="JPEG",
            quality=spec["quality"],
            subsampling=0,
            optimize=True,
            progressive=True,
        )
        return output_path, img.size[0], img.size[1]
