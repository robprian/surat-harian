#!/usr/bin/env python3
"""Build Surat Harian book-style static site from ~/workspace/daily-letters/*.html.

Output (repo root): index.html (interactive book), edisi/YYYY-MM-DD.html (single sheet),
edisi/*.jpg covers. Rebuild is idempotent.
"""
import os, re, glob, shutil, html, json

SRC = os.path.expanduser("~/workspace/daily-letters")
OUT = os.path.dirname(os.path.abspath(__file__))

FONTS = ('@import url("https://fonts.googleapis.com/css2?'
         'family=Alegreya:ital,wght@0,400;0,500;0,600;0,700;1,400;1,700'
         '&family=Caveat:wght@400;500;600;700&family=Oooh+Baby'
         '&family=Tenor+Sans&display=swap");')

BOOK_CSS = FONTS + """
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{background:radial-gradient(1200px 800px at 50% 30%,#3a2c22,#241a13 70%);
  color:#23221f;font-family:Alegreya,Georgia,serif;min-height:100vh;
  display:flex;flex-direction:column;align-items:center;overflow-x:hidden}
header{padding:22px 16px 6px;text-align:center;color:#f1e7da}
header h1{font-family:Caveat,cursive;font-size:clamp(2.4rem,6vw,3.4rem);margin:0;line-height:1;color:#f5d9a8}
header p{margin:.3rem 0 0;font-style:italic;color:#cdbfa9}
.stage{perspective:2200px;width:min(1060px,96vw);margin:14px auto 6px;position:relative}
.stage::before,.stage::after{content:"";position:absolute;top:6px;bottom:6px;width:14px;z-index:0}
.stage::before{left:-12px;border-radius:6px 0 0 6px;transform:skewY(1.2deg);
  background:repeating-linear-gradient(90deg,#e7d9bd 0 2px,#c9b896 2px 3px);box-shadow:-6px 10px 18px rgba(0,0,0,.45)}
.stage::after{right:-12px;border-radius:0 6px 6px 0;transform:skewY(-1.2deg);
  background:repeating-linear-gradient(90deg,#c9b896 0 1px,#e7d9bd 1px 3px);box-shadow:6px 10px 18px rgba(0,0,0,.45)}
@media(max-width:760px){.stage::before,.stage::after{display:none}}
.book{position:relative;width:100%;aspect-ratio:16/10.4;max-height:76vh;z-index:1;
  transform:rotateX(3deg);transform-style:preserve-3d;filter:drop-shadow(0 34px 44px rgba(0,0,0,.6))}
.book::after{content:"";position:absolute;left:50%;top:0;bottom:0;width:46px;transform:translateX(-50%);
  background:linear-gradient(90deg,transparent,rgba(90,60,20,.28) 42%,rgba(60,38,10,.5) 50%,rgba(90,60,20,.28) 58%,transparent);
  pointer-events:none;z-index:40}
@media(max-width:760px){.book{transform:none}.book::after{display:none}}
@media(max-width:760px){.book{aspect-ratio:3/4.4;max-height:74vh}}
.sheet{position:absolute;top:0;left:50%;width:50%;height:100%;
  transform-origin:left center;transform-style:preserve-3d;
  transition:transform .85s cubic-bezier(.25,.7,.3,1)}
@media(max-width:760px){.sheet{left:0;width:100%;transform-origin:center}}
.face{position:absolute;inset:0;overflow:hidden;padding:clamp(18px,3.4vw,44px);
  background:linear-gradient(100deg,#e9dcc4,#f7efdd 12%,#fbf5e8 55%,#f3e8d2);
  backface-visibility:hidden;-webkit-backface-visibility:hidden}
.face.front{border-radius:4px 14px 14px 4px;box-shadow:inset 18px 0 28px -18px rgba(90,60,20,.45)}
.face.back{transform:rotateY(180deg);border-radius:14px 4px 4px 14px;
  box-shadow:inset -18px 0 28px -18px rgba(90,60,20,.45)}
@media(max-width:760px){.face.front,.face.back{border-radius:12px}}
.sheet.flipped{transform:rotateY(-180deg)}
.sheet .face::after{content:"";position:absolute;inset:0;pointer-events:none;
  background:linear-gradient(90deg,rgba(90,60,20,.35),transparent 22%,transparent 78%,rgba(90,60,20,.18))}
@media(max-width:760px){.sheet.flipped{transform:rotateY(-180deg)}
.sheet .face::after{content:"";position:absolute;inset:0;pointer-events:none;
  background:linear-gradient(90deg,rgba(90,60,20,.35),transparent 22%,transparent 78%,rgba(90,60,20,.18))}}
.under{position:absolute;top:0;height:100%;width:50%;padding:clamp(18px,3.4vw,44px);
  background:linear-gradient(100deg,#e9dcc4,#f7efdd 12%,#fbf5e8 55%,#f3e8d2);overflow:hidden}
.under.left{left:0;border-radius:14px 4px 4px 14px;box-shadow:inset -18px 0 28px -18px rgba(90,60,20,.45)}
.under.right{right:0;border-radius:4px 14px 14px 4px;box-shadow:inset 18px 0 28px -18px rgba(90,60,20,.45)}
@media(max-width:760px){.under{display:none}}
.cover{background:linear-gradient(140deg,#7a3303,#a13f04 55%,#5e2702);color:#fbeed3;
  display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;
  border:6px double rgba(245,217,168,.65);border-radius:6px 16px 16px 6px}
.cover .ct{font-family:Caveat,cursive;font-size:clamp(2.6rem,7vw,4.4rem);line-height:1;margin:0;color:#f5d9a8}
.cover .cs{font-style:italic;margin-top:.6rem;color:#f3ddba}
.cover .cr{font-family:"Oooh Baby",Caveat,cursive;font-size:2.2rem;margin-top:2.2rem;color:#f5d9a8}
.dateline{text-align:center;font-style:italic;margin:0 0 .8rem;color:#6f6555}
.title{font-family:Caveat,cursive;font-size:clamp(2rem,5.4vw,3.1rem);color:#a13f04;
  text-align:center;line-height:.95;margin:0 0 1.2rem;font-weight:500}
.lead{font-size:1.22rem;font-weight:600}
p{margin:0 0 1rem;font-size:1rem;line-height:1.5}
h2{font-family:"Tenor Sans",Georgia,serif;font-weight:400;font-size:1.5rem;margin:1.4rem 0 .6rem}
mark{background:linear-gradient(104deg,transparent .5%,#ffe3c0 .5%,#ffe3c0 96%,transparent 96%);padding:.05em .15em;color:inherit}
.pullquote{background:#fff;border:1px solid #e3d6c1;border-radius:14px;
  font-family:Caveat,cursive;font-size:1.45rem;line-height:1.25;margin:1.3rem 0;padding:.9rem 1.1rem}
.byline{font-family:"Oooh Baby",Caveat,cursive;font-size:2.1rem;color:#a13f04;margin:1rem 0}
.cover-img{width:100%;max-height:34%;object-fit:cover;border-radius:10px;display:block;margin-top:.6rem}
.pageno{position:absolute;bottom:14px;font-size:.85rem;color:#8a7a5f;font-style:italic}
.pageno.r{right:22px}.pageno.l{left:22px}
.toc{list-style:none;padding:0;margin:0}
.toc li{border-bottom:1px dotted #c9b896}
.toc a{display:flex;justify-content:space-between;gap:1rem;padding:.5rem .1rem;
  color:#23221f;text-decoration:none;font-size:1rem}
.toc a:hover{color:#a13f04}
.toc .d{color:#6f6555;font-size:.88rem;white-space:nowrap}
.controls{display:flex;gap:14px;align-items:center;justify-content:center;
  padding:12px 16px 30px;color:#e8dcc4;flex-wrap:wrap}
.controls button{background:#a13f04;color:#fff;border:0;border-radius:999px;
  padding:.6rem 1.4rem;font-family:inherit;font-size:1rem;cursor:pointer}
.controls button:disabled{opacity:.35;cursor:default}
.controls .hint{font-style:italic;color:#b7a888;font-size:.92rem}
.zone{position:absolute;top:0;height:100%;width:18%;z-index:60;cursor:pointer}
.zone.l{left:0}.zone.r{right:0}
"""

