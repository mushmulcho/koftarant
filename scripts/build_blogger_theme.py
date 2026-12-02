#!/usr/bin/env python3
"""Build the Blogger theme from blogger/ (template.xml, theme.css, head.js, theme.js).

    python3 scripts/build_blogger_theme.py

writes export/blogger-theme.xml (upload it in Blogger: Theme -> ⋮ -> Restore)
and export/blogger-theme-preview.html (a local look at it with real posts).
The campaign list in the sidebar is filled in newest first from config.json.
"""
import html
import re
import json
import os
import sys
import xml.dom.minidom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from export_blogger import ROOT, OUT, absolute_images, campaign_of, campaigns_newest_first, labels  # noqa: E402

SRC = os.path.join(ROOT, "blogger")


def read(name):
    return open(os.path.join(SRC, name), encoding="utf-8").read()


INCLUDABLE = r"<b:includable id='{id}'[^>]*?(?:/>|>[\s\S]*?</b:includable>)"


def with_blogger_widgets(theme):
    """Put Blogger's own widgets into the template.

    Blogger refuses to save a theme that leaves out a widget the blog has, and a
    widget only shows in the section it was created in. So every section and widget
    of the base theme (Contempo, blogger/contempo-base.xml) is kept with its id;
    only the markup of Blog1 and Label1 is replaced by ours (blogger/includables.xml).
    """
    base = read("contempo-base.xml")
    ours = read("includables.xml")
    a, b = base.index("<b:defaultmarkups>"), base.index("</b:defaultmarkups>") + len("</b:defaultmarkups>")
    theme = theme.replace("<!--DEFAULTMARKUPS-->", base[a:b])

    def restyle(widget_xml):
        wid = re.search(r"id='(\w+)'", widget_xml).group(1)
        mine = re.search(r"<widget id='%s'>([\s\S]*?)</widget>" % wid, ours)
        if not mine:
            return widget_xml
        for inc in re.findall(r"<b:includable id='(\w+)'", mine.group(1)):
            widget_xml = re.sub(INCLUDABLE.format(id=inc), "", widget_xml)
        return widget_xml.replace("</b:widget>", mine.group(1).strip() + "\n</b:widget>")

    others = []
    for sec in re.findall(r"<b:section [\s\S]*?</b:section>", base):
        sid = re.search(r"id='(\w+)'", sec).group(1)
        sec = re.sub(r"<b:widget [\s\S]*?</b:widget>", lambda m: restyle(m.group(0)), sec)
        slot = "<!--SECTION:%s-->" % sid
        if slot in theme:
            theme = theme.replace(slot, sec)
        else:
            others.append(sec)
    theme = theme.replace("<!--OTHER_SECTIONS-->", "\n".join(others))
    assert "<!--SECTION:" not in theme, "a section of the template is missing from the base theme"
    return theme


def main():
    posts = json.load(open(os.path.join(ROOT, "data", "posts.json"), encoding="utf-8"))["posts"]
    order = campaigns_newest_first(posts)
    css, head_js = read("theme.css"), read("head.js")
    authors = {}
    for p in posts:
        authors.setdefault(p["author"], []).append(re.sub(r"\s+", " ", p["title"]).strip())
    body_js = (read("theme.js").replace("/*CAMPAIGNS*/[]", json.dumps(order, ensure_ascii=False))
               .replace("/*AUTHORS*/{}", json.dumps(authors, ensure_ascii=False)))
    for part in (css, head_js, body_js):
        assert "]]>" not in part, "]]> would end the CDATA block"
    theme = (read("template.xml").replace("/*CSS*/", css)
             .replace("/*HEAD_JS*/", head_js).replace("/*BODY_JS*/", body_js))
    theme = with_blogger_widgets(theme)
    xml.dom.minidom.parseString(theme.encode("utf-8"))  # must be well-formed XML, or Blogger refuses it
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "blogger-theme.xml"), "w", encoding="utf-8") as fh:
        fh.write(theme)
    print("export/blogger-theme.xml:", len(theme) // 1024, "KB; campaigns:", ", ".join(order))

    # Local preview: the same CSS and scripts around markup like Blogger's, with real posts.
    e = html.escape
    counts = {}
    for p in posts:
        c = campaign_of(p)
        if c:
            counts[c] = counts.get(c, 0) + 1
    side = "".join(f'<a class="camp" data-label="{e(c)}" href="#"> {e(c)}<small>{n} публикации</small></a>'
                   for c, n in sorted(counts.items()))
    items = "".join(
        f'<a class="item" href="?post={i}"><h2>{e(p["title"])}</h2><div class="meta">{p["published"][:10]} · {e(p["author"])}'
        + (f' · {len(p["comments"])} коментара' if p["comments"] else "")
        + '</div><p class="snip">snippet…</p></a>' for i, p in enumerate(posts[:12]))
    p = next(p for p in posts if p["comments"] and "images/" in p["html"])
    full = (f'<article class="one"><a class="back" href="?">← Към всички</a><h2 class="t">{e(p["title"])}</h2>'
            f'<div class="meta">{p["published"][:10]} · {e(p["author"])}</div><div class="tags">'
            + "".join(f'<a class="tag" href="#">{e(l)}</a>' for l in labels(p))
            + f'</div><div class="body post-body">{absolute_images(p["html"])}</div><div class="comments-wrap"><h4>Коментари</h4><ol>'
            + "".join(f'<li class="comment"><div class="comment-block"><div class="comment-header"><cite class="user"><a href="#">{e(c["author"])}</a></cite>'
                      f'<span class="datetime"><a href="#">{c["published"][:10]}</a></span></div><p class="comment-content">{c["html"]}</p>'
                      f'<span class="comment-actions"><a href="#">Отговор</a></span></div></li>' for c in p["comments"])
            + "</ol></div></article>")
    page = f"""<!DOCTYPE html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Preview</title><script>{head_js}</script><style>{css}</style></head><body>
<header class="top"><div class="in"><h1><a href="?">Three Legged Goblin</a></h1><p class="sub">D&amp;D, Warhammer и други кампании</p></div>
<div class="themes"><button aria-expanded="false" id="theme-btn" type="button">◐ Тема</button><ul hidden id="theme-list" role="menu"></ul></div></header>
<div class="layout"><aside class="side"><details class="camps"><summary>Кампании</summary><a class="camp all" href="?">Всички публикации</a>
<div class="camp-list">{side}</div></details></aside><main class="content"><form class="search"><input id="q" name="q" type="search" placeholder="Търси име, място, NPC…"></form>
<div class="posts" id="list">{items}</div><div id="full" hidden>{full}</div><nav class="pager"><a class="older" href="#">По-стари →</a></nav></main></div>
<footer>Цялото съдържание е архивирано и в <a href="#">архива с търсачка</a>.</footer>
<script>if(location.search.indexOf('post=')>0){{document.getElementById('list').innerHTML=document.getElementById('full').innerHTML;}}</script>
<script>{body_js}</script></body></html>"""
    with open(os.path.join(OUT, "blogger-theme-preview.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    print("export/blogger-theme-preview.html written")


if __name__ == "__main__":
    main()
