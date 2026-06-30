#!/usr/bin/env python3
"""
CADRE publishing engine.

Renders every markdown draft in drafts/ into a full article page and wires it
into the homepage feed, the archive, and the RSS feed — in one command.

Usage:
    python3 publish.py            # publish all drafts in drafts/
    python3 publish.py --dry-run  # show what would happen, change nothing

Draft format (drafts/my-article.md):

    ---
    title: Your article headline
    rubric: Festival circuit
    date: 2026-07-12          # optional, defaults to today
    lede: A one-paragraph italic standfirst.
    description: SEO description for <meta> (optional, defaults to lede)
    ---

    An ordinary paragraph.

    ## A subheading

    > A pull-quote.

    Another paragraph.

Published drafts are moved to drafts/published/ so they are not re-rendered.
"""

import os
import re
import sys
import html
import datetime
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
DRAFTS = os.path.join(ROOT, "drafts")
DONE = os.path.join(DRAFTS, "published")
ARTICLES = os.path.join(ROOT, "articles")
MAX_FEED = 6  # how many cards to keep on the homepage

MONTHS_EN = ["", "January", "February", "March", "April", "May", "June",
             "July", "August", "September", "October", "November", "December"]
MONTHS_ABBR = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
RSS_DAY = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

DRY = "--dry-run" in sys.argv


def slugify(title):
    t = title.lower()
    # transliterate cyrillic so slugs stay url-safe
    table = {
        'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ё':'e','ж':'zh','з':'z',
        'и':'i','й':'y','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r',
        'с':'s','т':'t','у':'u','ф':'f','х':'h','ц':'ts','ч':'ch','ш':'sh',
        'щ':'sch','ъ':'','ы':'y','ь':'','э':'e','ю':'yu','я':'ya'}
    t = ''.join(table.get(c, c) for c in t)
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t or "article"


