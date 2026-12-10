# Workflow

Full procedure: [docs/workflow.md](https://github.com/dexhunter/yanhua.ai/blob/main/docs/workflow.md).

`data/digests.json` is the source of truth. `python3 scripts/update_digest.py check` validates it. `python3 scripts/update_digest.py build` rewrites `data/digests.js` (newest 7 editions), `data/digests-archive.js` (older cards), `feed.xml` and `feed.json` (newest 60 cards), the latest-edition block in `index.html`, and the gitignored `research/` pages (summaries and topic pages) and `sitemap.xml`.

Each date is one edition. The first append of a date creates it. A later append of the same date prepends new cards and keeps the cards already filed. `check` requires bilingual fields, sentence limits, a source, an X status URL, and tags taken from the topic list in `data/digests.json`.

GitHub Pages runs `build` and then the tests on every push to `main`, and deploys the repository root only if they pass. That push tells IndexNow about the newest edition's URLs, syncs the Resend list, and does not send mail. The daily send is one run a day, in the evening: a manual run of the Pages workflow with "Email the latest edition through Resend" checked. Each subscriber receives one language. The send script skips a language that already has a live broadcast for that day.

Research summaries are `/research/<id>/zh.html` and `/research/<id>/en.html`. Each links its topics and up to five related summaries, and names its sources. Topic pages are `/research/topic/<tag>/zh.html` and `en.html`. Their `<title>` and meta description are shortened for search results; the heading and Open Graph tags keep the full text. `og:image` is `assets/banner.jpg`. Feed items link to the Chinese summary and keep the old id `https://yanhua.ai/#<id>`. `404.html` is the not-found page, marked `noindex`. `robots.txt` is committed: the content-signal comments, then `User-agent: *`, `Content-Signal: search=yes,ai-input=yes,ai-train=no`, `Allow: /`, and the `Sitemap:` line.

Tests: `python3 -m unittest discover -s tests`. A clean checkout is missing `research/`, so some tests error until `build` has been run.
