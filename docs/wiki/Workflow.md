# Workflow

Full procedure: [docs/workflow.md](https://github.com/dexhunter/yanhua.ai/blob/main/docs/workflow.md).

`data/digests.json` is the source of truth. `python3 scripts/update_digest.py check` validates it. `python3 scripts/update_digest.py build` rewrites `data/digests.js`, `feed.xml`, `feed.json`, the latest-edition block in `index.html`, and the gitignored `research/` pages and `sitemap.xml`.

Each date is one edition. The first append of a date creates it. A later append of the same date prepends new cards and keeps the cards already filed. `check` requires bilingual fields, sentence limits, a source, and an X status URL.

GitHub Pages runs `build` on every push to `main`, then deploys the repository root. That push syncs the Resend list and does not send mail. Sending is a manual run of the Pages workflow with "Email the latest edition through Resend" checked. Each subscriber receives one language. The send script skips a language that already has a live broadcast for that day.

Research summaries are `/research/<id>/zh.html` and `/research/<id>/en.html`. Feed items link to the Chinese summary and keep the old id `https://yanhua.ai/#<id>`. `robots.txt` is committed: content-signal comments, then `Sitemap: https://yanhua.ai/sitemap.xml`, and no crawler rules.

Tests: `python3 -m unittest discover -s tests`. A clean checkout is missing `research/`, so one test errors until `build` has been run.