BOOK_JS = """
const PAGES = __PAGES__;
let cur = Math.max(0, Math.min(PAGES.length-1,
  (parseInt(new URLSearchParams(location.search).get('p'))||1)-1));
const book = document.getElementById('book');
const mobile = () => window.matchMedia('(max-width:760px)').matches;
function sheetHTML(i){
  const p = PAGES[i];
  return p ? p.html : '';
}
function render(){
  const m = mobile();
  const step = m ? 1 : 2;
  if(!m && cur % 2 === 1) cur -= 1;
  let h = '';
  if(!m){
    h += '<div class="under left">' + sheetHTML(cur) + '</div>';
    h += '<div class="under right">' + sheetHTML(cur+1) + '</div>';
  }
  // flipping sheet overlay handled by animate(); static render shows under pages
  book.innerHTML = h + (m ? '<div class="sheet" id="sheet"><div class="face front">'
      + sheetHTML(cur) + '</div><div class="face back">' + sheetHTML(cur+1) + '</div></div>'
      : '<div class="sheet" id="sheet" style="visibility:hidden"><div class="face front"></div><div class="face back"></div></div>');
  document.getElementById('prev').disabled = cur <= 0;
  document.getElementById('next').disabled = cur + step >= PAGES.length;
  document.getElementById('pos').textContent =
    'Halaman ' + (cur+1) + (m?'':'–'+Math.min(cur+2,PAGES.length)) + ' dari ' + PAGES.length;
}
let busy = false;
function go(dir){
  if(busy) return;
  const m = mobile(), step = m ? 1 : 2;
  const target = cur + dir*step;
  if(target < 0 || target >= PAGES.length) return;
  busy = true;
  const sheet = document.getElementById('sheet');
  if(m){
    sheet.querySelector('.back').innerHTML = sheetHTML(target);
    requestAnimationFrame(()=>{ sheet.classList.add('flipped'); });
    setTimeout(()=>{ cur = target; busy=false; render(); }, 880);
    return;
  }
  // desktop: build flipping sheet over the spread
  sheet.style.visibility = 'visible';
  sheet.style.zIndex = 50;
  const front = sheet.querySelector('.front'), back = sheet.querySelector('.back');
  if(dir > 0){
    front.innerHTML = sheetHTML(cur+1);
    back.innerHTML = sheetHTML(target);
    sheet.classList.remove('flipped');
    requestAnimationFrame(()=>requestAnimationFrame(()=>sheet.classList.add('flipped')));
  } else {
    front.innerHTML = sheetHTML(cur-1);
    back.innerHTML = sheetHTML(cur);
    sheet.classList.add('flipped');
    requestAnimationFrame(()=>requestAnimationFrame(()=>sheet.classList.remove('flipped')));
  }
  setTimeout(()=>{ cur = target; busy=false; render(); }, 880);
}
function jumpTo(i){ if(busy) return; cur = i; render(); window.scrollTo({top:0,behavior:'smooth'}); }
document.getElementById('next').onclick = ()=>go(1);
document.getElementById('prev').onclick = ()=>go(-1);
document.getElementById('zoneR').onclick = ()=>go(1);
document.getElementById('zoneL').onclick = ()=>go(-1);
document.addEventListener('keydown', e=>{
  if(e.key==='ArrowRight') go(1);
  if(e.key==='ArrowLeft') go(-1);
});
let tx=null;
book.addEventListener('touchstart',e=>{tx=e.touches[0].clientX},{passive:true});
book.addEventListener('touchend',e=>{
  if(tx===null) return;
  const dx=e.changedTouches[0].clientX-tx; tx=null;
  if(dx<-40) go(1); else if(dx>40) go(-1);
},{passive:true});
window.addEventListener('resize', ()=>{ if(!busy) render(); });
render();
"""

