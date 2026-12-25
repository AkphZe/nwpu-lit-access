#!/usr/bin/env python3
"""RIS/JSON -> resumable PDF queue -> corpus and Zotero import bundle."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import uuid
from collections import Counter
from pathlib import Path
from lit_common import (doi, get_manifest, identity, load_json, local_pdf, now,
                        pdf_info, project_lock, public_open, record_id,
                        safe_error, save_json, save_manifest, title_key)


def ris_records(path):
    blocks, row, tag = [], {}, None
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"^([A-Z0-9]{2})\s+-\s?(.*)$", line)
        if m:
            tag, value = m.groups()
            if tag == "TY":
                if row:
                    raise ValueError("RIS record missing ER")
                row = {"TY": [value]}
            elif tag == "ER":
                if row:
                    blocks.append(row)
                row, tag = {}, None
            else:
                row.setdefault(tag, []).append(value)
        elif line.strip() and tag and row:
            row[tag][-1] += " " + line.strip()
    if row:
        raise ValueError("RIS final record missing ER")
    for n, r in enumerate(blocks):
        def first(*keys):
            return next((r[k][0] for k in keys if r.get(k)), "")
        typ = {"JOUR": "journalArticle", "CONF": "conferencePaper", "CPAPER": "conferencePaper",
               "THES": "thesis", "BOOK": "book", "CHAP": "bookSection", "RPRT": "report"}.get(first("TY"), "journalArticle")
        yield {"title": first("TI", "T1"), "doi": first("DO"), "authors": r.get("AU", r.get("A1", [])),
               "year": first("PY", "Y1", "DA")[:4], "date": first("PY", "Y1", "DA"), "item_type": typ,
               "journal": first("JF", "JO", "T2"), "volume": first("VL"), "issue": first("IS"),
               "pages": first("SP") + (("-" + first("EP")) if first("EP") else ""),
               "abstract": first("AB", "N2"), "url": first("UR"), "tags": r.get("KW", []),
               "source": Path(path).name, "source_id": first("ID", "AN") or str(n + 1),
               "pdf_candidates": [{"url": x, "route": "unknown", "allowed": False} for x in r.get("L1", []) if x.startswith(("https://", "http://"))]}


def prepare(args):
    project = Path(args.project).resolve()
    project.mkdir(parents=True, exist_ok=True)
    with project_lock(project):
        manifest = load_json(project / "manifest.json", {"schema_version": 2, "project_id": uuid.uuid4().hex,
                             "created_at": now(), "records": [], "imports": []})
        if manifest.get("schema_version") != 2:
            raise ValueError("incompatible manifest")
        by_identity = {identity(r): r for r in manifest["records"]}
        raw = duplicates = 0
        for file in args.inputs:
            path = Path(file)
            source_hash = hashlib.sha256(path.read_bytes()).hexdigest()
            if any(x["sha256"] == source_hash for x in manifest["imports"]):
                continue
            if path.suffix.lower() == ".ris":
                incoming = list(ris_records(path))
            elif path.suffix.lower() == ".json":
                data = load_json(path)
                incoming = data if isinstance(data, list) else data["records"]
            else:
                raise ValueError("仅支持 UTF-8 RIS 或 JSON；BibTeX 请先经 Zotero 转为 RIS")
            batch_duplicates = 0
            for n, src in enumerate(incoming):
                r = dict(src)
                if not isinstance(r.get("title"), str) or not r["title"].strip():
                    raise ValueError(f"{path.name} record {n+1}: missing title")
                r["doi"] = doi(r.get("doi"))
                r.setdefault("source", path.name)
                r.setdefault("source_id", str(n + 1))
                r.setdefault("authors", [])
                r.setdefault("year", "")
                r.setdefault("pdf_candidates", [])
                key = identity(r)
                provenance = {"file": path.name, "sha256": source_hash, "source_id": r["source_id"]}
                raw += 1
                if key in by_identity:
                    old = by_identity[key]
                    old.setdefault("provenance", []).append(provenance)
                    for c in r["pdf_candidates"]:
                        if c not in old["pdf_candidates"]:
                            old["pdf_candidates"].append(c)
                    for field in ("abstract", "url", "journal", "volume", "issue", "pages"):
                        if not old.get(field) and r.get(field):
                            old[field] = r[field]
                    duplicates += 1
                    batch_duplicates += 1
                    continue
                r.update(id=record_id(r), status="pending", screening="inbox", provenance=[provenance])
                # Never trust imported download state or local paths.
                for f in ("pdf_path", "sha256", "bytes", "download_error"):
                    r.pop(f, None)
                r.setdefault("access", "abstract-only")
                r["metadata_verification"] = "unverified"
                r["pdf_identity"] = "unverified"
                by_identity[key] = r
                manifest["records"].append(r)
            manifest["imports"].append({"file": path.name, "sha256": source_hash, "raw_records": len(incoming),
                                        "duplicates": batch_duplicates, "imported_at": now()})
        save_manifest(project, manifest)
        for name, fields in {
            "search_log.csv": ["search_id", "date", "database", "query", "filters", "hits", "exported_count", "access_route", "export_file", "limitations"],
            "screening.csv": ["record_id", "title_abstract_decision", "fulltext_decision", "reason", "reviewer", "date"],
            "evidence_matrix.csv": ["record_id", "design", "sample", "device", "outcome", "result", "unit", "limitations", "page", "evidence_level"],
            "claim_citation_map.csv": ["claim_id", "claim", "record_id", "source_locator", "verdict", "reason"]
        }.items():
            p = project / name
            if not p.exists():
                with p.open("w", encoding="utf-8-sig", newline="") as f:
                    csv.writer(f).writerow(fields)
        print(json.dumps({"new_raw_records": raw, "new_duplicates": duplicates, "unique_records": len(manifest["records"])}, ensure_ascii=False))


def oa_selection(manifest, records, reason):
    """Require an explicit, auditable selection before using supplemental OA."""
    if not records:
        return set()
    if not reason or not reason.strip():
        raise ValueError("开放补取必须记录学校全文核验结果或用户明确指定的 OA 范围：--oa-reason")
    selected = set(records)
    known = {r["id"] for r in manifest["records"]}
    if selected - known:
        raise ValueError("开放补取包含未知 record_id，请使用 manifest 中的真实 ID")
    return selected


def resolve(args):
    project, m = get_manifest(args.project)
    selected = oa_selection(m, args.records, args.oa_reason)
    email = os.environ.get("UNPAYWALL_EMAIL", "")
    if not email or "@" not in email:
        raise ValueError("设置 UNPAYWALL_EMAIL 后才能用 Unpaywall；或由浏览器填写 pdf_candidates")
    with project_lock(project):
        for r in m["records"]:
            if r["id"] not in selected or not r.get("doi") or r.get("oa_checked") or r.get("pdf_path"):
                continue
            r["oa_reason"] = args.oa_reason.strip()
            url = "https://api.unpaywall.org/v2/" + urllib.parse.quote(r["doi"], safe="") + "?" + urllib.parse.urlencode({"email": email})
            try:
                with public_open(url) as res:
                    data = json.load(res)
                candidates = data.get("oa_locations") or []
                for c in candidates:
                    if c.get("url_for_pdf"):
                        route = "preprint" if c.get("version") == "submittedVersion" else "open"
                        item = {"url": c["url_for_pdf"], "route": route, "allowed": True,
                                "method": "direct", "source": "Unpaywall", "version": c.get("version"), "license": c.get("license")}
                        if item not in r["pdf_candidates"]:
                            r["pdf_candidates"].append(item)
                r["oa_checked"] = now()
            except Exception as e:
                r["oa_error"] = safe_error(e)
                if getattr(e, "code", None) in (401, 403, 429):
                    save_manifest(project, m)
                    print("OA 服务拒绝或限流；已保存进度，请稍后续跑。")
                    return 2
            save_manifest(project, m)
            time.sleep(max(1, args.delay))
    return 0


def download(args):
    project, m = get_manifest(args.project)
    oa_records = oa_selection(m, args.oa_records, args.oa_reason)
    pdfdir = project / "pdfs"
    pdfdir.mkdir(exist_ok=True)
    blocked_hosts = set()
    with project_lock(project):
        for r in m["records"]:
            if r.get("status") == "downloaded":
                try:
                    info = pdf_info(local_pdf(project, r))
                    if info["sha256"] == r.get("sha256"):
                        continue
                except (ValueError, OSError, TypeError):
                    pass
                r["status"] = "invalid-local-pdf"
            r["status"] = "needs-browser"
            if r["id"] in oa_records:
                r["oa_reason"] = args.oa_reason.strip()
            candidates = sorted(r.get("pdf_candidates", []), key=lambda c: c.get("route") != "institutional")
            for c in candidates:
                if not c.get("allowed") or c.get("method", "direct") != "direct" or c.get("route") not in ("open", "preprint", "institutional"):
                    continue
                if c.get("route") in ("open", "preprint") and r["id"] not in oa_records:
                    continue
                url = c.get("url", "")
                host = urllib.parse.urlsplit(url).hostname
                if host in blocked_hosts:
                    r["status"] = "host-paused"
                    continue
                part = pdfdir / (r["id"] + ".part")
                try:
                    with public_open(url, timeout=args.timeout) as res, part.open("wb") as f:
                        size = 0
                        while True:
                            chunk = res.read(1024 * 256)
                            if not chunk:
                                break
                            size += len(chunk)
                            if size > args.max_mb * 1024 * 1024:
                                raise ValueError("pdf-size-limit")
                            f.write(chunk)
                        expected = res.headers.get("Content-Length")
                        if expected and size != int(expected):
                            raise ValueError("truncated-transfer")
                    info = pdf_info(part)
                    dest = pdfdir / (r["id"] + ".pdf")
                    os.replace(part, dest)
                    r.update(info, status="downloaded", pdf_path=dest.relative_to(project).as_posix(),
                             access=c["route"], downloaded_at=now(), pdf_identity="unverified")
                    r.pop("download_error", None)
                    break
                except Exception as e:
                    r["download_error"] = safe_error(e)
                    r["status"] = "needs-browser" if getattr(e, "code", None) in (401, 403) else "download-failed"
                    if getattr(e, "code", None) in (401, 403, 429):
                        blocked_hosts.add(host)
                        r["status"] = "rate-limited" if getattr(e, "code", None) == 429 else "needs-browser"
                finally:
                    part.unlink(missing_ok=True)
                    save_manifest(project, m)
                    time.sleep(max(1, args.delay))
            save_manifest(project, m)
        with (project / "browser_queue.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["record_id", "title", "doi", "landing_url", "status"])
            for r in m["records"]:
                if r.get("status") != "downloaded":
                    w.writerow([r["id"], r["title"], r.get("doi", ""), r.get("url", ""), r["status"]])
    print(json.dumps(dict(Counter(r["status"] for r in m["records"])), ensure_ascii=False))
    return 2 if any(r["status"] != "downloaded" for r in m["records"]) else 0


def attach(args):
    project, m = get_manifest(args.project)
    with project_lock(project):
        r = next((r for r in m["records"] if r["id"] == args.record), None)
        if not r:
            raise ValueError("record-id-not-found")
        src = Path(args.pdf).resolve()
        info = pdf_info(src)
        dest = project / "pdfs" / (r["id"] + ".pdf")
        dest.parent.mkdir(exist_ok=True)
        if src != dest:
            shutil.copy2(src, dest)
        r.update(info, status="downloaded", pdf_path=dest.relative_to(project).as_posix(), access=args.access,
                 pdf_identity="verified" if args.identity_verified else "unverified", downloaded_at=now())
        save_manifest(project, m)
    print(r["id"], r["status"])


def export(args):
    project, m = get_manifest(args.project)
    out = project / "zotero-import"
    out.mkdir(exist_ok=True)
    (out / "files").mkdir(exist_ok=True)
    def clean(v):
        return re.sub(r"[\r\n\x00]+", " ", str(v or "")).strip()
    with (out / "references.ris").open("w", encoding="utf-8", newline="") as f:
        for r in m["records"]:
            typ = {"conferencePaper":"CPAPER", "book":"BOOK", "bookSection":"CHAP", "thesis":"THES", "report":"RPRT"}.get(r.get("item_type"), "JOUR")
            pairs = [("TY", typ), ("ID", r["id"]), ("TI", r["title"]), ("DO", r.get("doi")),
                     ("PY", r.get("year")), ("T2", r.get("journal")), ("VL", r.get("volume")),
                     ("IS", r.get("issue")), ("SP", r.get("pages")), ("AB", r.get("abstract")), ("UR", r.get("url"))]
            for author in r.get("authors", []):
                name = author if isinstance(author, str) else author.get("name") or (author.get("lastName", "") + ", " + author.get("firstName", ""))
                pairs.append(("AU", name))
            pairs += [("KW", "s:" + r.get("screening", "inbox")), ("KW", "a:" + r.get("access", "abstract-only")), ("KW", "nwpu:" + r["id"])]
            if r.get("pdf_path"):
                src = local_pdf(project, r)
                dst = out / "files" / src.name
                shutil.copy2(src, dst)
                pairs.append(("L1", "files/" + src.name))
            for tag, value in pairs:
                if clean(value):
                    f.write(tag + "  - " + clean(value) + "\n")
            f.write("ER  - \n\n")
    print(str(out / "references.ris"))
    print("保留 files/ 相对目录；在 Zotero 文件导入中勾选复制附件。尚未写入 Zotero。")


def corpus(args):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise RuntimeError("全文抽取需 pypdf：python -m pip install pypdf")
    project, m = get_manifest(args.project)
    out = project / "corpus"
    out.mkdir(exist_ok=True)
    index = []
    with project_lock(project):
        for r in m["records"]:
            entry = {"record_id": r["id"], "title": r["title"], "doi": r.get("doi", ""), "access": r.get("access"), "status": "abstract-only"}
            if r.get("pdf_path"):
                try:
                    path = local_pdf(project, r)
                    reader = PdfReader(str(path))
                    pages = [{"page": n+1, "text": page.extract_text() or ""} for n, page in enumerate(reader.pages)]
                    entry.update(status="text-extracted" if sum(len(p["text"].strip()) for p in pages) > 100 else "needs-ocr", pages=len(pages))
                    save_json(out / (r["id"] + ".json"), {"record_id": r["id"], "sha256": r["sha256"], "pages": pages})
                    entry["text_file"] = r["id"] + ".json"
                except Exception as e:
                    entry.update(status="extraction-failed", error=safe_error(e))
            index.append(entry)
        save_json(out / "index.json", index)
    print(json.dumps(dict(Counter(x["status"] for x in index))))


def audit(args):
    project, m = get_manifest(args.project)
    byid = {r["id"]: r for r in m["records"]}
    issues, claims = [], []
    path = project / "claim_citation_map.csv"
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as f:
            claims = list(csv.DictReader(f))
    if not claims:
        issues.append({"issue": "no-claims-extracted"})
    for c in claims:
        r = byid.get(c.get("record_id"))
        reason = []
        if not r:
            reason.append("unknown-record")
        else:
            if r.get("metadata_verification") != "verified":
                reason.append("metadata-unverified")
            if r.get("pdf_identity") != "verified" and r.get("pdf_path"):
                reason.append("pdf-identity-unverified")
        if c.get("verdict") != "supported":
            reason.append("support-not-verified")
        if not c.get("source_locator"):
            reason.append("missing-page-or-section")
        if reason:
            issues.append({"claim_id": c.get("claim_id"), "issues": reason})
    report = {"checked_at": now(), "claims": len(claims), "status": "needs-review" if issues else "recorded-checks-complete",
              "issues": issues, "limitation": "仅检查人工核验记录的完整性；不自动判定论文真实支持论断。"}
    save_json(project / "citation_audit.json", report)
    print(json.dumps(report, ensure_ascii=False))
    return 2 if issues else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    for name, fn in [("prepare", prepare), ("resolve", resolve), ("download", download), ("attach", attach), ("export", export), ("corpus", corpus), ("audit", audit)]:
        p = sub.add_parser(name)
        p.add_argument("--project", required=True)
        p.set_defaults(fn=fn)
        if name == "prepare":
            p.add_argument("inputs", nargs="+")
        if name in ("download", "resolve"):
            p.add_argument("--delay", type=float, default=3)
            p.add_argument("--oa-reason", required=name == "resolve", help="observed institutional fulltext outcome or explicit user OA scope")
        if name == "resolve":
            p.add_argument("--records", nargs="+", required=True, help="existing record IDs eligible for supplemental OA lookup")
        if name == "download":
            p.add_argument("--oa-records", nargs="+", default=[], help="explicit record IDs eligible for supplemental open/preprint download")
            p.add_argument("--timeout", type=int, default=45)
            p.add_argument("--max-mb", type=int, default=100)
        if name == "attach":
            p.add_argument("--record", required=True)
            p.add_argument("--pdf", required=True)
            p.add_argument("--access", choices=["institutional", "open", "preprint"], required=True)
            p.add_argument("--identity-verified", action="store_true")
    args = ap.parse_args()
    try:
        return args.fn(args) or 0
    except (ValueError, RuntimeError, OSError) as e:
        print("ERROR:", str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
