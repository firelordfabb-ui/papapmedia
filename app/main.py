"""FastAPI entrypoint for PapapMedia — TeraBox Viewer, Video Downloader & HD Enhancer."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
import shutil
import tempfile

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import yt_dlp

from app.services import enhance_service, terabox_service, ytdlp_service
from app.services.job_manager import job_manager
from app.utils import detect_platform, get_lan_ip, is_allowed_media_url, sanitize_filename

_BACKGROUND_TASKS: set[asyncio.Task[None]] = set()

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
MAX_ENHANCE_UPLOAD_BYTES = 500 * 1024 * 1024  # 500 MB
MAX_PHOTO_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MB
UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1 MB
_IMAGE_UPLOAD_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic", ".heif", ".tiff"}
_SOCIAL_PLATFORMS = ("instagram", "tiktok", "whatsapp", "facebook")


async def _save_upload_to_temp(
    file: UploadFile,
    temp_dir: Path,
    max_bytes: int,
    fallback_name: str,
) -> tuple[Path, str]:
    """Stream an UploadFile into temp_dir while enforcing size limits."""
    original_name = sanitize_filename(file.filename or fallback_name, fallback=fallback_name)
    stem = Path(original_name).stem or Path(fallback_name).stem
    ext = Path(original_name).suffix or Path(fallback_name).suffix
    input_path = temp_dir / f"input{ext}"

    total_bytes = 0
    try:
        with input_path.open("wb") as out_fp:
            while True:
                chunk = await file.read(UPLOAD_CHUNK_SIZE)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    max_mb = max_bytes // (1024 * 1024)
                    raise HTTPException(
                        status_code=413,
                        detail=f"Ukuran file melebihi batas maksimal {max_mb} MB.",
                    )
                out_fp.write(chunk)
        if total_bytes == 0:
            raise HTTPException(status_code=400, detail="File yang diunggah kosong.")
    finally:
        await file.close()

    return input_path, stem

load_dotenv(BASE_DIR / ".env")

app = FastAPI(title="PapapMedia", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=(
        r"^https?://(localhost|127\.0\.0\.1|"
        r"10\.\d{1,3}\.\d{1,3}\.\d{1,3}|"
        r"192\.168\.\d{1,3}\.\d{1,3}|"
        r"172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}|"
        r"[a-zA-Z0-9-]+\.hf\.space)(:\d+)?$"
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class AnalyzeRequest(BaseModel):
    url: str = Field(..., min_length=4, description="URL TeraBox, YouTube, TikTok, atau Instagram")
    dir: str = Field(default="", description="Subfolder path opsional untuk TeraBox")


@app.get("/")
async def serve_index() -> FileResponse:
    """Serve the single-page web UI."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health_check() -> dict[str, object]:
    """Return runtime status, FFmpeg readiness, and local LAN URL for mobile access."""
    port = int(os.getenv("PORT", "8000"))
    lan_ip = get_lan_ip()
    return {
        "status": "ok",
        "app": "PapapMedia",
        "yt_dlp": yt_dlp.version.__version__,
        "ffmpeg": bool(ytdlp_service.get_ffmpeg_path()),
        "terabox_cookie_configured": bool((os.getenv("TERABOX_NDUS") or "").strip()),
        "lan_ip": lan_ip,
        "lan_url": f"http://{lan_ip}:{port}",
    }


@app.post("/api/analyze")
async def analyze_url(
    payload: AnalyzeRequest,
    x_terabox_cookie: str | None = Header(default=None, alias="X-Terabox-Cookie"),
) -> dict[str, object]:
    """Analyze a TeraBox share link or YouTube/TikTok/Instagram URL."""
    url = payload.url.strip()
    platform = detect_platform(url)

    if platform == "unknown":
        raise HTTPException(
            status_code=400,
            detail="URL tidak dikenali. Gunakan tautan TeraBox, YouTube, TikTok, Instagram, atau Facebook.",
        )

    if platform == "terabox":
        return await terabox_service.fetch_share_info(
            url=url,
            ndus_cookie=x_terabox_cookie,
            dir_path=payload.dir,
        )

    try:
        return await ytdlp_service.analyze_media(url=url, platform=platform)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Gagal menganalisis tautan {platform.title()}: {exc}",
        ) from exc


