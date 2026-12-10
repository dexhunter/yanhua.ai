# Decisions

Full log: [docs/decisions.md](https://github.com/dexhunter/yanhua.ai/blob/main/docs/decisions.md).

These are in `main`. Open pull requests are not included.

- Cards are the git file `data/digests.json`. The site has no content database for editions. ([#6](https://github.com/dexhunter/yanhua.ai/pull/6))
- The reader has no mark-read control and no bookmark control. ([#11](https://github.com/dexhunter/yanhua.ai/pull/11))
- A card link is `https://yanhua.ai/?mode=deck#<id>`. ([#20](https://github.com/dexhunter/yanhua.ai/pull/20))
- `README.md` is Chinese. `README.en.md` is English. ([#13](https://github.com/dexhunter/yanhua.ai/pull/13))
- One email language per subscriber. ([6eeaba8](https://github.com/dexhunter/yanhua.ai/commit/6eeaba8b098e78ba49f80f00c63ee8241c68e716), 2026-11-11)
- Times are written as 09:00 and 18:00 UTC+0. ([#14](https://github.com/dexhunter/yanhua.ai/pull/14))
- One edition per date. The morning append creates it. The evening append prepends. ([#16](https://github.com/dexhunter/yanhua.ai/pull/16))
- Real `@handle` mentions are links. `PR@1`, `pass@1`, and `Best@1` stay text. ([#9](https://github.com/dexhunter/yanhua.ai/pull/9))
- Bilingual static research archive and sitemap, generated at deploy and gitignored. ([#21](https://github.com/dexhunter/yanhua.ai/pull/21))
- Homepage canonical URL, Open Graph tags, and a `Sitemap:` line in `robots.txt`. ([#22](https://github.com/dexhunter/yanhua.ai/pull/22))
- Crawler-readable homepage, Article data, sitemap `lastmod`, feed links to `/research/<id>/zh.html` with the old ids kept, and the content-signal comments restored in `robots.txt`. ([#23](https://github.com/dexhunter/yanhua.ai/pull/23))
- Shorter search titles, newest 7 editions in `data/digests.js` with older cards in `data/digests-archive.js`, `og:image` `assets/banner.jpg`, feeds of the newest 60 cards, `404.html` marked `noindex`, and IndexNow after a deploy from `main`. `robots.txt` allows search and AI answers and refuses training: `Content-Signal: search=yes,ai-input=yes,ai-train=no` with `Allow: /`. `ai-input=yes` was set on purpose. ([#24](https://github.com/dexhunter/yanhua.ai/pull/24))
- Cards use only the seven topic ids in `tags`; `check` rejects any other. Each topic has a page in both languages, research pages link related summaries and name their sources, and the Pages workflow runs the tests before it deploys. ([#25](https://github.com/dexhunter/yanhua.ai/pull/25))
- Nothing the build writes is committed. The homepage source is `index.template.html`, and the cache token is a hash of the content. ([#27](https://github.com/dexhunter/yanhua.ai/pull/27))
- The daily send is one run a day, in the evening.
