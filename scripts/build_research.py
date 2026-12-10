"""Generate human-readable, bilingual research pages from the digest data."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://yanhua.ai"
PREVIEW = SITE + "/assets/banner.jpg"
RESEARCH = ROOT / "research"
MANIFEST = RESEARCH / ".generated-pages.json"
ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\Z")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")
MARKDOWN_HANDLE = re.compile(r"\[@([^]]+)\]\(https?://[^)]+\)")
INLINE_MENTION = re.compile(r"\[@([A-Za-z0-9_]{1,15})\]\(([^()\s]*)\)")


def plain(value: object) -> str:
    return MARKDOWN_HANDLE.sub(r"@\1", str(value))


def text(value: object) -> str:
    return html.escape(plain(value), quote=True)


def search_title(item: dict, lang: str) -> str:
    """Document title for a card: its short title when that language has one, otherwise a cut of the full title."""
    block = item.get("short_title")
    if isinstance(block, dict):
        value = plain(block.get(lang) or "").strip()
        if value:
            return value
    return shorten(item["title"][lang], 60)


def shorten(value: object, width: int) -> str:
    """Cut text to what a search result shows, at a word or punctuation break; a CJK character counts as two."""
    value = plain(value).strip()
    used = 0
    for end, char in enumerate(value):
        used += 2 if ord(char) > 0x2E7F else 1
        if used > width - 1:
            break
    else:
        return value
    head = value[:end]
    stop = max(head.rfind(mark) for mark in " ，。；：、")
    if stop >= len(head) * 0.6:
        head = head[:stop]
    return head.rstrip(" ,;:.，。；：、(（-—") + "…"


def edition_date(edition: dict) -> str | None:
    date = str(edition.get("date") or "")
    return date if DATE_RE.match(date) else None


def safe_url(value: object) -> str | None:
    url = str(value).strip()
    if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in url):
        return None
    try:
        parts = urlsplit(url)
        if parts.scheme.lower() not in ("https", "http") or not parts.hostname or parts.username or parts.password:
            return None
        _ = parts.port
    except ValueError:
        return None
    return url


def inline_text(value: object) -> str:
    """Render only recognized linked mentions; escape all other input."""
    raw = str(value)
    parts = []
    cursor = 0
    for match in INLINE_MENTION.finditer(raw):
        parts.append(html.escape(raw[cursor:match.start()], quote=True))
        handle, destination = match.groups()
        url = safe_url(destination)
        label = html.escape('@' + handle, quote=True)
        if url and not any(char in url for char in '\\<>\"\''):
            parts.append(f'<a href="{html.escape(url, quote=True)}" rel="noopener noreferrer">{label}</a>')
        else:
            parts.append(label)
        cursor = match.end()
    parts.append(html.escape(raw[cursor:], quote=True))
    return ''.join(parts)


def source_name(url: str) -> str:
    """What a source link points at: the paper id, the repository, the X handle, or the site."""
    parts = urlsplit(url)
    host = (parts.hostname or "").lower().removeprefix("www.")
    segments = [segment for segment in parts.path.split("/") if segment]
    if host == "arxiv.org" and len(segments) >= 2 and segments[0] in ("abs", "pdf"):
        return "arXiv:" + re.sub(r"(v\d+)?(\.pdf)?\Z", "", segments[1])
    if host == "github.com" and len(segments) >= 2:
        return f"{segments[0]}/{segments[1].removesuffix('.git')}"
    if host in ("x.com", "twitter.com") and segments:
        return "@" + segments[0]
    return host


def sources(item: dict, lang: str) -> list[tuple[str, str]]:
    """Source links as (url, label); the label names the source, as in "Paper: arXiv:2610.00000"."""
    candidates = [(entry.get("url", ""), entry.get(lang) or entry.get("en") or entry.get("zh") or "Source") for entry in item.get("links", [])]
    if item.get("arxiv"):
        candidates.append(("https://arxiv.org/abs/" + str(item["arxiv"]), "arXiv"))
    if item.get("repo"):
        repo = str(item["repo"])
        candidates.append((repo if repo.startswith(("http://", "https://")) else "https://github.com/" + repo.lstrip("/"), "GitHub"))
    result, seen = [], set()
    for raw, label in candidates:
        url = safe_url(raw)
        if url and url not in seen:
            seen.add(url)
            name = source_name(url)
            label = str(label)
            if name and name.casefold() not in label.casefold():
                label += ("：" if lang == "zh" else ": ") + name
            result.append((url, label))
    return result


def structured_data(item: dict, edition: dict, lang: str, path: str) -> str:
    """schema.org description of one summary page, safe to place inside a script tag."""
    site_name = '演化日报' if lang == 'zh' else 'Yanhua Daily'
    publisher = {"@type": "Organization", "name": site_name, "url": SITE + "/"}
    data = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": plain(item["title"][lang]),
        "description": plain(item["why"][lang]),
        "inLanguage": "zh-Hans" if lang == "zh" else "en",
        "url": SITE + path,
        "mainEntityOfPage": SITE + path,
        "author": publisher,
        "publisher": publisher,
        "image": PREVIEW,
    }
    if edition_date(edition):
        data["datePublished"] = edition_date(edition)
    based_on = [{"@type": "CreativeWork", "name": plain(label), "url": url} for url, label in sources(item, lang)]
    if based_on and item.get("authors"):
        # The authors wrote the source, not this summary: credit them on the paper when there is one.
        paper = next((work for work in based_on if "arxiv.org/" in work["url"]), based_on[0])
        paper["creditText"] = plain(item["authors"])
    if based_on:
        data["isBasedOn"] = based_on
    body = json.dumps(data, ensure_ascii=False)
    for char in "<>&":
        body = body.replace(char, f"\\u{ord(char):04x}")
    return f'<script type="application/ld+json">{body}</script>\n'


def page_head(title: str, lang: str, path: str, description: str, alternate: str | None = None, extra: str = "", kind: str = "", document_title: str | None = None) -> str:
    canonical = html.escape(SITE + path, quote=True)
    site_name = '演化日报' if lang == 'zh' else 'Yanhua Daily'
    summary = text(description)
    short_summary = html.escape(shorten(description, 160), quote=True)
    short_title = html.escape(shorten(title, 60) if document_title is None else document_title, quote=True)
    alternates = ""
    if alternate:
        links = {lang: path, ("en" if lang == "zh" else "zh"): alternate}
        links["x-default"] = links["zh"]
        alternates = "\n".join(f'<link rel="alternate" hreflang="{key}" href="{html.escape(SITE + value, quote=True)}">' for key, value in links.items())
    return f'''<!DOCTYPE html>
<html lang="{'zh-Hans' if lang == 'zh' else 'en'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{short_title} · {site_name}</title>
<meta name="description" content="{short_summary}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="{kind or ('article' if alternate else 'website')}">
<meta property="og:site_name" content="{site_name}">
<meta property="og:title" content="{text(title)}">
<meta property="og:description" content="{summary}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="{'zh_CN' if lang == 'zh' else 'en_US'}">
<meta property="og:image" content="{PREVIEW}">
<meta property="og:image:width" content="1280">
<meta property="og:image:height" content="640">
<meta name="twitter:card" content="summary_large_image">
{alternates}
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/research.css">
{extra}</head>'''


def topic_path(tag: str, lang: str) -> str:
    return f"/research/topic/{tag}/{lang}.html"


def topic_links(tags: list[dict], lang: str, skip: str = "") -> str:
    return " · ".join(f'<a href="{topic_path(tag["id"], lang)}">{text(tag["label"][lang])}</a>' for tag in tags if tag["id"] != skip)


def related_items(item: dict, items: list[dict], limit: int = 5) -> list[dict]:
    """Cards that share the most topics with this one; ties go to the nearest in publication order."""
    tags = set(item.get("tags") or [])
    at = next(index for index, other in enumerate(items) if other["id"] == item["id"])
    scored = [(-len(tags & set(other.get("tags") or [])), abs(index - at), other) for index, other in enumerate(items) if index != at]
    return [other for shared, _, other in sorted(scored, key=lambda row: row[:2]) if shared][:limit]


def article(item: dict, edition: dict, lang: str, tags: list[dict] | None = None, related: list[tuple[dict, dict]] | None = None) -> str:
    ident = item["id"]
    path = f"/research/{ident}/{lang}.html"
    other = "en" if lang == "zh" else "zh"
    labels = {"zh": ("一句话结论", "问题背景", "核心机制与实证", "指标", "来源", "研究归档", "返回阅读器", "English"),
              "en": ("Key takeaway", "Problem", "Mechanism and evidence", "Metric", "Sources", "Research archive", "Reader", "中文")}[lang]
    title = item["title"][lang]
    source_links = "\n".join(f'<li><a href="{html.escape(url, quote=True)}" rel="noopener noreferrer">{text(label)}</a></li>' for url, label in sources(item, lang))
    author_label = '原文作者：' if lang == 'zh' else 'Source authors: '
    summary_label = '演化日报摘要' if lang == 'zh' else 'Summary by Yanhua Daily'
    byline = f'<p class="byline">{author_label}{inline_text(item["authors"])}</p>' if item.get("authors") else ""
    edition_label = text(edition.get("label", {}).get(lang) or edition.get("date") or "")
    if edition_date(edition):
        edition_label = f'<time datetime="{edition_date(edition)}">{edition_label}</time>'
    reader = f"/#{ident}" if lang == "zh" else f"/?lang=en#{ident}"
    own_tags = [tag for tag in tags or [] if tag["id"] in (item.get("tags") or [])]
    topics = f'<p class="topics">{"主题：" if lang == "zh" else "Topics: "}{topic_links(own_tags, lang)}</p>' if own_tags else ""
    related_section = ""
    if related:
        rows = "".join(
            f'<li><a href="/research/{other["id"]}/{lang}.html">{text(other["title"][lang])}</a> <span class="edition">{text(other_edition.get("label", {}).get(lang) or "")}</span></li>'
            for other, other_edition in related
        )
        related_section = f'\n<section class="related"><h2>{"相关摘要" if lang == "zh" else "Related summaries"}</h2><ul class="archive-list">{rows}</ul></section>'
    return page_head(title, lang, path, item["why"][lang], f"/research/{ident}/{other}.html", structured_data(item, edition, lang, path), document_title=search_title(item, lang)) + f'''
<body><header class="site-header"><nav aria-label="Navigation"><a class="brand" href="/">{'演化日报' if lang == 'zh' else 'Yanhua Daily'}</a><span><a href="/research/index.html">{labels[5]}</a> · <a href="/research/{ident}/{other}.html" lang="{'en' if other == 'en' else 'zh-Hans'}">{labels[7]}</a></span></nav></header>
<main><article><p class="edition">{edition_label}</p><h1>{inline_text(title)}</h1><p class="byline">{summary_label}</p>{byline}{topics}
<section class="takeaway"><h2>{labels[0]}</h2><p>{inline_text(item['why'][lang])}</p></section>
<section><h2>{labels[1]}</h2><p>{inline_text(item['what'][lang])}</p></section>
<section><h2>{labels[2]}</h2><p>{inline_text(item['how'][lang])}</p></section>
<section><h2>{labels[3]}</h2><p>{inline_text(item['metric'][lang])}</p></section>
<section><h2>{labels[4]}</h2><ul class="sources">{source_links}</ul></section>{related_section}
</article></main><footer><a href="{reader}">{labels[6]}</a> · <a href="/feed.xml">RSS</a> · <a href="/feed.json">JSON Feed</a></footer></body></html>\n'''


def topic(doc: dict, tag: dict, lang: str) -> str:
    """Every card filed under one topic, newest first, each with its one-sentence conclusion."""
    editions = {e["id"]: e for e in doc["editions"]}
    items = [item for item in doc["items"] if tag["id"] in (item.get("tags") or [])]
    label = tag["label"][lang]
    other = "en" if lang == "zh" else "zh"
    path = topic_path(tag["id"], lang)
    if lang == "zh":
        title = f"{label}：研究摘要"
        description = f"演化日报关于{label}的 {len(items)} 篇研究摘要，从新到旧排列，每篇附一句话结论。"
        nav = ("研究归档", "English", "其他主题：")
    else:
        title = f"{label}: research summaries"
        description = f"{len(items)} research summaries on {label} from Yanhua Daily, newest first, each with a one-sentence takeaway."
        nav = ("Research archive", "中文", "Other topics: ")
    rows = "\n".join(
        f'<li><a href="/research/{item["id"]}/{lang}.html">{text(item["title"][lang])}</a>'
        f'<p><span class="edition">{text(editions[item["edition"]].get("label", {}).get(lang) or "")}</span> {text(item["why"][lang])}</p></li>'
        for item in items
    )
    return page_head(title, lang, path, description, topic_path(tag["id"], other), kind="website") + f'''
<body><header class="site-header"><nav aria-label="Navigation"><a class="brand" href="/">{'演化日报' if lang == 'zh' else 'Yanhua Daily'}</a><span><a href="/research/index.html">{nav[0]}</a> · <a href="{topic_path(tag["id"], other)}" lang="{'en' if other == 'en' else 'zh-Hans'}">{nav[1]}</a></span></nav></header>
<main><h1>{text(title)}</h1><p>{text(description)}</p><p class="topics">{nav[2]}{topic_links(doc.get("tags") or [], lang, tag["id"])}</p>
<ul class="archive-list topic-list">{rows}</ul>
</main><footer><a href="/feed.xml">RSS</a> · <a href="/feed.json">JSON Feed</a></footer></body></html>\n'''


def archive(doc: dict) -> str:
    editions = {e["id"]: e for e in doc["editions"]}
    sections = []
    for edition in doc["editions"]:
        items = [item for item in doc["items"] if item["edition"] == edition["id"]]
        if not items:
            continue
        rows = []
        for item in items:
            ident = item["id"]
            rows.append(f'<li><a href="/research/{ident}/zh.html" lang="zh-Hans">{text(item["title"]["zh"])}</a> <span class="separator">/</span> <a href="/research/{ident}/en.html" lang="en">{text(item["title"]["en"])}</a></li>')
        sections.append(f'<section><h2>{text(edition["label"]["zh"])} / {text(edition["label"]["en"])}</h2><ul class="archive-list">{"".join(rows)}</ul></section>')
    tags = doc.get("tags") or []
    topics = ""
    if tags:
        pairs = " · ".join(f'<a href="{topic_path(tag["id"], "zh")}" lang="zh-Hans">{text(tag["label"]["zh"])}</a> <span class="separator">/</span> <a href="{topic_path(tag["id"], "en")}" lang="en">{text(tag["label"]["en"])}</a>' for tag in tags)
        topics = f'<p class="topics">主题 <span lang="en">/ Topics</span>: {pairs}</p>'
    return page_head("研究归档 / Research archive", "zh", "/research/index.html", "按日期浏览演化日报的中英文研究摘要。Browse Yanhua Daily research summaries in Chinese and English by edition.") + '''
<body><header class="site-header"><nav><a class="brand" href="/">演化日报 · Yanhua Daily</a><a href="/">阅读器 / Reader</a></nav></header><main><h1>研究归档 <span lang="en">/ Research archive</span></h1><p>按日期浏览中英文研究摘要。 <span lang="en">Browse research summaries in Chinese and English by edition.</span></p>''' + topics + "\n".join(sections) + '\n</main><footer><a href="/feed.xml">RSS</a> · <a href="/feed.json">JSON Feed</a></footer></body></html>\n'


def checked_relative(value: str) -> Path:
    path = Path(value)
    if path.is_absolute() or not path.parts or any(part in (".", "..") for part in path.parts):
        raise ValueError(f"unsafe generated path: {value!r}")
    parts = path.parts[1:] if len(path.parts) == 3 and path.parts[0] == "topic" else path.parts
    if value != "index.html" and (len(parts) != 2 or not ID_RE.fullmatch(parts[0]) or parts[1] not in ("zh.html", "en.html")):
        raise ValueError(f"unexpected generated path: {value!r}")
    return path


def write_research(doc: dict) -> None:
    editions = {e["id"]: e for e in doc["editions"]}
    ids = [item["id"] for item in doc["items"]]
    if len(set(ids)) != len(ids) or any(not isinstance(ident, str) or not ID_RE.fullmatch(ident) for ident in ids):
        raise ValueError("item ids must be unique URL-safe slugs")
    if RESEARCH.is_symlink() or MANIFEST.is_symlink() or (ROOT / "sitemap.xml").is_symlink():
        raise ValueError("generated paths must not be symlinks")
    RESEARCH.mkdir(exist_ok=True)
    previous = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.is_file() else []
    previous_paths = {checked_relative(value) for value in previous}
    pages = {Path("index.html"): archive(doc)}
    tags = doc.get("tags") or []
    if any(not isinstance(tag.get("id"), str) or not ID_RE.fullmatch(tag["id"]) for tag in tags):
        raise ValueError("tag ids must be URL-safe slugs")
    lastmod: dict[Path, str | None] = {}
    for item in doc["items"]:
        related = [(other, editions[other["edition"]]) for other in related_items(item, doc["items"])]
        for lang in ("zh", "en"):
            rel = Path(item["id"]) / f"{lang}.html"
            pages[rel] = article(item, editions[item["edition"]], lang, tags, related)
            lastmod[rel] = edition_date(editions[item["edition"]])
    for tag in tags:
        dated = [edition_date(editions[item["edition"]]) for item in doc["items"] if tag["id"] in (item.get("tags") or [])]
        if not dated:
            continue
        for lang in ("zh", "en"):
            rel = Path("topic") / tag["id"] / f"{lang}.html"
            pages[rel] = topic(doc, tag, lang)
            lastmod[rel] = max(filter(None, dated), default=None)
    for rel in pages.keys() | previous_paths:
        target = RESEARCH / rel
        if target.parent.is_symlink() or target.is_symlink():
            raise ValueError(f"refusing symlink: {target}")
        if rel in pages and target.exists() and rel not in previous_paths:
            raise ValueError(f"refusing to overwrite untracked research file: {target}")
    for rel, body in pages.items():
        target = RESEARCH / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    for rel in previous_paths - pages.keys():
        target = RESEARCH / rel
        if target.is_file():
            target.unlink()
        for folder in target.parents:
            if folder == RESEARCH or not folder.is_dir() or any(folder.iterdir()):
                break
            folder.rmdir()
    MANIFEST.write_text(json.dumps(sorted(str(p) for p in pages), indent=2) + "\n", encoding="utf-8")
    newest = max(filter(None, lastmod.values()), default=None)
    urls = [(SITE + "/", newest), (SITE + "/research/index.html", newest)]
    urls += [(SITE + "/research/" + rel.as_posix(), date) for rel, date in lastmod.items()]
    entries = "\n".join(f"  <url><loc>{xml_escape(url)}</loc>{f'<lastmod>{date}</lastmod>' if date else ''}</url>" for url, date in urls)
    (ROOT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}\n</urlset>\n', encoding="utf-8")
