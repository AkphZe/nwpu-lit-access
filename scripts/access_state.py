#!/usr/bin/env python3
"""Record observed access, scoped to one project and browser session."""
import argparse
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from lit_common import load_json, save_json

PUBLIC_DBS = ("PubMed", "OpenAlex", "SemanticScholar", "Crossref")
SUBSCRIPTION_DBS = ("Scopus", "WebOfScience", "ScienceDirect", "IEEE", "CNKI",
                    "EiCompendex", "SpringerLink", "Wiley", "ACM")
DBS = SUBSCRIPTION_DBS + PUBLIC_DBS + ("EasyConnect", "Campus", "WebVPN", "Library")
ROUTES = ("webvpn", "library-redirect", "campus", "easyconnect", "public")
CAPABILITIES = ("search", "export", "fulltext", "connection", "navigation")


def fresh(entry, session, hours=12):
    if not isinstance(entry, dict):
        return False
    try:
        age = datetime.now(timezone.utc) - datetime.fromisoformat(entry["verified_at"])
        return entry.get("session") == session and timedelta(0) <= age < timedelta(hours=hours)
    except (KeyError, ValueError, TypeError):
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", required=True)
    ap.add_argument("--session", required=True, help="non-secret profile/run label; never a SID or cookie")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("show")
    sub.add_parser("reset")
    p = sub.add_parser("set")
    p.add_argument("database", choices=DBS)
    p.add_argument("status", choices=["ok", "fail", "unknown"])
    p.add_argument("--capability", nargs="+", choices=CAPABILITIES, default=["search"])
    p.add_argument("--route", choices=ROUTES)
    p.add_argument("--note", required=True, help="actual observed evidence; no credentials or signed URLs")
    args = ap.parse_args()
    if not args.session.strip():
        ap.error("--session cannot be blank")
    if args.command == "set":
        if not args.note.strip():
            ap.error("--note must describe actual observed evidence")
        if args.status == "ok" and not args.route:
            ap.error("ok requires the observed --route")
    path = Path(args.project) / "state" / "access.json"
    if args.command == "reset":
        save_json(path, {})
        return 0
    data = load_json(path, {})
    if not isinstance(data, dict):
        raise ValueError("invalid access state; verify the browser and reset the state")
    if args.command == "set":
        data[args.database] = {
            "status": args.status, "session": args.session,
            "capabilities": list(dict.fromkeys(args.capability)), "route": args.route,
            "verified_at": datetime.now(timezone.utc).isoformat(timespec="microseconds"), "note": args.note.strip(),
        }
        save_json(path, data)
        print("Recorded observation:", args.database, args.status)
    else:
        for name, e in data.items():
            if not isinstance(e, dict):
                print(name, "invalid; needs verification")
                continue
            print(name, e.get("status"), e.get("capabilities", e.get("capability")),
                  e.get("route"), "fresh" if fresh(e, args.session) else "stale-or-other-session",
                  e.get("note", ""))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        print("ERROR:", str(exc), file=sys.stderr)
        sys.exit(1)
