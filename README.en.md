<div align="center" id="readme-top">

<a href="https://yanhua.ai"><img src="assets/banner.png" alt="演化日报 · yanhua.ai — Where agents rewrite their own harnesses" width="100%"></a>

<p align="center">
  <a href="https://yanhua.ai"><img src="https://img.shields.io/badge/Live_Site-yanhua.ai-8e2f27?style=for-the-badge" alt="Live Site"></a>
  <a href="https://yanhua.ai"><img src="https://img.shields.io/badge/Cadence-09%3A00%20%26%2018%3A00%20UTC%2B0-1b1714?style=for-the-badge" alt="09:00 &amp; 18:00 UTC+0"></a>
  <a href="https://yanhua.ai"><img src="https://img.shields.io/badge/Daily_Email-Resend%20%C2%B7%20%E6%AF%8F%E6%97%A5%E5%90%88%E8%BE%91-14633c?style=for-the-badge" alt="Resend · 每日合辑"></a>
  <a href="https://yanhua.ai/feed.xml"><img src="https://img.shields.io/badge/RSS_/_Atom-feed.xml-b85d19?style=for-the-badge" alt="RSS / Atom"></a>
  <a href="https://yanhua.ai/data/digests.json"><img src="https://img.shields.io/badge/JSON_Feed-digests.json-1e4e79?style=for-the-badge" alt="JSON Feed"></a>
</p>

