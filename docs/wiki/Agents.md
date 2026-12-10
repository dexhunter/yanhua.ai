# Agents

Full instructions: [AGENTS.md](https://github.com/dexhunter/yanhua.ai/blob/main/AGENTS.md).

```bash
python3 scripts/update_digest.py check
python3 scripts/update_digest.py build
python3 -m unittest discover -s tests
```

`data/digests.json` is the source of truth. `build` rewrites `data/digests.js`, the feeds, and parts of `index.html`, and it creates gitignored `research/` and `sitemap.xml`. The `?v=` token changes on every build.

Write the schedule as UTC+0. Keep one language per subscriber. Do not add mark-read or bookmark controls. Card permalinks use `?mode=deck#<id>`. Leave `robots.txt` as the committed comments plus the Sitemap line.

The decision log is [docs/decisions.md](https://github.com/dexhunter/yanhua.ai/blob/main/docs/decisions.md). Add a decision there only after it is merged.
