#!/usr/bin/env python3
"""Direct, checkpointed Zotero v3 import with stored PDF attachments.

Local mode requires write-capable Zotero and its user-granted local API key.
Web mode requires ZOTERO_API_KEY and an explicit user/group library ID.
Never writes zotero.sqlite or assumes cloud localhost reaches a user's desktop.
"""
import argparse
import hashlib
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from lit_common import (UA, doi, get_manifest, identity, load_json, local_pdf, now,
                        project_lock, safe_error, save_json)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def key():
    return "".join(secrets.choice("23456789ABCDEFGHIJKLMNPQRSTUVWXYZ") for _ in range(8))


class Zotero:
    def __init__(self, mode, library_type, library_id):
        self.mode = mode
        self.base = "http://127.0.0.1:23119/api" if mode == "local" else "https://api.zotero.org"
        self.prefix = "/" + library_type + "/" + library_id
        self.token = os.environ.get("ZOTERO_LOCAL_API_KEY" if mode == "local" else "ZOTERO_API_KEY", "")
        self.server_id = None
        self.pause_until = 0
        self.opener = urllib.request.build_opener(NoRedirect(), urllib.request.ProxyHandler({}) if mode == "local" else urllib.request.ProxyHandler())
        if mode == "local":
            _, headers = self.request("GET", "/")
            self.server_id = headers.get("Zotero-Server-ID")
            if not self.server_id:
                raise RuntimeError("本机 Zotero 未提供写 API。使用 export 生成带附件 RIS，或选择 Web API 模式。")
        elif not self.token:
            raise RuntimeError("Web API 模式需要环境变量 ZOTERO_API_KEY（文库及文件写权限）")
        self.scope = self.base + self.prefix + ":" + str(self.server_id or "web")

    def authorize(self):
        data, _ = self.request("POST", "/local/authorize", payload={"appName": "NWPU Literature Workflow"}, auth=False)
        self.token = data["key"]

    def request(self, method, path, payload=None, form=None, headers=None, auth=True):
        h = {"User-Agent": UA, "Zotero-API-Version": "3"}
        if self.server_id:
            h["Zotero-Server-ID"] = self.server_id
        if method != "GET" and self.mode == "local" and auth and not self.token:
            self.authorize()
        if self.token and auth:
            h["Zotero-API-Key"] = self.token
        body = None
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            h["Content-Type"] = "application/json"
        if form is not None:
            body = urllib.parse.urlencode(form).encode("utf-8")
            h["Content-Type"] = "application/x-www-form-urlencoded"
        h.update(headers or {})
        for attempt in range(2):
            if self.pause_until > time.time():
                time.sleep(self.pause_until - time.time())
            req = urllib.request.Request(self.base + path, body, h, method=method)
            try:
                with self.opener.open(req, timeout=90) as res:
                    raw = res.read()
                    backoff = int(res.headers.get("Backoff", "0"))
                    self.pause_until = time.time() + backoff
                    if backoff > 60:
                        raise RuntimeError("Zotero 要求较长退避；请保存进度后稍后续跑")
                    try:
                        data = json.loads(raw) if raw else None
                    except ValueError:
                        data = raw
                    return data, res.headers
            except urllib.error.HTTPError as exc:
                if exc.code == 401 and self.mode == "local" and auth and method != "GET" and attempt == 0:
                    self.token = ""
                    self.authorize()
                    h["Zotero-API-Key"] = self.token
                    continue
                raise

    def get(self, path):
        try:
            value, _ = self.request("GET", self.prefix + path)
            return value
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise

    def list(self, path, params=None):
        rows, start = [], 0
        while True:
            q = dict(params or {}, start=start, limit=100, format="json")
            data = self.get(path + "?" + urllib.parse.urlencode(q))
            if not isinstance(data, list):
                raise RuntimeError("unexpected-list-response")
            rows += data
            if len(data) < 100:
                return rows
            start += len(data)

    def library_version(self):
        """Local API (Zotero 7+) requires If-Unmodified-Since-Version on POST; read current version."""
        _, headers = self.request("GET", self.prefix + "/items?limit=1")
        return headers.get("Last-Modified-Version", "0")

    def create(self, resource, obj):
        result = None
        for attempt in range(3):
            headers = {"Zotero-Write-Token": secrets.token_hex(16)}
            if self.mode == "local":
                headers["If-Unmodified-Since-Version"] = self.library_version()
            try:
                result, _ = self.request("POST", self.prefix + "/" + resource, payload=[obj], headers=headers)
                break
            except urllib.error.HTTPError as exc:
                if exc.code == 412 and attempt < 2:
                    continue
                raise
        if not isinstance(result, dict) or result.get("failed"):
            codes = [str(x.get("code", "unknown")) for x in (result or {}).get("failed", {}).values()]
            raise RuntimeError("Zotero item write failed: " + ",".join(codes))
        successful = result.get("successful", {}).get("0")
        k = successful.get("key") if successful else result.get("success", {}).get("0") or result.get("unchanged", {}).get("0")
        if not k:
            raise RuntimeError("Zotero 未返回逐项成功结果")
        return k

    def add_to_collection(self, item, collection):
        d = item["data"]
        collections = d.get("collections", [])
        if collection not in collections:
            self.request("PATCH", self.prefix + "/items/" + item["key"],
                         payload={"collections": collections + [collection]},
                         headers={"If-Unmodified-Since-Version": str(item["version"])})

    def upload(self, attachment, path):
        blob = path.read_bytes()
        md5 = hashlib.md5(blob).hexdigest()
        current = self.get("/items/" + attachment)
        old = current["data"].get("md5")
        if old == md5:
            return md5
        if old:
            raise RuntimeError("attachment-content-conflict; do not overwrite")
        endpoint = self.prefix + "/items/" + attachment + "/file"
        cond = {"If-None-Match": "*"}
        data, _ = self.request("POST", endpoint, form={"md5": md5, "filename": path.name,
                                "filesize": len(blob), "mtime": int(path.stat().st_mtime * 1000)}, headers=cond)
        if not data.get("exists"):
            url = urllib.parse.urljoin(self.base + "/", data["url"])
            parsed = urllib.parse.urlsplit(url)
            if self.mode == "local":
                if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost", "::1") or parsed.port != 23119:
                    raise RuntimeError("unexpected-local-upload-host")
            elif parsed.scheme != "https" or parsed.username or parsed.password:
                raise RuntimeError("unexpected-web-upload-url")
            # No Zotero key, cookies or server header goes to the upload host.
            body = data.get("prefix", "").encode() + blob + data.get("suffix", "").encode()
            request = urllib.request.Request(url, body, {"Content-Type": data["contentType"], "User-Agent": UA}, method="POST")
            with self.opener.open(request, timeout=120) as res:
                if res.status != 201:
                    raise RuntimeError("upload-did-not-return-201")
                res.read()
            self.request("POST", endpoint, form={"upload": data["uploadKey"]}, headers=cond)
        final = self.get("/items/" + attachment)
        if final["data"].get("md5") != md5:
            raise RuntimeError("attachment-hash-verification-failed")
        return md5