def extract(path):
    s = open(path, encoding="utf-8").read()
    title = re.search(r"<title>(.*?)</title>", s, re.S)
    title = html.unescape(title.group(1).strip()) if title else os.path.basename(path)
    m = re.search(r'<article class="article">(.*?)</article>', s, re.S)
    body = m.group(1).strip() if m else ""
    body = re.sub(r'<hr class="divider">', "", body)
    date = os.path.basename(path)[:10]
    dl = re.search(r'class="dateline">(.*?)</p>', body)
    dateline = html.unescape(dl.group(1).strip()) if dl else date
    return date, title, dateline, body

def chunks(body):
    """Split article body into page-sized chunks of top-level blocks."""
    blocks = re.findall(r'<(?:p|h1|h2|div)[^>]*>.*?</(?:p|h1|h2|div)>', body, re.S)
    if not blocks:
        return [body]
    pages, cur, size = [], [], 0
    for b in blocks:
        text_len = len(re.sub(r"<[^>]+>", "", b))
        limit = 950 if not pages else 1250
        if cur and size + text_len > limit:
            pages.append("\n".join(cur)); cur, size = [], 0
        cur.append(b); size += text_len
    if cur:
        pages.append("\n".join(cur))
    return pages

def main():
    files = sorted(glob.glob(os.path.join(SRC, "20*.html")))
    editions = [e for e in (extract(f) for f in files) if e[3]]
    ed_dir = os.path.join(OUT, "edisi")
    if os.path.isdir(ed_dir):
        shutil.rmtree(ed_dir)
    os.makedirs(ed_dir)
    covers = {}
    for jpg in glob.glob(os.path.join(SRC, "20*.jpg")):
        date = os.path.basename(jpg)[:10]
        covers.setdefault(date, os.path.basename(jpg))
        shutil.copy(jpg, os.path.join(ed_dir, os.path.basename(jpg)))

    # ---- book pages: cover, TOC (newest first), then editions newest -> oldest
    pages = []
    pages.append({"html": '<div class="cover" style="position:absolute;inset:0">'
                          '<p class="ct">Surat Harian</p>'
                          '<p class="cs">Satu cerita pendek dan satu quote,<br>setiap pagi.</p>'
                          '<p class="cr">rgw</p></div>'})
    toc_items = []
    page_of = {}
    # reserve TOC pages after we know edition start pages; two-pass below
    edition_pages = []
    for date, title, dateline, body in reversed(editions):
        start = None
        ep = []
        if date in covers:
            ep.append({"html": f'<p class="dateline">{html.escape(dateline)}</p>'
                               f'<img class="cover-img" style="max-height:88%" src="edisi/{covers[date]}" alt="">',
                       "date": date})
        for chunk in chunks(body):
            ep.append({"html": chunk, "date": date})
        edition_pages.append((date, title, dateline, ep))

    toc_per_page = 14
    toc_count = max(1, (len(edition_pages) + toc_per_page - 1) // toc_per_page)
    cursor = 1 + toc_count
    for date, title, dateline, ep in edition_pages:
        page_of[date] = cursor
        cursor += len(ep)
    for t in range(toc_count):
        items = []
        for date, title, dateline, ep in edition_pages[t*toc_per_page:(t+1)*toc_per_page]:
            items.append(f'<li><a href="#" onclick="jumpTo({page_of[date]});return false">'
                         f'<span>{html.escape(title)}</span>'
                         f'<span class="d">{html.escape(dateline)}</span></a></li>')
        head = '<h2 style="text-align:center">Daftar Isi</h2>' if t == 0 else '<h2 style="text-align:center">Daftar Isi (lanjutan)</h2>'
        pages.append({"html": head + '<ul class="toc">' + "\n".join(items) + "</ul>"})
    for date, title, dateline, ep in edition_pages:
        pages.extend(ep)
    pages.append({"html": '<div style="display:flex;flex-direction:column;align-items:center;'
                          'justify-content:center;height:100%;text-align:center">'
                          '<p class="title">Sampai besok pagi.</p>'
                          '<p style="font-style:italic;color:#6f6555">Edisi baru terbit setiap hari '
                          'sekitar pukul 08.23 WIB.</p><p class="byline">rgw</p></div>'})
    for i, p in enumerate(pages):
        side = "l" if i % 2 == 0 else "r"
        p["html"] += f'<span class="pageno {side}">{i+1}</span>'

    index = f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Surat Harian — cerita pendek setiap pagi</title>
<meta name="description" content="Cerita pendek dan quote harian, satu edisi baru setiap pagi. Ditulis dan ditandatangani rgw.">
<style>{BOOK_CSS}</style></head>
<body>
<header><h1>Surat Harian</h1><p>Buka seperti buku — klik tepi halaman, geser, atau pakai tombol panah.</p></header>
<div class="stage"><div class="book" id="book"></div>
<div class="zone l" id="zoneL" style="position:absolute"></div></div>
<div class="controls">
<button id="prev">← Sebelumnya</button>
<span id="pos"></span>
<button id="next">Berikutnya →</button>
<span class="hint">Daftar isi ada di halaman 2</span>
</div>
<script>{BOOK_JS.replace("__PAGES__", json.dumps(pages))}</script>
</body></html>
"""
    # zones need positioning relative to stage; fix by wrapping in JS-free way:
    index = index.replace('<div class="stage"><div class="book" id="book"></div>\n<div class="zone l" id="zoneL" style="position:absolute"></div></div>',
                          '<div class="stage" style="position:relative"><div class="book" id="book"></div>'
                          '<div class="zone l" id="zoneL"></div><div class="zone r" id="zoneR"></div></div>')
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(index)

    # ---- single-sheet edition pages (direct links / sharing)
    for i, (date, title, dateline, body) in enumerate(editions):
        cover = (f'<img class="cover-img" src="{covers[date]}" alt="">' if date in covers else "")
        prev_link = (f'<a href="{editions[i-1][0]}.html">← {html.escape(editions[i-1][1])}</a>'
                     if i > 0 else "<span></span>")
        next_link = (f'<a href="{editions[i+1][0]}.html">{html.escape(editions[i+1][1])} →</a>'
                     if i < len(editions) - 1 else "<span></span>")
        sheet = f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} — Surat Harian</title>
<style>{BOOK_CSS}
.sheetpage{{width:min(680px,94vw);margin:26px auto 60px;padding:clamp(24px,5vw,52px);
background:linear-gradient(100deg,#e9dcc4,#f7efdd 12%,#fbf5e8 55%,#f3e8d2);
border-radius:6px 16px 16px 6px;box-shadow:0 30px 50px rgba(0,0,0,.5),inset 18px 0 28px -18px rgba(90,60,20,.45)}}
.nav{{display:flex;justify-content:space-between;gap:1rem;margin-top:2.4rem}}
.nav a{{color:#a13f04;text-decoration:none}}
</style></head>
<body><main class="sheetpage">{body}{cover}
<nav class="nav">{prev_link}<a href="../">Buku Surat Harian</a>{next_link}</nav>
</main></body></html>
"""
        with open(os.path.join(ed_dir, f"{date}.html"), "w", encoding="utf-8") as f:
            f.write(sheet)
    print(f"{len(editions)} editions, {len(pages)} book pages -> {OUT}")

if __name__ == "__main__":
    main()
