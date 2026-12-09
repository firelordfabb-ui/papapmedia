"""Utility helpers for platform detection, filename sanitization, formatting, and SSRF protection."""

from __future__ import annotations

import ipaddress
import re
import socket
from typing import Literal
from urllib.parse import urlparse

PlatformType = Literal["terabox", "youtube", "tiktok", "instagram", "facebook", "unknown"]

TERABOX_DOMAINS: tuple[str, ...] = (
    "terabox.com",
    "1024terabox.com",
    "teraboxapp.com",
    "4funbox.com",
    "mirrobox.com",
    "nephobox.com",
    "teraboxlink.com",
    "freeterabox.com",
    "1024tera.com",
    "momerybox.com",
    "teraboxshare.com",
)

YOUTUBE_DOMAINS: tuple[str, ...] = (
    "youtube.com",
    "youtu.be",
    "youtube-nocookie.com",
)

TIKTOK_DOMAINS: tuple[str, ...] = (
    "tiktok.com",
    "tiktokv.com",
)

INSTAGRAM_DOMAINS: tuple[str, ...] = (
    "instagram.com",
    "instagr.am",
)

FACEBOOK_DOMAINS: tuple[str, ...] = (
    "facebook.com",
    "fb.watch",
    "fb.com",
)

ALLOWED_MEDIA_HOST_SUFFIXES: tuple[str, ...] = (
    "terabox.com",
    "1024terabox.com",
    "1024tera.com",
    "teraboxapp.com",
    "teraboxlink.com",
    "nephobox.com",
    "freeterabox.com",
    "4funbox.com",
    "mirrobox.com",
    "teraboxcdn.com",
    "dubox.com",
    "baidupcs.com",
    "googlevideo.com",
    "tiktokcdn.com",
    "tiktokcdn-us.com",
    "tiktokv.com",
    "cdninstagram.com",
    "fbcdn.net",
)

_WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *{f"COM{i}" for i in range(1, 10)},
    *{f"LPT{i}" for i in range(1, 10)},
}


def _matches_domain(host: str, domains: tuple[str, ...]) -> bool:
    """Return True if host exactly matches or is a subdomain of any listed domain."""
    return any(host == domain or host.endswith(f".{domain}") for domain in domains)


def detect_platform(url: str) -> PlatformType:
    """Detect supported media platform from a URL string."""
    if not url or not isinstance(url, str):
        return "unknown"

    candidate = url.strip()
    if "://" not in candidate:
        candidate = f"https://{candidate}"

    try:
        parsed = urlparse(candidate)
    except ValueError:
        return "unknown"

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return "unknown"

    host = parsed.hostname.rstrip(".").lower()

    if _matches_domain(host, TERABOX_DOMAINS):
        return "terabox"
    if _matches_domain(host, YOUTUBE_DOMAINS):
        return "youtube"
    if _matches_domain(host, TIKTOK_DOMAINS):
        return "tiktok"
    if _matches_domain(host, INSTAGRAM_DOMAINS):
        return "instagram"
    if _matches_domain(host, FACEBOOK_DOMAINS):
        return "facebook"
    return "unknown"


def sanitize_filename(name: str, fallback: str = "media") -> str:
    """Sanitize a filename so it is safe across OS filesystems and HTTP headers."""
    cleaned = re.sub(r'[\x00-\x1f\x7f<>:"/\\|?*;\']+', "_", name or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")

    if not cleaned:
        cleaned = fallback

    stem, dot, ext = cleaned.rpartition(".")
    if not dot:
        stem = cleaned
        ext = ""

    stem = stem.strip(" .") or fallback
    if stem.upper() in _WINDOWS_RESERVED_NAMES:
        stem = f"_{stem}"

    max_stem_len = max(16, 180 - (len(ext) + 1 if ext else 0))
    stem = stem[:max_stem_len].rstrip(" .")

    return f"{stem}.{ext}" if ext else stem


def is_allowed_media_url(url: str) -> bool:
    """Strict SSRF guard permitting only HTTPS/HTTP URLs on known media CDN hosts."""
    if not url or not isinstance(url, str):
        return False

    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False

    if parsed.scheme not in ("http", "https"):
        return False
    if parsed.username or parsed.password:
        return False
    if not parsed.hostname:
        return False

    host = parsed.hostname.rstrip(".").lower()
    if host in ("localhost",) or host.endswith((".local", ".internal", ".localhost")):
        return False

    try:
        ipaddress.ip_address(host)
        # Reject all raw IP literals (loopback, private, link-local, metadata, etc.)
        return False
    except ValueError:
        pass

    return _matches_domain(host, ALLOWED_MEDIA_HOST_SUFFIXES)


def format_bytes(num_bytes: int | float | None) -> str:
    """Format byte counts into human-readable units."""
    if num_bytes is None:
        return "-"
    try:
        value = float(num_bytes)
    except (TypeError, ValueError):
        return "-"
    if value < 0:
        return "-"
    if value == 0:
        return "0 B"

    units = ("B", "KB", "MB", "GB", "TB")
    idx = 0
    while value >= 1024 and idx < len(units) - 1:
        value /= 1024.0
        idx += 1

    if idx == 0:
        return f"{int(value)} B"
    return f"{value:.2f} {units[idx]}"


def format_duration(seconds: int | float | None) -> str:
    """Format duration in seconds into HH:MM:SS or MM:SS."""
    if seconds is None:
        return "-"
    try:
        total = int(round(float(seconds)))
    except (TypeError, ValueError):
        return "-"
    if total < 0:
        return "-"

    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def get_lan_ip() -> str:
    """Return this machine's primary local LAN IPv4 address for mobile/same-Wi-Fi access."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        return ip or "127.0.0.1"
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()
