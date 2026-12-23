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
body{background:#ece0cb;background-image:radial-gradient(1000px 600px at 50% -10%,#f7efdd,#ece0cb 60%);
  color:#23221f;font-family:Alegreya,Georgia,serif;min-height:100vh;
  display:flex;flex-direction:column;align-items:center;overflow-x:hidden}
header{padding:22px 16px 6px;text-align:center;color:#5e2702}
header h1{font-family:Caveat,cursive;font-size:clamp(2.4rem,6vw,3.4rem);margin:0;line-height:1;color:#8a3403}
header p{margin:.3rem 0 0;font-style:italic;color:#8a7350}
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
.dateline{text-align:center;font-style:normal;letter-spacing:.22em;text-transform:uppercase;font-size:.78rem;margin:0 0 .9rem;color:#9a7b4f;font-family:'Tenor Sans',Georgia,serif}
.title{font-family:Caveat,cursive;font-size:clamp(2.6rem,7vw,3.9rem);color:#8a3403;
  text-align:center;line-height:.95;margin:0 0 1.6rem;font-weight:600}
.title::after{content:"❦";display:block;font-size:1.1rem;color:#c9a35f;margin-top:.7rem}
.lead{font-size:1.18rem;font-weight:500;line-height:1.65}
.lead::first-letter{font-family:Caveat,cursive;font-size:3.4em;float:left;line-height:.78;
  padding:.06em .12em 0 0;color:#a13f04;font-weight:700}
p{margin:0 0 1.15rem;font-size:1.08rem;line-height:1.72;text-align:justify;hyphens:auto}
h2{font-family:"Tenor Sans",Georgia,serif;font-weight:400;font-size:1.35rem;letter-spacing:.06em;
  text-transform:uppercase;color:#8a3403;margin:2rem 0 .7rem;text-align:left}
mark{background:linear-gradient(104deg,transparent .5%,#ffe3c0 .5%,#ffe3c0 96%,transparent 96%);padding:.05em .15em;color:inherit}
.pullquote{background:linear-gradient(160deg,#fffdf6,#fdf3df);border:1px solid #e8d9ba;
  border-left:4px solid #c9a35f;border-radius:6px 16px 16px 6px;
  font-family:Caveat,cursive;font-size:1.7rem;line-height:1.3;margin:1.8rem 0;padding:1.1rem 1.4rem;
  color:#5e2702;box-shadow:0 10px 24px rgba(122,84,20,.12)}
.byline{font-family:"Oooh Baby",Caveat,cursive;font-size:2.6rem;color:#a13f04;margin:1.4rem 0 0;text-align:right}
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
  sheet.style.transition = 'none';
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
document.getElementById('fsbtn').onclick = ()=>{
  if(document.fullscreenElement) document.exitFullscreen();
  else document.documentElement.requestFullscreen();
};
document.addEventListener('fullscreenchange', ()=>setTimeout(()=>{ paginate(); render(); }, 300));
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

def make_quote_card(path, quote, illus_path, title):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1080, 1350
    img = Image.new("RGB", (W, H), (241, 231, 218))
    d = ImageDraw.Draw(img)
    y = 56
    if illus_path and os.path.exists(illus_path):
        ill = Image.open(illus_path).convert("RGB")
        tw, th = W - 112, 560
        scale = max(tw / ill.width, th / ill.height)
        ill = ill.resize((int(ill.width * scale), int(ill.height * scale)))
        x0 = (ill.width - tw) // 2; y0 = (ill.height - th) // 2
        ill = ill.crop((x0, y0, x0 + tw, y0 + th))
        mask = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw, th], 28, fill=255)
        img.paste(ill, (56, y), mask)
        y += th + 64
    font_path = os.path.expanduser("~/workspace/daily-letters/fonts/Caveat.ttf")
    def wrap(text, font, max_w):
        words, lines, cur = text.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if d.textlength(t, font=font) <= max_w or not cur:
                cur = t
            else:
                lines.append(cur); cur = w
        if cur: lines.append(cur)
        return lines
    size = 76
    while size > 40:
        font = ImageFont.truetype(font_path, size)
        lines = wrap(quote, font, W - 180)
        if y + len(lines) * int(size * 1.22) < H - 190:
            break
        size -= 6
    for line in lines:
        w = d.textlength(line, font=font)
        d.text(((W - w) / 2, y), line, font=font, fill=(122, 51, 3))
        y += int(size * 1.22)
    d.line([(W/2 - 70, y + 26), (W/2 + 70, y + 26)], fill=(138, 115, 80), width=3)
    sig = ImageFont.truetype(font_path, 72)
    d.text((86, H - 150), "rgw", font=sig, fill=(161, 63, 4))
    small = ImageFont.truetype(font_path, 44)
    label = "Surat Harian"
    d.text((W - 86 - d.textlength(label, font=small), H - 128), label,
           font=small, fill=(138, 115, 80))
    img.save(path, quality=90)

def main():
    files = sorted(glob.glob(os.path.join(SRC, "20*.html")))
    editions = [e for e in (extract(f) for f in files) if e[3]]
    ed_dir = os.path.join(OUT, "edisi")
    if os.path.isdir(ed_dir):
        shutil.rmtree(ed_dir)
    os.makedirs(ed_dir)
    import datetime
    covers = {}
    illus = {}
    for webp in glob.glob(os.path.join(SRC, "*.webp")):
        d = datetime.date.fromtimestamp(os.path.getmtime(webp)).isoformat()
        if d not in illus or os.path.getmtime(webp) > os.path.getmtime(illus[d]):
            illus[d] = webp
    illus = {}
    for webp in glob.glob(os.path.join(SRC, "*.webp")):
        d = datetime.date.fromtimestamp(os.path.getmtime(webp)).isoformat()
        if d not in illus or os.path.getmtime(webp) > os.path.getmtime(illus[d]):
            illus[d] = webp
    quotecards = {}
    for date, title, dateline, body in editions:
        pq = re.search(r'class="pullquote">(.*?)</div>', body, re.S)
        if not pq:
            continue
        quote = html.unescape(re.sub(r"<[^>]+>", "", pq.group(1))).strip()
        name = f"{date}-quote.jpg"
        make_quote_card(os.path.join(ed_dir, name), quote,
                        illus.get(date), title)
        quotecards[date] = name
    for date, webp in illus.items():
        name = f"{date}-ilustrasi.webp"
        shutil.copy(webp, os.path.join(ed_dir, name))
        covers[date] = name

    # ---- index: a real book — cover, spine, page edges, flip; text paginated
    # in the browser by measurement so nothing is ever cut off.
    data = []
    for date, title, dateline, body in reversed(editions):
        blocks = re.findall(r'<(?:p|h1|h2|div)[^>]*>.*?</(?:p|h1|h2|div)>', body, re.S)
        data.append({"date": date, "title": title, "dateline": dateline,
                     "blocks": blocks, "cover": covers.get(date, "")})
    index = """<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Surat Harian — cerita pendek setiap pagi</title>
<meta name="description" content="Cerita pendek dan quote harian, satu edisi baru setiap pagi. Ditulis dan ditandatangani rgw.">
<style>""" + BOOK_CSS + r"""
body{background:#2e2018;background-image:
  radial-gradient(1100px 700px at 50% 18%,#4a3524,#2e2018 72%),
  repeating-linear-gradient(93deg,rgba(0,0,0,.14) 0 2px,transparent 2px 90px)}
header h1{color:#f5d9a8} header p{color:#cdbfa9}
.stage{perspective:2400px;width:min(1080px,97vw);margin:16px auto 4px;position:relative}
.bookwrap{position:relative;padding:14px 16px;border-radius:10px 18px 18px 10px;
  background:linear-gradient(120deg,#5e2702,#7a3303 30%,#8a3d08 55%,#5e2702);
  box-shadow:0 40px 70px rgba(0,0,0,.65),inset 0 0 0 2px rgba(245,217,168,.35),
             inset 14px 0 24px -10px rgba(0,0,0,.7)}
.book{position:relative;width:100%;aspect-ratio:16/10.6;max-height:78vh;z-index:1;
  transform-style:preserve-3d}
@media(max-width:760px){.book{aspect-ratio:3/4.5;max-height:76vh}.bookwrap{padding:10px}}
.book::after{content:"";position:absolute;left:50%;top:0;bottom:0;width:52px;transform:translateX(-50%);
  background:linear-gradient(90deg,transparent,rgba(90,60,20,.30) 40%,rgba(60,38,10,.55) 50%,rgba(90,60,20,.30) 60%,transparent);
  pointer-events:none;z-index:40}
@media(max-width:760px){.book::after{display:none}}
.edges{position:absolute;top:18px;bottom:18px;width:12px;z-index:0;
  background:repeating-linear-gradient(90deg,#efe3c8 0 2px,#c9b896 2px 3px)}
.edges.l{left:3px;border-radius:4px 0 0 4px}.edges.r{right:3px;border-radius:0 4px 4px 0}
@media(max-width:760px){.edges{display:none}}
.sheet{position:absolute;top:0;left:50%;width:50%;height:100%;z-index:30;
  transform-origin:left center;transform-style:preserve-3d;
  transition:transform .9s cubic-bezier(.25,.7,.3,1)}
@media(max-width:760px){.sheet{left:0;width:100%}}
.face{position:absolute;inset:0;overflow:hidden;padding:clamp(20px,3.6vw,46px);
  background:linear-gradient(100deg,#e9dcc4,#f7efdd 10%,#fffaf0 55%,#f3e8d2);
  backface-visibility:hidden;-webkit-backface-visibility:hidden}
.face.front{border-radius:3px 12px 12px 3px;box-shadow:inset 20px 0 30px -18px rgba(90,60,20,.5)}
.face.back{transform:rotateY(180deg);border-radius:12px 3px 3px 12px;
  box-shadow:inset -20px 0 30px -18px rgba(90,60,20,.5)}
@media(max-width:760px){.face.front,.face.back{border-radius:10px}}
.sheet.flipped{transform:rotateY(-180deg)}
.sheet .face::after{content:"";position:absolute;inset:0;pointer-events:none;
  background:linear-gradient(90deg,rgba(90,60,20,.32),transparent 20%,transparent 80%,rgba(90,60,20,.16))}
.under{position:absolute;top:0;height:100%;width:50%;overflow:hidden;
  padding:clamp(20px,3.6vw,46px);
  background:linear-gradient(100deg,#e9dcc4,#f7efdd 10%,#fffaf0 55%,#f3e8d2)}
.under.left{left:0;border-radius:12px 3px 3px 12px;box-shadow:inset -20px 0 30px -18px rgba(90,60,20,.5)}
.under.right{right:0;border-radius:3px 12px 12px 3px;box-shadow:inset 20px 0 30px -18px rgba(90,60,20,.5)}
@media(max-width:760px){.under{display:none}}
.coverpage{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;
  justify-content:center;text-align:center;color:#fbeed3;border-radius:3px 12px 12px 3px;
  background:linear-gradient(140deg,#7a3303,#a13f04 55%,#5e2702);
  border:5px double rgba(245,217,168,.7)}
.coverpage .ct{font-family:Caveat,cursive;font-size:clamp(2.8rem,7vw,4.6rem);margin:0;color:#f5d9a8;line-height:1}
.coverpage .cs{font-style:italic;color:#f3ddba;margin-top:.7rem}
.coverpage .cr{font-family:"Oooh Baby",Caveat,cursive;font-size:2.4rem;color:#f5d9a8;margin-top:2.4rem}
.plate{width:100%;height:100%;object-fit:cover;border-radius:8px;display:block}
.controls{display:flex;gap:14px;align-items:center;justify-content:center;
  padding:14px 16px 34px;color:#e8dcc4;flex-wrap:wrap}
:fullscreen header{display:none}
:fullscreen body{overflow:hidden}
:fullscreen .stage{width:min(1080px,98vw,calc((100dvh - 58px)*1.51));margin-top:6px}
:fullscreen .book{max-height:calc(100dvh - 86px)}
:fullscreen .controls{padding:8px 16px 10px}
@media(max-width:760px){
  :fullscreen .stage{width:98vw;margin-top:4px}
  :fullscreen .book{aspect-ratio:auto;height:calc(100dvh - 52px);max-height:none}
  :fullscreen .controls{position:fixed;left:0;right:0;bottom:0;z-index:80;
    background:linear-gradient(transparent,rgba(20,12,6,.75));padding:14px 16px 8px}
  :fullscreen .controls .hint{display:none}
}
.controls button{background:#a13f04;color:#fff;border:0;border-radius:999px;
  padding:.6rem 1.4rem;font-family:inherit;font-size:1rem;cursor:pointer}
.controls button:disabled{opacity:.35;cursor:default}
.controls .hint{font-style:italic;color:#b7a888;font-size:.92rem}
.zone{position:absolute;top:0;height:100%;width:16%;z-index:60;cursor:pointer}
.sidenav{position:absolute;top:50%;transform:translateY(-50%);z-index:70;
  width:52px;height:52px;border-radius:50%;border:2px solid rgba(245,217,168,.65);
  background:rgba(94,39,2,.82);color:#f5d9a8;font-size:2rem;line-height:1;cursor:pointer;
  box-shadow:0 10px 24px rgba(0,0,0,.5);display:flex;align-items:center;justify-content:center}
.sidenav.l{left:-26px}.sidenav.r{right:-26px}
.sidenav:disabled{opacity:.25;cursor:default}
@media(max-width:760px){.sidenav{width:44px;height:44px}.sidenav.l{left:-8px}.sidenav.r{right:-8px}}
.zone.l{left:0}.zone.r{right:0}
#measure{position:absolute;visibility:hidden;pointer-events:none;left:-9999px;top:0}
</style></head>
<body>
<header><h1>Surat Harian</h1><p>Buka seperti buku — klik tepi halaman, geser, atau pakai tombol panah.</p></header>
<div class="stage"><div class="bookwrap">
<div class="edges l"></div><div class="edges r"></div>
<div class="book" id="book"></div>
<div class="zone l" id="zoneL"></div><div class="zone r" id="zoneR"></div>
<button class="sidenav l" id="prev" aria-label="Halaman sebelumnya">‹</button>
<button class="sidenav r" id="next" aria-label="Halaman berikutnya">›</button>
</div></div>
<div class="controls"><span id="pos"></span>
<button id="fsbtn" style="background:#a13f04;color:#fff;border:0;border-radius:999px;padding:.5rem 1.2rem;font-family:inherit;cursor:pointer">Layar penuh</button>
<span class="hint">Daftar isi setelah sampul</span></div>
<div id="measure"></div>
<script>
const EDITIONS = __DATA__;
const book = document.getElementById('book');
const measure = document.getElementById('measure');
const mobile = () => window.matchMedia('(max-width:760px)').matches;
let PAGES = [], cur = 0, busy = false;

function pageBox(){
  const r = book.getBoundingClientRect();
  const pad = Math.min(46, Math.max(20, window.innerWidth * 0.036));
  return {w: (mobile()? r.width : r.width/2) - pad*2, h: r.height - pad*2};
}
function fits(html, box){
  measure.style.width = box.w + 'px';
  measure.innerHTML = html;
  return measure.scrollHeight <= box.h;
}
function splitBlock(block, box, current){
  // split a long block by sentences until it fits with current content
  const m = block.match(/^<(p|h1|h2|div)([^>]*)>([\s\S]*)<\/\1>$/);
  if(!m) return [block];
  const [,tag,attrs,inner] = m;
  const parts = inner.split(/(?<=[.!?…])\s+/);
  if(parts.length < 2) return [block];
  const out = []; let acc = '', first = true;
  for(const part of parts){
    const trial = acc ? acc + ' ' + part : part;
    const html = '<'+tag+attrs+'>' + trial + '</'+tag+'>';
    const base = first ? current : '';
    if(acc && !fits(base + html, box)){
      out.push('<'+tag+attrs+'>' + acc + '</'+tag+'>');
      acc = part; first = false;
    } else acc = trial;
  }
  if(acc) out.push('<'+tag+attrs+'>' + acc + '</'+tag+'>');
  return out;
}
function paginate(){
  const box = pageBox();
  const editionPages = EDITIONS.map(ed => {
    const pages = [];
    if(ed.cover) pages.push('<p class="dateline">' + ed.dateline + '</p>' +
      '<img class="plate" style="height:calc(100% - 3rem)" src="edisi/' + ed.cover + '" alt="">');
    let curHtml = '';
    const blocks = [];
    for(let i=0;i<ed.blocks.length;i++){
      if(/<h2[^>]*>\s*Untuk hari ini/i.test(ed.blocks[i])){
        blocks.push(ed.blocks.slice(i).join(''));
        break;
      }
      blocks.push(ed.blocks[i]);
    }
    for(const block of blocks){
      if(fits(curHtml + block, box)){ curHtml += block; continue; }
      const pieces = splitBlock(block, box, curHtml);
      for(const piece of pieces){
        if(curHtml && !fits(curHtml + piece, box)){ pages.push(curHtml); curHtml = piece; }
        else curHtml += piece;
      }
    }
    if(curHtml){
      const plain = curHtml.replace(/<[^>]+>/g,'').trim();
      if(pages.length && plain.length < 40) pages[pages.length-1] += curHtml;
      else pages.push(curHtml);
    }
    return pages;
  });
  const tocPer = mobile() ? 12 : 13;
  const tocCount = Math.max(1, Math.ceil(EDITIONS.length / tocPer));
  const starts = []; let cursor = 1 + tocCount;
  editionPages.forEach(p => { starts.push(cursor); cursor += p.length; });
  PAGES = ['<div class="coverpage"><p class="ct">Surat Harian</p>' +
    '<p class="cs">Satu cerpen pendek dan satu quote,<br>setiap pagi.</p>' +
    '<p class="cr">rgw</p></div>'];
  for(let t=0;t<tocCount;t++){
    let items = '';
    EDITIONS.slice(t*tocPer,(t+1)*tocPer).forEach((ed,i)=>{
      items += '<li><a href="#" onclick="jumpTo(' + starts[t*tocPer+i] + ');return false">' +
        '<span>' + ed.title + '</span><span class="d">' + ed.dateline + '</span></a></li>';
    });
    PAGES.push('<h2 style="text-align:center">Daftar Isi' + (t?' (lanjutan)':'') +
      '</h2><ul class="toc">' + items + '</ul>');
  }
  editionPages.forEach(p => PAGES.push(...p));
  PAGES.push('<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;height:100%;text-align:center">' +
    '<p class="title">Sampai besok pagi.</p>' +
    '<p style="font-style:italic;color:#6f6555">Edisi baru terbit setiap hari sekitar pukul 08.23 WIB.</p>' +
    '<p class="byline" style="text-align:center">rgw</p></div>');
  PAGES = PAGES.map((h,i)=> h + '<span class="pageno ' + (i%2?'r':'l') + '">' + (i+1) + '</span>');
  if(cur >= PAGES.length) cur = PAGES.length - 1;
}
function sheetHTML(i){ return PAGES[i] || ''; }
function render(){
  const m = mobile(), step = m ? 1 : 2;
  if(!m && cur % 2 === 1) cur -= 1;
  let h = '';
  if(!m) h += '<div class="under left">' + sheetHTML(cur) + '</div>' +
              '<div class="under right">' + sheetHTML(cur+1) + '</div>';
  h += '<div class="sheet" id="sheet"' + (m?'':' style="visibility:hidden"') + '>' +
       '<div class="face front">' + (m?sheetHTML(cur):'') + '</div>' +
       '<div class="face back"></div></div>';
  book.innerHTML = h;
  document.getElementById('prev').disabled = cur <= 0;
  document.getElementById('next').disabled = cur + step >= PAGES.length;
  document.getElementById('pos').textContent = 'Halaman ' + (cur+1) +
    (m?'':'–'+Math.min(cur+2,PAGES.length)) + ' dari ' + PAGES.length;
}
function go(dir){
  if(busy) return;
  const m = mobile(), step = m ? 1 : 2, target = cur + dir*step;
  if(target < 0 || target >= PAGES.length) return;
  busy = true;
  const sheet = document.getElementById('sheet');
  sheet.style.transition = 'none';
  const front = sheet.querySelector('.front'), back = sheet.querySelector('.back');
  let from = 0, to = -180;
  if(m){
    back.innerHTML = sheetHTML(target);
  } else {
    sheet.style.visibility = 'visible';
    if(dir > 0){ front.innerHTML = sheetHTML(cur+1); back.innerHTML = sheetHTML(target); }
    else { front.innerHTML = sheetHTML(cur-1); back.innerHTML = sheetHTML(cur); from = -180; to = 0; }
  }
  const mid = (from + to) / 2;
  sheet.animate([
    {transform:'rotateY(' + from + 'deg) rotateX(0deg) scale(1)', filter:'brightness(1)'},
    {transform:'rotateY(' + (mid*0.55) + 'deg) rotateX(-4deg) scale(1.015)', filter:'brightness(1.06)', offset:.32},
    {transform:'rotateY(' + mid + 'deg) rotateX(-7deg) scale(1.03)', filter:'brightness(.92)', offset:.55},
    {transform:'rotateY(' + (mid*1.45) + 'deg) rotateX(-3deg) scale(1.012)', filter:'brightness(1.04)', offset:.8},
    {transform:'rotateY(' + to + 'deg) rotateX(0deg) scale(1)', filter:'brightness(1)'}
  ], {duration:950, easing:'cubic-bezier(.3,.65,.3,1)', fill:'forwards'});
  setTimeout(()=>{ cur = target; busy = false; render(); }, 960);
}
function jumpTo(i){ if(busy) return; cur = i; render(); window.scrollTo({top:0,behavior:'smooth'}); }
document.getElementById('fsbtn').onclick = ()=>{
  if(document.fullscreenElement) document.exitFullscreen();
  else document.documentElement.requestFullscreen();
};
document.addEventListener('fullscreenchange', ()=>setTimeout(()=>{ paginate(); render(); }, 300));
document.getElementById('next').onclick = ()=>go(1);
document.getElementById('prev').onclick = ()=>go(-1);
document.getElementById('zoneR').onclick = ()=>go(1);
document.getElementById('zoneL').onclick = ()=>go(-1);
document.addEventListener('keydown', e=>{
  if(e.key==='ArrowRight') go(1);
  if(e.key==='ArrowLeft') go(-1);
});
let tx = null;
book.addEventListener('touchstart', e=>{ tx = e.touches[0].clientX; }, {passive:true});
book.addEventListener('touchend', e=>{
  if(tx===null) return;
  const dx = e.changedTouches[0].clientX - tx; tx = null;
  if(dx < -40) go(1); else if(dx > 40) go(-1);
}, {passive:true});
let rz;
window.addEventListener('resize', ()=>{ clearTimeout(rz); rz = setTimeout(()=>{ if(!busy){ paginate(); render(); } }, 250); });
paginate(); render();
if(document.fonts && document.fonts.ready) document.fonts.ready.then(()=>{ paginate(); render(); });
</script>
</body></html>
"""
    index = index.replace("__DATA__", json.dumps(data))
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(index)

    # ---- single-sheet edition pages (direct links / sharing)
    for i, (date, title, dateline, body) in enumerate(editions):
        cover = ""
        if date in covers:
            img = f'<img class="cover-img" src="{covers[date]}" alt="">'
            body = re.sub(r'(</h1>)', r'\1' + img, body, count=1)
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
.sharebox{{margin-top:2.6rem;text-align:center;border-top:1px dotted #c9b896;padding-top:1.6rem}}
.sharebox h2{{text-align:center}}
.quotecard{{width:min(420px,100%);border-radius:14px;box-shadow:0 16px 34px rgba(122,84,20,.28)}}
.sharebtns{{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:1.1rem}}
.sbtn{{background:#a13f04;color:#fff;border:0;border-radius:999px;padding:.6rem 1.4rem;
font-family:inherit;font-size:1rem;cursor:pointer;text-decoration:none}}
</style></head>
<body><main class="sheetpage">{body}
<div class="sharebox">
<h2>Bagikan quote hari ini</h2>
<img class="quotecard" src="{quotecards.get(date,'')}" alt="Kartu quote {html.escape(title)}">
<div class="sharebtns">
<a class="sbtn" href="{quotecards.get(date,'')}" download>Unduh gambar</a>
<button class="sbtn" onclick="shareQuote()">Bagikan</button>
<button class="sbtn" onclick="toggleFs()">Layar penuh</button>
</div></div>
<nav class="nav">{prev_link}<a href="../">Buku Surat Harian</a>{next_link}</nav>
<script>
async function shareQuote(){{
  const url = location.origin + location.pathname.replace(/[^/]*$/, '{quotecards.get(date,'')}');
  try {{
    const blob = await (await fetch(url)).blob();
    const file = new File([blob], '{quotecards.get(date,'quote.jpg')}', {{type:'image/jpeg'}});
    if (navigator.canShare && navigator.canShare({{files:[file]}})) {{
      await navigator.share({{files:[file], title:'{html.escape(title)} — Surat Harian',
        text:'Baca cerpennya di ' + location.href}});
      return;
    }}
  }} catch(e) {{}}
  if (navigator.share) navigator.share({{title:'{html.escape(title)} — Surat Harian', url:location.href}});
  else location.href = url;
}}
function toggleFs(){{
  if (document.fullscreenElement) document.exitFullscreen();
  else document.documentElement.requestFullscreen();
}}
</script>
</main></body></html>
"""
        with open(os.path.join(ed_dir, f"{date}.html"), "w", encoding="utf-8") as f:
            f.write(sheet)
    print(f"{len(editions)} editions -> {OUT}")

if __name__ == "__main__":
    main()
