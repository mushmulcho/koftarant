#!/usr/bin/env python3
"""Make Blogger import files from the archive (data/posts.json).

Blogger -> Settings -> Manage blog -> Import content takes these files.
Every post keeps its title, date, labels and comments. Images point to the
copies on this site (config.json "site"), so they keep working even if the
old blog and its image hosting disappear.

    python3 scripts/export_blogger.py

writes export/blogger-test.xml (2 posts, to try the import first) and
export/blogger-import-1.xml, -2.xml ... (all posts, split so no file is big).
Only the Python standard library is used.
"""
import json
import os
import re
from xml.sax.saxutils import escape, quoteattr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
SITE = CONFIG["site"].rstrip("/") + "/"
OUT = os.path.join(ROOT, "export")
PER_FILE = 50  # keeps every file under 1 MB

KIND = "http://schemas.google.com/blogger/2008/kind#"
LOCAL_IMG = re.compile(r"""(?<=["'(=])images/([0-9a-f]{16}\.\w+)""")


def absolute_images(html):
    return LOCAL_IMG.sub(lambda m: SITE + "images/" + m.group(1), html)


def author(name):
    return f"<author><name>{escape(name)}</name><email>noreply@blogger.com</email></author>"


def campaign_label(name):
    """The Blogger label for a campaign in config.json (glitch marks dropped: C҉Y҉_҉B҉O҉R҉G -> CY_BORG)."""
    return name.replace("҉", "").strip()


CAMPAIGN_RULES = [(campaign_label(c["name"]), re.compile(c["match"], re.I)) for c in CONFIG["campaigns"]]


def campaign_of(p):
    """The campaign label for a post (first matching rule in config.json), or None."""
    return next((label for label, rx in CAMPAIGN_RULES if rx.search(p["title"].strip())), None)


def campaigns_newest_first(posts):
    first = {}
    for p in posts:
        c = campaign_of(p)
        if c and (c not in first or p["published"] < first[c]):
            first[c] = p["published"]
    return sorted(first, key=first.get, reverse=True)


def labels(p):
    """The post's own labels plus its campaign (an own label that only differs in case is dropped)."""
    camp = campaign_of(p)
    own = [l for l in p["labels"] if not camp or l.lower() != camp.lower()]
    return ([camp] if camp else []) + own


def entries(p):
    out = [
        "<entry>",
        f"<id>{escape(p['id'])}</id>",
        f"<published>{p['published']}</published><updated>{p['updated']}</updated>",
        f"<category scheme='http://schemas.google.com/g/2005#kind' term='{KIND}post'/>",
        *(f"<category scheme='http://www.blogger.com/atom/ns#' term={quoteattr(l)}/>" for l in labels(p)),
        f"<title type='text'>{escape(p['title'])}</title>",
        f"<content type='html'>{escape(absolute_images(p['html']))}</content>",
    ]
    if p.get("url"):
        out.append(f"<link rel='alternate' type='text/html' href={quoteattr(p['url'])} title={quoteattr(p['title'])}/>")
    out += [author(p["author"]), "</entry>"]
    # comments have no ids in the archive: make unique ones from the post's id
    for n, c in enumerate(p.get("comments", []), 1):
        out += [
            "<entry>",
            f"<id>{escape(p['id'])}{n:04d}</id>",
            f"<published>{c['published']}</published><updated>{c['published']}</updated>",
            f"<category scheme='http://schemas.google.com/g/2005#kind' term='{KIND}comment'/>",
            "<title type='text'></title>",
            f"<content type='html'>{escape(absolute_images(c['html']))}</content>",
            author(c["author"]),
            f"<thr:in-reply-to ref={quoteattr(p['id'])} href={quoteattr(p.get('url', ''))} type='text/html'/>",
            "</entry>",
        ]
    return out


def write(name, posts, blog_id):
    lines = [
        "<?xml version='1.0' encoding='UTF-8'?>",
        "<feed xmlns='http://www.w3.org/2005/Atom' xmlns:thr='http://purl.org/syndication/thread/1.0'"
        " xmlns:gd='http://schemas.google.com/g/2005'>",
        f"<id>{escape(blog_id)}</id>",
        f"<updated>{max(p['updated'] for p in posts)}</updated>",
        f"<title type='text'>{escape(CONFIG['title'])}</title>",
        "<generator version='7.00' uri='http://www.blogger.com'>Blogger</generator>",
    ]
    for p in posts:
        lines += entries(p)
    lines.append("</feed>")
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"{name}: {len(posts)} posts, {sum(len(p.get('comments', [])) for p in posts)} comments, "
          f"{os.path.getsize(path) // 1024} KB")


def main():
    posts = json.load(open(os.path.join(ROOT, "data", "posts.json"), encoding="utf-8"))["posts"]
    posts = sorted(posts, key=lambda p: p["published"])  # oldest first
    blog_id = posts[0]["id"].split(".post-")[0]
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.startswith("blogger-") and f.endswith(".xml"):
            os.remove(os.path.join(OUT, f))
    # the test file: the oldest post with comments and the oldest post with an image
    commented = next(p for p in posts if p.get("comments"))
    pictured = next(p for p in posts if LOCAL_IMG.search(p["html"]) and p is not commented)
    write("blogger-test.xml", [commented, pictured], blog_id)
    for i in range(0, len(posts), PER_FILE):
        write(f"blogger-import-{i // PER_FILE + 1}.xml", posts[i:i + PER_FILE], blog_id)


if __name__ == "__main__":
    main()