def parse_draft(text):
    m = re.match(r"\s*---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        raise ValueError("draft is missing the --- frontmatter --- block")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, m.group(2).strip()


def md_body_to_html(body):
    out = []
    for block in re.split(r"\n\s*\n", body.strip()):
        block = block.strip()
        if not block:
            continue
        if block.startswith("## "):
            out.append(f"  <h2>{html.escape(block[3:].strip())}</h2>")
        elif block.startswith(">"):
            quote = " ".join(l.lstrip("> ").strip() for l in block.splitlines())
            out.append(f"  <blockquote>{html.escape(quote)}</blockquote>")
        else:
            para = html.escape(" ".join(block.splitlines()))
            out.append(f"  <p>{para}</p>")
    return "\n".join(out)


ARTICLE_TMPL = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — CADRE</title>
<meta name="description" content="{description}">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../css/style.css">
</head>
<body>
<header class="site-head"><div class="wrap">
  <h1 class="site-title"><a href="../index.html">CADRE</a></h1>
  <div class="site-tagline">Independent cinema journal</div>
  <nav class="nav"><a href="../index.html">Journal</a><a href="../archive.html">Archive</a><a href="../about.html">About</a></nav>
</div></header>

<main class="wrap article">
  <div class="meta">{rubric} · {date_long}</div>
  <h1>{title}</h1>
  <p class="lede">{lede}</p>
{body}
  <div class="byline">By the editors of CADRE · {rubric}</div>
  <p class="back"><a href="../index.html">← All pieces</a></p>
</main>
<footer class="site-foot"><div class="wrap">CADRE · est. 2026</div></footer>
</body>
</html>
"""


def insert_between(path, start, end, new_block, prepend=True):
    with open(path, encoding="utf-8") as f:
        content = f.read()
    s = content.index(start) + len(start)
    e = content.index(end)
    inner = content[s:e]
    inner = (new_block + inner) if prepend else (inner + new_block)
    return content[:s] + inner + content[e:], inner


def trim_feed(inner, maxn):
    cards = re.split(r"(?=  <article class=\"post-card\">)", inner)
    cards = [c for c in cards if c.strip()]
    if len(cards) > maxn:
        kept = cards[:maxn]
        return "\n" + "".join(kept)
    return inner


def write(path, content):
    if DRY:
        print(f"  [dry-run] would write {os.path.relpath(path, ROOT)}")
        return
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def publish_one(draft_path):
    with open(draft_path, encoding="utf-8") as f:
        meta, body = parse_draft(f.read())

    title = meta["title"]
    rubric = meta.get("rubric", "Dispatch")
    lede = meta.get("lede", "")
    description = meta.get("description", lede)[:180]
    date_str = meta.get("date") or datetime.date.today().isoformat()
    d = datetime.date.fromisoformat(date_str)
    slug = meta.get("slug") or slugify(title)
    fname = f"{slug}.html"

    date_long = f"{d.day} {MONTHS_EN[d.month]} {d.year}"
    date_abbr = f"{d.day:02d} {MONTHS_ABBR[d.month]} {d.year}"
    rss_date = f"{RSS_DAY[d.weekday()]}, {d.day:02d} {MONTHS_ABBR[d.month]} {d.year} 09:00:00 +0000"

    # 1) article page
    article_html = ARTICLE_TMPL.format(
        title=html.escape(title), description=html.escape(description),
        rubric=html.escape(rubric), date_long=date_long,
        lede=html.escape(lede), body=md_body_to_html(body))
    write(os.path.join(ARTICLES, fname), article_html)

    # 2) homepage feed (newest first, trimmed)
    card = (
        f'  <article class="post-card">\n'
        f'    <div class="meta">{html.escape(rubric)} · {date_long}</div>\n'
        f'    <h2><a href="articles/{fname}">{html.escape(title)}</a></h2>\n'
        f'    <p>{html.escape(lede)}</p>\n'
        f'  </article>\n')
    idx = os.path.join(ROOT, "index.html")
    content, inner = insert_between(idx, "<!-- FEED:START -->", "<!-- FEED:END -->", "\n" + card)
    s = content.index("<!-- FEED:START -->") + len("<!-- FEED:START -->")
    e = content.index("<!-- FEED:END -->")
    content = content[:s] + trim_feed(content[s:e], MAX_FEED) + content[e:]
    write(idx, content)

    # 3) archive row
    arch_row = (f'  <article class="post-card"><div class="meta">{date_abbr} · '
                f'{html.escape(rubric)}</div><h2><a href="articles/{fname}">'
                f'{html.escape(title)}</a></h2></article>\n')
    arch = os.path.join(ROOT, "archive.html")
    content, _ = insert_between(arch, "<!-- ARCHIVE:START -->", "<!-- ARCHIVE:END -->", "\n" + arch_row)
    write(arch, content)

    # 4) rss item
    item = (f'  <item>\n'
            f'    <title>{html.escape(title)}</title>\n'
            f'    <link>https://cadre-journal.example/articles/{fname}</link>\n'
            f'    <pubDate>{rss_date}</pubDate>\n'
            f'    <description>{html.escape(lede)}</description>\n'
            f'  </item>\n')
    rss = os.path.join(ROOT, "rss.xml")
    content, _ = insert_between(rss, "<!-- ITEMS:START -->", "<!-- ITEMS:END -->", "\n" + item)
    write(rss, content)

    # 5) retire the draft
    if not DRY:
        os.makedirs(DONE, exist_ok=True)
        shutil.move(draft_path, os.path.join(DONE, os.path.basename(draft_path)))

    print(f"  published: {title}  ->  articles/{fname}")


def main():
    if not os.path.isdir(DRAFTS):
        os.makedirs(DRAFTS, exist_ok=True)
        print("Created drafts/ — drop markdown drafts there and re-run.")
        return
    drafts = sorted(
        os.path.join(DRAFTS, f) for f in os.listdir(DRAFTS)
        if f.endswith(".md"))
    if not drafts:
        print("No drafts to publish in drafts/.")
        return
    print(f"Publishing {len(drafts)} draft(s){' [dry-run]' if DRY else ''}:")
    for d in drafts:
        try:
            publish_one(d)
        except Exception as e:
            print(f"  ERROR in {os.path.basename(d)}: {e}")
    print("Done.")


if __name__ == "__main__":
    main()
