#!/usr/bin/env python3
"""
Lightweight zero-dependency HTTP + SQLite server for Grand Luxury Christmas Tree.
- Stores share metadata in SQLite (<DATA_DIR>/trees.db)
- Stores uploaded compressed images on disk (<DATA_DIR>/uploads/<share_id>/)
- Serves creator page (/) and gift share page (/s/<share_id>)
"""

import base64
import json
import mimetypes
import os
import re
import secrets
import sqlite3
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent
HTML_ENTRY = BASE_DIR / "圣诞树new.html"
BGM_FILE = BASE_DIR / "bgm.mp3"
DATA_DIR = Path(os.environ.get("DATA_DIR", str(BASE_DIR / "data"))).resolve()
UPLOADS_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "trees.db"

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8080"))
MAX_BODY_BYTES = 40 * 1024 * 1024  # 40 MB
MAX_PHOTOS = 60

SHARE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,32}$")
DATA_URL_RE = re.compile(r"^data:image/(jpeg|jpg|png|webp|gif);base64,([A-Za-z0-9+/=\s]+)$", re.IGNORECASE)

DB_LOCK = threading.Lock()


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS trees (
                id TEXT PRIMARY KEY,
                recipient TEXT NOT NULL DEFAULT '',
                sender TEXT NOT NULL DEFAULT '',
                message TEXT NOT NULL DEFAULT '',
                photos_json TEXT NOT NULL DEFAULT '[]',
                created_at INTEGER NOT NULL
            )
            """
        )
        conn.commit()


def generate_share_id() -> str:
    return secrets.token_urlsafe(6)  # 8 URL-safe chars


def save_tree(recipient: str, sender: str, message: str, photos: list) -> dict:
    recipient = str(recipient or "").strip()[:30]
    sender = str(sender or "").strip()[:30]
    message = str(message or "").strip()[:300]

    if not isinstance(photos, list):
        raise ValueError("photos 必须是数组")
    if len(photos) > MAX_PHOTOS:
        raise ValueError(f"最多支持上传 {MAX_PHOTOS} 张照片")

    share_id = generate_share_id()
    share_upload_dir = UPLOADS_DIR / share_id
    saved_photos = []

    if photos:
        share_upload_dir.mkdir(parents=True, exist_ok=True)

    for idx, item in enumerate(photos):
        if not isinstance(item, dict):
            continue
        raw_src = str(item.get("src") or "").strip()
        title = str(item.get("title") or f"珍藏瞬间 {idx + 1}").strip()[:60]
        match = DATA_URL_RE.match(raw_src)
        if not match:
            continue
        ext = match.group(1).lower()
        if ext == "jpeg":
            ext = "jpg"
        try:
            img_bytes = base64.b64decode(match.group(2), validate=False)
        except Exception:
            continue
        if not img_bytes or len(img_bytes) > 8 * 1024 * 1024:
            continue

        filename = f"{idx}.{ext}"
        (share_upload_dir / filename).write_bytes(img_bytes)
        saved_photos.append({"title": title, "src": f"/uploads/{share_id}/{filename}"})

    created_at = int(time.time())
    with DB_LOCK, sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO trees (id, recipient, sender, message, photos_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (share_id, recipient, sender, message, json.dumps(saved_photos, ensure_ascii=False), created_at),
        )
        conn.commit()

    return {
        "id": share_id,
        "url": f"/s/{share_id}",
        "photoCount": len(saved_photos),
    }


def append_tree_photo(share_id: str, title: str, raw_src: str) -> dict:
    match = DATA_URL_RE.match(str(raw_src or "").strip())
    if not match:
        raise ValueError("无效的图片格式")
    ext = match.group(1).lower()
    if ext == "jpeg":
        ext = "jpg"
    try:
        img_bytes = base64.b64decode(match.group(2), validate=False)
    except Exception:
        raise ValueError("图片解码失败")
    if not img_bytes or len(img_bytes) > 8 * 1024 * 1024:
        raise ValueError("单张图片体积超出限制")

    clean_title = str(title or "珍藏瞬间").strip()[:60]
    with DB_LOCK, sqlite3.connect(DB_PATH) as conn:
        row = conn.execute("SELECT photos_json FROM trees WHERE id = ?", (share_id,)).fetchone()
        if not row:
            raise KeyError("未找到这棵圣诞树")
        try:
            photos = json.loads(row[0])
        except Exception:
            photos = []
        if len(photos) >= MAX_PHOTOS:
            raise ValueError(f"最多支持上传 {MAX_PHOTOS} 张照片")

        idx = len(photos)
        share_upload_dir = UPLOADS_DIR / share_id
        share_upload_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{idx}.{ext}"
        (share_upload_dir / filename).write_bytes(img_bytes)

        photos.append({"title": clean_title, "src": f"/uploads/{share_id}/{filename}"})
        conn.execute(
            "UPDATE trees SET photos_json = ? WHERE id = ?",
            (json.dumps(photos, ensure_ascii=False), share_id),
        )
        conn.commit()
    return {"ok": True, "photoCount": len(photos)}


def get_tree(share_id: str):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT id, recipient, sender, message, photos_json, created_at FROM trees WHERE id = ?",
            (share_id,),
        ).fetchone()
    if not row:
        return None
    try:
        photos = json.loads(row["photos_json"])
    except Exception:
        photos = []
    return {
        "id": row["id"],
        "to": row["recipient"],
        "from": row["sender"],
        "msg": row["message"],
        "photos": photos,
        "createdAt": row["created_at"],
    }


class TreeRequestHandler(BaseHTTPRequestHandler):
    server_version = "ChristmasTreeServer/1.0"

    def log_message(self, format: str, *args) -> None:
        print(f"[{time.strftime('%H:%M:%S')}] {self.address_string()} - {format % args}", flush=True)

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, file_path: Path, content_type: str, cache_control: str) -> None:
        if not file_path.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "File not found"})
            return
        data = file_path.read_bytes()
        total_len = len(data)
        range_header = self.headers.get("Range")

        if range_header and range_header.startswith("bytes="):
            try:
                spec = range_header[6:].split(",")[0].strip()
                start_s, end_s = spec.split("-", 1)
                start = int(start_s) if start_s else 0
                end = int(end_s) if end_s else total_len - 1
                start = max(0, min(start, total_len - 1))
                end = max(start, min(end, total_len - 1))
                chunk = data[start : end + 1]
                self.send_response(HTTPStatus.PARTIAL_CONTENT)
                self.send_header("Content-Type", content_type)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{total_len}")
                self.send_header("Content-Length", str(len(chunk)))
                self.send_header("Cache-Control", cache_control)
                self.end_headers()
                self.wfile.write(chunk)
                return
            except Exception:
                pass

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(total_len))
        self.send_header("Cache-Control", cache_control)
        self.end_headers()
        self.wfile.write(data)

    def _normalize_path(self, raw_path: str) -> str:
        path = unquote(urlparse(raw_path).path)
        if path == "/christmastree":
            return "/"
        if path.startswith("/christmastree/"):
            return path[len("/christmastree"):]
        return path

    def do_GET(self) -> None:
        path = self._normalize_path(self.path)

        if path == "/api/health":
            self._send_json(HTTPStatus.OK, {"ok": True})
            return

        if path == "/bgm.mp3":
            self._send_file(BGM_FILE, "audio/mpeg", "public, max-age=604800")
            return

        if path.startswith("/api/trees/"):
            share_id = path[len("/api/trees/"):].strip("/")
            if not SHARE_ID_RE.match(share_id):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "无效的分享链接 ID"})
                return
            tree = get_tree(share_id)
            if not tree:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "未找到这棵圣诞树"})
                return
            self._send_json(HTTPStatus.OK, tree)
            return

        if path.startswith("/uploads/"):
            rel = path[len("/uploads/"):].lstrip("/")
            parts = Path(rel).parts
            if len(parts) != 2 or not SHARE_ID_RE.match(parts[0]):
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
                return
            target = (UPLOADS_DIR / parts[0] / parts[1]).resolve()
            if UPLOADS_DIR not in target.parents or not target.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Image not found"})
                return
            ctype, _ = mimetypes.guess_type(str(target))
            self._send_file(target, ctype or "application/octet-stream", "public, max-age=31536000, immutable")
            return

        # Serve main HTML for creator (/), entry (/index.html, /圣诞树new.html), and share pages (/s/<id>)
        if path in ("/", "/index.html", "/圣诞树new.html") or (
            path.startswith("/s/") and SHARE_ID_RE.match(path[len("/s/"):].strip("/"))
        ):
            self._send_file(HTML_ENTRY, "text/html; charset=utf-8", "no-cache")
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def _read_request_body(self) -> bytes:
        transfer_encoding = (self.headers.get("Transfer-Encoding") or "").lower()
        if "chunked" in transfer_encoding:
            chunks = []
            total = 0
            while True:
                line = self.rfile.readline(64)
                if not line:
                    break
                size_str = line.split(b";", 1)[0].strip()
                if not size_str:
                    continue
                chunk_size = int(size_str, 16)
                if chunk_size == 0:
                    self.rfile.readline(64)
                    break
                total += chunk_size
                if total > MAX_BODY_BYTES:
                    raise OverflowError("请求体积超出限制（最大 40MB）")
                chunks.append(self.rfile.read(chunk_size))
                self.rfile.readline(2)  # trailing CRLF
            return b"".join(chunks)

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("无效的 Content-Length")

        if content_length <= 0 or content_length > MAX_BODY_BYTES:
            raise OverflowError("请求体积超出限制（最大 40MB）")

        remaining = content_length
        parts = []
        while remaining > 0:
            chunk = self.rfile.read(min(remaining, 65536))
            if not chunk:
                break
            parts.append(chunk)
            remaining -= len(chunk)
        return b"".join(parts)

    def do_POST(self) -> None:
        path = self._normalize_path(self.path)

        is_create = (path == "/api/trees")
        photo_match = re.match(r"^/api/trees/([A-Za-z0-9_-]{4,32})/photos$", path)

        if not is_create and not photo_match:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return

        try:
            raw_body = self._read_request_body()
        except OverflowError as exc:
            self._send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": str(exc)})
            return
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "无效的 JSON 数据"})
            return

        if photo_match:
            share_id = photo_match.group(1)
            try:
                result = append_tree_photo(
                    share_id=share_id,
                    title=payload.get("title", ""),
                    raw_src=payload.get("src", ""),
                )
            except KeyError as exc:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
                return
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"照片保存失败: {exc}"})
                return
            self._send_json(HTTPStatus.OK, result)
            return

        try:
            result = save_tree(
                recipient=payload.get("to", ""),
                sender=payload.get("from", ""),
                message=payload.get("msg", ""),
                photos=payload.get("photos", []),
            )
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"保存失败: {exc}"})
            return

        self._send_json(HTTPStatus.CREATED, result)


def main() -> None:
    init_db()
    server = ThreadingHTTPServer((HOST, PORT), TreeRequestHandler)
    print(f"🎄 Grand Luxury Tree server running at http://{HOST}:{PORT}/ (SQLite: {DB_PATH})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
