# SPDX-License-Identifier: MIT
"""Audit F-commerce product posts for price clarity and buyer trust.

Offline, zero-dependency. Input is text the seller already wrote; the tool
never scrapes a platform and never invents a price, charge, or policy.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import asdict, dataclass, field
from typing import Dict, Iterable, List, Optional

BANGLA_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

# (key, weight, label_en, label_bn, patterns)
CHECKS = [
    ("price", 25, "price shown in the post", "পোস্টে দাম দেওয়া",
     [r"(?:৳|tk\.?|taka|টাকা)\s*[\d,]+", r"[\d,]+\s*(?:৳|tk\.?|taka|টাকা)",
      r"(?:price|dam|দাম)\s*[:\-]?\s*[\d,]+"]),
    ("delivery_charge", 12, "delivery charge stated", "ডেলিভারি চার্জ দেওয়া",
     [r"delivery charge", r"delivary charge", r"ডেলিভারি চার্জ",
      r"delivery\s*[:\-]?\s*(?:৳|tk)?\s*[\d,]+", r"charge\s*[:\-]?\s*(?:৳|tk)?\s*[\d,]+",
      r"free delivery", r"ফ্রি ডেলিভারি"]),
    ("delivery_time", 8, "delivery time stated", "ডেলিভারির সময় দেওয়া",
     [r"\d+\s*[-–]?\s*\d*\s*(?:days?|din|দিন)", r"same day", r"next day",
      r"delivery time", r"ডেলিভারি সময়"]),
    ("payment", 10, "payment method stated (COD/bKash/Nagad)",
     "পেমেন্ট পদ্ধতি দেওয়া (ক্যাশ অন ডেলিভারি/বিকাশ/নগদ)",
     [r"\bcod\b", r"cash on delivery", r"ক্যাশ অন ডেলিভারি", r"bkash", r"বিকাশ",
      r"nagad", r"নগদ", r"advance", r"অগ্রিম"]),
    ("return_policy", 10, "return/exchange policy stated", "রিটার্ন/এক্সচেঞ্জ নীতি দেওয়া",
     [r"return", r"exchange", r"refund", r"রিটার্ন", r"এক্সচেঞ্জ", r"ফেরত"]),
    ("variant", 8, "size/colour/variant stated", "সাইজ/রঙ/ভ্যারিয়েন্ট দেওয়া",
     [r"\bsize\b", r"সাইজ", r"colour|color", r"রঙ", r"\b(?:s|m|l|xl|xxl)\b\s*[,/]",
      r"variant", r"ভ্যারিয়েন্ট"]),
    ("contact", 9, "contact route stated (phone/WhatsApp/inbox order)",
     "যোগাযোগের উপায় দেওয়া (ফোন/হোয়াটসঅ্যাপ/ইনবক্সে অর্ডার)",
     [r"01[3-9]\d{8}", r"whatsapp", r"হোয়াটসঅ্যাপ", r"call", r"কল করুন",
      r"inbox (?:to|for) order", r"অর্ডার করতে"]),
    ("order_step", 8, "how to order explained", "কীভাবে অর্ডার করবেন বলা",
     [r"to order", r"order korte", r"অর্ডার করতে", r"comment", r"কমেন্ট",
      r"send (?:your )?(?:name|address|phone)", r"নাম.*ঠিকানা.*(?:মোবাইল|ফোন)"]),
    ("availability", 5, "stock/availability stated", "স্টক/প্রাপ্যতা দেওয়া",
     [r"in stock", r"stock", r"স্টক", r"available", r"পাওয়া যাচ্ছে",
      r"limited", r"সীমিত", r"pre-?order", r"প্রি-?অর্ডার"]),
    ("delivery_area", 5, "delivery area stated", "ডেলিভারি এলাকা দেওয়া",
     [r"inside dhaka", r"outside dhaka", r"ঢাকার ভিতরে", r"ঢাকার বাইরে",
      r"all over bangladesh", r"সারাদেশ", r"sara ?desh", r"nationwide"]),
]

HIDDEN_PRICE = [r"inbox for price", r"price.{0,15}inbox", r"dam.{0,15}inbox", r"inbox.{0,15}dam",
                r"ইনবক্সে দাম", r"দাম জানতে ইনবক্স", r"inbox korun.*dam",
                r"pm for price", r"check inbox"]
OFFER_WORDS = [r"offer", r"discount", r"অফার", r"ছাড়", r"sale", r"%\s*off"]
DEADLINE_WORDS = [r"until", r"till", r"last date", r"শেষ তারিখ", r"পর্যন্ত",
                  r"\d{1,2}\s*(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)",
                  r"today only", r"আজকেই"]
EXAGGERATED = [r"100%\s*(?:guarantee|original|pure|effective)", r"miracle",
               r"best in bangladesh", r"no side effect", r"সেরা",
               r"guaranteed result", r"cures?\b"]


def normalize(text: str) -> str:
    return (text or "").translate(BANGLA_DIGITS).lower()


def _any(patterns: Iterable[str], text: str) -> bool:
    return any(re.search(p, text) for p in patterns)


@dataclass
class ListingAudit:
    listing_id: str
    title: str
    score: int
    grade: str
    verdict: str  # READY / FIX_FIRST / REWRITE
    present: List[str] = field(default_factory=list)
    missing: List[str] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    fix_lines_en: List[str] = field(default_factory=list)
    fix_lines_bn: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return asdict(self)


def grade_for(score: int) -> str:
    return "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 55 \
        else "D" if score >= 40 else "F"


def audit_listing(listing_id: str, title: str, post_text: str) -> ListingAudit:
    text = normalize(f"{title}\n{post_text}")
    present, missing, flags = [], [], []
    score = 0
    labels = {}
    for key, weight, en, bn, patterns in CHECKS:
        labels[key] = (en, bn)
        if _any(patterns, text):
            present.append(key)
            score += weight
        else:
            missing.append(key)
    hidden = _any(HIDDEN_PRICE, text)
    if hidden and "price" not in present:
        flags.append("hidden_price")
        score = max(0, score - 10)
    elif hidden:
        flags.append("hidden_price_phrase_with_price")
    if _any(OFFER_WORDS, text) and not _any(DEADLINE_WORDS, text):
        flags.append("offer_without_deadline")
        score = max(0, score - 5)
    if _any(EXAGGERATED, text):
        flags.append("exaggerated_claim")
        score = max(0, score - 5)
    if len((post_text or "").strip()) < 40:
        flags.append("post_too_short")
    verdict = "READY" if score >= 80 and "hidden_price" not in flags else \
        "FIX_FIRST" if score >= 50 else "REWRITE"
    fix_en = [f"Add: {labels[k][0]}." for k in missing]
    fix_bn = [f"যোগ করুন: {labels[k][1]}।" for k in missing]
    if "hidden_price" in flags:
        fix_en.insert(0, "Show the price in the post instead of 'inbox for price'.")
        fix_bn.insert(0, "'ইনবক্সে দাম' না লিখে পোস্টেই দাম দিন।")
    return ListingAudit(listing_id or "-", title or "-", score, grade_for(score),
                        verdict, present, missing, flags, fix_en, fix_bn)


def rewrite_skeleton(audit: ListingAudit) -> str:
    """A fill-in skeleton using only facts already present; blanks stay blank."""
    lines = [audit.title, "Price: ___ taka",
             "Delivery charge: inside Dhaka ___ / outside Dhaka ___ taka",
             "Delivery time: ___ days", "Payment: Cash on Delivery",
             "Size/Colour: ___", "Return/Exchange: ___",
             "To order: inbox your name, address and mobile number."]
    return "\n".join(lines)


@dataclass
class AuditReport:
    audits: List[ListingAudit]
    average_score: float
    verdict_counts: Dict[str, int]
    missing_counts: Dict[str, int]
    hidden_price_count: int

    def to_dict(self) -> Dict:
        return {"average_score": self.average_score,
                "verdict_counts": self.verdict_counts,
                "missing_counts": self.missing_counts,
                "hidden_price_count": self.hidden_price_count,
                "audits": [a.to_dict() for a in self.audits]}


def audit_rows(rows: Iterable[Dict[str, str]]) -> AuditReport:
    audits = []
    for i, row in enumerate(rows, 1):
        audits.append(audit_listing(
            (row.get("id") or row.get("listing_id") or str(i)).strip(),
            (row.get("title") or "").strip(),
            row.get("post_text") or row.get("text") or row.get("caption") or ""))
    verdicts: Dict[str, int] = {}
    missing_counts: Dict[str, int] = {}
    for a in audits:
        verdicts[a.verdict] = verdicts.get(a.verdict, 0) + 1
        for m in a.missing:
            missing_counts[m] = missing_counts.get(m, 0) + 1
    avg = round(sum(a.score for a in audits) / len(audits), 1) if audits else 0.0
    hidden = sum(1 for a in audits if "hidden_price" in a.flags)
    return AuditReport(audits, avg, verdicts,
                       dict(sorted(missing_counts.items(), key=lambda kv: -kv[1])),
                       hidden)


def read_csv(text: str) -> List[Dict[str, str]]:
    return list(csv.DictReader(io.StringIO(text)))


def report_csv(report: AuditReport) -> str:
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["id", "title", "score", "grade", "verdict", "missing", "flags"])
    for a in report.audits:
        w.writerow([a.listing_id, a.title, a.score, a.grade, a.verdict,
                    ";".join(a.missing), ";".join(a.flags)])
    return out.getvalue()


def render_text(report: AuditReport, lang: str = "en") -> str:
    bn = lang == "bn"
    head = (f"লিস্টিং অডিট: {len(report.audits)}টি পোস্ট, গড় স্কোর "
            f"{report.average_score}/100, দাম লুকানো {report.hidden_price_count}টিতে"
            if bn else
            f"Listing audit: {len(report.audits)} posts, average score "
            f"{report.average_score}/100, hidden price in {report.hidden_price_count}")
    lines = [head, ""]
    for a in report.audits:
        lines.append(f"[{a.listing_id}] {a.title} — {a.score}/100 ({a.grade}) {a.verdict}")
        for fix in (a.fix_lines_bn if bn else a.fix_lines_en):
            lines.append(f"  - {fix}")
        if a.flags:
            lines.append(f"  flags: {', '.join(a.flags)}")
    if report.missing_counts:
        lines += ["", ("সবচেয়ে বেশি যা নেই: " if bn else "Most often missing: ")
                  + ", ".join(f"{k} x{v}" for k, v in report.missing_counts.items())]
    return "\n".join(lines) + "\n"