@app.get("/api/download")
async def download_video(
    background_tasks: BackgroundTasks,
    url: str = Query(..., min_length=4),
    format_id: str = Query(default="bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"),
    audio_only: bool = Query(default=False),
) -> FileResponse:
    """Download video/audio via yt-dlp into a temporary folder and stream it to the browser."""
    platform = detect_platform(url)
    if platform not in ("youtube", "tiktok", "instagram", "facebook"):
        raise HTTPException(
            status_code=400,
            detail="Endpoint unduhan ini hanya mendukung tautan YouTube, TikTok, Instagram, dan Facebook.",
        )

    try:
        file_path, filename, temp_dir = await asyncio.to_thread(
            ytdlp_service.download_media,
            url,
            format_id,
            audio_only,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Gagal mengunduh media: {exc}",
        ) from exc

    background_tasks.add_task(shutil.rmtree, temp_dir, True)
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream",
        background=background_tasks,
    )


@app.post("/api/enhance-video")
async def enhance_uploaded_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    resolution: str = Form(default="1080p"),
    preset: str = Form(default="hd_sharp"),
    fps: str = Form(default="original"),
    hdr_mode: str = Form(default="sdr"),
) -> FileResponse:
    """Upscale and sharpen an uploaded video file into crisp SDR or HDR10+ MP4."""
    if resolution not in enhance_service.RESOLUTION_MAP:
        raise HTTPException(status_code=400, detail="Resolusi harus 1080p, 1440p, atau 2160p.")
    if preset not in enhance_service.PRESET_FILTERS:
        raise HTTPException(status_code=400, detail="Preset harus hd_sharp, vivid, atau denoise.")
    if fps not in ("original", "60"):
        raise HTTPException(status_code=400, detail="FPS harus original atau 60.")
    if hdr_mode not in ("sdr", "hdr10plus"):
        raise HTTPException(status_code=400, detail="Mode HDR harus sdr atau hdr10plus.")

    temp_dir = Path(tempfile.mkdtemp(prefix="hd_"))
    try:
        input_path, stem = await _save_upload_to_temp(
            file, temp_dir, MAX_ENHANCE_UPLOAD_BYTES, "video.mp4"
        )
        hdr_suffix = "_HDR10Plus" if hdr_mode == "hdr10plus" else ""
        out_filename = f"{stem}_HD_{resolution}{hdr_suffix}.mp4"
        output_path = temp_dir / out_filename
        download_name = sanitize_filename(out_filename, fallback="video_HD.mp4")

        await asyncio.to_thread(
            enhance_service.enhance_video,
            input_path,
            output_path,
            resolution,
            preset,
            fps,
            hdr_mode,
        )
    except HTTPException:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    except Exception as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    background_tasks.add_task(shutil.rmtree, temp_dir, True)
    return FileResponse(
        path=output_path,
        filename=download_name,
        media_type="video/mp4",
        background=background_tasks,
    )


