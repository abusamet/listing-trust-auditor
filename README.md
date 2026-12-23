<p align="center"><img src="assets/banner.svg" alt="listing-trust-auditor banner" width="100%"></p>

<h1 align="center">listing-trust-auditor</h1>

<p align="center"><b>Show the price. Earn the order.</b><br>
Audit Bangladesh F-commerce product posts for hidden prices and the missing trust details that make buyers scroll past — in English, Bangla, and Banglish, fully offline.</p>

<p align="center">
<img src="https://img.shields.io/badge/license-MIT-gold" alt="License MIT">
<img src="https://img.shields.io/github/actions/workflow/status/abusamet/listing-trust-auditor/ci.yml?label=CI" alt="CI">
<img src="https://img.shields.io/badge/version-0.1.0-navy" alt="Version 0.1.0">
<img src="https://img.shields.io/badge/python-3.9%2B-blue" alt="Python 3.9+">
<img src="https://img.shields.io/badge/PRs-welcome-brightgreen" alt="PRs Welcome">
</p>

## Why This Exists

"Inbox for price" is still the default on Bangladeshi Facebook pages, and it
keeps costing sales: buyers who wanted a number get a conversation, wait,
compare three other pages, and buy elsewhere. December 2026 F-commerce guides
keep naming the same fix — put the price, delivery charge, payment method,
and return terms **in the post**. Bangladesh's Digital Commerce Operation
Guidelines likewise expect the price and delivery terms to be stated.

Sellers rarely audit a whole page of old posts, though. This tool does: feed
it a CSV of your own post captions and it scores each one, names exactly what
is missing, and hands back fix lines plus a rewrite skeleton — without
inventing a single price or policy for you.

## Key Features

- **10 weighted trust checks** — price (25), delivery charge (12), payment
  COD/bKash/Nagad (10), return/exchange policy (10), contact route (9),
  delivery time (8), size/colour/variant (8), order step (8), stock (5),
  delivery area (5). Score 0–100, grade A–F.
- **Verdicts** — `READY`, `FIX_FIRST`, `REWRITE`, with `--strict` exit code
  for CI or a weekly scheduled audit.
- **Flags** — hidden price ("inbox for price", "dam jante inbox korun",
  "ইনবক্সে দাম"), offer without a deadline, exaggerated claims
  ("100% guarantee", "miracle"), post too short.
- **Bangla / Banglish / English** — Bangla digits (১৮৫০ টাকা) are understood;
  fix lines render in English or Bangla (`--lang bn`).
- **Rewrite skeleton** — a fill-in post structure with blanks where facts are
  missing; the tool never fabricates your price or charges.
- **Batch reports** — average score, hidden-price count, and a
  most-often-missing ranking across the page; text, JSON, or CSV output.
- **Zero dependencies, offline** — Python 3.9+ standard library only. It
  reads files you pass it; it never scrapes Facebook or posts anything.

## Architecture

<p align="center"><img src="assets/architecture.svg" alt="Architecture diagram" width="100%"></p>

Your posts (CSV or `--text`) → 10 pattern checks per post → weighted score,
grade, verdict, and flags → EN/BN fix lines, rewrite skeleton, and batch
summary in text/JSON/CSV.

## Quick Start

```bash
git clone https://github.com/abusamet/listing-trust-auditor.git
cd listing-trust-auditor
python -m listing_trust_auditor examples/posts.csv
```

Output (verified):

```text
Listing audit: 4 posts, average score 60.0/100, hidden price in 1

[P1] Cotton Panjabi — 100/100 (A) READY
[P2] New Collection Dress — 0/100 (F) REWRITE
  - Show the price in the post instead of 'inbox for price'.
  ...
[P3] Wireless Earbuds — 55/100 (C) FIX_FIRST
[P4] শাড়ি কালেকশন — 85/100 (A) READY
```

Audit one post, in Bangla, with a rewrite skeleton:

```bash
python -m listing_trust_auditor --text "dam jante inbox korun" --lang bn --rewrite
python -m listing_trust_auditor posts.csv --json > audit.json
python -m listing_trust_auditor posts.csv --strict   # exit 1 if any REWRITE
```

CSV format: `id,title,post_text` — see `examples/posts.csv` (fictional data).

Run the tests:

```bash
python -m unittest discover -s tests -v
```

## Agentic Prompts & Automation

- `prompts/system_agent.md` — a Listing Trust Coach system prompt that turns
  the JSON audit into prioritised fixes and a rewritten post, asking for any
  missing fact instead of inventing it.
- `prompts/automation_workflow.md` — a weekly audit loop: export posts, run
  with `--strict`, draft fixes with an agent, human approves before posting.

## Honest Limitations

- Pattern-based, not an LLM: unusual phrasings can be missed, and a post can
  score well while still being a bad offer. It checks completeness, not truth.
- It audits text you supply; it does not fetch posts from Facebook.
- Weights reflect common buyer questions, not measured conversion data.

## Roadmap

- More Banglish spellings from real (anonymised) seller captions.
- Optional per-category checklists (clothing size charts, gadget warranty).
- A `--min-score` gate and per-page trend comparison between two CSVs.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). New detection patterns need a test;
fictional sample data only.

## License

MIT — Copyright (c) 2026 Abu Samet Ibna Haque. See [LICENSE](LICENSE).
