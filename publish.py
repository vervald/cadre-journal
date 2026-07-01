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


# maps the rubric to a cover-art palette class
COVER_MAP = {
    "festival circuit": "festival",
    "festivals": "festival",
    "world cinema": "world",
    "craft": "craft",
    "auteurs": "auteurs",
    "dispatch": "dispatch",
}


def cover_class(rubric):
    return COVER_MAP.get(rubric.strip().lower(), "default")


# shared header (relative prefix differs for article pages vs root)
def header(prefix=""):
    return f"""<header class="site-head">
  <div class="wrap">
    <h1 class="site-title"><a href="{prefix}index.html">CADRE</a></h1>
    <div class="site-tagline">Independent cinema journal · festivals · auteurs · world cinema</div>
    <nav class="nav">
      <a href="{prefix}index.html">Journal</a>
      <a href="{prefix}festivals.html">Festivals</a>
      <a href="{prefix}archive.html">Archive</a>
      <a href="{prefix}standards.html">Standards</a>
      <a href="{prefix}about.html">About</a>
      <a href="{prefix}contact.html">Contact</a>
    </nav>
  </div>
</header>"""


def footer(prefix=""):
    return f"""<footer class="site-foot">
  <div class="wrap">
    <div class="cols">
      <div>
        <div class="brand">CADRE</div>
        <p>An independent journal on auteur and festival cinema. The festival circuit, world cinema, and the craft of direction — since 2026.</p>
      </div>
      <div>
        <h4>Sections</h4>
        <ul>
          <li><a href="{prefix}festivals.html">Festivals</a></li>
          <li><a href="{prefix}archive.html">Archive</a></li>
          <li><a href="{prefix}standards.html">Editorial standards</a></li>
        </ul>
      </div>
      <div>
        <h4>Contact</h4>
        <ul>
          <li><a href="{prefix}about.html">About</a></li>
          <li><a href="{prefix}contact.html">Contact &amp; imprint</a></li>
          <li><a href="{prefix}rss.xml">RSS</a></li>
        </ul>
      </div>
    </div>
    <div class="legal">
      <span>© 2026 CADRE — independent cinema journal</span>
      <span>editor@cadre-journal.example · Published bi-weekly</span>
    </div>
  </div>
</footer>"""


ARTICLE_TMPL = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — CADRE</title>
<meta name="description" content="{description}">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700;9..144,900&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../css/style.css">
</head>
<body>

{header}

<main class="article">
  <div class="article-hero cover cover--{cover}">
    <span class="strip top"></span><span class="strip bot"></span>
    <span class="cover__cat">{rubric}</span>
    <span class="cover__mark">C</span>
    <div class="inner">
      <div class="meta">{rubric} · {date_long}</div>
      <h1>{title}</h1>
    </div>
  </div>

  <div class="article-body">
    <p class="lede">{lede}</p>
{body}
    <div class="byline">By the editors of CADRE · {rubric}</div>
    <p class="back"><a href="../index.html">← All pieces</a></p>
  </div>
</main>

{footer}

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
    cards = re.split(r"(?=    <article class=\"card\">)", inner)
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

    cov = cover_class(rubric)

    # 1) article page
    article_html = ARTICLE_TMPL.format(
        title=html.escape(title), description=html.escape(description),
        rubric=html.escape(rubric), date_long=date_long, cover=cov,
        lede=html.escape(lede), body=md_body_to_html(body),
        header=header("../"), footer=footer("../"))
    write(os.path.join(ARTICLES, fname), article_html)

    # 2) homepage feed (newest first, trimmed)
    card = (
        f'    <article class="card">\n'
        f'      <a class="card__cover cover cover--{cov}" href="articles/{fname}" aria-label="Read">\n'
        f'        <span class="strip top"></span><span class="strip bot"></span>\n'
        f'        <span class="cover__cat">{html.escape(rubric)}</span><span class="cover__mark">C</span>\n'
        f'      </a>\n'
        f'      <div class="card__body">\n'
        f'        <div class="meta">{html.escape(rubric)} · {date_long}</div>\n'
        f'        <h2><a href="articles/{fname}">{html.escape(title)}</a></h2>\n'
        f'        <p>{html.escape(lede)}</p>\n'
        f'      </div>\n'
        f'    </article>\n')
    idx = os.path.join(ROOT, "index.html")
    content, inner = insert_between(idx, "<!-- FEED:START -->", "<!-- FEED:END -->", "\n" + card)
    s = content.index("<!-- FEED:START -->") + len("<!-- FEED:START -->")
    e = content.index("<!-- FEED:END -->")
    content = content[:s] + trim_feed(content[s:e], MAX_FEED) + content[e:]
    write(idx, content)

    # 3) archive row
    day_label = f"{d.day:02d} {MONTHS_ABBR[d.month]}"
    arch_row = (f'  <div class="list-row"><span class="d">{day_label}</span>'
                f'<h2><a href="articles/{fname}">{html.escape(title)}</a>'
                f'<span class="r">{html.escape(rubric)}</span></h2></div>\n')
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
