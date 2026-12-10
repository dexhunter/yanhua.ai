# Agents

Full instructions: [AGENTS.md](https://github.com/dexhunter/yanhua.ai/blob/main/AGENTS.md).

```bash
python3 scripts/update_digest.py check
python3 scripts/update_digest.py build
python3 -m unittest discover -s tests
```

`data/digests.json` is the source of truth. `build` writes `index.html` (from `index.template.html`), `data/digests.js`, `data/digests-archive.js`, the feeds, `research/`, and `sitemap.xml`. All are gitignored. Edit the homepage in `index.template.html`. The `?v=` token is a hash of the content, so a build leaves `git status` clean.

Write the schedule as UTC+0. The daily send is one run a day, in the evening. Keep one language per subscriber. Do not add mark-read or bookmark controls. Card permalinks use `?mode=deck#<id>`. Tag a card only with the topic ids in `tags` at the top of `data/digests.json`. Leave `robots.txt` as the content-signal comments, then `User-agent: *`, `Content-Signal: search=yes,ai-input=yes,ai-train=no`, `Allow: /`, and the Sitemap line.

The decision log is [docs/decisions.md](https://github.com/dexhunter/yanhua.ai/blob/main/docs/decisions.md). Add a decision there only after it is merged.
