#!/usr/bin/env python3
"""Build and extend the Yanhua daily digest.

Source of truth: data/digests.json
Regenerates:     data/digests.js, data/digests-archive.js, feed.xml, feed.json, bilingual research/
                 pages, sitemap.xml, and in index.html the latest-edition block
                 and the ?v= cache token on local assets

Usage
-----
  python3 scripts/update_digest.py build
  python3 scripts/update_digest.py check
  python3 scripts/update_digest.py append path/to/edition.json

An edition file looks like:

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
      "how": {"zh": "一两句机制，关键数字放这里。", "en": "One or two sentences on the mechanism and the key numbers."},
      "why": {"zh": "一句人话结论。", "en": "One human-readable sentence stating the conclusion."},
      "metric": {"zh": "……", "en": "……"},
      "pills": [{"zh": "指标", "en": "Metric", "value": "1.0", "tone": "up"}],
      "arxiv": "2610.00000",
      "authors": "Name et al.",
      "handle": "@someone",
      "links": [{"zh": "论文", "en": "Paper", "url": "https://arxiv.org/abs/2610.00000"}]
    }
  ]
}

short_title is optional. The daily digest job may write it. When a language's
value is non-empty, that research page uses it as <title>; otherwise the
page shortens title. The visible heading stays the full title. If the
field is present, check requires a non-empty zh and en.

Each calendar date is one edition. append canonicalizes the id to that
date, clears slot, and strips 早间版 / 晚间版 / Morning / Evening from
the label. A new date is inserted at the front. Appending the same date
prepends the new cards and keeps cards from earlier that day. Matching
item ids are updated in place, so a re-run is idempotent. Pass
--replace-edition to overwrite the whole date instead.

  python3 scripts/update_digest.py append path/to/edition.json
  python3 scripts/update_digest.py append path/to/edition.json --replace-edition
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

from build_research import text as html_text
from build_research import write_research

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "digests.json"
JS = ROOT / "data" / "digests.js"
RSS = ROOT / "feed.xml"
JS_ARCHIVE = ROOT / "data" / "digests-archive.js"
JSON_FEED = ROOT / "feed.json"
# The reader's first file holds this many editions; older cards load after the first paint.
RECENT_EDITIONS = 7
# Feed readers keep what they have already fetched, so the feeds carry only the newest cards.
FEED_ITEMS = 60
INDEX = ROOT / "index.html"
HASHED_ASSETS = (ROOT / "assets" / "app.css", ROOT / "assets" / "app.js", ROOT / "data" / "config.js")
SITE = "https://yanhua.ai"
ASSET_RE = re.compile(
    r'(?P<prefix>(?:href|src)=")/(?P<path>assets/app\.css|assets/app\.js|data/config\.js|data/digests\.js)(?:\?v=[^"]*)?"'
)

HOME_RE = re.compile(r"(<!-- latest-edition:start -->).*?(<!-- latest-edition:end -->)", re.DOTALL)

REQUIRED_I18N = ("title", "what", "how", "why", "metric")
SENTENCE_BOUNDS = {"what": (1, 1), "how": (1, 2), "why": (1, 1)}
SLOTS = {"morning": (9, 0), "evening": (18, 0), "": (12, 0)}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLOT_LABEL_RE = re.compile(r"早间版|晚间版|\bMorning\b|\bEvening\b")
# A real @mention: not glued to a metric or email (PR@1, pass@1, user@domain.com),
# not a bare @1, and not followed by .tld.
HANDLE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])@(?=[A-Za-z0-9_]*[A-Za-z_])([A-Za-z0-9_]{1,15})(?![A-Za-z0-9_])(?!\.[A-Za-z0-9_])"
)
# Prose may store [@handle](https://x.com/handle). Collapse that to @handle before
# linkify so the page and feeds show the handle, not the raw markdown URL.
MD_HANDLE_RE = re.compile(
    r"\[@([A-Za-z0-9_]{1,15})\]\(https?://(?:www\.)?(?:x|twitter)\.com/\1(?:/status/\d+)?/?\)",
    re.IGNORECASE,
)
X_URL_RE = re.compile(
    r"^https?://(?:www\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})(?:/status/(\d+))?/?(?:[?#].*)?$",
    re.IGNORECASE,
)
STATUS_POST_RE = re.compile(
    r"https?://(?:www\.)?(?:x|twitter)\.com/[A-Za-z0-9_]{1,15}/status/\d+",
    re.IGNORECASE,
)
GENERIC_POST_LABELS = {"分享", "原文", "帖子", "推文", "x", "x 原帖", "post", "source", "thread", "x post"}
ARXIV_RE = re.compile(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})(?:v\d+)?", re.IGNORECASE)
GITHUB_RE = re.compile(r"^https?://(?:www\.)?github\.com/([^/#?\s]+)/([^/#?\s]+)", re.IGNORECASE)
PAPER_ICON = (
    '<svg class="source-ico" width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" focusable="false">'
    '<path d="M3.2 1.7h5l2.6 2.6v8H3.2z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
    '<path d="M8.1 1.8v2.6h2.6M5 7.2h4M5 9.3h3.2" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)
REPO_ICON = (
    '<svg class="source-ico" width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" focusable="false">'
    '<path d="M5 4.1 2.5 7 5 9.9M9 4.1 11.5 7 9 9.9" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)
X_ICON = (
    '<svg class="source-ico" width="14" height="14" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    '<path fill="currentColor" d="M14.06 3h3.16l-6.9 7.89L18.4 21h-3.2l-5.02-6.56L5.3 21H2.13l7.38-8.44L2.7 3h3.28l4.54 6.01L14.06 3Zm-1.11 16.2h1.75L7.16 4.68H5.3l7.65 14.52Z"/>'
    "</svg>"
)
SOURCE_ICONS = {"paper": PAPER_ICON, "repo": REPO_ICON, "x": X_ICON}
# A sentence end is CJK terminal punctuation, or . ! ? that is not the dot inside a decimal.
SENT_RE = re.compile(r"(?<!\d)[.!?](?!\d)|[。！？]|(?<=\d)[.!?](?!\d)(?=\s|$)")


def load() -> dict:
    with DATA.open(encoding="utf-8") as fh:
        return json.load(fh)


def save_json(doc: dict) -> None:
    DATA.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sentence_count(text: str) -> int:
    return len(SENT_RE.findall(text.strip()))


def problems(doc: dict) -> list[str]:
    errors: list[str] = []
    editions = {e["id"] for e in doc.get("editions", [])}
    topics = {tag.get("id") for tag in doc.get("tags", [])}
    seen: set[str] = set()
    if not doc.get("editions"):
        errors.append("no editions")
    for item in doc.get("items", []):
        ident = item.get("id", "")
        if not ident:
            errors.append("item missing id")
            continue
        if ident in seen:
            errors.append(f"duplicate id {ident}")
        seen.add(ident)
        if item.get("edition") not in editions:
            errors.append(f"{ident}: unknown edition {item.get('edition')}")
        for key in REQUIRED_I18N:
            block = item.get(key)
            if not isinstance(block, dict) or not str(block.get("zh", "")).strip() or not str(block.get("en", "")).strip():
                errors.append(f"{ident}: missing zh/en for {key}")
                continue
            bounds = SENTENCE_BOUNDS.get(key)
            if not bounds:
                continue
            lo, hi = bounds
            for lang in ("zh", "en"):
                count = sentence_count(str(block[lang]))
                if not lo <= count <= hi:
                    errors.append(f"{ident}: {key}.{lang} has {count} sentences, want {lo}-{hi}")
        short = item.get("short_title")
        if short is not None:
            if not isinstance(short, dict) or not str(short.get("zh", "")).strip() or not str(short.get("en", "")).strip():
                errors.append(f"{ident}: short_title needs non-empty zh and en")
        if not item.get("tags"):
            errors.append(f"{ident}: no tags")
        for tag in item.get("tags") or []:
            if tag not in topics:
                errors.append(f"{ident}: unknown tag {tag}; use one of {', '.join(sorted(topics))}")
        if not source_entries(item):
            errors.append(f"{ident}: no paper, repo, post, or other source link")
        if not any(STATUS_POST_RE.search(str(link.get("url") or "")) for link in (item.get("links") or [])):
            errors.append(f"{ident}: missing an X post URL (https://x.com/<handle>/status/<id>)")
    return errors


def edition_stamp(edition: dict, index: int) -> datetime:
    hour, minute = SLOTS.get(edition.get("slot") or "", (12, 0))
    year, month, day = (int(part) for part in edition["date"].split("-"))
    return datetime(year, month, day, hour, minute + index, tzinfo=timezone.utc)


def handle_url_map(item: dict) -> dict[str, str]:
    found: dict[str, str] = {}
    for link in item.get("links") or []:
        match = X_URL_RE.match(str(link.get("url") or ""))
        if not match:
            continue
        key = match.group(1).lower()
        url = str(link["url"])
        prev = found.get(key)
        if prev is None or (match.group(2) and "/status/" not in prev):
            found[key] = url
    return found


def linkify(text: str, item: dict) -> str:
    urls = handle_url_map(item)
    text = MD_HANDLE_RE.sub(lambda match: f"@{match.group(1)}", text)

    def repl(match: re.Match[str]) -> str:
        name = match.group(1)
        href = urls.get(name.lower()) or f"https://x.com/{name}"
        return f'<a href="{escape(href)}" target="_blank" rel="noopener noreferrer">@{escape(name)}</a>'

    return HANDLE_RE.sub(repl, escape(text))


def source_entries(item: dict) -> list[dict]:
    raw = [dict(link) for link in (item.get("links") or []) if link.get("url")]
    seen = {str(link["url"]) for link in raw}
    arxiv = str(item.get("arxiv") or "").strip()
    if arxiv:
        url = f"https://arxiv.org/abs/{arxiv}"
        if url not in seen:
            raw.insert(0, {"zh": "论文", "en": "Paper", "url": url})
            seen.add(url)
    repo = str(item.get("repo") or "").strip()
    if repo:
        url = repo if repo.startswith("http") else f"https://github.com/{repo.lstrip('/')}"
        if url not in seen:
            raw.append({"zh": "仓库", "en": "Repo", "url": url})
    docs: list[dict] = []
    posts: list[dict] = []
    seen_status: set[str] = set()
    for link in raw:
        match = X_URL_RE.match(str(link["url"]))
        if match and match.group(2):
            url = str(link["url"])
            if url not in seen_status:
                seen_status.add(url)
                posts.append({"handle": match.group(1), "url": url, "zh": link.get("zh"), "en": link.get("en")})
            continue
        if match:
            continue
        docs.append(link)
    entries: list[dict] = []
    for link in docs:
        url = str(link["url"])
        ax = ARXIV_RE.search(url)
        gh = GITHUB_RE.match(url)
        if ax:
            ident = ax.group(1)
            label = f"论文 arXiv:{ident}"
            kind = "paper"
        elif gh:
            slug = f"{gh.group(1)}/{gh.group(2).removesuffix('.git')}"
            label = f"GitHub: {slug}"
            kind = "repo"
        else:
            label = str(link.get("zh") or link.get("en") or "原文")
            kind = "paper"
        entries.append({"url": url, "label": label, "icon": kind})
    for post in posts:
        entries.append({"url": post["url"], "label": x_post_label(post), "icon": "x"})
    return entries


def x_post_label(post: dict) -> str:
    zh = str(post.get("zh") or "").strip()
    handle = str(post.get("handle") or "")
    bare = zh.lstrip("@").casefold() == handle.casefold()
    if zh and not bare and zh.casefold() not in GENERIC_POST_LABELS:
        return zh
    return f"X 原帖 · @{handle}"


def source_html(item: dict) -> str:
    parts = [
        (
            f'<a class="source-link" href="{escape(entry["url"])}" target="_blank" rel="noopener noreferrer">'
            f'{SOURCE_ICONS[entry["icon"]]}{escape(entry["label"])}</a>'
        )
        for entry in source_entries(item)
    ]
    if not parts:
        return ""
    return "<p>" + " ".join(parts) + "</p>"


def item_html(item: dict) -> str:
    zh = (
        f"<p><strong>核心结论</strong> {linkify(item['why']['zh'], item)}</p>"
        f"<p><strong>问题背景</strong> {linkify(item['what']['zh'], item)}</p>"
        f"<p><strong>核心机制与实证</strong> {linkify(item['how']['zh'], item)}</p>"
    )
    en = (
        "<hr/>"
        f"<p><strong>Takeaway</strong> {linkify(item['why']['en'], item)}</p>"
        f"<p><strong>Problem</strong> {linkify(item['what']['en'], item)}</p>"
        f"<p><strong>How &amp; Evidence</strong> {linkify(item['how']['en'], item)}</p>"
    )
    return zh + en + source_html(item)


def cache_token(doc: dict) -> str:
    """Newest edition id plus a hash of the cards and the page's own assets: the same inputs give the same token."""
    edition = ""
    editions = doc.get("editions") or []
    if editions and isinstance(editions[0], dict):
        edition = re.sub(r"[^A-Za-z0-9._-]", "", str(editions[0].get("id") or ""))
    digest = hashlib.sha256(json.dumps(doc, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    for path in HASHED_ASSETS:
        if path.is_file():
            digest.update(path.read_bytes())
    stamp = digest.hexdigest()[:12]
    return f"{edition}-{stamp}" if edition else stamp


def bust_asset_urls(token: str) -> None:
    if not INDEX.is_file():
        return
    html = INDEX.read_text(encoding="utf-8")

    def repl(match: re.Match[str]) -> str:
        return f'{match.group("prefix")}/{match.group("path")}?v={token}"'

    updated, count = ASSET_RE.subn(repl, html)
    if count and updated != html:
        INDEX.write_text(updated, encoding="utf-8")


def latest_edition_html(doc: dict) -> str:
    """The newest edition as plain HTML, for readers and crawlers that do not run JavaScript."""
    editions = doc.get("editions") or []
    if not editions:
        return ""
    edition = editions[0]
    cards = []
    for item in doc["items"]:
        if item["edition"] != edition["id"]:
            continue
        base = f"/research/{item['id']}"
        cards.append(
            f'<article><h3><a href="{base}/zh.html">{html_text(item["title"]["zh"])}</a></h3>'
            f'<p>{html_text(item["why"]["zh"])}</p>'
            f'<p lang="en"><a href="{base}/en.html">{html_text(item["title"]["en"])}</a>: {html_text(item["why"]["en"])}</p></article>'
        )
    label = edition["label"]
    heading = f'最新一期 {html_text(label["zh"])} <span lang="en">/ Latest edition, {html_text(label["en"])}</span>'
    site = doc.get("site") or {}
    intro = ""
    if site:
        intro = (
            f'<h1>{html_text(site["title"]["zh"])} <span lang="en">/ {html_text(site["title"]["en"])}</span></h1>\n'
            f'<p>{html_text(site["tagline"]["zh"])}。{html_text(site["description"]["zh"])}</p>\n'
            f'<p lang="en">{html_text(site["tagline"]["en"])}. {html_text(site["description"]["en"])}</p>\n'
        )
    return f'<section class="noscript" id="latest-edition">{intro}<h2>{heading}</h2>\n' + "\n".join(cards) + "\n</section>"


def write_home(doc: dict) -> None:
    """Fill the marked block in index.html; the app replaces it once it has loaded."""
    if not INDEX.is_file():
        return
    html = INDEX.read_text(encoding="utf-8")
    block = latest_edition_html(doc)
    updated = HOME_RE.sub(lambda match: f"{match.group(1)}\n{block}\n{match.group(2)}", html)
    if updated != html:
        INDEX.write_text(updated, encoding="utf-8")


def write_js(doc: dict) -> None:
    token = cache_token(doc)
    recent = {edition["id"] for edition in doc["editions"][:RECENT_EDITIONS]}
    first = [item for item in doc["items"] if item["edition"] in recent]
    rest = [item for item in doc["items"] if item["edition"] not in recent]
    head = dict(doc, items=first)
    if rest:
        head["archive"] = {"src": f"/data/digests-archive.js?v={token}", "count": len(rest)}

    def dump(value: object) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    JS.write_text(f"window.YANHUA_DIGESTS = {dump(head)};\n", encoding="utf-8")
    JS_ARCHIVE.write_text(f"window.YANHUA_DIGESTS_ARCHIVE = {dump(rest)};\n", encoding="utf-8")
    bust_asset_urls(token)


def write_feeds(doc: dict) -> None:
    by_edition = {e["id"]: e for e in doc["editions"]}
    counts: dict[str, int] = {}
    rss_items: list[str] = []
    json_items: list[dict] = []
    newest: datetime | None = None

    for item in doc["items"][:FEED_ITEMS]:
        edition = by_edition[item["edition"]]
        index = counts.get(edition["id"], 0)
        counts[edition["id"]] = index + 1
        stamp = edition_stamp(edition, index)
        newest = stamp if newest is None or stamp > newest else newest
        link = f"{SITE}/research/{item['id']}/zh.html"
        # The id stays the old reader address so feed readers do not show every item again.
        ident = f"{SITE}/#{item['id']}"
        title = f"{item['title']['zh']} / {item['title']['en']}"
        description = item["why"]["zh"]
        content = item_html(item)
        rss_items.append(
            "\n".join(
                [
                    "    <item>",
                    f"      <title>{escape(title)}</title>",
                    f"      <link>{escape(link)}</link>",
                    f"      <guid isPermaLink=\"false\">{escape(ident)}</guid>",
                    f"      <pubDate>{format_datetime(stamp)}</pubDate>",
                    f"      <category>{escape(edition['label']['zh'])}</category>",
                    f"      <description>{escape(description)}</description>",
                    f"      <content:encoded><![CDATA[{content}]]></content:encoded>",
                    "    </item>",
                ]
            )
        )
        json_items.append(
            {
                "id": ident,
                "url": link,
                "title": title,
                "summary": description,
                "content_html": content,
                "date_published": stamp.isoformat(),
                "tags": item.get("tags", []),
                "language": "zh-Hans",
            }
        )

    updated = newest or datetime.now(timezone.utc)
    channel_title = "演化日报 · Yanhua RSI & Harness Search"
    channel_desc = "递归自我改进与智能体框架搜索日报。Recursive self-improvement and agent harness search, in Chinese and English."
    rss = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>{escape(channel_title)}</title>
    <link>{SITE}/</link>
    <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>
    <description>{escape(channel_desc)}</description>
    <language>zh-Hans</language>
    <lastBuildDate>{format_datetime(updated)}</lastBuildDate>
{chr(10).join(rss_items)}
  </channel>
</rss>
"""
    RSS.write_text(rss, encoding="utf-8")
    feed = {
        "version": "https://jsonfeed.org/version/1.1",
        "title": channel_title,
        "home_page_url": f"{SITE}/",
        "feed_url": f"{SITE}/feed.json",
        "description": channel_desc,
        "language": "zh-Hans",
        "items": json_items,
    }
    JSON_FEED.write_text(json.dumps(feed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build() -> int:
    doc = load()
    found = problems(doc)
    if found:
        print("\n".join(found), file=sys.stderr)
        return 1
    write_research(doc)
    write_js(doc)
    write_home(doc)
    write_feeds(doc)
    print(f"built {len(doc['items'])} cards, {len(doc['editions'])} editions")
    return 0


def english_date(iso: str) -> str:
    year, month, day = (int(part) for part in iso.split("-"))
    return f"{day} {MONTHS[month - 1]} {year}"


def canonical_edition(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raise SystemExit("edition must be an object")
    edition = dict(raw)
    raw_id = str(edition.get("id") or "").strip()
    date = str(edition.get("date") or "").strip()
    if not date:
        match = DATE_RE.match(raw_id)
        date = match.group(0) if match else ""
    if not DATE_RE.fullmatch(date):
        raise SystemExit(f"edition date must be YYYY-MM-DD, got {date or raw_id!r}")
    label = edition.get("label") if isinstance(edition.get("label"), dict) else {}
    zh = str(label.get("zh") or "").strip()
    en = str(label.get("en") or "").strip()
    if not zh or not en or SLOT_LABEL_RE.search(zh) or SLOT_LABEL_RE.search(en):
        label = {"zh": date, "en": english_date(date)}
    else:
        label = {"zh": zh, "en": en}
    edition["id"] = date
    edition["date"] = date
    edition["slot"] = ""
    edition["label"] = label
    return edition


def edition_matches(existing: dict, edition: dict) -> bool:
    existing_id = str(existing.get("id") or "")
    existing_date = str(existing.get("date") or "")
    date = edition["date"]
    return existing_id == edition["id"] or existing_date == date or existing_id.startswith(date + "-")


def merge_items(doc: dict, edition: dict, incoming: list[dict], replace: bool) -> None:
    old_ids = {str(existing.get("id") or "") for existing in doc.get("editions") or [] if edition_matches(existing, edition)}
    old_ids.add(edition["id"])
    seen: set[str] = set()
    prepared: list[dict] = []
    for item in incoming:
        if not isinstance(item, dict) or not str(item.get("id") or "").strip():
            raise SystemExit("every appended item needs an id")
        item_id = str(item["id"])
        if item_id in seen:
            raise SystemExit(f"duplicate id in append file: {item_id}")
        seen.add(item_id)
        item["edition"] = edition["id"]
        prepared.append(item)

    editions: list[dict] = []
    placed = False
    for existing in doc.get("editions") or []:
        if edition_matches(existing, edition):
            if not placed:
                editions.append(edition)
                placed = True
            continue
        editions.append(existing)
    if not placed:
        editions.insert(0, edition)
    doc["editions"] = editions

    remaining = [item for item in doc.get("items") or [] if str(item.get("id") or "") not in seen]
    result: list[dict] = []
    pending: list[dict] = []
    inserted = False

    def flush() -> None:
        nonlocal inserted
        if inserted:
            return
        result.extend(prepared)
        if not replace:
            result.extend(pending)
        inserted = True

    for item in remaining:
        belongs = str(item.get("edition") or "") in old_ids
        if belongs and replace:
            flush()
            continue
        if belongs:
            item["edition"] = edition["id"]
            pending.append(item)
            continue
        if pending and not inserted:
            flush()
        result.append(item)
    if not inserted:
        if pending:
            flush()
        else:
            result = prepared + result
    doc["items"] = result


def append(path: Path, replace: bool = False) -> int:
    doc = load()
    patch = json.loads(path.read_text(encoding="utf-8"))
    edition = canonical_edition(patch["edition"])
    items = patch.get("items")
    if not isinstance(items, list):
        raise SystemExit("append file needs an items array")
    merge_items(doc, edition, items, replace)
    found = problems(doc)
    if found:
        print("\n".join(found), file=sys.stderr)
        return 1
    save_json(doc)
    return build()


def main(argv: list[str]) -> int:
    args = list(argv[1:])
    replace = "--replace-edition" in args
    args = [arg for arg in args if arg != "--replace-edition"]
    if not args or args[0] not in {"build", "check", "append"}:
        print(__doc__)
        return 2
    if args[0] == "check":
        found = problems(load())
        if found:
            print("\n".join(found), file=sys.stderr)
            return 1
        print("ok")
        return 0
    if args[0] == "build":
        return build()
    if len(args) != 2:
        print("append needs a path to an edition json file", file=sys.stderr)
        return 2
    return append(Path(args[1]), replace=replace)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