def creator(author):
    if isinstance(author, dict):
        d = {k: author[k] for k in ("firstName", "lastName", "name") if author.get(k)}
        if d.get("name"):
            d = {"name": d["name"]}
        return dict(d, creatorType="author")
    if "," in author:
        last, first = author.split(",", 1)
        return {"creatorType": "author", "lastName": last.strip(), "firstName": first.strip()}
    return {"creatorType": "author", "name": author}


def same_record(data, r):
    if r.get("doi"):
        extra = re.search(r"^DOI:\s*(.+)$", data.get("extra", ""), re.M | re.I)
        return doi(data.get("DOI")) == r["doi"] or bool(extra and doi(extra.group(1)) == r["doi"])
    return identity({"title": data.get("title", ""), "year": data.get("date", "")[:4], "authors": data.get("creators", [])}) == identity(r)


def run(args):
    project, manifest = get_manifest(args.project)
    if args.dry_run:
        print(json.dumps({"mode": args.mode, "records": len(manifest["records"]),
                          "pdfs": sum(bool(r.get("pdf_path")) for r in manifest["records"]),
                          "collection": args.collection, "writes": False}, ensure_ascii=False))
        return 0
    library_id = args.library_id or ("0" if args.mode == "local" else os.environ.get("ZOTERO_USER_ID", ""))
    if not library_id.isdigit():
        raise ValueError("提供数字文库 ID：--library-id；Web 个人库也可用 ZOTERO_USER_ID")
    statefile = project / "zotero-state.json"
    with project_lock(project):
        api = Zotero(args.mode, args.library_type, library_id)
        state = load_json(statefile, {"scope": api.scope, "collection": {"key": key(), "name": args.collection}, "records": {}})
        if state["scope"] != api.scope:
            raise RuntimeError("文库或本地实例改变；保留原状态，用另一项目副本处理，禁止混用条目键")
        col = state["collection"]
        if col["name"] != args.collection:
            raise RuntimeError("续跑时 --collection 必须与首次一致")
        save_json(statefile, state)
        existing = api.get("/collections/" + col["key"])
        if not existing:
            api.create("collections", {"key": col["key"], "name": col["name"], "parentCollection": False})
        elif existing["data"]["name"] != col["name"]:
            raise RuntimeError("collection-key-conflict")
        failures = 0
        # Build a DOI index once: avoids one full-text quicksearch per record on large imports.
        known_dois = set()
        try:
            for it in api.list("/items/top"):
                v = doi(it.get("data", {}).get("DOI"))
                if v:
                    known_dois.add(v)
        except Exception:
            known_dois = None
        importable = len(manifest["records"])
        for idx, r in enumerate(manifest["records"], 1):
            st = state["records"].setdefault(r["id"], {})
            try:
                rdoi = doi(r.get("doi"))
                item = api.get("/items/" + st["parent_key"]) if st.get("parent_key") else None
                if not item and not st.get("parent_key"):
                    if known_dois is not None and rdoi and rdoi not in known_dois:
                        candidates = []
                        matches = []
                    else:
                        candidates = api.list("/items", {"q": r.get("doi") or r["title"], "qmode": "everything", "itemType": "-attachment"})
                        matches = [x for x in candidates if same_record(x["data"], r)]
                        if not matches and r.get("doi"):
                            # Web quicksearch does not guarantee DOI-field indexing.
                            candidates = api.list("/items", {"q": r["title"], "qmode": "titleCreatorYear", "itemType": "-attachment"})
                            matches = [x for x in candidates if same_record(x["data"], r)]
                    if len(matches) > 1:
                        raise RuntimeError("ambiguous-existing-duplicates")
                    if matches:
                        item = matches[0]
                if item:
                    if not same_record(item["data"], r) and "nwpu:" + r["id"] not in [t["tag"] for t in item["data"].get("tags", [])]:
                        raise RuntimeError("parent-record-mismatch")
                    st["parent_key"] = item["key"]
                    save_json(statefile, state)
                    api.add_to_collection(item, col["key"])
                else:
                    st.setdefault("parent_key", key())
                    save_json(statefile, state)
                    typ = r.get("item_type", "journalArticle")
                    # Local API does not expose /items/new; build a minimal valid payload per type.
                    payload = {
                        "itemType": typ,
                        "title": r["title"],
                        "creators": [creator(a) for a in r.get("authors", [])],
                        "date": r.get("date") or r.get("year", ""),
                        "abstractNote": r.get("abstract", ""),
                        "url": r.get("url", ""),
                        "tags": [{"tag": "nwpu:" + r["id"]}, {"tag": "s:" + r.get("screening", "inbox")},
                                 {"tag": "a:" + r.get("access", "abstract-only")}],
                        "collections": [col["key"]],
                        "key": st["parent_key"],
                    }
                    if r.get("doi"):
                        payload["DOI"] = r["doi"]
                    container = {"journalArticle": "publicationTitle", "conferencePaper": "proceedingsTitle",
                                 "bookSection": "bookTitle"}.get(typ)
                    if container and r.get("journal"):
                        payload[container] = r["journal"]
                    for f in ("volume", "issue", "pages"):
                        if r.get(f):
                            payload[f] = r[f]
                    api.create("items", payload)
                    if known_dois is not None and rdoi:
                        known_dois.add(rdoi)
                st["metadata_status"] = "created-or-reused"
                save_json(statefile, state)
                path = local_pdf(project, r)
                if path:
                    md5 = hashlib.md5(path.read_bytes()).hexdigest()
                    children = api.list("/items/" + st["parent_key"] + "/children")
                    matches = [x for x in children if x["data"].get("itemType") == "attachment" and x["data"].get("md5") == md5]
                    if matches:
                        st.update(attachment_key=matches[0]["key"], attachment_status="verified", md5=md5)
                    else:
                        st.setdefault("attachment_key", key())
                        save_json(statefile, state)
                        child = api.get("/items/" + st["attachment_key"])
                        if child and child["data"].get("parentItem") != st["parent_key"]:
                            raise RuntimeError("attachment-parent-conflict")
                        if not child:
                            template, _ = api.request("GET", api.prefix + "/items/new?itemType=attachment&linkMode=imported_file")
                            template.update(key=st["attachment_key"], parentItem=st["parent_key"], title="Full text PDF",
                                            filename=path.name, contentType="application/pdf")
                            api.create("items", template)
                        st["md5"] = api.upload(st["attachment_key"], path)
                        st["attachment_status"] = "verified"
                else:
                    st["attachment_status"] = "no-local-pdf"
                st.update(status="complete", checked_at=now())
                st.pop("error", None)
            except Exception as e:
                failures += 1
                detail = str(e) if isinstance(e, RuntimeError) else safe_error(e)
                st.update(status="incomplete", error=detail, checked_at=now())
                print(r["id"], "incomplete", detail, file=sys.stderr)
                save_json(statefile, state)
                if getattr(e, "code", None) in (401, 403, 409, 412, 413, 429) or isinstance(e, (TimeoutError, urllib.error.URLError)):
                    print("接口拒绝、冲突、额度或网络中断，已保存进度；解决后以同一命令续跑。", file=sys.stderr)
                    break
            save_json(statefile, state)
        report = {"collection_key": col["key"], "records": len(manifest["records"]),
                  "complete": sum(x.get("status") == "complete" for x in state["records"].values()),
                  "verified_pdfs": sum(x.get("attachment_status") == "verified" for x in state["records"].values()),
                  "failures_this_run": failures}
        save_json(project / "zotero-report.json", report)
        print(json.dumps(report, ensure_ascii=False))
        return 2 if report["complete"] != report["records"] else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", required=True)
    ap.add_argument("--mode", choices=["local", "web"], default="local")
    ap.add_argument("--library-type", choices=["users", "groups"], default="users")
    ap.add_argument("--library-id")
    ap.add_argument("--collection", required=True)
    ap.add_argument("--dry-run", action="store_true")
    try:
        return run(ap.parse_args())
    except Exception as e:
        print("ERROR:", str(e) if isinstance(e, (ValueError, RuntimeError)) else safe_error(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
