# SPDX-License-Identifier: MIT
"""CLI: audit a CSV of product posts, or one post with --text."""
from __future__ import annotations
import argparse, json, sys
from .core import audit_listing, audit_rows, read_csv, render_text, report_csv, rewrite_skeleton

def main(argv=None) -> int:
    p=argparse.ArgumentParser(prog="listing-trust-auditor",description="Audit F-commerce product posts for price clarity and buyer trust (EN/BN).")
    p.add_argument("csv",nargs="?",help="CSV with id,title,post_text columns")
    p.add_argument("--text",help="audit a single post text instead of a CSV")
    p.add_argument("--title",default="Untitled")
    p.add_argument("--lang",choices=["en","bn"],default="en")
    p.add_argument("--json",action="store_true")
    p.add_argument("--csv-out",action="store_true")
    p.add_argument("--rewrite",action="store_true",help="print a fill-in rewrite skeleton per post")
    p.add_argument("--strict",action="store_true",help="exit 1 if any post verdict is REWRITE")
    a=p.parse_args(argv)
    if a.text:
        rows=[{"id":"1","title":a.title,"post_text":a.text}]
    elif a.csv:
        with open(a.csv,encoding="utf-8-sig") as f: rows=read_csv(f.read())
    else:
        p.error("give a CSV path or --text")
    report=audit_rows(rows)
    if a.json: print(json.dumps(report.to_dict(),ensure_ascii=False,indent=2))
    elif a.csv_out: print(report_csv(report),end="")
    else:
        print(render_text(report,a.lang),end="")
        if a.rewrite:
            for audit in report.audits:
                print(f"\n--- rewrite skeleton [{audit.listing_id}] ---\n{rewrite_skeleton(audit)}")
    return 1 if a.strict and any(x.verdict=="REWRITE" for x in report.audits) else 0
if __name__=="__main__":
    raise SystemExit(main())