@app.post("/api/enhance-photo")
async def enhance_uploaded_photo(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    scale: int = Form(default=2),
    preset: str = Form(default="hd_sharp"),
    output_format: str = Form(default="png"),
) -> FileResponse:
    """Upscale and sharpen an uploaded photo to high-resolution PNG or JPEG."""
    if scale not in (2, 3, 4):
        raise HTTPException(status_code=400, detail="Skala foto harus 2, 3, atau 4.")
    if preset not in ("hd_sharp", "vivid", "denoise"):
        raise HTTPException(status_code=400, detail="Preset harus hd_sharp, vivid, atau denoise.")
    fmt = output_format.lower()
    if fmt not in ("png", "jpg"):
        raise HTTPException(status_code=400, detail="Format output harus png atau jpg.")

    temp_dir = Path(tempfile.mkdtemp(prefix="hd_img_"))
    try:
        input_path, stem = await _save_upload_to_temp(
            file, temp_dir, MAX_PHOTO_UPLOAD_BYTES, "foto.png"
        )
        output_path = temp_dir / f"{stem}_HD_{scale}x.{fmt}"
        download_name = sanitize_filename(f"{stem}_HD_{scale}x.{fmt}", fallback=f"foto_HD.{fmt}")

        _, out_w, out_h = await asyncio.to_thread(
            enhance_service.enhance_photo,
            input_path,
            output_path,
            scale,
            preset,
            fmt,
        )
    except HTTPException:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    except Exception as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Gagal memproses foto HD: {exc}") from exc

    background_tasks.add_task(shutil.rmtree, temp_dir, True)
    media_type = "image/jpeg" if fmt == "jpg" else "image/png"
    return FileResponse(
        path=output_path,
        filename=download_name,
        media_type=media_type,
        headers={"X-Output-Dimensions": f"{out_w}x{out_h}"},
        background=background_tasks,
    )


@app.post("/api/transcode-social")
async def transcode_for_social(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    platform: str = Form(default="instagram"),
    strength: str = Form(default="balanced"),
) -> FileResponse:
    """Transcode a video or photo to platform-tuned anti-compression specs."""
    target = platform.lower()
    if target not in _SOCIAL_PLATFORMS:
        raise HTTPException(
            status_code=400,
            detail="Platform sosmed harus instagram, tiktok, whatsapp, atau facebook.",
        )
    if strength not in ("balanced", "sharp"):
        raise HTTPException(status_code=400, detail="Strength harus balanced atau sharp.")

    content_type = (file.content_type or "").lower()
    ext_lower = Path(file.filename or "").suffix.lower()
    is_photo = content_type.startswith("image/") or ext_lower in _IMAGE_UPLOAD_EXTS

    temp_dir = Path(tempfile.mkdtemp(prefix="soc_"))
    try:
        if is_photo:
            input_path, stem = await _save_upload_to_temp(
                file, temp_dir, MAX_PHOTO_UPLOAD_BYTES, "foto.jpg"
            )
            output_path = temp_dir / f"{stem}_{target}.jpg"
            download_name = sanitize_filename(f"{stem}_{target}.jpg", fallback=f"foto_{target}.jpg")
            _, out_w, out_h = await asyncio.to_thread(
                enhance_service.transcode_social_photo,
                input_path,
                output_path,
                target,
                strength,
            )
            background_tasks.add_task(shutil.rmtree, temp_dir, True)
            return FileResponse(
                path=output_path,
                filename=download_name,
                media_type="image/jpeg",
                headers={
                    "X-Media-Type": "photo",
                    "X-Output-Dimensions": f"{out_w}x{out_h}",
                },
                background=background_tasks,
            )

        input_path, stem = await _save_upload_to_temp(
            file, temp_dir, MAX_ENHANCE_UPLOAD_BYTES, "video.mp4"
        )
        output_path = temp_dir / f"{stem}_{target}.mp4"
        download_name = sanitize_filename(f"{stem}_{target}.mp4", fallback=f"video_{target}.mp4")
        await asyncio.to_thread(
            enhance_service.transcode_social_video,
            input_path,
            output_path,
            target,
            strength,
        )
    except HTTPException:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    except Exception as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Gagal transcode untuk {target}: {exc}") from exc

    background_tasks.add_task(shutil.rmtree, temp_dir, True)
    return FileResponse(
        path=output_path,
        filename=download_name,
        media_type="video/mp4",
        headers={"X-Media-Type": "video"},
        background=background_tasks,
    )


