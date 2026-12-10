"""Regression tests for static research generation and digest integration."""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_research


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class StaticResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dataset = json.loads((ROOT / "data/digests.json").read_text(encoding="utf-8"))
        cls.item = dataset["items"][0]
        cls.edition = next(e for e in dataset["editions"] if e["id"] == cls.item["edition"])
        cls.doc = {"tags": dataset["tags"], "editions": [cls.edition], "items": [cls.item]}

    def test_escape_safe_sources_and_bilingual_metadata(self):
        item = copy.deepcopy(self.item)
        item["title"]["en"] = '<script>alert("x")</script> & title'
        item["why"]["en"] = 'A & B < C'
        item["links"] = [{"url": "javascript:alert(1)", "en": "bad"}, {"url": 'https://example.org/?a=1&b=2', "en": '<Original>'}]
        item.pop("arxiv", None)
        item.pop("repo", None)
        output = build_research.article(item, self.edition, "en")
        doc = Links()
        doc.feed(output)
        self.assertNotIn('<script>', output)
        self.assertIn('&lt;script&gt;', output)
        self.assertIn('A &amp; B &lt; C', output)
        self.assertNotIn('javascript:', output)
        hrefs = [attrs.get("href") for tag, attrs in doc.tags if tag == "a"]
        self.assertIn('https://example.org/?a=1&b=2', hrefs)
        rel = [attrs for tag, attrs in doc.tags if tag == "link"]
        self.assertIn({'rel': 'alternate', 'hreflang': 'zh', 'href': f'https://yanhua.ai/research/{item["id"]}/zh.html'}, rel)
        self.assertIn({'rel': 'canonical', 'href': f'https://yanhua.ai/research/{item["id"]}/en.html'}, rel)
        zh = build_research.article(item, self.edition, "zh")
        self.assertIn(f'hreflang="en" href="https://yanhua.ai/research/{item["id"]}/en.html"', zh)
        self.assertNotIn('javascript:', zh)

    def test_inline_mentions_and_attribution(self):
        rendered = build_research.inline_text('Text [@ashfold](https://x.com/ashfold?a=1&b=2) <script>')
        self.assertEqual(rendered, 'Text <a href="https://x.com/ashfold?a=1&amp;b=2" rel="noopener noreferrer">@ashfold</a> &lt;script&gt;')
        for destination in ('javascript:alert', '//example.com/x', 'https://user:pass@example.com/', 'https://example.com/\\evil', 'https://example.com/"onmouseover="x'):
            rendered = build_research.inline_text(f'[@alice]({destination})')
            self.assertEqual(rendered, '@alice', destination)
        self.assertEqual(build_research.inline_text('PR@1 user@example.com [@bad-name](https://x.com/x)'), 'PR@1 user@example.com [@bad-name](https://x.com/x)')
        item = copy.deepcopy(self.item)
        item['authors'] = 'Alice & Bob'
        en = build_research.article(item, self.edition, 'en')
        zh = build_research.article(item, self.edition, 'zh')
        self.assertIn('Summary by Yanhua Daily', en)
        self.assertIn('Source authors: Alice &amp; Bob', en)
        self.assertIn('演化日报摘要', zh)
        self.assertIn('原文作者：Alice &amp; Bob', zh)

    def test_all_embedded_mentions_render_in_their_fields(self):
        dataset = json.loads((ROOT / 'data/digests.json').read_text(encoding='utf-8'))
        editions = {edition['id']: edition for edition in dataset['editions']}
        occurrences = 0
        for item in dataset['items']:
            for lang in ('zh', 'en'):
                page = build_research.article(item, editions[item['edition']], lang)
                for field in ('title', 'why', 'what', 'how', 'metric'):
                    value = item[field][lang]
                    for match in build_research.INLINE_MENTION.finditer(value):
                        occurrences += 1
                        url = build_research.safe_url(match.group(2))
                        self.assertIsNotNone(url, (item['id'], lang, field))
                        anchor = build_research.inline_text(match.group(0))
                        self.assertIn(anchor, build_research.inline_text(value))
                        self.assertIn(build_research.inline_text(value), page)
        self.assertGreater(occurrences, 0)

    def test_description_preview_tags_and_default_language(self):
        item = copy.deepcopy(self.item)
        item['why']['en'] = 'Gain by [@alice](https://x.com/alice) & "quoted" <b>'
        doc = Links()
        doc.feed(build_research.article(item, self.edition, 'en'))
        meta = {attrs.get('name') or attrs.get('property'): attrs['content'] for tag, attrs in doc.tags if tag == 'meta' and 'content' in attrs}
        self.assertEqual(meta['description'], 'Gain by @alice & "quoted" <b>')
        self.assertEqual(meta['og:description'], meta['description'])
        self.assertEqual(meta['og:title'], item['title']['en'])
        self.assertEqual(meta['og:url'], f'https://yanhua.ai/research/{item["id"]}/en.html')
        self.assertEqual(meta['og:type'], 'article')
        self.assertEqual(meta['og:locale'], 'en_US')
        links = [attrs for tag, attrs in doc.tags if tag == 'link']
        self.assertIn({'rel': 'alternate', 'hreflang': 'x-default', 'href': f'https://yanhua.ai/research/{item["id"]}/zh.html'}, links)
        archive = Links()
        archive.feed(build_research.archive(self.doc))
        self.assertIn(('meta', {'property': 'og:type', 'content': 'website'}), archive.tags)

    def test_search_title_and_description_are_cut_at_a_break(self):
        item = copy.deepcopy(self.item)
        # The newest card may already carry short_title. This test is the fallback cut.
        item.pop('short_title', None)
        item['title']['en'] = 'Name (Lab): ' + 'word ' * 40
        item['why']['en'] = 'Sentence ' * 60
        item['title']['zh'] = '名称（实验室）：' + '很长的标题，' * 20
        for lang in ('en', 'zh'):
            page = build_research.article(item, self.edition, lang)
            doc = Links()
            doc.feed(page)
            meta = {attrs.get('name') or attrs.get('property'): attrs['content'] for tag, attrs in doc.tags if tag == 'meta' and 'content' in attrs}
            title = page.split('<title>')[1].split(' · ')[0]
            self.assertTrue(title.endswith('…'), title)
            self.assertLessEqual(sum(2 if ord(char) > 0x2E7F else 1 for char in title), 60)
            self.assertEqual(meta['og:title'], item['title'][lang])
            self.assertIn(f'<h1>{item["title"][lang]}</h1>', page)
        self.assertEqual(title, '名称（实验室）：很长的标题，很长的标题，很长的标题…')
        self.assertLessEqual(len(meta['description']), 160)
        self.assertEqual(build_research.shorten('Short title', 60), 'Short title')
        self.assertEqual(build_research.shorten('Evolving a harness lets a frozen model win ' * 3, 60), 'Evolving a harness lets a frozen model win Evolving a…')

    def test_short_title_is_optional_and_used_for_the_document_title(self):
        import update_digest
        item = copy.deepcopy(self.item)
        item['short_title'] = {'en': 'Search & Evolve <fast>', 'zh': '短标题'}
        page = build_research.article(item, self.edition, 'en')
        self.assertIn('<title>Search &amp; Evolve &lt;fast&gt; · Yanhua Daily</title>', page)
        self.assertIn(f'<h1>{build_research.inline_text(item["title"]["en"])}</h1>', page)
        doc = Links()
        doc.feed(page)
        meta = {attrs.get('property') or attrs.get('name'): attrs['content'] for tag, attrs in doc.tags if tag == 'meta' and 'content' in attrs}
        self.assertEqual(meta['og:title'], item['title']['en'])
        zh = build_research.article(item, self.edition, 'zh')
        self.assertIn('<title>短标题 · 演化日报</title>', zh)
        self.assertIn(f'<h1>{build_research.inline_text(item["title"]["zh"])}</h1>', zh)

        blank = copy.deepcopy(self.item)
        blank['title']['en'] = 'Evolving a harness lets a frozen model win ' * 3
        blank['short_title'] = {'en': '   ', 'zh': ''}
        fallen = build_research.article(blank, self.edition, 'en')
        self.assertEqual(fallen.split('<title>')[1].split(' · ')[0], 'Evolving a harness lets a frozen model win Evolving a…')
        self.assertIn(f'<h1>{blank["title"]["en"]}</h1>', fallen)

        dataset = json.loads((ROOT / 'data/digests.json').read_text(encoding='utf-8'))
        dataset['items'][0]['short_title'] = {'zh': '短标题', 'en': 'Short title'}
        self.assertEqual(update_digest.problems(dataset), [])
        dataset['items'][0]['short_title'] = 'Short title'
        self.assertIn('short_title', update_digest.problems(dataset)[0])
        dataset['items'][0]['short_title'] = {'zh': '短标题'}
        self.assertTrue(any('short_title' in line for line in update_digest.problems(dataset)))

    def test_robots_states_signals_and_not_found_page_is_not_indexed(self):
        robots = (ROOT / 'robots.txt').read_text(encoding='utf-8')
        rules = [line for line in robots.splitlines() if line and not line.startswith('#')]
        self.assertEqual(rules[:3], ['User-agent: *', 'Content-Signal: search=yes,ai-input=yes,ai-train=no', 'Allow: /'])
        missing = Links()
        missing.feed((ROOT / '404.html').read_text(encoding='utf-8'))
        self.assertIn(('meta', {'name': 'robots', 'content': 'noindex'}), missing.tags)
        self.assertIn(('a', {'href': '/research/index.html'}), missing.tags)

    def test_reader_data_is_split_and_feeds_are_capped(self):
        dataset = json.loads((ROOT / 'data/digests.json').read_text(encoding='utf-8'))
        head = json.loads((ROOT / 'data/digests.js').read_text(encoding='utf-8').removeprefix('window.YANHUA_DIGESTS = ').rstrip().removesuffix(';'))
        rest = json.loads((ROOT / 'data/digests-archive.js').read_text(encoding='utf-8').removeprefix('window.YANHUA_DIGESTS_ARCHIVE = ').rstrip().removesuffix(';'))
        self.assertEqual(head['items'] + rest, dataset['items'])
        self.assertEqual({item['edition'] for item in head['items']}, {edition['id'] for edition in dataset['editions'][:7]})
        self.assertEqual(head['archive']['count'], len(rest))
        index = (ROOT / 'index.html').read_text(encoding='utf-8')
        token = index.split('/data/digests.js?v=')[1].split('"')[0]
        self.assertEqual(head['archive']['src'], f'/data/digests-archive.js?v={token}')
        feed = json.loads((ROOT / 'feed.json').read_text(encoding='utf-8'))
        self.assertEqual(len(feed['items']), min(60, len(dataset['items'])))

    def test_check_rejects_a_tag_that_is_not_a_topic(self):
        import update_digest
        dataset = json.loads((ROOT / 'data/digests.json').read_text(encoding='utf-8'))
        self.assertEqual(update_digest.problems(dataset), [])
        dataset['items'][0]['tags'] = ['harness-search', 'made-up']
        found = update_digest.problems(dataset)
        self.assertEqual(len(found), 1)
        self.assertIn('unknown tag made-up', found[0])
        self.assertIn('python3 -m unittest discover -s tests', (ROOT / '.github/workflows/pages.yml').read_text())

    def test_sources_are_named(self):
        item = copy.deepcopy(self.item)
        item.pop('arxiv', None)
        item.pop('repo', None)
        item['links'] = [
            {'en': 'Paper', 'zh': '论文', 'url': 'https://arxiv.org/pdf/2610.01234v2'},
            {'en': 'Code', 'zh': '代码', 'url': 'https://github.com/owner/repo.git'},
            {'en': 'X Post', 'zh': 'X 原帖', 'url': 'https://x.com/alice/status/1'},
            {'en': 'Blog', 'zh': '博客', 'url': 'https://www.example.org/post'},
            {'en': 'GitHub', 'zh': 'GitHub', 'url': 'https://github.com/GitHub/docs'},
        ]
        self.assertEqual([label for _, label in build_research.sources(item, 'en')],
                         ['Paper: arXiv:2610.01234', 'Code: owner/repo', 'X Post: @alice', 'Blog: example.org', 'GitHub: GitHub/docs'])
        self.assertEqual(build_research.sources(item, 'zh')[0][1], '论文：arXiv:2610.01234')

    def test_topic_pages_related_cards_and_their_links(self):
        dataset = json.loads((ROOT / 'data/digests.json').read_text(encoding='utf-8'))
        tag = dataset['tags'][0]
        tagged = [item for item in dataset['items'] if tag['id'] in item['tags']]
        page = build_research.topic(dataset, tag, 'en')
        doc = Links()
        doc.feed(page)
        hrefs = [attrs.get('href') for name, attrs in doc.tags if name == 'a']
        for item in tagged:
            self.assertIn(f'/research/{item["id"]}/en.html', hrefs)
        self.assertLess(hrefs.index(f'/research/{tagged[0]["id"]}/en.html'), hrefs.index(f'/research/{tagged[-1]["id"]}/en.html'))
        self.assertIn(f'/research/topic/{dataset["tags"][1]["id"]}/en.html', hrefs)
        self.assertIn(('link', {'rel': 'alternate', 'hreflang': 'zh', 'href': f'https://yanhua.ai/research/topic/{tag["id"]}/zh.html'}), doc.tags)
        self.assertIn(('meta', {'property': 'og:type', 'content': 'website'}), doc.tags)

        item = tagged[0]
        related = build_research.related_items(item, dataset['items'])
        self.assertEqual(len(related), 5)
        self.assertNotIn(item['id'], [other['id'] for other in related])
        shared = [len(set(item['tags']) & set(other['tags'])) for other in related]
        self.assertEqual(shared, sorted(shared, reverse=True))
        self.assertTrue(all(shared))
        editions = {edition['id']: edition for edition in dataset['editions']}
        card = build_research.article(item, editions[item['edition']], 'zh', dataset['tags'], [(other, editions[other['edition']]) for other in related])
        self.assertIn(f'<a href="/research/topic/{tag["id"]}/zh.html">{tag["label"]["zh"]}</a>', card)
        for other in related:
            self.assertIn(f'<a href="/research/{other["id"]}/zh.html">', card)
        self.assertIn(f'/research/topic/{tag["id"]}/en.html', build_research.archive(dataset))

        self.assertEqual(build_research.checked_relative('topic/harness-search/en.html'), Path('topic/harness-search/en.html'))
        for bad in ('topic/../en.html', 'topics/harness-search/en.html', 'topic/harness-search/index.html'):
            with self.assertRaises(ValueError):
                build_research.checked_relative(bad)
        sitemap = (ROOT / 'sitemap.xml').read_text(encoding='utf-8')
        self.assertIn(f'<loc>https://yanhua.ai/research/topic/{tag["id"]}/zh.html</loc><lastmod>{editions[tagged[0]["edition"]]["date"]}</lastmod>', sitemap)

    def test_structured_data_date_and_sitemap_lastmod(self):
        item = copy.deepcopy(self.item)
        item['title']['en'] = 'Title </script><b> & [@alice](https://x.com/alice)'
        page = build_research.article(item, self.edition, 'en')
        self.assertEqual(page.count('</script>'), 1)
        self.assertIn(f'<time datetime="{self.edition["date"]}">', page)
        self.assertIn(f'<a href="/?lang=en#{item["id"]}">', page)
        data = json.loads(page.split('<script type="application/ld+json">')[1].split('</script>')[0])
        self.assertEqual(data['@type'], 'Article')
        self.assertEqual(data['headline'], 'Title </script><b> & @alice')
        self.assertEqual(data['datePublished'], self.edition['date'])
        self.assertEqual(data['inLanguage'], 'en')
        self.assertEqual(data['url'], f'https://yanhua.ai/research/{item["id"]}/en.html')
        self.assertEqual([work['url'] for work in data['isBasedOn']], [url for url, _ in build_research.sources(item, 'en')])
        self.assertEqual([work['creditText'] for work in data['isBasedOn'] if 'creditText' in work], [item['authors']])
        self.assertIn('<meta property="og:image" content="https://yanhua.ai/assets/banner.jpg">', page)
        undated = build_research.article(item, {**self.edition, 'date': 'soon'}, 'en')
        self.assertNotIn('<time', undated)
        self.assertNotIn('datePublished', undated)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            research = root / 'research'
            with patch.multiple(build_research, ROOT=root, RESEARCH=research, MANIFEST=research / '.generated-pages.json'):
                build_research.write_research(self.doc)
            entries = {el[0].text: el[1].text for el in ElementTree.parse(root / 'sitemap.xml').getroot()}
            # Homepage, archive, the card in two languages, and its one topic in two languages.
            self.assertEqual(len(entries), 4 + 2 * len(self.item['tags']))
            self.assertEqual(set(entries.values()), {self.edition['date']})

    def test_robots_points_to_sitemap(self):
        self.assertIn('Sitemap: https://yanhua.ai/sitemap.xml', (ROOT / 'robots.txt').read_text().splitlines())
        index = Links()
        index.feed((ROOT / 'index.html').read_text(encoding='utf-8'))
        self.assertIn(('link', {'rel': 'canonical', 'href': 'https://yanhua.ai/'}), index.tags)

    def test_url_validation(self):
        for url in ['javascript:alert(1)', '//example.com/path', 'https://example.com/a\n', 'https://user:secret@example.com/', 'https://example.com:bad']:
            if url.endswith('\n'):
                # Leading/trailing whitespace is normalized; embedded whitespace is forbidden.
                url = 'https://example.com/a\nb'
            self.assertIsNone(build_research.safe_url(url), url)
        self.assertEqual(build_research.safe_url('https://example.org/?a=1&b=2'), 'https://example.org/?a=1&b=2')

    def test_generation_stale_cleanup_and_unrelated_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            research = root / "research"
            with patch.multiple(build_research, ROOT=root, RESEARCH=research, MANIFEST=research / '.generated-pages.json'):
                build_research.write_research(self.doc)
                old_page = research / self.item['id'] / 'en.html'
                first = old_page.read_bytes()
                sitemap = (root / 'sitemap.xml').read_bytes()
                build_research.write_research(self.doc)
                self.assertEqual(first, old_page.read_bytes())
                self.assertEqual(sitemap, (root / 'sitemap.xml').read_bytes())
                self.assertTrue((research / self.item['id'] / 'zh.html').is_file())
                self.assertIn(f'/research/{self.item["id"]}/en.html', (research / 'index.html').read_text())
                urls = {el.text for el in ElementTree.parse(root / 'sitemap.xml').iter() if el.tag.endswith('}loc')}
                self.assertIn('https://yanhua.ai/research/' + self.item['id'] + '/en.html', urls)
                extra = research / 'keep-me.txt'
                extra.write_text('keep')
                build_research.write_research({'editions': [self.edition], 'items': []})
                self.assertFalse(old_page.exists())
                self.assertEqual(extra.read_text(), 'keep')
                self.assertFalse((root / 'robots.txt').exists())

    def test_invalid_slug_and_untracked_overwrite_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            research = root / 'research'
            with patch.multiple(build_research, ROOT=root, RESEARCH=research, MANIFEST=research / '.generated-pages.json'):
                bad = copy.deepcopy(self.doc)
                bad['items'][0]['id'] = '../escape'
                with self.assertRaises(ValueError):
                    build_research.write_research(bad)
                research.mkdir()
                (research / 'index.html').write_text('owned by someone else')
                with self.assertRaises(ValueError):
                    build_research.write_research(self.doc)
                self.assertEqual((research / 'index.html').read_text(), 'owned by someone else')

    def test_actual_dataset_languages_alternates_and_feeds(self):
        dataset = json.loads((ROOT / 'data/digests.json').read_text(encoding='utf-8'))
        index = (ROOT / 'index.html').read_text(encoding='utf-8')
        self.assertIn('href="/research/index.html"', index)
        self.assertIn('python3 scripts/update_digest.py build', (ROOT / '.github/workflows/pages.yml').read_text())
        for item in dataset['items']:
            for lang in ('zh', 'en'):
                page = ROOT / 'research' / item['id'] / f'{lang}.html'
                html = page.read_text(encoding='utf-8')
                doc = Links()
                doc.feed(html)
                lang_value = next(attrs['lang'] for tag, attrs in doc.tags if tag == 'html')
                self.assertEqual(lang_value, 'zh-Hans' if lang == 'zh' else 'en')
                links = [attrs for tag, attrs in doc.tags if tag == 'link']
                for other in ('zh', 'en'):
                    self.assertIn({'rel': 'alternate', 'hreflang': other, 'href': f'https://yanhua.ai/research/{item["id"]}/{other}.html'}, links)
        fed = dataset['items'][:60]
        urls = {f'https://yanhua.ai/research/{item["id"]}/zh.html' for item in fed}
        ids = {f'https://yanhua.ai/#{item["id"]}' for item in fed}
        feed = json.loads((ROOT / 'feed.json').read_text(encoding='utf-8'))
        self.assertEqual({item['url'] for item in feed['items']}, urls)
        self.assertEqual({item['id'] for item in feed['items']}, ids)
        rss = ElementTree.parse(ROOT / 'feed.xml')
        self.assertEqual({node.text for node in rss.findall('./channel/item/link')}, urls)
        self.assertEqual({node.text for node in rss.findall('./channel/item/guid')}, ids)
        self.assertEqual({node.get('isPermaLink') for node in rss.findall('./channel/item/guid')}, {'false'})
        latest = [item for item in dataset['items'] if item['edition'] == dataset['editions'][0]['id']]
        self.assertTrue(latest)
        self.assertIn(f'<h1>{dataset["site"]["title"]["zh"]} ', index)
        home = Links()
        home.feed(index)
        self.assertIn(('meta', {'property': 'og:image', 'content': 'https://yanhua.ai/assets/banner.jpg'}), home.tags)
        self.assertTrue((ROOT / 'assets/banner.jpg').is_file())
        site = json.loads(index.split('<script type="application/ld+json">')[1].split('</script>')[0])
        self.assertEqual((site['@type'], site['url']), ('WebSite', 'https://yanhua.ai/'))
        for item in latest:
            self.assertIn(f'<a href="/research/{item["id"]}/zh.html">', index)
            self.assertIn(f'<a href="/research/{item["id"]}/en.html">', index)
            self.assertIn(build_research.text(item['why']['en']), index)

    def test_append_build_and_feed_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'data').mkdir()
            (root / 'scripts').mkdir()
            for file in ['update_digest.py', 'build_research.py']:
                (root / 'scripts' / file).write_bytes((ROOT / 'scripts' / file).read_bytes())
            (root / 'index.html').write_text('<a href="/research/index.html">Archive</a><script src="/data/digests.js"></script><!-- latest-edition:start -->old<!-- latest-edition:end -->')
            (root / 'data/digests.json').write_text(json.dumps(self.doc), encoding='utf-8')
            script = root / 'scripts/update_digest.py'
            subprocess.run([sys.executable, str(script), 'build'], check=True, capture_output=True, text=True)
            new_item = copy.deepcopy(self.item)
            new_item['id'] = 'test-new-id'
            patch_path = root / 'incoming.json'
            patch_path.write_text(json.dumps({'edition': self.edition, 'items': [new_item]}), encoding='utf-8')
            subprocess.run([sys.executable, str(script), 'append', str(patch_path)], check=True, capture_output=True, text=True)
            self.assertTrue((root / 'research/test-new-id/zh.html').is_file())
            self.assertTrue((root / 'research/test-new-id/en.html').is_file())
            feed = json.loads((root / 'feed.json').read_text())
            urls = {item['url'] for item in feed['items']}
            self.assertEqual(urls, {f'https://yanhua.ai/research/{self.item["id"]}/zh.html', 'https://yanhua.ai/research/test-new-id/zh.html'})
            self.assertEqual({item['id'] for item in feed['items']}, {f'https://yanhua.ai/#{self.item["id"]}', 'https://yanhua.ai/#test-new-id'})
            rss = ElementTree.parse(root / 'feed.xml')
            self.assertEqual({node.text for node in rss.findall('./channel/item/link')}, urls)
            home = (root / 'index.html').read_text(encoding='utf-8')
            self.assertNotIn('>old<', home)
            self.assertIn('<a href="/research/test-new-id/zh.html">', home)
            self.assertEqual(home.count('latest-edition:start'), 1)
            self.assertRegex(home, r'src="/data/digests\.js\?v=[0-9-]+-[0-9a-f]{12}"')
            built = {name: (root / name).read_bytes() for name in ('index.html', 'data/digests.js', 'feed.xml', 'feed.json')}
            subprocess.run([sys.executable, str(script), 'build'], check=True, capture_output=True, text=True)
            self.assertEqual({name: (root / name).read_bytes() for name in built}, built)

    def test_sample_edition_with_and_without_short_title_still_passes(self):
        """Append a new edition and re-run check, build, and the suite.

        The Pages deploy builds, then runs these tests, and does not deploy if one fails.
        The newest card has a short title, which used to make the cut-title test fail.
        """
        if os.environ.get('YANHUA_SKIP_SAMPLE_EDITION'):
            self.skipTest('the sample edition check runs the suite once')
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / 'repo'
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns('.git', 'research', '__pycache__', 'sitemap.xml'))
            before = json.loads((copy / 'data' / 'digests.json').read_text(encoding='utf-8'))
            sample_date = (date.fromisoformat(before['editions'][0]['date']) + timedelta(days=1)).isoformat()
            for ident in ('sample-short-title-card', 'sample-cut-title-card'):
                self.assertNotIn(ident, {item['id'] for item in before['items']})
            short_title = {
                'zh': '带短标题的样例：' + '很长的标题，' * 12,
                'en': 'Sample card with a short title whose full title is long enough that a search result would otherwise cut it at a break.',
            }
            cut_title = {
                'zh': '名称（实验室）：' + '很长的标题，' * 20,
                'en': 'Name (Lab): ' + 'word ' * 40,
            }
            body = {
                'what': {
                    'zh': '问题是部署测试必须同时覆盖有短标题和没有短标题的卡。',
                    'en': 'The problem is that deploy tests must cover a card with a short title and a card without one.',
                },
                'how': {
                    'zh': '构建会为有短标题的卡使用短标题，并为没有短标题的卡截断长标题。',
                    'en': 'The build uses the short title when a card has one and cuts a long title when a card does not.',
                },
                'why': {
                    'zh': '因此最新一版同时放入这两种卡时，检查、构建和测试都应该通过。',
                    'en': 'A new edition with both cards should still pass check, build, and the unit tests.',
                },
                'metric': {'zh': '两种标题', 'en': 'Both titles'},
                'authors': 'Sample Author',
                'handle': '@sample',
            }
            def card(ident, title, links, short=None):
                item = {'id': ident, 'edition': sample_date, 'tags': ['harness-search'], 'title': title, **body, 'links': links}
                if short is not None:
                    item['short_title'] = short
                return item
            edition = {
                'edition': {'id': sample_date, 'date': sample_date, 'slot': ''},
                'items': [
                    card('sample-short-title-card', short_title, [
                        {'zh': '论文', 'en': 'Paper', 'url': 'https://arxiv.org/abs/2612.00001'},
                        {'zh': 'X 原帖', 'en': 'X Post', 'url': 'https://x.com/sample/status/1'},
                    ], {'zh': '短标题样例', 'en': 'Short sample'}),
                    card('sample-cut-title-card', cut_title, [
                        {'zh': '论文', 'en': 'Paper', 'url': 'https://arxiv.org/abs/2612.00002'},
                        {'zh': 'X 原帖', 'en': 'X Post', 'url': 'https://x.com/sample/status/2'},
                    ]),
                ],
            }
            incoming = copy / 'sample-edition.json'
            incoming.write_text(json.dumps(edition, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            script = copy / 'scripts' / 'update_digest.py'

            def run(args):
                return subprocess.run([sys.executable, str(script), *args], cwd=copy, capture_output=True, text=True)

            appended = run(['append', str(incoming)])
            self.assertEqual(appended.returncode, 0, appended.stderr)
            self.assertIn('built ', appended.stdout)
            checked = run(['check'])
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertEqual(checked.stdout.strip(), 'ok')
            after = json.loads((copy / 'data' / 'digests.json').read_text(encoding='utf-8'))
            self.assertEqual(after['editions'][0]['id'], sample_date)
            self.assertEqual(after['items'][0]['id'], 'sample-short-title-card')
            self.assertEqual(after['items'][0]['short_title'], {'zh': '短标题样例', 'en': 'Short sample'})
            self.assertEqual(after['items'][1]['id'], 'sample-cut-title-card')
            self.assertNotIn('short_title', after['items'][1])

            def document_title(name):
                page = (copy / 'research' / name).read_text(encoding='utf-8')
                return page, page.split('<title>')[1].split(' · ')[0]

            short_page, short_document = document_title('sample-short-title-card/en.html')
            self.assertEqual(short_document, 'Short sample')
            self.assertTrue(build_research.shorten(short_title['en'], 60).endswith('…'))
            self.assertIn(f'<h1>{short_title["en"]}</h1>', short_page)
            short_zh, short_zh_document = document_title('sample-short-title-card/zh.html')
            self.assertEqual(short_zh_document, '短标题样例')
            self.assertIn(f'<h1>{short_title["zh"]}</h1>', short_zh)
            cut_page, cut_document = document_title('sample-cut-title-card/en.html')
            self.assertEqual(cut_document, build_research.shorten(cut_title['en'], 60))
            self.assertTrue(cut_document.endswith('…'))
            self.assertIn(f'<h1>{cut_title["en"]}</h1>', cut_page)
            cut_zh, cut_zh_document = document_title('sample-cut-title-card/zh.html')
            self.assertEqual(cut_zh_document, '名称（实验室）：很长的标题，很长的标题，很长的标题…')
            self.assertIn(f'<h1>{cut_title["zh"]}</h1>', cut_zh)

            def generated_bytes():
                names = ['data/digests.json', 'data/digests.js', 'data/digests-archive.js', 'feed.xml', 'feed.json', 'index.html', 'sitemap.xml']
                found = {name: (copy / name).read_bytes() for name in names}
                for path in (copy / 'research').rglob('*'):
                    if path.is_file():
                        found[str(path.relative_to(copy))] = path.read_bytes()
                return found

            first = generated_bytes()
            rebuilt = run(['build'])
            self.assertEqual(rebuilt.returncode, 0, rebuilt.stderr)
            second = generated_bytes()
            changed = sorted(name for name in set(first) | set(second) if first.get(name) != second.get(name))
            self.assertEqual(changed, [])
            env = os.environ.copy()
            env['YANHUA_SKIP_SAMPLE_EDITION'] = '1'
            suite = subprocess.run(
                [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'],
                cwd=copy, env=env, capture_output=True, text=True,
            )
            self.assertEqual(suite.returncode, 0, suite.stdout + suite.stderr)
            self.assertIn('OK', suite.stderr)
            self.assertIn('skipped=1', suite.stderr)
            ran = int(suite.stderr.split('Ran ')[1].split(' ')[0])
            self.assertGreaterEqual(ran, 19)


if __name__ == '__main__':
    unittest.main()
