# Automation workflow — weekly listing audit

1. Export the week's product posts to `posts.csv` (id, title, post_text).
2. Run: `python -m listing_trust_auditor posts.csv --json > audit.json`
3. In CI or a scheduled job add `--strict` so a REWRITE verdict fails the run.
4. Feed `audit.json` to the Listing Trust Coach prompt
   (`prompts/system_agent.md`) for seller-ready fix drafts.
5. A human approves every edited post before it goes back on the page.
   This tool never posts, messages, or scrapes anything by itself.