def _spawn_job_task(coro) -> None:
    task = asyncio.create_task(coro)
    _BACKGROUND_TASKS.add(task)
    task.add_done_callback(_BACKGROUND_TASKS.discard)


@app.post("/api/jobs/transcode-social")
async def start_social_transcode_job(
    file: UploadFile = File(...),
    platform: str = Form(default="instagram"),
    strength: str = Form(default="balanced"),
) -> JSONResponse:
    """Save upload and process social anti-compression transcode in background."""
    target = platform.lower()
    if target not in _SOCIAL_PLATFORMS:
        raise HTTPException(
            status_code=400,
            detail="Platform sosmed harus instagram, tiktok, whatsapp, atau facebook.",
        )
    if strength not in ("balanced", "sharp"):
        raise HTTPException(status_code=400, detail="Strength harus balanced atau sharp.")

    content_type = (file.content_type or "").lower()
    ext_lower = Path(file.filename or "").suffix.lower()
    is_photo = content_type.startswith("image/") or ext_lower in _IMAGE_UPLOAD_EXTS

    temp_dir = Path(tempfile.mkdtemp(prefix="job_soc_"))
    try:
        if is_photo:
            input_path, stem = await _save_upload_to_temp(
                file, temp_dir, MAX_PHOTO_UPLOAD_BYTES, "foto.jpg"
            )
            download_name = sanitize_filename(f"{stem}_{target}.jpg", fallback=f"foto_{target}.jpg")
            output_path = temp_dir / download_name
            rec = job_manager.create_job(
                media_type="photo",
                filename=download_name,
                content_type="image/jpeg",
                temp_dir=temp_dir,
            )

            async def _run_photo() -> None:
                try:
                    _, out_w, out_h = await asyncio.to_thread(
                        enhance_service.transcode_social_photo,
                        input_path,
                        output_path,
                        target,
                        strength,
                    )
                    job_manager.mark_done(
                        rec.job_id,
                        file_path=output_path,
                        dimensions=f"{out_w}x{out_h}",
                    )
                except Exception as exc:
                    job_manager.mark_error(rec.job_id, f"Gagal transcode foto: {exc}")

            _spawn_job_task(_run_photo())
        else:
            input_path, stem = await _save_upload_to_temp(
                file, temp_dir, MAX_ENHANCE_UPLOAD_BYTES, "video.mp4"
            )
            download_name = sanitize_filename(f"{stem}_{target}.mp4", fallback=f"video_{target}.mp4")
            output_path = temp_dir / download_name
            rec = job_manager.create_job(
                media_type="video",
                filename=download_name,
                content_type="video/mp4",
                temp_dir=temp_dir,
            )

            async def _run_video() -> None:
                try:
                    await asyncio.to_thread(
                        enhance_service.transcode_social_video,
                        input_path,
                        output_path,
                        target,
                        strength,
                    )
                    job_manager.mark_done(rec.job_id, file_path=output_path)
                except Exception as exc:
                    job_manager.mark_error(rec.job_id, f"Gagal transcode video: {exc}")

            _spawn_job_task(_run_video())
    except HTTPException:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    except Exception as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return JSONResponse(
        status_code=202,
        content={"job_id": rec.job_id, "media_type": rec.media_type},
    )


