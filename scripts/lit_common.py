#!/usr/bin/env python3
"""Shared project IO; Python 3.10+, no third-party dependency."""
import contextlib
import hashlib
import json
import os
import re
import socket
import ipaddress
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "NWPU-Literature-Workflow/2.0"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def load_json(path, default=None):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else default


@contextlib.contextmanager
def project_lock(project):
    p = Path(project) / ".pipeline.lock"
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise RuntimeError("项目正在处理或上次异常退出留下锁；确认没有进程运行后才删除 .pipeline.lock")
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        yield
    finally:
        p.unlink(missing_ok=True)


def doi(value):
    s = str(value or "").strip()
    s = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi\s*:\s*)", "", s, flags=re.I)
    return urllib.parse.unquote(s).strip().lower()


def title_key(s):
    return re.sub(r"[\W_]+", "", str(s).casefold())


def identity(r):
    if doi(r.get("doi")):
        return "doi:" + doi(r["doi"])
    if r.get("pmid"):
        return "pmid:" + str(r["pmid"])
    # Conservative fallback: require year and first author. No fuzzy merging.
    authors = r.get("authors") or []
    author = authors[0] if authors else ""
    if isinstance(author, dict):
        first = author.get("name") or author.get("lastName", "")
    else:
        first = str(author).split(",", 1)[0]
    if r.get("year") and first:
        return "tya:" + "|".join([title_key(r.get("title", "")), str(r["year"]), title_key(first)])
    return "source:" + str(r.get("source", "")) + ":" + str(r.get("source_id", "")) + ":" + title_key(r.get("title", ""))


def record_id(r):
    return "R" + hashlib.sha256(identity(r).encode()).hexdigest()[:16]


def pdf_info(path):
    p = Path(path)
    if not p.is_file() or p.stat().st_size < 16:
        raise ValueError("missing-or-empty-pdf")
    with p.open("rb") as f:
        if not f.read(1024).lstrip().startswith(b"%PDF-"):
            raise ValueError("not-a-pdf")
        f.seek(max(0, p.stat().st_size - 4096))
        if b"%%EOF" not in f.read():
            raise ValueError("possibly-truncated-pdf")
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return {"sha256": h.hexdigest(), "bytes": p.stat().st_size}


def public_url(url):
    """Do not allow direct-download manifests to address local/network services."""
    u = urllib.parse.urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password:
        raise ValueError("invalid-public-url")
    if u.port not in (None, 80, 443):
        raise ValueError("unsupported-public-port")
    for item in socket.getaddrinfo(u.hostname, u.port or (443 if u.scheme == "https" else 80), type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(item[4][0]).is_global:
            raise ValueError("non-public-address-use-browser")
    return url


class PublicRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        public_url(newurl)
        if urllib.parse.urlsplit(req.full_url).scheme == "https" and urllib.parse.urlsplit(newurl).scheme != "https":
            raise ValueError("https-downgrade")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def public_open(url, timeout=30):
    public_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return urllib.request.build_opener(PublicRedirect()).open(req, timeout=timeout)


def safe_error(exc):
    # Do not log signed URLs, query strings, proxy credentials or API keys.
    code = getattr(exc, "code", None)
    return "http-" + str(code) if code else type(exc).__name__


def get_manifest(project):
    p = Path(project).resolve()
    value = load_json(p / "manifest.json")
    if not isinstance(value, dict) or value.get("schema_version") != 2:
        raise ValueError("先运行 prepare 建立 manifest.json")
    return p, value


def save_manifest(project, manifest):
    manifest["updated_at"] = now()
    save_json(Path(project) / "manifest.json", manifest)


def local_pdf(project, record):
    if not record.get("pdf_path"):
        return None
    p = (Path(project) / record["pdf_path"]).resolve()
    if not p.is_relative_to(Path(project).resolve()):
        raise ValueError("pdf-path-outside-project")
    pdf_info(p)
    return p
