# Agents

演化日报 / Yanhua Daily is a static bilingual site. Editions and cards live in `data/digests.json`. That file is the source of truth. `data/digests.js` is the newest 7 editions for the first paint. Older cards are in `data/digests-archive.js`.

Read [docs/workflow.md](docs/workflow.md) before changing the digest, the build, or the mail script. Read [docs/decisions.md](docs/decisions.md) before reversing a decision. [PRODUCT.md](PRODUCT.md) and [DESIGN.md](DESIGN.md) are the product and the visual system. [README.md](README.md) is Chinese. [README.en.md](README.en.md) is English. Keep each README in one language.

## Commands

```bash
python3 scripts/update_digest.py check
python3 scripts/update_digest.py build
python3 -m unittest discover -s tests
```

`check` only validates. `build` validates, then rewrites committed files and generated files:

| Path | Committed? |
| --- | --- |
| `data/digests.js` | yes, newest 7 editions plus the full edition list |
| `data/digests-archive.js` | yes, older cards |
| `feed.xml`, `feed.json` | yes, newest 60 cards |
| `index.html` (latest-edition block and `?v=` tokens) | yes |
| `404.html`, `robots.txt` | yes, not generated |
| `research/**` (summaries and topic pages), `sitemap.xml` | no, gitignored; the Pages workflow builds them before upload |

The `?v=` token includes the current UTC time, so `build` dirties `index.html` and the archive URL inside `data/digests.js` even when the digest is unchanged. Commit a build only when the digest or the generated copy is meant to change.

A clean checkout has no `research/` directory. Tests that read those pages error until `build` has been run. The Pages workflow runs the tests after its build and does not deploy if one fails. After a build used only to run tests, restore `index.html` and `data/digests.js` if the cache token was the only edit.

## Rules already decided

- One edition per date. The first `append` of a date creates it at the front of the file. A later `append` of the same date prepends the new cards and keeps that morning's cards. `--replace-edition` overwrites the date.
- The schedule is 09:00 and 18:00 UTC+0. Write those times as UTC+0.
- One email language per subscriber, `zh` or `en`. The daily send is one run a day, in the evening, started by hand from the Pages workflow. A push syncs Resend and does not send. The send script skips a language that already has a live broadcast for that day.
- The reader has no mark-read control and no bookmark control.
- A card permalink is `https://yanhua.ai/?mode=deck#<id>` (`&lang=en` when the page is English).
- A card uses only the topic ids in `tags` at the top of `data/digests.json`. `check` and `append` reject any other tag. Add a new topic to that list first.
- A real `@handle` is a link to X. `PR@1`, `pass@1`, and `Best@1` stay text.
- `robots.txt` is committed. After the content-signal comments it sets `User-agent: *`, `Content-Signal: search=yes,ai-input=yes,ai-train=no`, and `Allow: /`, then the `Sitemap:` line. `ai-input=yes` is intentional. The build does not regenerate the file.
- Open pull requests are not decisions. Leave them out of `docs/decisions.md` until they are merged.

After a pull request merges, the Pages workflow may delete the remote branch when its name is `cursor/…` or `build-trigger-…`.

## Docs

- [docs/README.md](docs/README.md) — index
- [docs/workflow.md](docs/workflow.md) — produce, validate, build, deploy, send
- [docs/decisions.md](docs/decisions.md) — decision log
- [docs/wiki/](docs/wiki/Home.md) — GitHub wiki pages. Publishing them is a separate push to the wiki repository, not part of a pull request here.
