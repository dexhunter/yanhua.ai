# Workflow

`data/digests.json` is the source of truth for editions and cards. There is no `digest.json` at the repository root. The page’s first file, `data/digests.js`, is `window.YANHUA_DIGESTS`: the full edition list and the cards from the newest 7 editions. Older cards are `window.YANHUA_DIGESTS_ARCHIVE` in the committed file `data/digests-archive.js`.

On 2026-12-10 the file held 48 editions and 344 cards, from `2026-10-22` through `2026-12-10`. Every edition `id` is the calendar date. `slot` is `""`. `label.zh` is that date and `label.en` is the same day as `10 Dec 2026`.

The site updates at 09:00 and 18:00 UTC+0. The daily email is one letter per reader for that date, in the one language they chose. The daily digest job runs `python3 scripts/send_newsletter_resend.py --send` once a day, around 18:00 UTC, after it publishes and syncs. It checks Resend broadcasts first, and the script's guard refuses a second send for the same day. `scripts/update_digest.py` does not look at the clock: the morning run is the first `append` of a date, and the evening run is a later `append` of the same date.

Both READMEs describe the CLI. [README.en.md](../README.en.md) also describes the research archive, the sitemap, and the tests. This page is the procedure checked against the scripts and `.github/workflows/pages.yml`.

## Edition file

`append` reads one JSON file. The path in the READMEs, `editions/2026-10-28.json`, is an example. The repository has no `editions/` directory.

```json
{
  "edition": {
    "id": "2026-10-28",
    "date": "2026-10-28",
    "slot": "",
    "label": {"zh": "2026-10-28", "en": "28 Oct 2026"}
  },
  "items": [
    {
      "id": "unique-slug",
      "edition": "2026-10-28",
      "tags": ["harness-search"],
      "title": {"zh": "……", "en": "……"},
      "short_title": {"zh": "短标题", "en": "Short title"},
      "what": {"zh": "一句问题。", "en": "One sentence on the problem."},
      "how": {"zh": "一两句机制。", "en": "One or two sentences on the mechanism."},
      "why": {"zh": "一句结论。", "en": "One sentence stating the conclusion."},
      "metric": {"zh": "……", "en": "……"},
      "pills": [{"zh": "指标", "en": "Metric", "value": "1.0", "tone": "up"}],
      "arxiv": "2610.00000",
      "authors": "Name et al.",
      "handle": "@someone",
      "links": [
        {"zh": "论文", "en": "Paper", "url": "https://arxiv.org/abs/2610.00000"},
        {"zh": "X 原帖", "en": "X Post", "url": "https://x.com/someone/status/1"}
      ]
    }
  ]
}
```

`why` is the sentence at the top of the card. `what` is the problem. `how` is the mechanism and the evidence. `pills[].tone` is `up`, `down`, or `flat`. 19 older pills carry `neutral`, which `assets/app.css` does not style. `pills[].value` may be a string or `{"zh", "en"}`.

`short_title` is optional. The daily digest job may write it. Each language is a short title for search results. When that language's value is non-empty, the research page's `<title>` uses it. When the field or that language is absent, `<title>` is the shortened `title`. The visible heading stays the full `title`. If the field is present, `check` requires a non-empty `zh` and `en`. Existing cards omit it.

`tags` holds topic ids. The seven topics are listed in `tags` at the top of `data/digests.json`: `harness-search`, `co-evolution`, `verification`, `agentic-rl`, `embodied`, `memory-skills`, and `autoresearch`. The reader filters on them and each one has a topic page. A card may use only those ids. To use a new one, add it to that list first, with a `zh` and an `en` label.

## Append

```bash
python3 scripts/update_digest.py append path/to/edition.json
python3 scripts/update_digest.py append path/to/edition.json --replace-edition
```

`append` canonicalizes the edition, merges it, validates, writes `data/digests.json`, then runs the same build as `build`.

Canonical form:

