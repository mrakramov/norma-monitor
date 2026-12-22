"""Command line tasks (run from the backend folder):

    python -m app.cli seed                   # sectors + 20 real summaries
    python -m app.cli create-admin EMAIL PASSWORD
    python -m app.cli collect lex|regulation [--ids ID ...]
    python -m app.cli process [--limit N]    # AI drafts for new documents
    python -m app.cli eval [--retrieval-only] [--min 0.9]
    python -m app.cli export-demo ../frontend/public/demo

`collect` and `process` are meant for cron (e.g. every 30 minutes).
"""

from __future__ import annotations

import argparse
import json
import sys

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Role, User
from app.security import hash_password


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m app.cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seed")
    a = sub.add_parser("create-admin")
    a.add_argument("email")
    a.add_argument("password")
    c = sub.add_parser("collect")
    c.add_argument("source", choices=["lex", "regulation"])
    c.add_argument("--ids", nargs="*", help="document ids to fetch instead of discovery")
    c.add_argument("--limit", type=int, default=50)
    pr = sub.add_parser("process")
    pr.add_argument("--limit", type=int, default=20)
    e = sub.add_parser("eval")
    e.add_argument("--file", default="eval/questions.json")
    e.add_argument("--retrieval-only", action="store_true", help="use the keywords in the file, no API calls")
    e.add_argument("--min", type=float, default=0.0, help="exit with an error below this hit@5")
    x = sub.add_parser("export-demo", help="static JSON for the GitHub Pages demo")
    x.add_argument("out_dir")
    args = p.parse_args(argv)

    db = SessionLocal()
    try:
        if args.cmd == "seed":
            from app.seed.seed import seed_documents, seed_sectors

            print(f"sectors added: {seed_sectors(db)}")
            print(f"documents added: {seed_documents(db)}")
        elif args.cmd == "create-admin":
            user = db.scalar(select(User).where(User.email == args.email.lower()))
            if user:
                user.role = Role.ADMIN
                user.password_hash = hash_password(args.password)
            else:
                db.add(User(email=args.email.lower(), password_hash=hash_password(args.password), role=Role.ADMIN))
            db.commit()
            print("admin ready")
        elif args.cmd == "collect":
            from app.collectors.lexuz import LexUzCollector
            from app.collectors.regulation import RegulationCollector

            collector = LexUzCollector() if args.source == "lex" else RegulationCollector()
            print(json.dumps(collector.run(db, ids=args.ids, limit=args.limit)))
        elif args.cmd == "process":
            from app.services.pipeline import process_pending

            print(f"processed: {process_pending(db, limit=args.limit)}")
        elif args.cmd == "export-demo":
            from app.services.demo_export import export_demo

            print(f"exported: {export_demo(db, args.out_dir)}")
        elif args.cmd == "eval":
            from app.ai.evaluate import run_eval

            report = run_eval(db, args.file, retrieval_only=args.retrieval_only)
            print(json.dumps(report, ensure_ascii=False, indent=1))
            if report["hit_at_5"] < args.min:
                return 1
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
