# Decisions

Dated record of decisions that are in `main`. Each entry is a merged pull request or a commit that landed on `main`, checked against the tree after [#27](https://github.com/dexhunter/yanhua.ai/pull/27). Open pull requests are not decisions. The entries for [#25](https://github.com/dexhunter/yanhua.ai/pull/25) and [#27](https://github.com/dexhunter/yanhua.ai/pull/27) were each written inside their pull request, so each reached `main` only when its pull request merged.

## 2026-10-27 — The site is the bilingual daily, and the cards are in git

[#6](https://github.com/dexhunter/yanhua.ai/pull/6) replaced the previous site with the RSI and harness-search daily. Simplified Chinese is the default reading. English is the same edition behind `?lang=en`. GitHub Pages serves the repository root. `CNAME` is `yanhua.ai`, and `.nojekyll` keeps Pages from running Jekyll.

Card text is the committed file `data/digests.json`, rebuilt into `data/digests.js`, `feed.xml`, and `feed.json`. The daily has no content database for editions. Reading analytics are separate: since [#20](https://github.com/dexhunter/yanhua.ai/pull/20) the worker's `CardAnalyticsDO` stores view, dwell, flip, click, and copy counts. That store is not the card archive.

[#6](https://github.com/dexhunter/yanhua.ai/pull/6) still kept read and bookmark state in the browser. [#11](https://github.com/dexhunter/yanhua.ai/pull/11) removed it the same day. See below.

## 2026-10-27 — GitHub Pages deploys on push to main

[#7](https://github.com/dexhunter/yanhua.ai/pull/7) restored `.github/workflows/pages.yml` after the old site files were removed. [#21](https://github.com/dexhunter/yanhua.ai/pull/21) later added `python3 scripts/update_digest.py build` before the upload. The current job is described in [workflow.md](workflow.md).

## 2026-10-27 — The card leads with a verdict, and subscribe goes through Resend

[#8](https://github.com/dexhunter/yanhua.ai/pull/8) put the one-sentence conclusion first and moved subscribe into the bottom-right dialog. The form posts to `https://subscribe.yanhua.ai`. The worker source in the repo is `scripts/cloudflare-resend-worker.js`.

The pull request's browser check posted `lang: "both"`. The one-language rule below replaced that.

## 2026-10-27 — Metric tokens stay text

[#9](https://github.com/dexhunter/yanhua.ai/pull/9) kept a cached script from blanking the page, and left metric `@`-tokens as text. `PR@1`, `pass@1`, `Best@1`, an email address, and a bare `@1` are not links. A real `@handle` is a link to `https://x.com/<handle>`. The build stamps `?v=` on the local assets in `index.html`.

## 2026-10-27 — One email for the day's cards

[#10](https://github.com/dexhunter/yanhua.ai/pull/10) stopped mailing a single edition as a short list and rendered every card for the date in one letter. `--preview` writes that letter locally and does not call Resend. The current letter is one language per reader, and its card links are `https://yanhua.ai/?mode=deck#<id>`. Both of those came later. The daily send is one run a day, in the evening.

## 2026-10-27 — No mark-read and no bookmark

[#11](https://github.com/dexhunter/yanhua.ai/pull/11) removed **标为已读 / Mark read** and **收藏 / Bookmark**. There is no account. The rail keeps search, editions, and topics. Publication counts in the stats strip come from the digest. `Space` or `Enter` flips a card. `J` / `K` or the arrow keys move between cards.

The browser still stores the page language, the color scheme, reader versus deck, whether the editions drawer is open, and the address typed into the subscribe dialog. It does not store a read set or a saved set of cards. `PRODUCT.md` states the same constraint.

## 2026-10-27 — README.md is Chinese and README.en.md is English

[#13](https://github.com/dexhunter/yanhua.ai/pull/13) split the README. `README.md` is Simplified Chinese and links to `README.en.md`. `README.en.md` is English and links back. Each file is one language. Technical tokens (`RSI`, `PR@1`, the CLI) stay as written.

## 2026-10-27 — Times are written in UTC+0

[#14](https://github.com/dexhunter/yanhua.ai/pull/14) writes the schedule as 09:00 and 18:00 UTC+0 in the READMEs, the banner, the stats line, `PRODUCT.md`, and `DESIGN.md`. New copy uses that same wording.

## 2026-10-27 — One edition per date

[#16](https://github.com/dexhunter/yanhua.ai/pull/16) folded morning and evening rows into one edition whose `id` is the date. The 09:00 UTC+0 append creates that edition. The 18:00 UTC+0 append prepends new cards and keeps the cards already filed that day. An existing card `id` is updated, so a re-run does not duplicate it. `--replace-edition` overwrites the whole date. `append` clears `slot` and strips `早间版` / `晚间版` / `Morning` / `Evening` from the label.

## 2026-10-28 — X posts, and card links use `?mode=deck#id`

[#20](https://github.com/dexhunter/yanhua.ai/pull/20) requires every card to carry an `https://x.com/<handle>/status/<id>` URL. `check` rejects a card without one. The byline links `@handle` to the profile. The source row links the status URL.

Copying a card writes `https://yanhua.ai/?mode=deck#<id>`, with `&lang=en` when the page is in English, and puts that URL in the address bar. Opening it lands on that flash card. `?mode=reader` stays in the reader. The page posts view, dwell, flip, click, and copy events to `https://subscribe.yanhua.ai/event`.

## 2026-11-11 — One language per subscriber

Commit [`6eeaba8`](https://github.com/dexhunter/yanhua.ai/commit/6eeaba8b098e78ba49f80f00c63ee8241c68e716) landed on `main` directly (author `rsi-daily-reminder`). It is not a merged pull request.

The subscribe dialog asks for one email language, 中文 or English, defaulting to the page language. The worker stores `lang` on the Resend contact and keeps the contact in exactly one language segment (`Email language: 中文` or `Email language: English`) plus General. The welcome email and the daily email use only that language. `--send` creates one broadcast per segment. Contacts with no language are Chinese. The once-per-day guard skips a language that already has a broadcast for that edition, and it also honors an older all-readers broadcast. `--send --dry-run` and `--preview --lang` come from this commit. The current guard is specified in [workflow.md](workflow.md).

## 2026-12-01 — Bilingual static research archive and sitemap

[#21](https://github.com/dexhunter/yanhua.ai/pull/21), merge commit [`75ee418`](https://github.com/dexhunter/yanhua.ai/commit/75ee418c9b6076018c379f0b4e357c582f012726), generates `research/<id>/zh.html`, `research/<id>/en.html`, `research/index.html`, and `sitemap.xml` during `build`. The Pages workflow runs that build before upload. `research/` and `sitemap.xml` are gitignored. The homepage links to the archive. Item ids must be unique URL-safe slugs. Only paths listed in `research/.generated-pages.json` are removed when a card disappears, and an untracked path collision aborts the build.

The title of [#21](https://github.com/dexhunter/yanhua.ai/pull/21) matches this change. The description stored on the pull request does not: it describes an unrelated benchmark brief. This entry follows the merge commit and the files it changed.

## 2026-12-10 — Homepage canonical, Open Graph, and the Sitemap line

[#22](https://github.com/dexhunter/yanhua.ai/pull/22) set the homepage canonical URL to `https://yanhua.ai/` and added Open Graph tags. Research pages gained `meta description` and `og:description` from `why`, plus `og:title`, `og:url`, `og:type`, `og:locale`, a Twitter card, and `hreflang="x-default"` pointing at the Chinese page. `robots.txt` gained `Sitemap: https://yanhua.ai/sitemap.xml`.

## 2026-12-10 — Crawler-readable homepage, Article data, feed links, and the content-signal comments

[#23](https://github.com/dexhunter/yanhua.ai/pull/23) made the pages readable without JavaScript.

- `build` writes the newest edition into `index.html` between the `latest-edition` markers. The reader replaces that block after it loads.
- Research pages carry schema.org `Article` data and a dated `<time>` tag. Sitemap entries carry `lastmod` from the edition date. `og:image` was `assets/banner.png`. The homepage carries schema.org `WebSite` data. [#24](https://github.com/dexhunter/yanhua.ai/pull/24) points `og:image` at `assets/banner.jpg`.
- Feed item links point at `/research/<id>/zh.html`. Item ids stay `https://yanhua.ai/#<id>`, and the RSS guid is `isPermaLink="false"`. [#24](https://github.com/dexhunter/yanhua.ai/pull/24) limits each feed to the newest 60 cards.
- Cloudflare serves the committed `robots.txt` as written, so the content-signal comments that used to be prepended are now in the file, above the `Sitemap:` line. That commit set no crawler rules. [#24](https://github.com/dexhunter/yanhua.ai/pull/24) added them.

[#22](https://github.com/dexhunter/yanhua.ai/pull/22) had described those comments as something Cloudflare would prepend to the committed file. [#23](https://github.com/dexhunter/yanhua.ai/pull/23) put the comments in the committed file.

## 2026-12-10 — Shorter search titles, a lighter first load, crawler rules, and IndexNow

[#24](https://github.com/dexhunter/yanhua.ai/pull/24), merge commit [`2c5e2a4`](https://github.com/dexhunter/yanhua.ai/commit/2c5e2a4d8101c3b595a7757a95af1aea7b31faef).

- On a research page, `<title>` and the meta description are cut to what a search result shows: width about 60 and 160, a CJK character counting as two, at a word or punctuation break, then an ellipsis. The heading, the Open Graph title and description, and the Article headline and description keep the full text.
- `data/digests.js` holds the full edition list and the cards from the newest 7 editions. Older cards are the committed file `data/digests-archive.js`. The reader loads that file after the first paint. A link to a later page, or to a card that is not in the first file, waits for it before painting.
- `og:image` on the homepage and on research pages, and the Article `image`, are `assets/banner.jpg`. `assets/banner.png` remains for the README.
- Feeds carry the newest 60 cards. Item ids stay `https://yanhua.ai/#<id>`.
- `404.html` is the not-found page. It is marked `noindex` and links to the latest edition and the research archive.
- After a deploy from a push to `main`, the Pages workflow sends the homepage, the research archive, and both language URLs of the newest edition to IndexNow. The key file `1f3e590c6cbfc4f83996f08315c473e9.txt` is public by design. The step continues on error. A manual dispatch does not run it.
- `robots.txt` states rules between the content-signal comments and the `Sitemap:` line:

```
User-agent: *
Content-Signal: search=yes,ai-input=yes,ai-train=no
Allow: /
```

Search indexing is allowed. Using the pages as input to an AI answer is allowed. Training is not. `ai-input=yes` was set on purpose in [`af32113`](https://github.com/dexhunter/yanhua.ai/commit/af32113f2fca68213a39bc67c87afbce900da125), after the owner agreed to it. The first commit on the pull request had left `ai-input` unset.

## 2026-12-10 — Topic pages, a fixed topic list, and tests before a deploy

[#25](https://github.com/dexhunter/yanhua.ai/pull/25).

- A card uses only the topic ids listed in `tags` in `data/digests.json`. `check` and `append` reject any other tag. A new topic is added to that list first.
- The topics are `harness-search`, `co-evolution`, `verification`, `agentic-rl`, `embodied`, `memory-skills`, and `autoresearch`. Autoresearch (自动科研) became the seventh because 61 cards already carried the tag.
- 24 cards had tags outside the list. `harness` became `harness-search`, `skills` became `memory-skills`, `evaluation` became `verification`, and `autonomous-discovery` became `autoresearch`. Other tags outside the list were dropped where the card kept a listed topic. Four cards were left with none and were given the closest topic: `rebranch-retrospective-branching` and `care-grounded-rsi-customer-service` are `agentic-rl`; `language-models-rewrite-their-own-weights` and `cosmos-recursive-self-improvement-development-system` are `co-evolution`.
- Each topic has a page per language at `/research/topic/<tag>/zh.html` and `en.html`, linked from the archive and from every summary with that topic, and listed in the sitemap.
- A research page links up to five related summaries, chosen by shared topics and then by nearness in file order.
- Source links on research pages name the source: `Paper: arXiv:2610.00000`, `Code: owner/repo`, `X Post: @handle`, or the host name.
- The Pages workflow runs the tests after the build. A failing test stops the deploy.

## 2026-12-10 — Nothing the build writes is committed

[#27](https://github.com/dexhunter/yanhua.ai/pull/27).

- `index.html`, `data/digests.js`, `data/digests-archive.js`, `feed.xml`, and `feed.json` are gitignored, like `research/` and `sitemap.xml` before them. The Pages workflow builds all of them before each deploy. The daily job used to commit `data/digests.js`, the feeds, and `index.html` alongside `data/digests.json`; it now commits only `data/digests.json`.
- The homepage source is `index.template.html`. `build` writes `index.html` from it. Homepage edits go in the template.
- The `?v=` cache token is the newest edition id plus a hash of the cards, `assets/app.css`, `assets/app.js`, and `data/config.js`. It replaced a token that held the build time. The same inputs give the same files, and a build leaves `git status` clean.
- A clean checkout has no homepage until `build` has been run.
