"""TeraBox web share parser and authenticated Range-streaming proxy service."""

from __future__ import annotations

import json
import mimetypes
import os
import re
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
import httpx

from app.utils import format_bytes, is_allowed_media_url, sanitize_filename

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
TERABOX_BASE = "https://www.1024terabox.com"

_VIDEO_EXTS = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v", ".flv", ".3gp"}
_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg"}
_AUDIO_EXTS = {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"}
_PDF_EXTS = {".pdf"}
_TEXT_EXTS = {
    ".txt", ".md", ".json", ".csv", ".log", ".xml", ".html", ".css",
    ".js", ".ts", ".py", ".java", ".c", ".cpp", ".ini", ".cfg",
    ".yml", ".yaml", ".sql", ".sh", ".bat",
}


def _categorize_item(filename: str, is_dir: bool) -> str:
    """Categorize a TeraBox entry by folder flag or file extension."""
    if is_dir:
        return "folder"
    lower = filename.lower()
    dot_idx = lower.rfind(".")
    ext = lower[dot_idx:] if dot_idx != -1 else ""
    if ext in _VIDEO_EXTS:
        return "video"
    if ext in _IMAGE_EXTS:
        return "image"
    if ext in _AUDIO_EXTS:
        return "audio"
    if ext in _PDF_EXTS:
        return "pdf"
    if ext in _TEXT_EXTS:
        return "text"
    return "document"


def _extract_surl_from_str(url: str) -> str | None:
    """Extract TeraBox share code (surl) from query string or /s/<id> path."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return None

    qs = parse_qs(parsed.query)
    if "surl" in qs and qs["surl"]:
        return qs["surl"][0]

    match = re.search(r"/s/([A-Za-z0-9_-]+)", parsed.path)
    if match:
        return match.group(1)

    return None


def _embed_surl(surl: str) -> str:
    """Normalize share code for TeraBox /sharing/embed player (strips leading '1' if present)."""
    if surl.startswith("1") and len(surl) > 1:
        return surl[1:]
    return surl


def _clean_ndus_value(ndus_cookie: str | None) -> str:
    """Return raw ndus cookie token from user header/query or TERABOX_NDUS env."""
    raw = (ndus_cookie or os.getenv("TERABOX_NDUS") or "").strip()
    if not raw:
        return ""
    if raw.startswith("ndus="):
        raw = raw.split("=", 1)[1].strip()
    if ";" in raw:
        raw = raw.split(";", 1)[0].strip()
    return raw


def _base_headers() -> dict[str, str]:
    """Return standard browser headers without overwriting AsyncClient cookie jar."""
    return {
        "User-Agent": DEFAULT_USER_AGENT,
        "Referer": f"{TERABOX_BASE}/",
        "Accept": "application/json, text/html, */*",
        "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
    }


def _attach_ndus_cookie(client: httpx.AsyncClient, ndus_val: str) -> None:
    """Attach ndus cookie to AsyncClient jar so TeraBox session cookies are preserved."""
    if not ndus_val:
        return
    for domain in (".1024terabox.com", ".terabox.com", ".teraboxapp.com"):
        client.cookies.set("ndus", ndus_val, domain=domain, path="/")


def _extract_tokens_from_html(html: str) -> dict[str, Any]:
    """Extract jsToken, shareid, uk, sign, timestamp, and bdstoken from TeraBox HTML."""
    tokens: dict[str, Any] = {}

    for pattern in (
        r'fn\(["\']([^"\']+)["\']\)',
        r'fn%28%22([A-Za-z0-9]+)%22%29',
        r'"jsToken"\s*:\s*"([^"]+)"',
        r"jsToken\s*=\s*['\"]([^'\"]+)['\"]",
    ):
        match = re.search(pattern, html)
        if match:
            tokens["jsToken"] = match.group(1)
            break

    if "jsToken" not in tokens:
        for encoded in re.finditer(r'decodeURIComponent\(["\']([^"\']+)["\']\)', html):
            decoded = unquote(encoded.group(1))
            inner = re.search(r'fn\(["\']([^"\']+)["\']\)', decoded)
            if inner:
                tokens["jsToken"] = inner.group(1)
                break

    shareid_match = re.search(r'"(?:shareid|share_id)"\s*:\s*"?([A-Za-z0-9_-]+)"?', html)
    if shareid_match:
        tokens["shareid"] = shareid_match.group(1)

    for key in ("uk", "sign", "timestamp", "bdstoken"):
        match = re.search(rf'"{key}"\s*:\s*"?([A-Za-z0-9_-]+)"?', html)
        if match:
            tokens[key] = match.group(1)

    return tokens


async def _resolve_dlinks_batch(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    tokens: dict[str, Any],
    fs_ids: list[str],
) -> tuple[dict[str, str], int | None]:
    """Query TeraBox /share/download in batch for direct download links."""
    shareid = tokens.get("shareid")
    uk = tokens.get("uk")
    sign = tokens.get("sign")
    timestamp = tokens.get("timestamp")
    if not (shareid and uk and sign and timestamp and fs_ids):
        return {}, None

    fid_list_json = json.dumps([int(fid) if str(fid).isdigit() else fid for fid in fs_ids])
    params: dict[str, Any] = {
        "app_id": "250528",
        "web": "1",
        "channel": "dubox",
        "clienttype": "0",
        "product": "share",
        "nozip": "0",
        "sign": sign,
        "timestamp": timestamp,
        "shareid": shareid,
        "uk": uk,
        "primaryid": shareid,
        "fid_list": fid_list_json,
    }
    if tokens.get("jsToken"):
        params["jsToken"] = tokens["jsToken"]
    if tokens.get("bdstoken"):
        params["bdstoken"] = tokens["bdstoken"]

    resolved: dict[str, str] = {}
    dl_errno: int | None = None

    def _extract_links(payload: dict[str, Any]) -> None:
        for row in payload.get("list") or []:
            fid = str(row.get("fs_id") or "")
            link = row.get("dlink")
            if fid and link:
                resolved[fid] = link
        if not resolved and payload.get("dlink") and len(fs_ids) == 1:
            resolved[str(fs_ids[0])] = payload["dlink"]

    try:
        resp = await client.get(f"{TERABOX_BASE}/share/download", params=params, headers=headers)
        data = resp.json()
        dl_errno = data.get("errno")
        if dl_errno in (0, None):
            _extract_links(data)
    except Exception:
        pass

    if not resolved:
        try:
            post_params = {k: v for k, v in params.items() if k != "fid_list"}
            resp = await client.post(
                f"{TERABOX_BASE}/share/download",
                params=post_params,
                data={"fid_list": fid_list_json},
                headers=headers,
            )
            data = resp.json()
            dl_errno = data.get("errno")
            if dl_errno in (0, None):
                _extract_links(data)
        except Exception:
            pass

    return resolved, dl_errno


async def fetch_share_info(
    url: str,
    ndus_cookie: str | None = None,
    dir_path: str = "",
) -> dict[str, Any]:
    """Fetch TeraBox shared folder/file metadata using legitimate TeraBox Web endpoints."""
    effective_cookie = _clean_ndus_value(ndus_cookie)
    headers = _base_headers()

    async with httpx.AsyncClient(follow_redirects=True, timeout=25.0) as client:
        _attach_ndus_cookie(client, effective_cookie)
        surl = _extract_surl_from_str(url)
        page_html = ""
        canonical_url = url

        try:
            page_resp = await client.get(url, headers=headers)
            canonical_url = str(page_resp.url)
            page_html = page_resp.text
            if not surl:
                surl = _extract_surl_from_str(canonical_url)
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Gagal menghubungi server TeraBox: {exc}",
            ) from exc

        if not surl:
            raise HTTPException(
                status_code=400,
                detail="Kode share TeraBox (surl) tidak ditemukan pada tautan tersebut.",
            )

        # Ensure jsToken and session state are extracted on www.1024terabox.com
        if urlparse(canonical_url).hostname != "www.1024terabox.com":
            try:
                tb_page = await client.get(f"{TERABOX_BASE}/s/{surl}", headers=headers)
                if tb_page.text:
                    page_html = tb_page.text
                    canonical_url = str(tb_page.url)
            except httpx.HTTPError:
                pass

        tokens = _extract_tokens_from_html(page_html)

        # Fetch shorturlinfo for shareid/uk/sign/timestamp and fallback listing
        info_candidates = [surl]
        alt_surl = _embed_surl(surl) if surl.startswith("1") else f"1{surl}"
        if alt_surl and alt_surl not in info_candidates:
            info_candidates.append(alt_surl)

        info_data: dict[str, Any] = {}
        info_errno: int | None = None
        for candidate in info_candidates:
            info_params: dict[str, Any] = {
                "app_id": "250528",
                "shorturl": candidate,
                "root": "1",
            }
            if tokens.get("jsToken"):
                info_params["jsToken"] = tokens["jsToken"]
            try:
                info_resp = await client.get(
                    f"{TERABOX_BASE}/api/shorturlinfo", params=info_params, headers=headers
                )
                candidate_data = info_resp.json()
                info_errno = candidate_data.get("errno")
                if info_errno in (0, None) and (
                    candidate_data.get("sign")
                    or candidate_data.get("list")
                    or candidate_data.get("shareid")
                ):
                    info_data = candidate_data
                    break
                if not info_data:
                    info_data = candidate_data
            except Exception:
                continue

        if info_data.get("shareid") and not tokens.get("shareid"):
            tokens["shareid"] = str(info_data["shareid"])
        if info_data.get("share_id") and not tokens.get("shareid"):
            tokens["shareid"] = str(info_data["share_id"])
        for key in ("uk", "sign", "timestamp"):
            if info_data.get(key) and not tokens.get(key):
                tokens[key] = str(info_data[key])

        is_root = not dir_path or dir_path == "/"
        shorturl_stripped = _embed_surl(surl)
        shorturl_candidates = [shorturl_stripped]
        if surl != shorturl_stripped:
            shorturl_candidates.append(surl)

        list_data: dict[str, Any] = {}
        for candidate_shorturl in shorturl_candidates:
            list_params: dict[str, Any] = {
                "app_id": "250528",
                "web": "1",
                "channel": "dubox",
                "clienttype": "0",
                "shorturl": candidate_shorturl,
                "root": "1" if is_root else "0",
                "page": "1",
                "num": "100",
                "order": "name",
                "desc": "0",
            }
            if not is_root:
                list_params["dir"] = dir_path
            if tokens.get("jsToken"):
                list_params["jsToken"] = tokens["jsToken"]

            try:
                list_resp = await client.get(
                    f"{TERABOX_BASE}/share/list", params=list_params, headers=headers
                )
                list_data = list_resp.json()
            except Exception:
                list_data = {}

            if list_data.get("errno") in (0, None) and list_data.get("list"):
                break

        for key in ("shareid", "uk", "sign", "timestamp"):
            if list_data.get(key) and not tokens.get(key):
                tokens[key] = str(list_data[key])
        if list_data.get("share_id") and not tokens.get("shareid"):
            tokens["shareid"] = str(list_data["share_id"])

        raw_list = list_data.get("list") or (info_data.get("list") if is_root else None) or []
        list_errno = list_data.get("errno")
        errno = list_errno if list_errno is not None else info_data.get("errno", 0)

        missing_fs_ids = [
            str(entry.get("fs_id") or "")
            for entry in raw_list
            if not bool(int(entry.get("isdir", 0))) and not entry.get("dlink") and entry.get("fs_id")
        ]

        batch_dlinks: dict[str, str] = {}
        dl_errno: int | None = None
        if missing_fs_ids and effective_cookie:
            batch_dlinks, dl_errno = await _resolve_dlinks_batch(
                client, headers, tokens, missing_fs_ids
            )

        items: list[dict[str, Any]] = []
        missing_dlink_count = 0
        dlink_count = 0

        for entry in raw_list:
            filename = entry.get("server_filename") or entry.get("filename") or "untitled"
            is_dir = bool(int(entry.get("isdir", 0)))
            size = int(entry.get("size", 0) or 0)
            fs_id = str(entry.get("fs_id") or "")
            thumbs = entry.get("thumbs") or {}
            thumb = thumbs.get("url3") or thumbs.get("url2") or thumbs.get("url1") or thumbs.get("icon")
            dlink = entry.get("dlink") or batch_dlinks.get(fs_id)

            if not is_dir:
                if dlink:
                    dlink_count += 1
                else:
                    missing_dlink_count += 1

            items.append(
                {
                    "fs_id": fs_id,
                    "filename": filename,
                    "size": size,
                    "size_formatted": "-" if is_dir else format_bytes(size),
                    "is_dir": is_dir,
                    "path": entry.get("path") or f"/{filename}",
                    "category": _categorize_item(filename, is_dir),
                    "thumbnail": thumb,
                    "dlink": dlink,
                }
            )

        print(
            f"[TeraBox] surl={surl} dir={dir_path or '/'} cookie={bool(effective_cookie)} "
            f"has_jsToken={bool(tokens.get('jsToken'))} has_sign={bool(tokens.get('sign'))} "
            f"has_shareid={bool(tokens.get('shareid'))} info_errno={info_errno} "
            f"list_errno={list_errno} dl_errno={dl_errno} items={len(items)} dlinks={dlink_count}"
        )

        requires_cookie = False
        notice: str | None = None
        diag_errno = dl_errno if dl_errno not in (0, None) else errno

        if errno in (-9, 105):
            notice = "Tautan TeraBox ini tidak ditemukan, sudah kedaluwarsa, atau terkunci kata sandi."
        elif errno not in (0, None) or not items:
            requires_cookie = True
            errno_note = f" (errno: {diag_errno})" if diag_errno not in (0, None) else ""
            if effective_cookie:
                notice = (
                    f"TeraBox membatasi akses atau sesi login (`ndus`) Anda sudah kedaluwarsa{errno_note}. "
                    "Anda masih bisa mencoba memutar video lewat Pemutar Web di bawah, atau perbarui cookie di menu Pengaturan."
                )
            else:
                notice = (
                    f"Anda dapat langsung menonton video lewat Mode Pemutar Web (Tanpa Cookie) di bawah{errno_note}. "
                    "Cookie `ndus` hanya bersifat opsional jika Anda ingin tombol unduh file langsung."
                )
        elif missing_dlink_count > 0:
            requires_cookie = True
            errno_note = f" (errno: {diag_errno})" if diag_errno not in (0, None) else ""
            if effective_cookie:
                notice = (
                    f"Daftar file berhasil dimuat, namun link unduh langsung belum diberikan oleh TeraBox{errno_note}. "
                    "Coba perbarui cookie `ndus` Anda atau gunakan Pemutar Web di atas."
                )
            else:
                notice = (
                    "Daftar file berhasil dimuat dan dapat ditonton lewat Pemutar Web (Tanpa Cookie) di bawah. "
                    "Cookie `ndus` hanya diperlukan jika ingin mengaktifkan tombol download langsung."
                )

        embed_url = f"{TERABOX_BASE}/sharing/embed?surl={_embed_surl(surl)}&resolution=1080&autoplay=false&mute=false"

        return {
            "platform": "terabox",
            "title": (list_data.get("title") or info_data.get("title") or f"TeraBox Share ({surl})"),
            "surl": surl,
            "embed_url": embed_url,
            "webpage_url": canonical_url,
            "current_dir": dir_path or "/",
            "items": items,
            "requires_cookie": requires_cookie,
            "cookie_used": bool(effective_cookie),
            "notice": notice,
        }


async def stream_terabox_url(
    dlink: str,
    range_header: str | None = None,
    ndus_cookie: str | None = None,
    as_attachment: bool = False,
    filename: str = "media",
) -> StreamingResponse:
    """Proxy-stream an allowed media URL with HTTP Range support for video seeking or download."""
    if not is_allowed_media_url(dlink):
        raise HTTPException(
            status_code=403,
            detail="URL media tidak diizinkan oleh kebijakan keamanan proxy.",
        )

    headers = _base_headers()
    if range_header:
        headers["Range"] = range_header

    client = httpx.AsyncClient(follow_redirects=True, timeout=httpx.Timeout(30.0, read=None))
    _attach_ndus_cookie(client, _clean_ndus_value(ndus_cookie))
    try:
        req = client.build_request("GET", dlink, headers=headers)
        upstream = await client.send(req, stream=True)
    except httpx.HTTPError as exc:
        await client.aclose()
        raise HTTPException(status_code=502, detail=f"Gagal streaming dari server media: {exc}") from exc

    final_url = str(upstream.url)
    if not is_allowed_media_url(final_url):
        await upstream.aclose()
        await client.aclose()
        raise HTTPException(
            status_code=403,
            detail="Redirect tujuan tidak berada di domain CDN media yang diizinkan.",
        )

    if upstream.status_code >= 400:
        status = upstream.status_code
        await upstream.aclose()
        await client.aclose()
        raise HTTPException(
            status_code=status,
            detail="Server media menolak permintaan (tautan kedaluwarsa atau cookie `ndus` diperlukan).",
        )

    resp_headers: dict[str, str] = {}
    for hdr in ("Content-Length", "Content-Range", "Accept-Ranges"):
        val = upstream.headers.get(hdr)
        if val:
            resp_headers[hdr] = val

    if "Accept-Ranges" not in resp_headers:
        resp_headers["Accept-Ranges"] = "bytes"

    safe_name = sanitize_filename(filename, fallback="media")
    content_type = (upstream.headers.get("Content-Type") or "").strip()
    if not as_attachment and (not content_type or content_type.startswith("application/octet-stream")):
        guessed_type, _ = mimetypes.guess_type(safe_name)
        if guessed_type:
            content_type = f"{guessed_type}; charset=utf-8" if guessed_type.startswith("text/") else guessed_type
    if not content_type:
        content_type = "application/octet-stream"

    if as_attachment:
        resp_headers["Content-Disposition"] = f'attachment; filename="{safe_name}"'
    else:
        resp_headers["Content-Disposition"] = f'inline; filename="{safe_name}"'

    async def body_iterator():
        try:
            async for chunk in upstream.aiter_bytes(chunk_size=65536):
                yield chunk
        finally:
            await upstream.aclose()
            await client.aclose()

    return StreamingResponse(
        body_iterator(),
        status_code=upstream.status_code,
        media_type=content_type,
        headers=resp_headers,
    )
