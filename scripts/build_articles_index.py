#!/usr/bin/env python3
"""Writes articles/index.html, a grid of every article in articles/<slug>/index.html, newest first.

Each article page supplies its own card: <title>, <meta name="description"> and
<meta property="article:published_time">. Run from the repository root after adding an article.
"""
import datetime
import html
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTICLES = ROOT / "articles"


class ArticleMeta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title, self.description, self.published = "", "", ""
        self._in_title = self._in_article = False
        self.article_text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "article":
            self._in_article = True
        elif tag == "meta" and a.get("name") == "description":
            self.description = a.get("content", "")
        elif tag == "meta" and a.get("property") == "article:published_time":
            self.published = a.get("content", "")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "article":
            self._in_article = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._in_article:
            self.article_text.append(data)


def read_article(page):
    meta = ArticleMeta()
    meta.feed(page.read_text(encoding="utf-8"))
    missing = [f for f in ("title", "description", "published") if not getattr(meta, f)]
    if missing:
        raise SystemExit(f"{page}: missing {', '.join(missing)}")
    words = len(re.findall(r"\w+", " ".join(meta.article_text)))
    return {
        "slug": page.parent.name,
        "title": meta.title.strip(),
        "description": meta.description,
        "date": datetime.date.fromisoformat(meta.published),
        "minutes": max(1, round(words / 230)),
    }


def card(a):
    return f"""  <a class="card" href="{html.escape(a['slug'])}/">
    <h2>{html.escape(a['title'])}</h2>
    <p>{html.escape(a['description'])}</p>
    <p class="muted">{a['date'].day} {a['date']:%B %Y} · {a['minutes']} min read</p>
  </a>"""


def main():
    articles = sorted((read_article(p) for p in ARTICLES.glob("*/index.html")),
                      key=lambda a: a["date"], reverse=True)
    cards = "\n".join(card(a) for a in articles)
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Articles</title>
<meta name="description" content="Articles on Android, Kotlin and engineering practice.">
<link rel="canonical" href="https://chands.github.io/articles/">
<style>
  :root {{ --bg: #ffffff; --text: #1c1c1e; --muted: #6b6b70; --line: #e5e5ea; --accent: #0a6cff; --card: #f5f6fa; }}
  @media (prefers-color-scheme: dark) {{ :root {{ --bg: #000000; --text: #f2f2f7; --muted: #a1a1a6; --line: #2c2c2e; --accent: #4a9dff; --card: #1c1c1e; }} }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--text); font: 16px/1.55 -apple-system, "Segoe UI", Roboto, system-ui, sans-serif; }}
  main {{ max-width: 1040px; margin: 0 auto; padding: 24px 16px 48px; }}
  h1 {{ font-size: 1.9rem; line-height: 1.2; margin: 8px 0 24px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; }}
  .card {{ display: flex; flex-direction: column; gap: 8px; padding: 20px; border-radius: 14px; background: var(--card);
          border: 1px solid var(--line); color: inherit; text-decoration: none; transition: border-color .15s, transform .15s; }}
  .card:hover, .card:focus-visible {{ border-color: var(--accent); transform: translateY(-2px); }}
  .card h2 {{ font-size: 1.12rem; line-height: 1.3; margin: 0; }}
  .card p {{ margin: 0; }}
  .card .muted {{ margin-top: auto; padding-top: 8px; }}
  .muted {{ color: var(--muted); font-size: .9rem; }}
  a {{ color: var(--accent); }}
  footer {{ margin-top: 48px; padding-top: 16px; border-top: 1px solid var(--line); }}
</style>
</head>
<body>
<main>
<h1>Articles</h1>
<div class="grid">
{cards}
</div>
<footer class="muted"><a href="../">Home</a> · <a href="https://github.com/chands">Contact</a></footer>
</main>
</body>
</html>
"""
    (ARTICLES / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote articles/index.html with {len(articles)} article(s)")


if __name__ == "__main__":
    main()
