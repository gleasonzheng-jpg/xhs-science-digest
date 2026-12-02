#!/usr/bin/env python3
"""Fetch and prepare Xiaohongshu video or image-text notes for multimodal analysis.

Supports:
1. Raw Xiaohongshu share text or URL (xhslink.com / xiaohongshu.com)
2. Local video or image file paths (--file), e.g. saved on phone and AirDropped to Mac

Outputs a single JSON object to stdout describing extracted metadata and ready-to-read
media file paths inside ~/Documents/XHS-Knowledge/.tmp/<run_id>.
"""

import argparse
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_KB_ROOT = Path.home() / "Documents" / "XHS-Knowledge"
DEFAULT_COOKIES_FILE = (
    Path.home() / ".gemini" / "config" / "skills" / "xhs-science-digest" / "cookies.txt"
)

URL_REGEX = re.compile(
    r"https?://(?:[a-zA-Z0-9-]+\.)?(?:xhslink\.(?:com|cn)|xiaohongshu\.com|rednote\.com)[^\s\"'<>，。！？、）】》]*"
)

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".gif"}

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


def find_bin(name: str) -> Optional[str]:
    found = shutil.which(name)
    if found:
        return found
    local_candidate = Path.home() / ".local" / "bin" / name
    if local_candidate.exists() and os.access(local_candidate, os.X_OK):
        return str(local_candidate)
    return None


def extract_xhs_url(raw_text: str) -> Optional[str]:
    m = URL_REGEX.search(raw_text)
    if not m:
        return None
    url = m.group(0).rstrip(".,;:!?)]}>，。；：！？】》")
    return url


def normalize_xhs_url(url: str) -> str:
    """Unwrap /login?redirectPath=... and normalize rednote.com -> xiaohongshu.com."""
    parsed = urllib.parse.urlparse(url)
    if "/login" in parsed.path:
        qs = urllib.parse.parse_qs(parsed.query)
        redirect_vals = qs.get("redirectPath") or qs.get("redirect")
        if redirect_vals:
            url = urllib.parse.unquote(redirect_vals[0])
            parsed = urllib.parse.urlparse(url)
    host = parsed.netloc.lower()
    if host.endswith("rednote.com"):
        new_host = host[:-len("rednote.com")] + "xiaohongshu.com"
        parsed = parsed._replace(scheme="https", netloc=new_host)
        url = urllib.parse.urlunparse(parsed)
    elif parsed.scheme == "http" and host.endswith("xiaohongshu.com"):
        parsed = parsed._replace(scheme="https")
        url = urllib.parse.urlunparse(parsed)
    return url