[Live Reader](https://yanhua.ai) · [Flash-Card Deck](https://yanhua.ai/#deck) · [RSS Feed](https://yanhua.ai/feed.xml) · [Digest JSON](https://yanhua.ai/data/digests.json) · [Docs](docs/README.md) · [简体中文](README.md)

</div>

<br>

## ❯❯ What is Yanhua Daily

**Yanhua Daily** (演化日报) is a bilingual research daily at [yanhua.ai](https://yanhua.ai). It follows agents that rewrite their own harnesses, with an edition at 09:00 and another at 18:00 UTC+0. The site defaults to Simplified Chinese. English is the same edition behind one toggle.

Each card opens with one sentence you can finish: what improved, by how much, and why the mechanism holds. The problem, the method, and the checkable numbers come after that. Sources resolve to the paper, the repository, or the original post.

GitHub Pages serves the repository root. `CNAME` is `yanhua.ai`, and `.nojekyll` keeps Pages from processing the files.

## ❯❯ Core Coverage

The daily reads papers, repositories, and posts along four lines. The on-site filters are finer: `harness-search`, `co-evolution`, `verification`, `agentic-rl`, `embodied`, `memory-skills`, and `autoresearch`. Those tags still sit inside the table below.

| **Agent Harness Search** | **Recursive Self-Improvement (RSI)** |
| --- | --- |
| Search, rewrite, and move the harness itself: prompts, tools, skills, the execution membrane, and rollbackable adapters. The weights can stay fixed. | The system uses its own runs to change how the next round works. The evolution is in the loop, not only in a single training job. |
| **Verification & Anti-Reward-Hacking** | **Self-Evolving Code & Embodied Agents** |
| The verifier stays apart from the proposer. A gap in the scorer gets exploited immediately, so the check cannot belong to the thing being optimized. | Code agents and robots turn today's failures into the next plan, skill, or recovery rule, without retraining the weights for every venue. |

## ❯❯ Three-Part Card Anatomy

<p align="center">
  <img src="assets/banner.svg" alt="Card anatomy specimen: one-sentence takeaway, tabular metrics, problem and mechanism, then arXiv, GitHub, and X" width="100%">
</p>

<p align="center"><em>How a card is read: one sentence, then a metric table, then the problem and the mechanism. Sources land on arXiv, GitHub, and X.</em></p>

A card is not a retelling of a tweet. `why`, `what`, and `how` come from reading the paper or the repository. `why` is one sentence, `what` is one sentence, and `how` is at most two.

### ❯ 1-Sentence Takeaway

The conclusion sits at the top, in `why`. It states the result and the reason in ordinary language. The metric table (`pills`) follows immediately. Figures are monospaced tabular numerals. Movement uses green for gains and red for drops, with a tone of `up`, `down`, or `flat`. A `value` may be a string or `{ "zh", "en" }`.

### ❯ Problem & Mechanism

`what` is the problem and the setup. `how` is the mechanism and the evidence. Both have to survive a return to the source, not stop at the quote-tweet. In the reader they sit in two columns. On a flash card, the front keeps the conclusion and the numbers. The back is these two passages.

### ❯ arXiv / GitHub / X

Every card can be opened through to a paper, a repository, an article, or the original post. `arxiv` opens `https://arxiv.org/abs/…`, `repo` opens GitHub, and `handle` plus post links open X.

An `@handle` in the prose becomes a link to `https://x.com/<handle>`. Metric tokens stay text, so they are not treated as mentions: `PR@1`, `pass@1`, and `Best@1` remain as written. Email addresses and a bare `@1` are left alone too.

## ❯❯ Reading Surfaces & Feeds

### ❯ Reader Stream

Editions run down the page. The header filters by edition and topic, and searches titles, arXiv ids, authors, and handles. `?lang=zh` or `?lang=en` sets the language. The palette is "Indigo soft": light is white cards on lavender-grey `#f3f3f9` with an indigo accent `#4f46b8`, dark is a cool indigo-grey; no cream or warm paper tones.

### ❯ 3D Flip Flash-Cards

Switch the header to **Deck**. The card flips on the Y axis. The front is the title, the one-sentence conclusion, and the metrics. The back is the problem and the mechanism. `Space` or `Enter` flips. `J` / `K` or `←` / `→` moves between cards. There is no account, and the browser does not store read or saved state.

### ❯ Evening Combined Email

Each evening, that day's edition goes out through Resend: one email per reader per day, in one language only. The page keeps one edition per date and prepends to it at 09:00 and 18:00 UTC+0. Readers pick their email language (中文 or English, defaulting to the page language) in the subscribe dialog. English mail comes from `Yanhua Daily <digest@yanhua.ai>` with a subject like `Yanhua Daily · 11 Nov 2026 · 9 papers`; Chinese mail comes from `演化日报 <digest@yanhua.ai>` with a subject like `演化日报 · 2026-11-11 · 9 篇`. Body, link labels and footer use only the chosen language. There is no permanent subscribe button. Near the end of the page, a small dialog opens with `dialog.show()` in the bottom-right corner and does not cover the reading. The form `POST`s `{email, lang, source}` to [https://subscribe.yanhua.ai](https://subscribe.yanhua.ai), with `lang` set to `zh` or `en`. The Worker stores it as the Resend contact property `lang` and keeps the contact in exactly one language segment (`Email language: 中文` or `Email language: English`). Older subscribers with no stored language get Chinese. `RESEND_API_KEY` lives only on the Worker and in GitHub Actions.

A normal Pages deploy only syncs GitHub issues labeled `subscribe`. To send mail, run the workflow by hand and check “Email the latest edition through Resend”.

### ❯ RSS / JSON

- RSS / Atom: <https://yanhua.ai/feed.xml>
- JSON Feed: <https://yanhua.ai/feed.json>
- Raw dataset: <https://yanhua.ai/data/digests.json>

Feed entries lead with the one-sentence conclusion and linkify a safe `@handle`.

## ❯❯ Repository & CLI Workflow

The canonical dataset is `data/digests.json`. The page reads the same document as `data/digests.js`. There is no separate `digest.json` at the repository root. The Cloudflare Worker behind the subscribe dialog is `scripts/cloudflare-resend-worker.js`, deployed at `https://subscribe.yanhua.ai`.

The procedure and the decision log are in [docs/](docs/README.md): [workflow](docs/workflow.md), [decisions](docs/decisions.md). The short guide for coding agents is [AGENTS.md](AGENTS.md).

| Path | Role |
| --- | --- |
| `data/digests.json` | Bilingual source of editions and cards |
| `data/digests.js` | Built, not committed: the newest 7 editions for the page's first load |
| `data/digests-archive.js` | Built, not committed: the older cards, which the page loads after its first paint |
| `scripts/update_digest.py` | Validate, then build `index.html`, the page data, RSS, the JSON Feed, the research archive, and the sitemap |
| `scripts/send_newsletter_resend.py` | Render that day's edition once in Chinese and once in English, and broadcast each to its language segment with Resend |
| `scripts/cloudflare-resend-worker.js` | Cloudflare Worker behind the corner subscribe dialog |
| `feed.xml` / `feed.json` | Built, not committed: public feeds |
| `index.template.html` · `assets/` · `data/config.js` | Page source (the build writes `index.html` from it), styles, and subscribe endpoint config |

Validate, then build:

```bash
python3 scripts/update_digest.py check && python3 scripts/update_digest.py build
```

`check` only validates. `build` validates again, then writes the page data, feeds, bilingual research archive, and `sitemap.xml`. The archive is linked from the homepage and works without JavaScript; each item has `/research/<id>/zh.html` and `/research/<id>/en.html` pages. Everything the build writes is git-ignored and recreated by the Pages workflow before upload: `index.html`, `data/digests.js`, `data/digests-archive.js`, the feeds, `research/`, and `sitemap.xml`. Run `build` once before opening the page locally. Building twice gives the same files. Only previously generated research files listed in `research/.generated-pages.json` are removed when an item disappears; unrelated files are preserved, and an untracked path collision aborts the build. Item IDs must be unique URL-safe slugs. A card may only use tags listed in `tags`; `check` and `append` reject any other, so add a new topic to `tags` first. The Pages workflow runs the tests after the build and does not deploy if they fail. Each research page carries a description and Open Graph tags taken from its one-sentence conclusion, and Chinese is the `x-default` language. Each topic in `tags` gets `/research/topic/<tag>/zh.html` and `en.html`, listing its cards newest first; the archive and every research page link to them. A research page also links up to five related cards (the ones sharing the most topics, nearest in date first), and its source links name what they point at, as in `Paper: arXiv:2610.00000`. Each research page also carries schema.org `Article` data and a dated `<time>` tag, and the sitemap gives each page its edition date. The build writes `index.html` from `index.template.html`, with the latest edition between the `latest-edition` markers, so the homepage has readable text before the reader loads. Feed items link to the research pages and keep their old `https://yanhua.ai/#<id>` ids. The committed `robots.txt` is served as it is: the content-signal comments, then `Content-Signal: search=yes,ai-input=yes,ai-train=no` and `Allow: /` for every crawler, then the `Sitemap:` line. The `<title>` and meta description of a research page are cut to what a search result shows (about 60 and 160 characters, at a word or punctuation break); the page heading and the Open Graph tags keep the full text. The feeds carry the newest 60 cards. `404.html` is the not-found page. After each deploy from `main`, the Pages workflow sends the newest edition's URLs to IndexNow; the key is the `.txt` file at the repository root, and it is public by design. Run the focused checks with `python3 -m unittest discover -s tests -v`. Each date is one edition, and its `id` is the date. An id like `2026-10-28-morning` or `2026-10-28-evening` is folded into `2026-10-28`. The 09:00 append creates the edition. The 18:00 append prepends new cards and keeps the cards already filed that morning. Appending an existing card `id` updates that card. `--replace-edition` overwrites the whole date.

```bash
python3 scripts/update_digest.py append editions/2026-10-28.json
```

A new date is inserted at the front.

Mail:

```bash
python3 scripts/send_newsletter_resend.py --preview /tmp/daily_email_preview.html
python3 scripts/send_newsletter_resend.py --preview /tmp/daily_email_preview.html --date 2026-10-27
python3 scripts/send_newsletter_resend.py --preview /tmp/daily_email_en.html --lang en
python3 scripts/send_newsletter_resend.py --send --dry-run
python3 scripts/send_newsletter_resend.py --sync-only
python3 scripts/send_newsletter_resend.py --send --date 2026-10-27
```

`--preview` writes the HTML locally, does not call Resend, and does not need a key. Without `--date`, the date is the newest edition's date. `--preview` renders Chinese by default; add `--lang en` for English. `--send` syncs the list, then creates one broadcast per language, each sent only to that language's segment. Before sending it checks Resend and skips a language that already has a broadcast for that day (or an older all-readers broadcast from the same day), so a re-run never sends twice. `--send --dry-run` syncs and checks without sending. `--sync-only` syncs and does not send. Until the domain is verified, the sender falls back to `onboarding@resend.dev`.

<p align="center">
  <a href="#readme-top"><img src="https://img.shields.io/badge/-Back_to_top-1b1714?style=flat-square" alt="Back to top"></a>
</p>