- The date is `YYYY-MM-DD`, taken from `date`, or from an `id` that is itself a date.
- An id such as `2026-10-28-morning` or `2026-10-28-evening` becomes `2026-10-28`.
- `slot` is cleared.
- A label that is empty, or that contains `早间版`, `晚间版`, `Morning`, or `Evening`, is replaced with the plain date (`2026-10-28` / `28 Oct 2026`).

Merge:

- A date that is not already an edition is inserted at the front of `editions`, and its cards are inserted at the front of `items`. That is the 09:00 append: it creates the edition. A missing older date is also inserted at the front. The file is not re-sorted by date.
- A date that already exists stays where it is. The new cards are placed in front of the cards already on that date. That is the 18:00 append.
- An item `id` that already exists is replaced by the incoming card and listed with the cards just appended. A second run of the same file does not create a second card.
- `--replace-edition` drops every previous card for that date and keeps only the incoming list.

## Validation

```bash
python3 scripts/update_digest.py check
```

`check` only reads `data/digests.json`. Success prints `ok` and exits 0. `build` and `append` run the same checks before they write.

`scripts/update_digest.py` rejects a document when:

- there is no edition
- an item has no `id`, or two items share an `id`
- `item.edition` is not an edition `id`
- `title`, `what`, `how`, `why`, or `metric` lacks a non-empty `zh` or `en`
- `short_title` is present but is not an object with a non-empty `zh` and `en`
- `what` or `why` is not exactly one sentence, or `how` is not one or two sentences, in either language
- `tags` is empty
- a tag is not one of the topic ids in the document's `tags` list
- the card has no paper, repository, post, or other source link
- no link matches `https://x.com/<handle>/status/<id>` or the `twitter.com` form of that URL

A sentence boundary is `。！？` or `.` `!` `?`. A dot between digits (`1.5`) is not a boundary. A dot after a digit counts when it is at the end of the text or before whitespace.

`scripts/build_research.py` also requires every item `id` to be a unique URL-safe slug: one leading letter or digit, then only letters, digits, `_`, and `-`. Topic ids must have the same form.

## Build

```bash
python3 scripts/update_digest.py build
```

`build` validates, then writes the outputs below. On this dataset it prints `built 344 cards, 48 editions`.

### Files the build rewrites and that are committed

| Path | What `build` writes |
| --- | --- |
| `data/digests.js` | `window.YANHUA_DIGESTS`: every edition, the cards from the newest 7 (`RECENT_EDITIONS`), and an `archive` pointer at the older file. Compact JSON. |
| `data/digests-archive.js` | `window.YANHUA_DIGESTS_ARCHIVE`: the cards outside those 7 editions. Compact JSON. |
| `feed.xml` | RSS 2.0 feed of the newest 60 cards (`FEED_ITEMS`) |
| `feed.json` | JSON Feed 1.1 of those same 60 cards |
| `index.html` | The block between `<!-- latest-edition:start -->` and `<!-- latest-edition:end -->`, and a new `?v=` token on `/assets/app.css`, `/assets/app.js`, `/data/config.js`, and `/data/digests.js` |

On 2026-12-10 the first file held 32 cards and the archive held 312. The edition list in the first file is still all 48 dates. `archive.src` is `/data/digests-archive.js?v={token}` and `archive.count` is the number of older cards. `index.html` loads `digests.js` only. The reader loads the archive script from that `src`.

The cache token is `{newest edition id}-{hash}` in the form `2026-12-10-cbb797eb0276`. The hash is the first 12 hex digits of a SHA-256 over the digest, `assets/app.css`, `assets/app.js`, and `data/config.js`. The same inputs give the same token and the same files, so a second build changes nothing. The token changes when a card or one of those assets changes. The same token is written into `archive.src`.

### Files the build creates and git ignores

`.gitignore` ignores `/research/` and `/sitemap.xml`. They are recreated by the Pages workflow before the artifact is uploaded.

