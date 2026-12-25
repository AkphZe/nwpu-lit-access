#!/usr/bin/env python3
"""Check recorded campus readiness; HTTP reachability never proves entitlement."""
import argparse
import json
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from access_state import PUBLIC_DBS, SUBSCRIPTION_DBS, fresh
from lit_common import load_json, safe_error, UA

TARGETS = {
    "Scopus": "https://www.scopus.com", "WebOfScience": "https://www.webofscience.com",
    "ScienceDirect": "https://www.sciencedirect.com", "IEEE": "https://ieeexplore.ieee.org",
    "CNKI": "https://www.cnki.net", "PubMed": "https://pubmed.ncbi.nlm.nih.gov/",
    "WebVPN": "https://webvpn.nwpu.edu.cn", "Library": "https://tushuguan.nwpu.edu.cn/index",
}
ROOTS = {"webvpn": "WebVPN", "campus": "Campus", "easyconnect": "EasyConnect"}


def evaluate(state, session, required=None, capabilities=None, route="webvpn", mode="institutional"):
    required = list(dict.fromkeys(required or ("Scopus", "WebOfScience")))
    capabilities = capabilities or (["search"] if mode == "public-only" else ["search", "export"])
    if not isinstance(state, dict):
        return {"gate": "verify", "targets": [], "reason": "invalid-state"}
    checks = []
    if mode == "institutional":
        root = ROOTS[route]
        checks.extend([(root, ["connection"], {route}, None),
                       ("Library", ["navigation"], {route}, root)])
    for db in required:
        routes = {"public"} if db in PUBLIC_DBS else {route, "library-redirect"}
        checks.append((db, capabilities, routes, "Library" if mode == "institutional" else None))
    rows, by_name = [], {}
    for db, needed, allowed_routes, parent in checks:
        entry = state.get(db, {})
        verdict, reason = "verify", "missing-stale-or-other-session"
        if fresh(entry, session):
            recorded = entry.get("capabilities")
            if entry.get("status") == "fail":
                verdict, reason = "blocked-observed", "observed-access-failure"
            elif entry.get("status") == "ok":
                if not isinstance(recorded, list) or not set(needed).issubset(set(x for x in recorded if isinstance(x, str))):
                    reason = "missing-capability-evidence"
                elif entry.get("route") not in allowed_routes:
                    reason = "missing-or-wrong-route"
                elif not isinstance(entry.get("note"), str) or not entry["note"].strip():
                    reason = "missing-observation"
                else:
                    verdict, reason = "pass-observed", "current-observation"
                    if parent:
                        parent_row = by_name[parent]
                        if parent_row["verdict"] != "pass-observed":
                            verdict, reason = "verify", "upstream-not-ready"
                        elif datetime.fromisoformat(entry["verified_at"]) < datetime.fromisoformat(state[parent]["verified_at"]):
                            verdict, reason = "verify", "reverify-after-upstream-login"
        row = {"database": db, "verdict": verdict, "required_capabilities": needed, "reason": reason}
        rows.append(row)
        by_name[db] = row
    gate = ("blocked" if any(x["verdict"] == "blocked-observed" for x in rows) else
            "verify" if any(x["verdict"] == "verify" for x in rows) else "pass")
    return {"gate": gate, "mode": mode, "route": route if mode == "institutional" else "public",
            "targets": rows,
            "note": "只核查观察记录，不自动登录；未通过先修复校园入口，不自动改用开放库。逐篇 PDF 权限另验。"}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", required=True)
    ap.add_argument("--session", required=True)
    ap.add_argument("--require", nargs="+", choices=SUBSCRIPTION_DBS + PUBLIC_DBS)
    ap.add_argument("--capability", nargs="+", choices=["search", "export", "fulltext"])
    ap.add_argument("--route", choices=tuple(ROOTS), default="webvpn")
    ap.add_argument("--mode", choices=["institutional", "public-only"], default="institutional")
    ap.add_argument("--authorization-note", default="", help="actual user authorization for an exception")
    ap.add_argument("--http", action="store_true", help="optional naked HTTP diagnostic; cannot change the gate")
    args = ap.parse_args()
    if (args.mode == "public-only" or args.route != "webvpn") and not args.authorization_note.strip():
        ap.error("an exception requires --authorization-note describing actual user authorization")
    if args.mode == "public-only" and (not args.require or any(db not in PUBLIC_DBS for db in args.require)):
        ap.error("public-only requires explicit public --require databases")
    if args.mode == "institutional" and args.require and all(db in PUBLIC_DBS for db in args.require):
        ap.error("public-only search requires an explicitly authorized public-only mode")
    if args.mode == "public-only" and args.capability and "fulltext" in args.capability:
        ap.error("public search does not establish publisher fulltext entitlement")
    try:
        state = load_json(Path(args.project) / "state" / "access.json", {})
    except (ValueError, OSError):
        state = None
    result = evaluate(state, args.session, args.require, args.capability, args.route, args.mode)
    if args.authorization_note:
        result["authorization_note"] = args.authorization_note
    for row in result["targets"]:
        db = row["database"]
        if args.http and db in TARGETS:
            try:
                request = urllib.request.Request(TARGETS[db], headers={"User-Agent": UA})
                with urllib.request.urlopen(request, timeout=8) as response:
                    row["http"] = response.status
            except Exception as exc:
                row["http"] = safe_error(exc)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return {"pass": 0, "blocked": 2, "verify": 3}[result["gate"]]


if __name__ == "__main__":
    sys.exit(main())
