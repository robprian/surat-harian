#!/usr/bin/env python3
"""Build static Surat Harian site from ~/workspace/daily-letters/*.html into ./public"""
import os, re, glob, shutil, html

SRC = os.path.expanduser("~/workspace/daily-letters")
OUT = os.path.dirname(os.path.abspath(__file__))

CSS = """
@import url("https://fonts.googleapis.com/css2?family=Alegreya:ital,wght@0,400;0,500;0,600;0,700;1,400;1,700&family=Caveat:wght@400;500;600;700&family=Oooh+Baby&family=Tenor+Sans&display=swap");
:root{--paper:#f1e7da;--card:#fff;--ink:#23221f;--soft:#6f6555;--accent:#a13f04;--highlight:#ffe3c0;--line:#e3d6c1}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font-family:Alegreya,Georgia,serif;font-size:1.1875rem;line-height:1.5}
.wrap{margin:0 auto;max-width:680px;padding:56px 16px 80px}
.site-title{font-family:Caveat,cursive;font-size:clamp(3rem,9vw,4.5rem);color:var(--accent);text-align:center;margin:0;line-height:1}
.site-sub{text-align:center;color:var(--soft);font-style:italic;margin:.5rem 0 2.5rem}
.dateline{text-align:center;font-style:italic;margin:0 0 1rem}
.title{font-family:Caveat,cursive;font-size:clamp(2.6rem,8vw,4rem);color:var(--accent);text-align:center;line-height:.95;margin:0 0 1.75rem;font-weight:500}
.lead{font-size:1.45rem;font-weight:600}
p{margin:0 0 1.6rem}
h2{font-family:"Tenor Sans",Georgia,serif;font-weight:400;font-size:1.9rem;margin:1.8rem 0 .8rem}
mark{background:linear-gradient(104deg,transparent .5%,var(--highlight) .5%,var(--highlight) 96%,transparent 96%);padding:.05em .15em;color:inherit}
.pullquote{background:var(--card);border:1px solid var(--line);border-radius:16px;box-shadow:0 12px 28px -22px rgba(35,34,31,.28);font-family:Caveat,cursive;font-size:1.6rem;line-height:1.25;margin:1.7rem 0;padding:1rem 1.2rem}
.byline{font-family:"Oooh Baby",Caveat,cursive;font-size:2.375rem;color:var(--accent);margin:1.4rem 0}
.cover{width:100%;border-radius:16px;margin:0 0 2rem;display:block}
.archive{list-style:none;padding:0;margin:0}
.archive li{border-bottom:1px solid var(--line)}
.archive a{display:flex;justify-content:space-between;gap:1rem;padding:.85rem .25rem;color:var(--ink);text-decoration:none}
.archive a:hover{color:var(--accent)}
.archive .d{color:var(--soft);font-size:.95rem;white-space:nowrap}
.nav{display:flex;justify-content:space-between;gap:1rem;margin-top:3rem;font-size:1rem}
.nav a{color:var(--accent);text-decoration:none}
.foot{text-align:center;color:var(--soft);font-style:italic;margin-top:3rem}
"""

def extract(path):
    s = open(path, encoding="utf-8").read()
    title = re.search(r"<title>(.*?)</title>", s, re.S)
    title = html.unescape(title.group(1).strip()) if title else os.path.basename(path)
    m = re.search(r'<article class="article">(.*?)</article>', s, re.S)
    body = m.group(1).strip() if m else ""
    # drop divider hr (styled via svg data uri in originals)
    body = re.sub(r'<hr class="divider">', "", body)
    date = os.path.basename(path)[:10]
    dateline = re.search(r'class="dateline">(.*?)</p>', body)
    dateline = html.unescape(dateline.group(1).strip()) if dateline else date
    return date, title, dateline, body

def page(title, inner):
    return f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} — Surat Harian</title>
<meta name="description" content="Cerita pendek dan quote harian, satu edisi baru setiap pagi.">
<style>{CSS}</style></head>
<body><main class="wrap">{inner}</main></body></html>
"""

def main():
    files = sorted(glob.glob(os.path.join(SRC, "20*.html")))
    editions = [extract(f) for f in files]
    editions = [e for e in editions if e[3]]
    if os.path.isdir(os.path.join(OUT, "edisi")):
        shutil.rmtree(os.path.join(OUT, "edisi"))
    os.makedirs(os.path.join(OUT, "edisi"))
    # copy cover jpgs
    covers = {}
    for jpg in glob.glob(os.path.join(SRC, "20*.jpg")):
        date = os.path.basename(jpg)[:10]
        covers.setdefault(date, os.path.basename(jpg))
        shutil.copy(jpg, os.path.join(OUT, "edisi", os.path.basename(jpg)))

    for i, (date, title, dateline, body) in enumerate(editions):
        cover = ""
        if date in covers:
            cover = f'<img class="cover" src="{covers[date]}" alt="Kartu ilustrasi {html.escape(title)}">'
        prev_link = (f'<a href="{editions[i-1][0]}.html">← {html.escape(editions[i-1][1])}</a>'
                     if i > 0 else "<span></span>")
        next_link = (f'<a href="{editions[i+1][0]}.html">{html.escape(editions[i+1][1])} →</a>'
                     if i < len(editions) - 1 else "<span></span>")
        inner = f"""{body}
{cover}
<nav class="nav">{prev_link}<a href="../">Arsip</a>{next_link}</nav>"""
        with open(os.path.join(OUT, "edisi", f"{date}.html"), "w", encoding="utf-8") as f:
            f.write(page(title, inner))

    latest = editions[-1]
    items = "\n".join(
        f'<li><a href="edisi/{d}.html"><span>{html.escape(t)}</span><span class="d">{html.escape(dl)}</span></a></li>'
        for d, t, dl, _ in reversed(editions))
    inner = f"""<h1 class="site-title">Surat Harian</h1>
<p class="site-sub">Satu cerita pendek dan satu quote, setiap pagi.</p>
{latest[3]}
<p style="text-align:center"><a href="edisi/{latest[0]}.html" style="color:var(--accent)">Buka edisi hari ini</a></p>
<h2>Arsip</h2>
<ul class="archive">{items}</ul>
<p class="foot">Ditulis setiap pagi, ditandatangani rgw.</p>"""
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(page("Surat Harian", inner))
    print(f"{len(editions)} editions -> {OUT}")

if __name__ == "__main__":
    main()