@app.post("/api/jobs/enhance-video")
async def start_enhance_video_job(
    file: UploadFile = File(...),
    resolution: str = Form(default="1080p"),
    preset: str = Form(default="hd_sharp"),
    fps: str = Form(default="original"),
    hdr_mode: str = Form(default="sdr"),
) -> JSONResponse:
    """Save upload and process HD / HDR10+ video enhancement in background."""
    if resolution not in enhance_service.RESOLUTION_MAP:
        raise HTTPException(status_code=400, detail="Resolusi harus 1080p, 1440p, atau 2160p.")
    if preset not in enhance_service.PRESET_FILTERS:
        raise HTTPException(status_code=400, detail="Preset harus hd_sharp, vivid, atau denoise.")
    if fps not in ("original", "60"):
        raise HTTPException(status_code=400, detail="FPS harus original atau 60.")
    if hdr_mode not in ("sdr", "hdr10plus"):
        raise HTTPException(status_code=400, detail="Mode HDR harus sdr atau hdr10plus.")

    temp_dir = Path(tempfile.mkdtemp(prefix="job_hd_"))
    try:
        input_path, stem = await _save_upload_to_temp(
            file, temp_dir, MAX_ENHANCE_UPLOAD_BYTES, "video.mp4"
        )
        hdr_suffix = "_HDR10Plus" if hdr_mode == "hdr10plus" else ""
        download_name = sanitize_filename(
            f"{stem}_HD_{resolution}{hdr_suffix}.mp4",
            fallback="video_HD.mp4",
        )
        output_path = temp_dir / download_name
        rec = job_manager.create_job(
            media_type="video",
            filename=download_name,
            content_type="video/mp4",
            temp_dir=temp_dir,
        )

        async def _run_enhance() -> None:
            try:
                await asyncio.to_thread(
                    enhance_service.enhance_video,
                    input_path,
                    output_path,
                    resolution,
                    preset,
                    fps,
                    hdr_mode,
                )
                job_manager.mark_done(rec.job_id, file_path=output_path)
            except Exception as exc:
                job_manager.mark_error(rec.job_id, str(exc))

        _spawn_job_task(_run_enhance())
    except HTTPException:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    except Exception as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return JSONResponse(
        status_code=202,
        content={"job_id": rec.job_id, "media_type": rec.media_type},
    )


@app.get("/api/jobs/{job_id}")
async def get_job_status(job_id: str) -> dict[str, object]:
    """Return current status and output URLs for an async media job."""
    rec = job_manager.get_job(job_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Pekerjaan tidak ditemukan atau sudah kedaluwarsa.")

    return {
        "job_id": rec.job_id,
        "status": rec.status,
        "media_type": rec.media_type,
        "filename": rec.filename,
        "dimensions": rec.dimensions,
        "file_size": rec.file_size,
        "error": rec.error,
        "preview_url": f"/api/jobs/{rec.job_id}/file" if rec.status == "done" else None,
        "download_url": f"/api/jobs/{rec.job_id}/file?download=true" if rec.status == "done" else None,
    }


@app.get("/api/jobs/{job_id}/file")
async def get_job_file(
    job_id: str,
    download: bool = Query(default=False),
) -> FileResponse:
    """Stream or download the completed output file for an async media job."""
    rec = job_manager.get_job(job_id)
    if not rec or rec.status != "done" or not rec.file_path or not rec.file_path.exists():
        raise HTTPException(status_code=404, detail="File hasil belum tersedia atau sudah kedaluwarsa.")

    if download:
        return FileResponse(
            path=rec.file_path,
            filename=rec.filename,
            media_type=rec.content_type,
        )
    return FileResponse(
        path=rec.file_path,
        media_type=rec.content_type,
        headers={"Content-Disposition": f'inline; filename="{rec.filename}"'},
    )


@app.get("/api/proxy/stream")
async def proxy_media_stream(
    url: str = Query(..., min_length=8),
    download: bool = Query(default=False),
    filename: str = Query(default="media.mp4"),
    cookie: str | None = Query(default=None),
    range_header: str | None = Header(default=None, alias="Range"),
    x_terabox_cookie: str | None = Header(default=None, alias="X-Terabox-Cookie"),
):
    """Stream or download an allowed CDN media URL with HTTP Range support."""
    if not is_allowed_media_url(url):
        raise HTTPException(
            status_code=403,
            detail="URL media tidak diizinkan oleh kebijakan keamanan proxy.",
        )

    effective_cookie = x_terabox_cookie or cookie
    return await terabox_service.stream_terabox_url(
        dlink=url,
        range_header=range_header,
        ndus_cookie=effective_cookie,
        as_attachment=download,
        filename=filename,
    )