def resolve_url_and_html(url: str, timeout: int = 15) -> Tuple[str, str, Optional[str]]:
    """Follow redirects (e.g. xhslink.cn -> xiaohongshu.com) and fetch lightweight HTML."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            final_url = resp.geturl()
            raw = resp.read(2 * 1024 * 1024)
            charset = resp.headers.get_content_charset() or "utf-8"
            body = raw.decode(charset, errors="replace")
            canonical_url = normalize_xhs_url(final_url)
            # If we got redirected to /login or rednote.com, try fetching the normalized xiaohongshu.com URL once.
            if canonical_url != final_url:
                try:
                    req2 = urllib.request.Request(
                        canonical_url,
                        headers={
                            "User-Agent": USER_AGENT,
                            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                        },
                    )
                    with urllib.request.urlopen(req2, timeout=timeout) as resp2:
                        final_url2 = resp2.geturl()
                        raw2 = resp2.read(2 * 1024 * 1024)
                        charset2 = resp2.headers.get_content_charset() or "utf-8"
                        body2 = raw2.decode(charset2, errors="replace")
                        if "/login" not in urllib.parse.urlparse(final_url2).path:
                            return normalize_xhs_url(final_url2), body2, None
                except Exception:
                    pass
            return canonical_url, body, None
    except urllib.error.HTTPError as exc:
        return normalize_xhs_url(url), "", f"HTTP {exc.code}: {exc.reason}"
    except Exception as exc:
        return normalize_xhs_url(url), "", str(exc)


def parse_html_metadata(page_html: str) -> Dict[str, Any]:
    """Extract basic OpenGraph / meta tags and image links if publicly exposed."""
    meta: Dict[str, Any] = {
        "title": "",
        "description": "",
        "images": [],
        "has_video_meta": False,
        "looks_blocked": False,
    }
    if not page_html:
        return meta

    lower_html = page_html.lower()
    if any(
        marker in lower_html
        for marker in (
            "redcaptcha",
            "安全验证",
            "滑块验证",
            "请先登录",
            "登录后查看",
            "website-login",
            "登录 - rednote",
            "登录 - 小红书",
        )
    ):
        meta["looks_blocked"] = True

    def get_meta(prop_or_name: str) -> List[str]:
        pattern = re.compile(
            r'<meta[^>]+(?:property|name)=["\']'
            + re.escape(prop_or_name)
            + r'["\'][^>]+content=["\']([^"\']*)["\']',
            re.IGNORECASE,
        )
        alt_pattern = re.compile(
            r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+(?:property|name)=["\']'
            + re.escape(prop_or_name)
            + r'["\']',
            re.IGNORECASE,
        )
        vals = [html.unescape(x.strip()) for x in pattern.findall(page_html)]
        if not vals:
            vals = [html.unescape(x.strip()) for x in alt_pattern.findall(page_html)]
        return [v for v in vals if v]

    titles = get_meta("og:title")
    if titles:
        meta["title"] = titles[0]
    else:
        tm = re.search(r"<title[^>]*>(.*?)</title>", page_html, re.IGNORECASE | re.DOTALL)
        if tm:
            meta["title"] = html.unescape(tm.group(1).strip())

    descs = get_meta("description") or get_meta("og:description")
    if descs:
        meta["description"] = descs[0]

    og_type = " ".join(get_meta("og:type")).lower()
    og_video = get_meta("og:video") or get_meta("og:video:url")
    if "video" in og_type or og_video:
        meta["has_video_meta"] = True
    meta["video_url"] = og_video[0] if og_video else ""

    images: List[str] = []
    for img_url in get_meta("og:image"):
        if img_url.startswith("//"):
            img_url = "https:" + img_url
        if img_url.startswith("http") and img_url not in images:
            images.append(img_url)
    meta["images"] = images
    return meta


def probe_video_duration_sec(video_path: Path, ffmpeg_bin: Optional[str]) -> Optional[float]:
    if not ffmpeg_bin:
        return None
    proc = subprocess.run(
        [ffmpeg_bin, "-hide_banner", "-i", str(video_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return None
    hours, minutes, seconds = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return hours * 3600 + minutes * 60 + seconds


def prepare_video_for_read(
    video_path: Path,
    workdir: Path,
    ffmpeg_bin: Optional[str],
    max_mb: float,
    chunk_seconds: int,
) -> List[Dict[str, Any]]:
    """Return one or more compact, slide-readable mp4 files ready for multimodal read_file."""
    size_mb = round(video_path.stat().st_size / (1024 * 1024), 2)
    duration = probe_video_duration_sec(video_path, ffmpeg_bin)

    needs_split = duration is not None and duration > (chunk_seconds + 45)
    needs_compress = size_mb > max_mb

    if not ffmpeg_bin or (not needs_split and not needs_compress):
        return [
            {
                "path": str(video_path.resolve()),
                "start_sec": 0,
                "end_sec": round(duration, 1) if duration is not None else None,
                "size_mb": size_mb,
            }
        ]

    prep_dir = workdir / "prepared"
    prep_dir.mkdir(parents=True, exist_ok=True)

    # First produce a crisp 720p version so slides/formulas remain legible at low file size.
    compact_path = prep_dir / "compact.mp4"
    transcode_cmd = [
        ffmpeg_bin,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_path),
        "-vf",
        "scale='min(1280,iw)':'min(720,ih)':force_original_aspect_ratio=decrease,scale=trunc(iw/2)*2:trunc(ih/2)*2",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "28",
        "-c:a",
        "aac",
        "-b:a",
        "64k",
        "-ac",
        "1",
        "-movflags",
        "+faststart",
        str(compact_path),
    ]
    res = subprocess.run(transcode_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    source_for_output = compact_path if (res.returncode == 0 and compact_path.exists()) else video_path

    if not needs_split:
        out_size = round(source_for_output.stat().st_size / (1024 * 1024), 2)
        return [
            {
                "path": str(source_for_output.resolve()),
                "start_sec": 0,
                "end_sec": round(duration, 1) if duration is not None else None,
                "size_mb": out_size,
            }
        ]

    seg_pattern = str(prep_dir / "part_%03d.mp4")
    split_cmd = [
        ffmpeg_bin,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(source_for_output),
        "-c",
        "copy",
        "-map",
        "0",
        "-f",
        "segment",
        "-segment_time",
        str(chunk_seconds),
        "-reset_timestamps",
        "1",
        seg_pattern,
    ]
    split_res = subprocess.run(split_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    parts = sorted(prep_dir.glob("part_*.mp4"))
    if split_res.returncode != 0 or not parts:
        out_size = round(source_for_output.stat().st_size / (1024 * 1024), 2)
        return [
            {
                "path": str(source_for_output.resolve()),
                "start_sec": 0,
                "end_sec": round(duration, 1) if duration is not None else None,
                "size_mb": out_size,
            }
        ]

    # Remove intermediate compact.mp4 to save disk space once segments exist.
    if compact_path.exists():
        compact_path.unlink(missing_ok=True)

    segments: List[Dict[str, Any]] = []
    cursor = 0.0
    for part in parts:
        p_dur = probe_video_duration_sec(part, ffmpeg_bin)
        p_size = round(part.stat().st_size / (1024 * 1024), 2)
        end_sec = round(cursor + p_dur, 1) if p_dur is not None else None
        segments.append(
            {
                "path": str(part.resolve()),
                "start_sec": round(cursor, 1),
                "end_sec": end_sec,
                "size_mb": p_size,
            }
        )
        if p_dur is not None:
            cursor += p_dur
    return segments


def download_images(image_urls: List[str], workdir: Path) -> List[Dict[str, Any]]:
    img_dir = workdir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    downloaded: List[Dict[str, Any]] = []
    for idx, img_url in enumerate(image_urls, start=1):
        try:
            req = urllib.request.Request(
                img_url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Referer": "https://www.xiaohongshu.com/",
                },
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                ctype = (resp.headers.get("Content-Type") or "").lower()
                ext = ".jpg"
                if "png" in ctype:
                    ext = ".png"
                elif "webp" in ctype:
                    ext = ".webp"
                data = resp.read(15 * 1024 * 1024)
            if len(data) < 2048:
                continue
            out_path = img_dir / f"slide_{idx:02d}{ext}"
            out_path.write_bytes(data)
            downloaded.append(
                {
                    "path": str(out_path.resolve()),
                    "page": idx,
                    "size_mb": round(len(data) / (1024 * 1024), 2),
                }
            )
        except Exception:
            continue
    return downloaded


def handle_local_files(
    file_paths: List[str],
    workdir: Path,
    ffmpeg_bin: Optional[str],
    max_mb: float,
    chunk_seconds: int,
) -> Dict[str, Any]:
    media_files: List[Dict[str, Any]] = []
    has_video = False
    has_image = False
    missing: List[str] = []

    for raw_p in file_paths:
        p = Path(raw_p).expanduser().resolve()
        if not p.exists():
            missing.append(raw_p)
            continue
        ext = p.suffix.lower()
        if ext in VIDEO_EXTS:
            has_video = True
            media_files.extend(
                prepare_video_for_read(p, workdir, ffmpeg_bin, max_mb, chunk_seconds)
            )
        elif ext in IMAGE_EXTS:
            has_image = True
            media_files.append(
                {
                    "path": str(p),
                    "page": len(media_files) + 1,
                    "size_mb": round(p.stat().st_size / (1024 * 1024), 2),
                }
            )
        else:
            media_files.append(
                {
                    "path": str(p),
                    "size_mb": round(p.stat().st_size / (1024 * 1024), 2),
                }
            )

    if missing and not media_files:
        return {
            "status": "error",
            "note_type": "unknown",
            "workdir": str(workdir),
            "error": f"找不到本地文件: {', '.join(missing)}",
            "media_files": [],
        }

    note_type = "video" if has_video else ("image_text" if has_image else "unknown")
    return {
        "status": "ok",
        "note_type": note_type,
        "workdir": str(workdir),
        "source_url": "本地素材",
        "resolved_url": "",
        "metadata": {
            "title": Path(file_paths[0]).stem,
            "author": "未知",
            "description": "",
            "upload_date": "",
            "duration_sec": media_files[-1].get("end_sec") if has_video and media_files else None,
            "tags": [],
        },
        "media_files": media_files,
        "missing_files": missing,
    }


def handle_url(
    raw_input: str,
    workdir: Path,
    cookies_path: Optional[Path],
    ytdlp_bin: Optional[str],
    ffmpeg_bin: Optional[str],
    max_mb: float,
    chunk_seconds: int,
) -> Dict[str, Any]:
    extracted = extract_xhs_url(raw_input)
    if not extracted:
        return {
            "status": "error",
            "note_type": "unknown",
            "workdir": str(workdir),
            "error": "未在输入中识别到小红书链接（xhslink.com 或 xiaohongshu.com）。",
            "media_files": [],
        }

    resolved_url, page_html, html_err = resolve_url_and_html(extracted)
    html_meta = parse_html_metadata(page_html)

    # Attempt yt-dlp first (handles Xiaohongshu video notes + metadata cleanly).
    ytdlp_error = ""
    if ytdlp_bin:
        dl_dir = workdir / "download"
        dl_dir.mkdir(parents=True, exist_ok=True)
        out_tmpl = str(dl_dir / "note.%(ext)s")
        cmd = [
            ytdlp_bin,
            "--no-playlist",
            "--no-warnings",
            "--write-info-json",
            "-f",
            "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b",
            "--merge-output-format",
            "mp4",
            "-o",
            out_tmpl,
        ]
        if ffmpeg_bin:
            cmd.extend(["--ffmpeg-location", str(Path(ffmpeg_bin).parent)])
        if cookies_path and cookies_path.exists():
            cmd.extend(["--cookies", str(cookies_path)])
        cmd.append(resolved_url or extracted)

        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        video_candidates = [
            p for p in sorted(dl_dir.glob("note.*")) if p.suffix.lower() in VIDEO_EXTS
        ]
        info_candidates = sorted(dl_dir.glob("*.info.json"))

        info: Dict[str, Any] = {}
        if info_candidates:
            try:
                info = json.loads(info_candidates[0].read_text(encoding="utf-8"))
            except Exception:
                info = {}

        if proc.returncode == 0 and video_candidates:
            video_file = video_candidates[0]
            media_files = prepare_video_for_read(
                video_file, workdir, ffmpeg_bin, max_mb, chunk_seconds
            )
            title = (info.get("title") or html_meta.get("title") or "").strip()
            description = (info.get("description") or html_meta.get("description") or "").strip()
            return {
                "status": "ok",
                "note_type": "video",
                "workdir": str(workdir),
                "source_url": extracted,
                "resolved_url": info.get("webpage_url") or resolved_url,
                "metadata": {
                    "title": title,
                    "author": (info.get("uploader") or info.get("channel") or "未知").strip(),
                    "description": description,
                    "upload_date": info.get("upload_date") or "",
                    "duration_sec": info.get("duration")
                    or (media_files[-1].get("end_sec") if media_files else None),
                    "tags": info.get("tags") or [],
                },
                "media_files": media_files,
            }

        ytdlp_error = (proc.stderr or proc.stdout or "").strip()
    else:
        ytdlp_error = "本机未找到 yt-dlp"

    # If yt-dlp hit a /login?redirectPath=... URL, unwrap it so browser fallback opens the real note URL directly.
    if "/login" in ytdlp_error and "redirectPath=" in ytdlp_error:
        m_err_url = re.search(r"https?://[^\s'\"]+/login\?[^\s'\"]+", ytdlp_error)
        if m_err_url:
            resolved_url = normalize_xhs_url(m_err_url.group(0))

    # If HTML directly exposed an og:video MP4 stream, download it directly.
    if html_meta.get("video_url") and not html_meta["looks_blocked"]:
        try:
            dl_dir = workdir / "download"
            dl_dir.mkdir(parents=True, exist_ok=True)
            out_mp4 = dl_dir / "og_video.mp4"
            req_v = urllib.request.Request(
                html_meta["video_url"],
                headers={"User-Agent": USER_AGENT, "Referer": "https://www.rednote.com/"},
            )
            with urllib.request.urlopen(req_v, timeout=60) as resp_v:
                with out_mp4.open("wb") as fh:
                    shutil.copyfileobj(resp_v, fh)
            if out_mp4.exists() and out_mp4.stat().st_size > 10000:
                media_files = prepare_video_for_read(
                    out_mp4, workdir, ffmpeg_bin, max_mb, chunk_seconds
                )
                return {
                    "status": "ok",
                    "note_type": "video",
                    "workdir": str(workdir),
                    "source_url": extracted,
                    "resolved_url": resolved_url,
                    "metadata": {
                        "title": html_meta.get("title", ""),
                        "author": "未知",
                        "description": html_meta.get("description", ""),
                        "upload_date": "",
                        "duration_sec": media_files[-1].get("end_sec") if media_files else None,
                        "tags": [],
                    },
                    "media_files": media_files,
                }
        except Exception:
            pass

    # If yt-dlp didn't produce a video, check whether this looks like a public image-text note.
    looks_imagetext = (
        not html_meta["has_video_meta"]
        and not html_meta["looks_blocked"]
        and bool(html_meta["images"])
        and ("No video formats found" in ytdlp_error or "image" in ytdlp_error.lower() or len(html_meta["images"]) >= 1)
    )
    if looks_imagetext:
        downloaded_imgs = download_images(html_meta["images"], workdir)
        # Note: og:image on Xiaohongshu often contains only the cover or partial carousel;
        # if only 1 image was found, advise browser verification so carousel pages aren't missed.
        if len(downloaded_imgs) >= 2:
            return {
                "status": "ok",
                "note_type": "image_text",
                "workdir": str(workdir),
                "source_url": extracted,
                "resolved_url": resolved_url,
                "metadata": {
                    "title": html_meta["title"],
                    "author": "未知",
                    "description": html_meta["description"],
                    "upload_date": "",
                    "duration_sec": None,
                    "tags": [],
                },
                "media_files": downloaded_imgs,
                "note": "通过公开页面提取到多张图集图片；如原帖含更多页或完整正文未展开，可再用内置浏览器补抓。",
            }

    # Distinguish image-text vs login/rate-limit fallback for browser subagent.
    is_likely_imagetext = (
        "No video formats found" in ytdlp_error
        or (not html_meta["has_video_meta"] and not html_meta["looks_blocked"] and bool(html_meta["title"]))
    )
    status = "need_browser_for_imagetext" if is_likely_imagetext else "need_browser_or_local"
    return {
        "status": status,
        "note_type": "image_text" if is_likely_imagetext else "unknown",
        "workdir": str(workdir),
        "source_url": extracted,
        "resolved_url": resolved_url,
        "metadata": {
            "title": html_meta.get("title", ""),
            "author": "未知",
            "description": html_meta.get("description", ""),
            "upload_date": "",
            "duration_sec": None,
            "tags": [],
        },
        "media_files": [],
        "ytdlp_error": ytdlp_error[:800],
        "html_error": html_err,
        "fallback_hint": (
            "该链接疑似纯图文笔记或需要页面渲染，请使用 browser subagent 打开 resolved_url 获取完整图文与正文。"
            if is_likely_imagetext
            else "无登录态抓取受限或需要登录态。请使用 browser subagent 打开 resolved_url（遇登录窗请用户扫码登录一次，勿绕过验证码），或请用户在手机保存视频/截图后传本地文件。"
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch and prepare Xiaohongshu content.")
    parser.add_argument("--input", help="Raw Xiaohongshu share text or URL.")
    parser.add_argument(
        "--file",
        action="append",
        dest="files",
        help="Local video or image file path (repeatable).",
    )
    parser.add_argument("--kb-root", default=str(DEFAULT_KB_ROOT), help="Knowledge base root.")
    parser.add_argument("--workdir", help="Optional explicit temp directory.")
    parser.add_argument(
        "--cookies",
        default=str(DEFAULT_COOKIES_FILE),
        help="Optional Netscape cookies.txt path.",
    )
    parser.add_argument("--max-mb", type=float, default=18.0, help="Target max MB per video clip.")
    parser.add_argument(
        "--chunk-seconds",
        type=int,
        default=360,
        help="Segment length in seconds for long videos (default: 360s = 6 min).",
    )
    args = parser.parse_args()

    if not args.input and not args.files:
        print(
            json.dumps(
                {"status": "error", "error": "必须提供 --input 或 --file 参数。"},
                ensure_ascii=False,
                indent=2,
            )
        )
        sys.exit(1)

    kb_root = Path(args.kb_root).expanduser().resolve()
    if args.workdir:
        workdir = Path(args.workdir).expanduser().resolve()
    else:
        run_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:20]
        workdir = kb_root / ".tmp" / run_id
    workdir.mkdir(parents=True, exist_ok=True)

    ytdlp_bin = find_bin("yt-dlp")
    ffmpeg_bin = find_bin("ffmpeg")
    cookies_path = Path(args.cookies).expanduser().resolve() if args.cookies else None

    if args.files:
        result = handle_local_files(
            args.files, workdir, ffmpeg_bin, args.max_mb, args.chunk_seconds
        )
    else:
        result = handle_url(
            args.input,
            workdir,
            cookies_path,
            ytdlp_bin,
            ffmpeg_bin,
            args.max_mb,
            args.chunk_seconds,
        )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