| Path | What it is |
| --- | --- |
| `research/index.html` | Archive index, Chinese and English titles for every card |
| `research/<id>/zh.html` | Chinese summary |
| `research/<id>/en.html` | English summary |
| `research/topic/<tag>/zh.html` | Chinese page for one topic |
| `research/topic/<tag>/en.html` | English page for one topic |
| `research/.generated-pages.json` | Manifest of paths this generator owns |
| `sitemap.xml` | Sitemap for the homepage, the archive, every summary, and every topic page |

The generator deletes a previous page only when its path is in that manifest and the new build no longer emits it. Any other file under `research/` is left in place. If a path it wants to write already exists and is not in the manifest, the build stops. A symlink at `research/`, the manifest, `sitemap.xml`, or a page path also stops the build.

`robots.txt` and `404.html` are committed. The build does not write them.

### Homepage, research pages, sitemap, feeds

The latest-edition block is plain HTML: the site title and description, then each card of the newest edition. The Chinese title links to `/research/<id>/zh.html` and the English title links to `/research/<id>/en.html`. Each side shows that language's `why`. `assets/app.js` replaces the contents of `#stage`, which holds this block, when the reader loads.

Each research page has Open Graph tags taken from the full `why`, `hreflang` alternates for `zh`, `en`, and `x-default` (the Chinese page), schema.org `Article` data (the full headline and description, language, url, `image`, `datePublished` from the edition date, sources, and the card's `authors` as `creditText` on the paper), and a `<time datetime="YYYY-MM-DD">`. On a card page, `<title>` is that language's `short_title` when the card has a non-empty one, and otherwise the title is shortened for a search result: about 60 width units, a CJK character counting as two, cut at a space or at `，。；：、` when that break sits in the last 40 percent of the cut, then an ellipsis. The meta description is shortened the same way, to about 160. Topic pages have no `short_title`, so their `<title>` is always that shortened form. The heading and the Open Graph title and description keep the full text. `og:image` and the Article `image` are `https://yanhua.ai/assets/banner.jpg`. `assets/banner.png` stays in the README. The Chinese page's reader link is `/#<id>`. The English page's reader link is `/?lang=en#<id>`. A hash opens the flash-card deck unless the URL also has `mode=reader`.

Under the byline a research page links its topics. After the sources it links up to five related summaries: the cards that share the most topics with it, and among equals the nearest in file order. A card that shares no topic is not listed. Each source link names what it points at, after the label from the card: `Paper: arXiv:2610.00000`, `Code: owner/repo`, `X Post: @handle`, or the site's host name for any other link. The Chinese page joins them with `：`.

Each topic has `/research/topic/<tag>/zh.html` and `/research/topic/<tag>/en.html`. The page lists every card with that topic, in file order (newest first), each with its edition date and its `why`, and links to the other topics. The two languages are `hreflang` alternates and `x-default` is the Chinese page. The archive index links every topic in both languages. A topic with no cards gets no page.

The reader paints from the newest 7 editions, then loads `digests-archive.js`. A link with `page` greater than 1, or a hash that is not already one of those cards, waits for the archive before the first paint.

`sitemap.xml` lists `https://yanhua.ai/`, `https://yanhua.ai/research/index.html`, every summary, and every topic page. A summary's `lastmod` is its edition date. A topic page's is the date of its newest card. The homepage and the archive use the newest edition date.

The feeds carry the newest 60 cards, in file order. Each item:

- RSS `<link>` and JSON Feed `url` are `https://yanhua.ai/research/<id>/zh.html`.
- RSS `<guid isPermaLink="false">` and JSON Feed `id` stay `https://yanhua.ai/#<id>`, the previous reader address, so a feed reader does not treat an existing card as new.
- The summary is `why` in Chinese. The HTML body is the Chinese and English takeaway, problem, and mechanism, plus source links.
- `pubDate` / `date_published` is the edition date at 12:00 UTC plus one minute for each card already emitted from that edition, in file order. Append clears `slot`, and an empty slot stamps noon UTC. The script still maps `morning` to 09:00 UTC and `evening` to 18:00 UTC if a slot were set. Current editions all have an empty slot. The largest edition in the file has 11 cards, so the minute offset stays inside the hour.

A real `@handle` in prose becomes a link to `https://x.com/<handle>`, or to that card's status URL when the handle matches one. `[@handle](https://x.com/handle)` is reduced to `@handle` and then linked. `PR@1`, `pass@1`, `Best@1`, an email address, and a bare `@1` stay text.

The copy-link control on a card writes `https://yanhua.ai/?mode=deck#<id>`, and `https://yanhua.ai/?mode=deck&lang=en#<id>` when the page is in English. Email titles use `https://yanhua.ai/?mode=deck#<id>`.

## Tests

```bash
python3 -m unittest discover -s tests
```

The suite is `tests/test_research.py` (19 tests): escaping, mentions, Open Graph, Article data, sitemap `lastmod`, the `Content-Signal` lines in `robots.txt`, the `noindex` not-found page, shortened search titles, an optional per-card short title, the 7-edition split and the 60-card feeds, named sources, topic pages and related summaries, the unknown-tag check, the homepage canonical URL, slug checks, feed links, an append that builds in a temporary directory, and a sample edition with one short title and one cut title that still passes check, build, and the suite.

`test_actual_dataset_languages_alternates_and_feeds` reads `research/<id>/zh.html` and `research/<id>/en.html` for every card. Those files are gitignored, so a clean checkout raises `FileNotFoundError` for that one test until `build` has been run. `test_topic_pages_related_cards_and_their_links` reads the generated `sitemap.xml` and errors the same way. After `build` on this tree, all 19 tests pass, and the build leaves the committed files as they were.

## Pages

`.github/workflows/pages.yml` runs on every push to `main` and on `workflow_dispatch`. The manual input is `send_newsletter` ("Email the latest edition through Resend"), default false. It is only a fallback. The workflow has no schedule. Concurrency group `pages` does not cancel an in-progress run.

1. Check out the repository.
2. Run `python3 scripts/update_digest.py build`.
3. Run `python3 -m unittest discover -s tests`. A failing test stops the run before anything is uploaded.
4. Upload the repository root as the Pages artifact and deploy it. The upload includes the `research/` tree and `sitemap.xml` just generated.
5. On a push to `main`, after the deploy, POST the newest edition's URLs to `https://api.indexnow.org/indexnow`. The list is `https://yanhua.ai/`, `https://yanhua.ai/research/index.html`, and `/research/<id>/zh.html` plus `/research/<id>/en.html` for every card whose edition is `editions[0]`. The key is the public file `1f3e590c6cbfc4f83996f08315c473e9.txt` at the repository root, and `keyLocation` is that file on `https://yanhua.ai/`. The step is `continue-on-error`, so a failure does not fail the deploy. A manual dispatch does not run it.
6. On a push to `main`, delete remote branches named `cursor/…` or `build-trigger-…` when they are the head of a closed or merged pull request, or when their commits are already contained in `main`. The head of an open pull request is kept.
7. Run `python3 scripts/send_newsletter_resend.py --sync-only`, except when this run is a manual dispatch with `send_newsletter` checked.
8. On that manual dispatch, run `python3 scripts/send_newsletter_resend.py --send` instead of the sync-only step. `--send` syncs and then sends. The script's guard refuses a second send for the same day.

A push to `main` publishes the site, notifies IndexNow, and syncs subscribers. It does not send the day's email. The daily digest job runs `python3 scripts/send_newsletter_resend.py --send` once a day, around 18:00 UTC, after it publishes and syncs, and only after checking Resend broadcasts.

GitHub Pages serves the repository root. `CNAME` is `yanhua.ai`. `.nojekyll` is present so Pages does not run Jekyll. `404.html` is the not-found page. It is marked `noindex` and links to the latest edition and the research archive.

The committed `robots.txt` is what is served. The content-signal comments come first. Then:

```
User-agent: *
Content-Signal: search=yes,ai-input=yes,ai-train=no
Allow: /
```

Then `Sitemap: https://yanhua.ai/sitemap.xml`. Search indexing is allowed, using the pages as input to an AI answer is allowed, and training is not. `ai-input=yes` was set on purpose. The homepage canonical URL is `https://yanhua.ai/`. `index.html` carries Open Graph tags, `og:image` `https://yanhua.ai/assets/banner.jpg`, and schema.org `WebSite` data. The archive is linked from the homepage at `/research/index.html`.

## Newsletter

Readers pick one email language in the subscribe dialog: 中文 or English. The default is the language of the page. The form `POST`s `{email, lang, source}` to <https://subscribe.yanhua.ai>. The worker in `scripts/cloudflare-resend-worker.js` is that host.

`lang` is stored as the Resend contact property `lang` (`en` or `zh`; any other value is stored as `zh`). The contact is kept in the General segment and in exactly one language segment:

| Segment | Id | Name |
| --- | --- | --- |
| General | `0f2fbb4e-3333-43c1-a0d2-16c69a7c3003` | the audience in `data/config.js` |
| English | `a1431dc1-2c68-4154-a9c5-db6a941f2b52` | Email language: English |
| 中文 | `a587e8b8-f849-47ae-9e63-e58eca856083` | Email language: 中文 |

`RESEND_SEGMENT_EN` and `RESEND_SEGMENT_ZH` override the language segment ids. A contact with no stored language is Chinese. The welcome email uses the chosen language. `RESEND_API_KEY` lives on the worker and in GitHub Actions. It is not in the static site.

```bash
python3 scripts/send_newsletter_resend.py --preview /tmp/daily_email_preview.html
python3 scripts/send_newsletter_resend.py --preview /tmp/daily_email_preview.html --date 2026-10-27
python3 scripts/send_newsletter_resend.py --preview /tmp/daily_email_en.html --lang en
python3 scripts/send_newsletter_resend.py --sync-only
python3 scripts/send_newsletter_resend.py --send --dry-run
python3 scripts/send_newsletter_resend.py --send --date 2026-10-27
```

`--preview` writes the HTML and a sibling `.txt` file. It does not call Resend and does not need a key. The default language is Chinese. The default date is the newest edition's date.

`--sync-only` reads GitHub issues labeled `subscribe` (a `lang: en` or `lang: zh` line in the issue, otherwise Chinese) and adds an address only when Resend does not already have it. Creating a contact is an upsert, so posting an existing address again would undo an unsubscribe. Sync then puts every contact in exactly one language segment. It sends no mail.

`--send` syncs, renders the date once in Chinese and once in English, and creates one broadcast per language to that language's segment. A language with no active subscribers is skipped.

Senders, overridable with `RESEND_FROM_ZH` and `RESEND_FROM_EN`:

- 中文: `演化日报 <digest@yanhua.ai>`, subject `演化日报 · 2026-11-11 · 9 篇`
- English: `Yanhua Daily <digest@yanhua.ai>`, subject `Yanhua Daily · 11 Nov 2026 · 9 papers`

Reply-to is `digest@yanhua.ai`. If the domain is not verified, the sender falls back to `onboarding@resend.dev`. If `RESEND_API_KEY` is unset, `--sync-only` and `--send` print a message and exit 0, so a Pages deploy is not marked failed.

### Guard against a second send

Before it creates a broadcast, `--send` lists broadcasts from Resend, up to five pages of 100. If that list cannot be loaded, it refuses to send. For each language it skips the send when a broadcast that is still live matches any of these:

1. The name starts with `yanhua {edition-date} {lang} ` (the name this script writes).
2. The segment is General and the name starts with `Yanhua Daily · {D Mon YYYY}` for that edition date (an older all-readers broadcast).
3. `created_at` is the current UTC date, and the segment is that language's segment or General.

Broadcasts whose status is `failed`, `canceled`, or `cancelled` do not count. The name checks use the edition date. The third check uses the UTC date of the send, so a broadcast already created today to that segment or to General also blocks a send, including a send of a different edition date.

`--send --dry-run` syncs, runs this guard, and creates no broadcast.
