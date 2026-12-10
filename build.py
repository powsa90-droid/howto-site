#!/usr/bin/env python3
"""하우투 정보 사이트 빌드 스크립트 (블로그형 레이아웃).

data/config.json + data/posts/*.json  ->  site/ (정적 HTML 전체)

글 JSON 형식:
{
  "kw": "포장이사 견적 받는 방법",
  "title": "포장이사 견적 받는 방법 비용 시기 알아보기",
  "slug": "moving-quote-how-to",
  "category": "moving",                # config.categories 의 slug
  "date": "2026-11-21",
  "publish_at": "2026-11-21T13:00:00+09:00",   # 선택: 예약 공개 시각(+09:00 필수). 지나기 전엔 빌드 제외
  "desc": "메타 설명 120자 안팎(키워드 포함)",
  "url": "https://...",                # 링크 카드 주소(공식 사이트 또는 제휴 링크)
  "og_title": "...", "og_desc": "...", "og_host": "example.com",
  "aff": false,                        # true면 제휴 링크 고지 문구와 rel=sponsored
  "captions": ["01 설명", "02 설명", ... 16개],   # 선택
  "body": [
    "IMG1",                 # 대표 이미지 images/{slug}/01.jpg
    "P:문단",               # 일반 문단 (**굵게** 지원)
    "EM:강조 문단",          # 노란 배경 빨간 굵은 글씨
    "AD1", "AD2", "AD3",    # 광고 자리
    "G1" ~ "G5",            # 이미지 3장 묶음 (G1=02~04, G2=05~07 ... G5=14~16)
    "H2",                   # 제목과 같은 그라데이션 h2 (H2:문구 로 다른 문구 가능)
    "H3:소제목",             # 본론 소제목(선택)
    "OG"                    # 링크 카드
  ]
}
H2 이전이 서론으로 계산된다. 기준: 전체 1,700자 / 서론 500자(띄어쓰기 제외), 서론 키워드 4회.
"""
from urllib.parse import quote
import csv, glob, hashlib, html, json, os, re, shutil
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
SITE = os.path.join(ROOT, "site")
KST = timezone(timedelta(hours=9))

MIN_TOTAL, MIN_INTRO, MIN_KW = 1700, 500, 4
RESERVED = {"images", "about", "contact", "privacy", "terms", "assets", "search", "admin", "checklist"}

cfg = json.load(open(os.path.join(DATA, "config.json"), encoding="utf-8"))
DOMAIN = cfg["domain"].rstrip("/")
NAME = cfg["site_name"]
OWNER = cfg.get("owner") or NAME
CATS = {c["slug"]: c["name"] for c in cfg["categories"]}
CAT = {c["slug"]: c for c in cfg["categories"]}           # 단계별 묶음 설정(h1, step, intro, order)
STEP_NO = {c["slug"]: i + 1 for i, c in enumerate(cfg["categories"])}
ICONS = {c["slug"]: c.get("icon", "") for c in cfg["categories"]}
TAGLINE = cfg.get("tagline") or "생활 속 방법을 실제 화면과 함께 쉽게 정리합니다"
esc = lambda s: html.escape(str(s or ""), quote=True)
POSTS = []          # load_posts() 후 채움 (사이드바·티커에서 사용)
ACTIVE = {}         # 글이 1개 이상 있는 카테고리만 (메뉴·사이드바·사이트맵에 노출)
BUILD_V = datetime.now(KST).strftime("%Y%m%d%H%M")
_sjs = os.path.join(SITE, "assets", "search.js")
SEARCH_V = hashlib.md5(open(_sjs, "rb").read()).hexdigest()[:8] if os.path.exists(_sjs) else BUILD_V


def inline(s):
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(s))
    # 사이트 안 다른 글 링크: [글자](/slug/)
    return re.sub(r"\[([^\]]+)\]\((/[a-z0-9\-/]*)\)", r'<a href="\2">\1</a>', t)


def cluster(slug):
    """한 단계(묶음)의 글을 config의 order 순서대로. order에 없는 새 글은 날짜순으로 뒤에 붙는다."""
    pos = {x: i for i, x in enumerate(CAT[slug].get("order", []))}
    items = [p for p in POSTS if p["category"] == slug]
    return sorted(items, key=lambda p: (pos.get(p["slug"], 10 ** 6), p["date"], p["slug"]))


def nospace_len(s):
    return len(re.sub(r"\s", "", s))


def write(path, text):
    full = os.path.join(SITE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


_VER = {}
def img_src(p, n):
    """이미지 주소에 내용 기반 버전(?v=)을 붙여, 이미지를 바꾸면 브라우저 캐시를 무시하고 새로 받게 한다."""
    path = f"/images/{p['slug']}/{n:02d}.jpg"
    if path not in _VER:
        full = os.path.join(SITE, path.lstrip("/"))
        _VER[path] = hashlib.md5(open(full, "rb").read()).hexdigest()[:8] if os.path.exists(full) else ""
    return path + (f"?v={_VER[path]}" if _VER[path] else "")


def read_min(p):
    txt = " ".join(x.split(":", 1)[1] for x in p["body"] if x.startswith(("P:", "EM:", "X:")))
    return max(1, round(nospace_len(txt) / 500))


def kdate(d):
    y, m, dd = d.split("-")
    return f"{y}. {int(m)}. {int(dd)}."


# ---------------------------------------------------------------- 공통 틀
ICON_SEARCH = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
ICON_MOON = '<svg class="i-moon" viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'
ICON_SUN = '<svg class="i-sun" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
ICON_MENU = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'
SPARK = '<svg class="spark" viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M12 2c.6 4.6 3.4 7.4 8 8-4.6.6-7.4 3.4-8 8-.6-4.6-3.4-7.4-8-8 4.6-.6 7.4-3.4 8-8z"/></svg>'


def head(title, desc, canonical, og_image=None, og_type="website", jsonld=None, active=""):
    img = og_image or f"{DOMAIN}/assets/og-default.png"
    ads = ""
    if cfg.get("ADSENSE_CLIENT"):
        ads = (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={esc(cfg["ADSENSE_CLIENT"])}" '
               'crossorigin="anonymous"></script>')
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    nav = "".join(f'<a href="/{s}/"{" class=on" if s == active else ""}>{esc(n)}</a>' for s, n in ACTIVE.items())
    nav += f'<a class="nav-tool{" on" if active == "checklist" else ""}" href="/checklist/">이사 체크리스트</a>'
    ticker = "".join(f'<a href="/{p["slug"]}/"><b>{kdate(p["date"])}</b> {esc(p["title"])}</a>' for p in POSTS[:8])
    ticker_html = (f'<div class="ticker"><div class="wrap ticker-in"><span class="ticker-tag"><i></i>최신 글</span>'
                   f'<div class="ticker-track"><div class="ticker-move">{ticker}{ticker}</div></div></div></div>') if POSTS else ""
    return f"""<!doctype html>
<html lang="{cfg.get('lang','ko')}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(NAME)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#6d4bea">
<link rel="alternate" type="application/rss+xml" title="{esc(NAME)}" href="{DOMAIN}/rss.xml">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="/style.css?v={BUILD_V}">
<link rel="icon" href="/assets/favicon.png">
<script>try{{var t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t;}}catch(e){{}}</script>
{ld}
{ads}
{cfg.get('HEAD_EXTRA','')}
</head>
<body>
<div class="topbar"><div class="wrap topbar-in">
<span class="today" id="today"></span>
<span class="topmsg">✨ {esc(TAGLINE)}</span>
</div></div>
<header class="header"><div class="wrap header-in">
<a class="logo" href="/"><span class="logo-mark">생</span>{esc(NAME)}</a>
<nav class="nav" id="nav">{nav}</nav>
<div class="tools">
<a class="icon-btn" id="searchBtn" href="/search/" aria-label="검색 (단축키 /)">{ICON_SEARCH}</a>
<button class="theme-btn" id="themeBtn" type="button" aria-label="다크 모드 전환">{ICON_SUN}{ICON_MOON}<span class="knob"></span></button>
<button class="icon-btn menu-btn" id="menuBtn" type="button" aria-label="메뉴">{ICON_MENU}</button>
</div>
</div></header>
<div class="sx" id="sx" hidden><div class="sx-back" data-close></div>
<div class="sx-panel" role="dialog" aria-label="사이트 검색"><div class="wrap">
<div class="sx-head"><form class="side-search big ac ac-inline" action="/search/" method="get" role="search"><input name="q" type="search" placeholder="어떤 방법을 찾으세요? 예: 전입신고, 확정일자" aria-label="검색어"><button type="submit" aria-label="검색">{ICON_SEARCH}</button></form>
<button class="sx-close" type="button" data-close aria-label="검색창 닫기">×</button></div>
</div></div></div>
{ticker_html}
<main class="wrap main">
"""


LIGHTBOX = """<div class="lb" id="lb" hidden><button class="lb-x" type="button" aria-label="닫기">✕</button><button class="lb-p" type="button" aria-label="이전 사진">‹</button><button class="lb-n" type="button" aria-label="다음 사진">›</button><div class="lb-s"><img alt=""></div><p class="lb-c"></p><p class="lb-h">사진을 누르면 원래 크기로 커집니다</p></div>
<script>
(function(){
var imgs=[].slice.call(document.querySelectorAll('.post-body figure:not(.hero-img) img'));if(!imgs.length)return;
var lb=document.getElementById('lb'),sc=lb.querySelector('.lb-s'),im=sc.querySelector('img'),cp=lb.querySelector('.lb-c'),i=0;
function show(k){i=(k+imgs.length)%imgs.length;var s=imgs[i];im.src=s.currentSrc||s.src;im.alt=s.alt;cp.textContent=(i+1)+' / '+imgs.length+'  '+(s.alt||'');lb.classList.remove('zoom');sc.scrollTop=0;sc.scrollLeft=0;}
function open(k){show(k);lb.hidden=false;document.documentElement.style.overflow='hidden';}
function close(){lb.hidden=true;lb.classList.remove('zoom');document.documentElement.style.overflow='';}
imgs.forEach(function(el,k){el.setAttribute('tabindex','0');el.setAttribute('role','button');el.addEventListener('click',function(){open(k)});el.addEventListener('keydown',function(e){if(e.key==='Enter'){open(k)}});});
im.addEventListener('click',function(e){e.stopPropagation();lb.classList.toggle('zoom');});
lb.querySelector('.lb-x').onclick=close;
lb.querySelector('.lb-p').onclick=function(e){e.stopPropagation();show(i-1)};
lb.querySelector('.lb-n').onclick=function(e){e.stopPropagation();show(i+1)};
lb.addEventListener('click',function(e){if(e.target===lb||e.target===sc)close();});
document.addEventListener('keydown',function(e){if(lb.hidden)return;if(e.key==='Escape')close();else if(e.key==='ArrowLeft')show(i-1);else if(e.key==='ArrowRight')show(i+1);});
var x0=null;lb.addEventListener('touchstart',function(e){x0=e.touches[0].clientX},{passive:true});
lb.addEventListener('touchend',function(e){if(x0===null||lb.classList.contains('zoom'))return;var d=e.changedTouches[0].clientX-x0;if(Math.abs(d)>50)show(d<0?i+1:i-1);x0=null;});
})();
</script>"""


def foot():
    year = datetime.now(KST).year
    cats = "".join(f'<li><a href="/{s}/">{ICONS.get(s,"")} {esc(n)}</a></li>' for s, n in ACTIVE.items()) or '<li>곧 첫 글이 올라옵니다</li>'
    return f"""</main>
<footer class="footer"><div class="wrap footer-grid">
<div><a class="logo" href="/"><span class="logo-mark">생</span>{esc(NAME)}</a>
<p>{esc(cfg['description'])}</p></div>
<div><h4>이사 단계별 안내</h4><ul>{cats}<li><a href="/checklist/">🗓️ 이사 날짜 체크리스트</a></li></ul></div>
<div><h4>사이트 안내</h4><ul><li><a href="/about/">소개</a></li><li><a href="/contact/">문의</a></li><li><a href="/privacy/">개인정보처리방침</a></li><li><a href="/terms/">이용약관</a></li><li><a href="/rss.xml">RSS</a></li></ul></div>
</div>
<div class="wrap copy">© {year} {esc(NAME)}. 글의 내용은 공식 안내를 바탕으로 작성되며, 실제 내용은 각 기관·업체 사정에 따라 바뀔 수 있습니다.</div>
</footer>
<script>
(function(){{
var d=new Date(),w='일월화수목금토'[d.getDay()];
var el=document.getElementById('today');if(el)el.textContent=d.getFullYear()+'년 '+(d.getMonth()+1)+'월 '+d.getDate()+'일 ('+w+')';
var b=document.getElementById('themeBtn');if(b)b.onclick=function(){{var r=document.documentElement,n=r.dataset.theme==='dark'?'light':'dark';r.dataset.theme=n;try{{localStorage.setItem('theme',n)}}catch(e){{}}}};
var m=document.getElementById('menuBtn');if(m)m.onclick=function(){{document.getElementById('nav').classList.toggle('open')}};
try{{var hit=JSON.stringify({{p:location.pathname,r:document.referrer}});if(!(navigator.sendBeacon&&navigator.sendBeacon('/api/hit',hit)))fetch('/api/hit',{{method:'POST',body:hit,keepalive:true}});}}catch(e){{}}
}})();
</script>
<script src="/assets/search.js?v={SEARCH_V}" defer></script>
{LIGHTBOX}
</body></html>
"""


def ad_slot(extra=""):
    return f'<div class="ad-slot{extra}">{cfg.get("AD","")}</div>'


# ---------------------------------------------------------------- 사이드바
def sidebar(recent_list=True):
    counts = {s: sum(1 for p in POSTS if p["category"] == s) for s in CATS}
    recent = "".join(
        f'<li><a href="/{p["slug"]}/"><img src="{img_src(p,1)}" alt="{esc(p["kw"])}" loading="lazy">'
        f'<span><strong>{esc(p["title"])}</strong><small>{kdate(p["date"])}</small></span></a></li>' for p in POSTS[:5])
    cats = "".join(f'<li><a href="/{s}/"><span>{ICONS.get(s,"")} {STEP_NO[s]}단계 {esc(n)}</span><em>{counts[s]}</em></a></li>' for s, n in ACTIVE.items())
    return f"""<aside class="sidebar">
<section class="widget author">
<div class="author-top"><span class="avatar">생</span><div><strong>{esc(OWNER)}</strong><small>{esc(NAME)} 운영자</small></div></div>
<p>안녕하세요, {esc(NAME)}를 운영하는 {esc(OWNER)}입니다. 전월세로 살며 이사할 때 겪는 일을 공식 자료로 확인하고, 직접 겪은 경험과 함께 순서대로 정리합니다.</p>
<a class="more-link" href="/about/">운영자 소개 보기 →</a>
<ul class="promise"><li><span>✔</span>공식 사이트에서 직접 확인한 내용</li><li><span>✔</span>단계별 실제 화면 캡처</li><li><span>✔</span>바뀐 정보는 빠르게 수정</li></ul>
<a class="btn" href="/contact/">문의하기</a>
</section>
<section class="widget"><h3>{SPARK}검색</h3>
<form class="side-search ac" action="/search/" method="get" role="search"><input name="q" type="search" placeholder="찾는 방법을 입력하세요" aria-label="검색어"><button type="submit" aria-label="검색">{ICON_SEARCH}</button></form>
</section>
{f'<section class="widget"><h3>{SPARK}최근 글</h3><ul class="recent">{recent}</ul></section>' if recent and recent_list else ''}
{f'<section class="widget"><h3>{SPARK}이사 단계별 안내</h3><ul class="cat-list">{cats}</ul><a class="more-link" href="/checklist/">이사 날짜 체크리스트 →</a></section>' if cats else ''}
{ad_slot(" side-ad")}
</aside>"""


# ---------------------------------------------------------------- 글 읽기
def load_posts():
    posts = []
    for fp in sorted(glob.glob(os.path.join(DATA, "posts", "*.json"))):
        p = json.load(open(fp, encoding="utf-8"))
        for k in ("kw", "title", "slug", "category", "date", "desc", "body"):
            if not p.get(k):
                raise SystemExit(f"{fp}: '{k}' 값이 없습니다")
        if p["category"] not in CATS:
            raise SystemExit(f"{fp}: 카테고리 '{p['category']}' 가 config에 없습니다")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", p["slug"]):
            raise SystemExit(f"{fp}: slug는 영문 소문자·숫자·하이픈만 씁니다")
        # 예약 글: "publish_at": "2026-12-04T12:45:00+09:00" 이 지나기 전에는 빌드에서 뺀다.
        # GitHub Actions(.github/workflows/scheduled-publish.yml)가 시각이 지나면 다시 빌드해 반영한다.
        if p.get("publish_at") and datetime.fromisoformat(p["publish_at"]) > datetime.now(KST):
            print(f"예약: {p['slug']} ({p['publish_at']} 공개, 이번 빌드에서 제외)")
            continue
        posts.append(p)
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts


def caption(p, n):
    caps = p.get("captions") or []
    return caps[n - 1] if len(caps) >= n else ""


def figure(p, n, cls=""):
    cap = caption(p, n)
    alt = cap or p["kw"]
    return (f'<figure class="{cls}"><img src="{img_src(p, n)}" alt="{esc(alt)}" loading="lazy" decoding="async">'
            + (f"<figcaption>{esc(cap)}</figcaption>" if cap else "") + "</figure>")


def offer_box(p):
    """단계별 제휴 안내 상자. data/config.json 의 offers[단계 slug] = {title, desc, url, label} 가 있을 때만 나온다.
    애드센스 승인 전에는 offers 를 비워 두므로 아무것도 나오지 않는다."""
    o = (cfg.get("offers") or {}).get(p["category"])
    if not o or not o.get("url"):
        return ""
    return (f'<aside class="offer"><div><strong>{esc(o.get("title",""))}</strong><p>{esc(o.get("desc",""))}</p></div>'
            f'<a class="btn" href="{esc(o["url"])}" rel="sponsored noopener" target="_blank">{esc(o.get("label") or "알아보기")}</a></aside>')


def link_card(p):
    if not p.get("url"):
        return ""
    rel = 'rel="sponsored noopener" ' if p.get("aff") else 'rel="noopener" '
    return f"""<a class="link-card" href="{esc(p['url'])}" {rel}target="_blank">
<span class="lc-host">🔗 {esc(p.get('og_host',''))}</span>
<strong class="lc-title">{esc(p.get('og_title') or p['url'])}</strong>
<span class="lc-desc">{esc(p.get('og_desc',''))}</span>
<span class="lc-go">바로가기 →</span></a>"""


def used_images(p):
    nums = set()
    for item in p["body"]:
        if item == "IMG1": nums.add(1)
        elif item.startswith("IMG:"): nums.add(int(item[4:]))
        elif item.startswith("G:"): nums.update(int(x) for x in item[2:].split(","))
        elif re.fullmatch(r"G[1-5]", item):
            g = int(item[1]); nums.update(range(2 + (g - 1) * 3, 5 + (g - 1) * 3))
    return sorted(nums)


def render_body(p):
    out, intro_text, all_text, seen_h2 = [], [], [], False
    for item in p["body"]:
        if item == "IMG1":
            out.append(figure(p, 1, "hero-img"))
        elif item.startswith(("P:", "EM:", "X:")):
            em = item.startswith("EM:")
            t = item.split(":", 1)[1].strip()
            out.append(f'<p class="em">{inline(t)}</p>' if em else f"<p>{inline(t)}</p>")
            all_text.append(t)
            if not seen_h2:
                intro_text.append(t)
        elif item in ("AD1", "AD2", "AD3"):
            out.append(ad_slot())
        elif item.startswith("IMG:"):
            out.append(figure(p, int(item[4:])))
        elif item.startswith("G:"):
            nums = [int(x) for x in item[2:].split(",")]
            # 2장 묶음도 한 줄에 한 장씩 세로로 놓는다(캡처 글자가 작아지지 않게, 2026-12-10)
            out.extend(figure(p, n) for n in nums)
        elif re.fullmatch(r"G[1-5]", item):
            g = int(item[1]); start = 2 + (g - 1) * 3
            out.extend(figure(p, n) for n in range(start, start + 3))
        elif item == "H2" or item.startswith("H2:"):
            seen_h2 = True
            out.append(f'<h2 class="h2">{esc(item[3:].strip() if item.startswith("H2:") else p["title"])}</h2>')
        elif item.startswith("H3:"):
            seen_h2 = True
            out.append(f"<h3>{esc(item[3:].strip())}</h3>")
        elif item == "OG":
            out.append(link_card(p))
        else:
            raise SystemExit(f"{p['slug']}: 알 수 없는 body 항목 '{item[:20]}'")
    intro = " ".join(intro_text); total = " ".join(all_text)
    stats = dict(total=nospace_len(total), intro=nospace_len(intro), kw=intro.count(p["kw"]))
    return "\n".join(out), stats


# ---------------------------------------------------------------- 카드
def meta_line(p):
    return f'<span class="m-date">{kdate(p["date"])}</span><span class="m-dot"></span><span>{read_min(p)}분 읽기</span>'


def badge(p, cls="badge"):
    return f'<a class="{cls}" href="/{p["category"]}/">{ICONS.get(p["category"],"")} {esc(CATS[p["category"]])}</a>'


def card(p):
    return f"""<article class="card">
<a class="card-img" href="/{p['slug']}/"><img src="{img_src(p, 1)}" alt="{esc(p['kw'])}" loading="lazy"></a>
<div class="card-body">{badge(p)}
<h3><a href="/{p['slug']}/">{esc(p['title'])}</a></h3>
<p>{esc(p['desc'])}</p>
<div class="meta">{meta_line(p)}</div></div>
</article>"""


def cat_chips(active=""):
    chips = f'<a href="/"{" class=on" if not active else ""}>전체</a>' + "".join(
        f'<a href="/{s}/"{" class=on" if s == active else ""}>{ICONS.get(s,"")} {esc(n)}</a>' for s, n in ACTIVE.items())
    return f'<div class="chips">{chips}</div>' if len(ACTIVE) > 1 else ''


# ---------------------------------------------------------------- 페이지
def post_page(p, posts):
    body, stats = render_body(p)
    url = f"{DOMAIN}/{p['slug']}/"
    sib = cluster(p["category"]); i = sib.index(p); n_sib = len(sib)
    prev_p = sib[i - 1] if i > 0 else None
    next_p = sib[i + 1] if i < n_sib - 1 else None
    # 관련 글: 최신 3개 고정이 아니라 같은 단계에서 이 글 다음 순서 3개(끝이면 처음으로 돌아감) → 내부 링크가 고르게 퍼진다
    related = [sib[(i + k) % n_sib] for k in range(1, min(4, n_sib))]
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": p["title"],
          "description": p["desc"], "datePublished": p["date"], "dateModified": p.get("updated", p["date"]),
          "image": [DOMAIN + img_src(p, 1)], "mainEntityOfPage": url,
          "author": {"@type": "Person", "name": OWNER, "url": f"{DOMAIN}/about/"}, "publisher": {"@type": "Organization", "name": NAME}}
    lds = [ld]
    faq_html = ""
    if p.get("faq"):
        faq_html = ('<section class="faq"><h2 class="faq-h">자주 묻는 질문</h2>' + "".join(
            f"<details><summary>{esc(q)}</summary><p>{inline(a)}</p></details>" for q, a in p["faq"]) + "</section>")
        lds.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", a).replace("**", "")}}
            for q, a in p["faq"]]})
    checked = ""
    if p.get("checked"):
        srcs = "".join(f'<li><a href="{esc(u)}" rel="nofollow noopener" target="_blank">{esc(n)}</a></li>' for n, u in p.get("sources", []))
        checked = (f'<div class="checked"><p>이 글의 절차와 기한·수수료는 <strong>{kdate(p["checked"])}</strong>에 공식 사이트에서 직접 확인했습니다. '
                   f'제도와 화면은 바뀔 수 있으니 신청 전에 공식 안내를 한 번 더 확인해 주세요.</p>'
                   + (f'<ul>{srcs}</ul>' if srcs else '') + '</div>')
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "홈", "item": DOMAIN + "/"},
        {"@type": "ListItem", "position": 2, "name": CATS[p["category"]], "item": f"{DOMAIN}/{p['category']}/"},
        {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]}
    offer = offer_box(p)
    notice = f'<p class="aff-notice">ⓘ {esc(cfg["affiliate_notice"])}</p>' if (p.get("aff") or offer) else ""
    step_nav = '<nav class="stepnav">' + (
        f'<a class="sn-prev" href="/{prev_p["slug"]}/"><small>← 이전 글</small><strong>{esc(prev_p["title"])}</strong></a>' if prev_p else '<span></span>') + (
        f'<a class="sn-next" href="/{next_p["slug"]}/"><small>다음 글 →</small><strong>{esc(next_p["title"])}</strong></a>' if next_p else
        f'<a class="sn-next" href="/{p["category"]}/"><small>이 단계 끝 →</small><strong>{esc(CATS[p["category"]])} 전체 보기</strong></a>') + '</nav>'
    rel_html = ""
    if related:
        rel_html = '<section class="related"><h3>' + SPARK + '이 단계에서 이어서 볼 글</h3><div class="rel-grid">' + "".join(
            f'<a href="/{q["slug"]}/"><img src="{img_src(q,1)}" alt="{esc(q["kw"])}" loading="lazy"><strong>{esc(q["title"])}</strong></a>'
            for q in related) + "</div></section>"
    html_ = head(p["title"], p["desc"], url, DOMAIN + img_src(p, 1), "article", lds + [crumb], p["category"]) + f"""
<div class="layout">
<div class="content">
<article class="post box">
<nav class="crumb"><a href="/">홈</a><span>›</span><a href="/{p['category']}/">{esc(CATS[p['category']])}</a></nav>
<a class="badge" href="/{p['category']}/">{ICONS.get(p['category'],'')} {STEP_NO[p['category']]}단계 · {esc(CATS[p['category']])} <em>{i + 1}/{n_sib}</em></a>
<h1>{esc(p['title'])}</h1>
<div class="meta post-meta"><a class="by" href="/about/"><span class="avatar sm">생</span>{esc(OWNER)}</a><span class="m-dot"></span>{meta_line(p)}</div>
{notice}
<div class="post-body">
{body}
</div>
{offer}
{checked}
{faq_html}
</article>
{step_nav}
{rel_html}
</div>
{sidebar()}
</div>
""" + foot()
    write(f"{p['slug']}/index.html", html_)
    stats["faq"] = len(p.get("faq", []))
    stats["links"] = len(re.findall(r"\]\(/[a-z0-9-]+/\)", " ".join(p["body"])))
    return stats


def mini(p, n=None):
    num = f'<b class="mini-n">{n}</b>' if n else ""
    return (f'<a class="mini" href="/{p["slug"]}/">{num}<img src="{img_src(p, 1)}" alt="" loading="lazy" width="56" height="56">'
            f'<span><strong>{esc(p["title"])}</strong><small>{esc(p["desc"])}</small></span></a>')


def steps_strip(active=""):
    """다섯 단계를 한 줄로 보여 주는 길잡이. 홈과 단계 페이지에서 같이 쓴다."""
    out = []
    for s, n in ACTIVE.items():
        c = CAT[s]
        out.append(f'<a class="step{" on" if s == active else ""}" href="/{s}/"><i>{STEP_NO[s]}</i>'
                   f'<span class="step-ic">{c.get("icon","")}</span><strong>{esc(n)}</strong>'
                   f'<small>{esc(c.get("step",""))}</small><em>글 {len(cluster(s))}개</em></a>')
    return f'<nav class="steps" aria-label="이사 단계">{"".join(out)}</nav>'


def home_page(posts):
    by_slug = {p["slug"]: p for p in posts}
    pop = "".join(f'<a href="/search/?q={quote(k)}">{esc(k)}</a>' for k in popular_words(posts)[:8])

    sit = ""
    for sc in cfg.get("situations", []):
        lis = ""
        for href, label in sc["links"]:
            slug = href.strip("/")
            if not label and slug not in by_slug:
                continue                      # 글이 지워졌으면 링크도 뺀다
            lis += f'<li><a href="{href}">{esc(label or by_slug[slug]["title"])}</a></li>'
        sit += f'<section class="sit box"><h3>{esc(sc["title"])}</h3><p>{esc(sc["desc"])}</p><ol>{lis}</ol></section>'

    stages = ""
    for s, n in ACTIVE.items():
        c = CAT[s]; items = cluster(s)
        stages += (f'<section class="stage box" id="s-{s}"><header><span class="stage-no">{STEP_NO[s]}단계</span>'
                   f'<h2><a href="/{s}/">{c.get("icon","")} {esc(c.get("h1") or n)}</a></h2>'
                   f'<p>{esc(c.get("step",""))} · 글 {len(items)}개</p><a class="stage-all" href="/{s}/">순서대로 보기 →</a></header>'
                   f'<div class="minis">{"".join(mini(p, i + 1) for i, p in enumerate(items))}</div></section>')

    recent = sorted(posts, key=lambda p: (p.get("updated", p["date"]), p["slug"]), reverse=True)[:6]
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": DOMAIN + "/",
           "description": cfg["description"],
           "potentialAction": {"@type": "SearchAction", "target": DOMAIN + "/search/?q={search_term_string}",
                               "query-input": "required name=search_term_string"}}]
    title = f"{NAME} | 전월세 계약부터 이사, 보증금 돌려받기까지"
    write("index.html", head(title, cfg["description"], f"{DOMAIN}/", jsonld=ld) + f"""
<section class="hm box">
<span class="hm-eyebrow">전월세 세입자를 위한 이사 노트</span>
<h1>계약서 쓰기 전부터<br>보증금 돌려받는 날까지</h1>
<p>이사하며 겪는 일을 다섯 단계로 나눠, 공식 자료로 확인한 기한·비용과 직접 겪은 경험을 순서대로 정리했습니다.</p>
<form class="side-search big ac" action="/search/" method="get" role="search"><input name="q" type="search" placeholder="예: 전입신고, 확정일자, 보증금 내용증명" aria-label="검색어"><button type="submit" aria-label="검색">{ICON_SEARCH}</button></form>
<div class="pop-chips" id="popChips">{('<span>많이 찾는 검색어</span>' + pop) if pop else ''}</div>
</section>
{steps_strip()}
<div class="sec-head"><h2>{SPARK}지금 어떤 상황이세요?</h2></div>
<div class="sits">{sit}</div>
<a class="tool-banner box" href="/checklist/"><span class="tb-ic">🗓️</span><span><strong>이사 날짜 체크리스트</strong><small>이사 날짜를 넣으면 예약할 일과 신고 기한이 날짜로 바뀌어 나옵니다.</small></span><em>열기 →</em></a>
<div class="layout">
<div class="content">
<div class="sec-head"><h2>{SPARK}단계별로 전부 보기</h2></div>
{stages}
<div class="sec-head recent-head"><h2>{SPARK}최근에 쓰거나 고친 글</h2></div>
<div class="cards">{"".join(card(p) for p in recent)}</div>
</div>
{sidebar(recent_list=False)}
</div>
""" + foot())


def cat_page(slug, name, items):
    """단계(묶음) 허브 페이지: 소개 글 + 읽는 순서대로 번호를 붙인 글 목록."""
    c = CAT[slug]; url = f"{DOMAIN}/{slug}/"
    h1 = c.get("h1") or name
    desc = c.get("meta") or f"{name} 관련 방법을 공식 안내와 실제 화면으로 정리한 글 모음입니다."
    slugs = list(ACTIVE)
    k = slugs.index(slug) if slug in slugs else -1
    prev_s = slugs[k - 1] if k > 0 else None
    next_s = slugs[k + 1] if 0 <= k < len(slugs) - 1 else None
    rows = "".join(
        f'<li><a class="hub-item" href="/{p["slug"]}/"><b>{i + 1}</b><img src="{img_src(p, 1)}" alt="" loading="lazy" width="84" height="84">'
        f'<span><strong>{esc(p["title"])}</strong><small>{esc(p["desc"])}</small>'
        f'<em>{kdate(p.get("checked") or p.get("updated") or p["date"])} 확인 · {read_min(p)}분 읽기</em></span></a></li>'
        for i, p in enumerate(items)) or '<li class="empty box">이 단계의 첫 글을 준비하고 있습니다.</li>'
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "description": desc, "url": url,
           "mainEntity": {"@type": "ItemList", "itemListElement": [
               {"@type": "ListItem", "position": i + 1, "name": p["title"], "url": f"{DOMAIN}/{p['slug']}/"} for i, p in enumerate(items)]}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "홈", "item": DOMAIN + "/"},
              {"@type": "ListItem", "position": 2, "name": name, "item": url}]}]
    hd = head(f"{h1} | {NAME}", desc, url, jsonld=ld, active=slug)
    if not items:
        hd = hd.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex">', 1)
    pn = '<nav class="stepnav">' + (
        f'<a class="sn-prev" href="/{prev_s}/"><small>← 이전 단계</small><strong>{STEP_NO[prev_s]}단계 {esc(CATS[prev_s])}</strong></a>' if prev_s else '<span></span>') + (
        f'<a class="sn-next" href="/{next_s}/"><small>다음 단계 →</small><strong>{STEP_NO[next_s]}단계 {esc(CATS[next_s])}</strong></a>' if next_s else
        '<a class="sn-next" href="/checklist/"><small>함께 쓰기 →</small><strong>이사 날짜 체크리스트</strong></a>') + '</nav>'
    write(f"{slug}/index.html", hd + f"""
{steps_strip(slug)}
<div class="layout">
<div class="content">
<section class="cat-hero box"><span class="cat-icon">{c.get('icon','')}</span><div><span class="stage-no">{STEP_NO[slug]}단계 · {esc(c.get('step',''))}</span><h1>{esc(h1)}</h1><p>{esc(c.get('intro',''))}</p></div></section>
<div class="sec-head"><h2>{SPARK}읽는 순서 ({len(items)}개)</h2></div>
<ol class="hub-list">{rows}</ol>
{pn}
</div>
{sidebar()}
</div>
""" + foot())


# 이사 날짜 체크리스트: (묶음 제목, 이사일 기준 날짜 차이, [(할 일, 글 slug, 기한 일수 또는 None), ...])
# 기한·조건은 각 글이 공식 출처로 확인한 내용만 옮겼다. 글을 고치면 여기 문구도 함께 고친다.
CHECKLIST = [
    ("이사 한 달 전", -30, [
        ("허가받은 이사업체인지 확인하고 두세 곳에서 방문 견적 받기", "moving-company-how-to-choose", None),
        ("견적서마다 사다리차·에어컨·추가요금 조건이 들어 있는지 같은 기준으로 비교하기", "packing-moving-quote-how-to-read", None),
        ("짐이 적다면 용달 이사도 함께 알아보기", "yongdal-moving-how-to", None),
        ("날짜를 고르는 중이라면 손없는날 확인하기", "son-eomneun-nal-check", None),
    ]),
    ("이사 날짜가 정해지면 바로", -21, [
        ("에어컨 이전설치 예약하기", "aircon-relocation-cost", None),
        ("통신사에 인터넷 이전 설치 신청하기(설치일은 이사 당일이나 다음 날)", "internet-move-install", None),
        ("입주청소를 맡긴다면 추가요금이 붙는 경우와 금액을 문자나 계약서로 받아 두기", "move-in-cleaning-checklist", None),
    ]),
    ("이사 2주 전", -14, [
        ("버릴 가구는 구청 대형폐기물 신고로 배출번호 받기", "bulky-waste-furniture-disposal", None),
        ("버릴 가전은 폐가전 무상 방문수거 예약하기(빈집 수거는 안 됨)", "e-waste-free-pickup-how-to", None),
    ]),
    ("이사 일주일 전", -7, [
        ("도시가스 전출·전입 방문 예약하기(서울도시가스 기준 당일 예약 불가)", "city-gas-move-in-out", None),
        ("아파트 세입자라면 관리사무소에서 장기수선충당금 납부 확인서 받기", "long-term-repair-fund-refund", None),
        ("나가는 집의 원상복구 범위 확인하기", "move-out-restoration-scope", None),
    ]),
    ("이사 당일", 0, [
        ("계량기 숫자로 전기요금 이사정산 하기", "electricity-bill-move-settlement", None),
        ("수도요금 정산하고 사용자 명의 바꾸기", "water-bill-name-change-move", None),
        ("보증금 받는 자리에서 장기수선충당금도 함께 정산하기", "long-term-repair-fund-refund", None),
        ("보증금을 못 받았다면 짐을 빼기 전에 임차권등기명령부터 확인하기", "lease-registration-order-how-to", None),
    ]),
    ("이사한 뒤", 1, [
        ("전입신고 하기(새 집으로 옮긴 날부터 14일 이내)", "move-in-report-online", 14),
        ("확정일자 받기(계약서만 있으면 잔금 전에도 가능)", "fixed-date-how-to", None),
        ("대항력은 입주와 전입신고를 마친 다음 날 0시에 생긴다는 점 확인하기", "tenant-opposing-power-timing", None),
        ("전입신고 때 우편물 주소 이전도 함께 신청하기", "mail-forwarding-after-move", None),
        ("자동차 주소 변경을 따로 해야 하는 경우인지 확인하기", "car-address-change-after-move", None),
        ("이삿짐이 깨졌다면 짐을 받은 날부터 30일 안에 업체에 알리기", "moving-company-how-to-choose", 30),
        ("전세보증보험은 잔금일과 전입신고일 중 늦은 날부터 계약기간 절반이 지나기 전에 신청하기", "jeonse-deposit-guarantee-how-to", None),
        ("전월세 신고는 계약서를 쓴 날부터 30일 안에 하기(이사일이 아니라 계약일 기준)", "lease-report-jeonse-wolse", None),
    ]),
]


def checklist_page():
    have = {p["slug"]: p for p in POSTS}
    url = f"{DOMAIN}/checklist/"
    groups, n = "", 0
    for title, off, items in CHECKLIST:
        lis = ""
        for text, slug, due in items:
            if slug not in have:
                continue
            n += 1
            lis += (f'<li><label><input type="checkbox" data-k="{slug}-{n}"><span>{esc(text)}'
                    + (f' <b class="ck-due" data-due="{due}"></b>' if due else "")
                    + f'</span></label><a href="/{slug}/">{esc(have[slug]["title"])} →</a></li>')
        if lis:
            groups += (f'<section class="ck-group box" data-off="{off}"><header><h2>{esc(title)}</h2>'
                       f'<span class="ck-date"></span></header><ul>{lis}</ul></section>')
    desc = "이사 날짜를 넣으면 한 달 전 업체 견적부터 이사 후 전입신고 기한까지 할 일이 날짜로 나오는 이사 체크리스트입니다. 항목마다 방법을 정리한 글로 이어집니다."
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "홈", "item": DOMAIN + "/"},
        {"@type": "ListItem", "position": 2, "name": "이사 날짜 체크리스트", "item": url}]}]
    write("checklist/index.html", head(f"이사 체크리스트, 날짜별 할 일 | {NAME}", desc, url, jsonld=ld, active="checklist") + f"""
<div class="layout">
<div class="content">
<section class="ck-top box">
<span class="stage-no">도구</span>
<h1>이사 날짜 체크리스트</h1>
<p>이사 날짜를 넣으면 아래 할 일 {n}가지가 실제 날짜로 바뀝니다. 한 달 전 업체 견적부터 이사한 뒤 전입신고 기한까지 순서대로 담았고, 항목마다 방법을 정리한 글로 이어집니다. 체크한 내용은 이 브라우저에만 저장됩니다.</p>
<div class="ck-form"><label for="ckDate">이사 날짜</label><input id="ckDate" type="date"><button class="btn" id="ckPrint" type="button">인쇄하기</button><button class="ck-reset" id="ckReset" type="button">체크 지우기</button></div>
<p class="ck-prog" id="ckProg"></p>
</section>
{groups}
<div class="checked"><p>기한과 조건은 각 글에서 공식 출처로 확인한 내용을 옮긴 것입니다. 날짜 계산은 이사 당일을 1일째로 세어 하루 여유 있게 보여 드리며, 제도는 바뀔 수 있으니 신청 전에 연결된 글의 확인 날짜와 공식 안내를 함께 봐 주세요.</p></div>
</div>
{sidebar()}
</div>
<script>
(function(){{
var KEY='ck-v1',st={{}};try{{st=JSON.parse(localStorage.getItem(KEY)||'{{}}')}}catch(e){{}}
function save(){{try{{localStorage.setItem(KEY,JSON.stringify(st))}}catch(e){{}}}}
var W='일월화수목금토',inp=document.getElementById('ckDate'),boxes=[].slice.call(document.querySelectorAll('.ck-group input'));
function fmt(d){{return (d.getMonth()+1)+'월 '+d.getDate()+'일('+W[d.getDay()]+')'}}
function add(d,n){{var x=new Date(d.getTime());x.setDate(x.getDate()+n);return x}}
function draw(){{
  var v=inp.value,d=v?new Date(v+'T00:00:00'):null;
  [].forEach.call(document.querySelectorAll('.ck-group'),function(g){{
    var off=+g.dataset.off,el=g.querySelector('.ck-date');
    el.textContent=!d?'':off<0?fmt(add(d,off))+'까지':off===0?fmt(d):fmt(add(d,1))+'부터';
  }});
  [].forEach.call(document.querySelectorAll('.ck-due'),function(b){{
    b.textContent=d?fmt(add(d,+b.dataset.due-1))+'까지':'';
  }});
  var done=boxes.filter(function(b){{return b.checked}}).length;
  document.getElementById('ckProg').textContent=done+' / '+boxes.length+' 완료';
}}
boxes.forEach(function(b){{b.checked=!!st[b.dataset.k];b.onchange=function(){{st[b.dataset.k]=b.checked?1:0;save();draw()}}}});
if(st._d)inp.value=st._d;
inp.onchange=function(){{st._d=inp.value;save();draw()}};
document.getElementById('ckPrint').onclick=function(){{window.print()}};
document.getElementById('ckReset').onclick=function(){{boxes.forEach(function(b){{b.checked=false;delete st[b.dataset.k]}});save();draw()}};
draw();
}})();
</script>
""" + foot())


def static_page(slug, title, paragraphs):
    url = f"{DOMAIN}/{slug}/"
    body = "".join(f"<h2>{esc(x[3:])}</h2>" if x.startswith("## ") else f"<p>{x}</p>" for x in paragraphs)
    write(f"{slug}/index.html", head(f"{title} | {NAME}", f"{NAME} {title}", url) +
          f'<div class="layout"><div class="content"><article class="post box page"><h1>{esc(title)}</h1><div class="post-body">{body}</div></article></div>{sidebar()}</div>' + foot())


MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")


def plain(t):
    return MD_LINK.sub(r"\1", t).replace("**", "").strip()


def popular_words(posts):
    """많이 찾는 검색어 기본값: config.popular_searches → 없으면 최신 글 키워드."""
    out = list(cfg.get("popular_searches") or [])
    for p in posts:
        if p["kw"] not in out:
            out.append(p["kw"])
    return out[:10]


def search_index(posts):
    idx, words = [], {}
    def add(w, wt):
        w = re.sub(r"\s+", " ", str(w)).strip(" ?·,")
        if 2 <= len(w) <= 30:
            words[w] = max(words.get(w, 0), wt)
    for p in posts:
        heads, text = [], []
        for item in p["body"]:
            if item.startswith(("P:", "EM:", "X:")):
                text.append(plain(item.split(":", 1)[1]))
            elif item.startswith(("H2:", "H3:")):
                heads.append(item[3:].strip())
        faq = [f[0] for f in p.get("faq", [])]
        tags = p.get("tags", [])
        idx.append({"t": p["title"], "k": p["kw"], "d": p["desc"], "c": CATS[p["category"]], "u": f"/{p['slug']}/",
                    "i": img_src(p, 1), "dt": kdate(p["date"]), "h": heads, "q": faq, "g": tags,
                    "x": " ".join(text)[:3000]})
        add(p["kw"], 10)
        for t in tags:
            add(t, 8)
        for part in re.split(r"[,:]", p["title"]):
            add(part, 6)
        for h in heads:
            add(h, 4)
    for s_, n in ACTIVE.items():
        add(n, 3)
    alltext = " ".join(" ".join([i["t"], i["k"], i["d"], i["x"]] + i["h"]) for i in idx).replace(" ", "")
    syn = [g for g in cfg.get("search_synonyms", []) if any(t.replace(" ", "") in alltext for t in g)]
    for g in syn:
        for t in g:
            if t.replace(" ", "") in alltext:
                add(t, 2)
    return {"posts": idx, "words": sorted(([w, v] for w, v in words.items()), key=lambda x: -x[1]),
            "syn": syn, "pop": popular_words(posts)}


def search_page():
    hd = head(f"검색 | {NAME}", f"{NAME} 글 검색", f"{DOMAIN}/search/")
    hd = hd.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex,follow">', 1)
    write("search/index.html", hd + f"""
<div class="layout"><div class="content">
<section class="box search-box"><h1>{SPARK}글 검색</h1>
<form class="side-search big ac" action="/search/" method="get" role="search"><input id="q" name="q" type="search" placeholder="예: 전입신고, 확정일자, 입주청소" aria-label="검색어"><button type="submit" aria-label="검색">{ICON_SEARCH}</button></form>
<p class="search-info" id="info">검색 중입니다…</p>
<div class="sr-rel" id="rel"></div></section>
<div class="chips sr-tabs" id="tabs"></div>
<div class="sr-list" id="results"></div>
<noscript><p class="box sr-none">검색은 자바스크립트가 켜져 있어야 동작합니다. <a href="/">최신 글 보기</a></p></noscript>
</div>{sidebar()}</div>
""" + foot())
    write("search.json", json.dumps(search_index(POSTS), ensure_ascii=False))


def static_pages():
    mail = esc(cfg["contact_email"]); n = esc(NAME)
    static_page("about", "소개", [
        f"{n}는 전월세로 사는 세입자가 이사하면서 겪는 일을 한곳에 순서대로 정리하는 사이트입니다. 계약서를 쓰기 전에 확인할 서류, 이사 직후의 전입신고와 확정일자, 이사 준비와 공과금 정산, 계약이 끝날 때 보증금을 돌려받는 방법까지 다섯 단계로 나누어 안내합니다. 생활 전반을 넓게 다루기보다 이 한 가지 주제를 끝까지 다루는 것을 목표로 합니다.",
        "## 운영자 소개",
        f"안녕하세요, {n}를 운영하는 {esc(OWNER)}입니다. 월세와 전세로 살며 이사를 겪었고, 그때마다 어디서부터 해야 할지 다시 찾아봐야 했던 일들을 정리해 두려고 이 사이트를 운영하고 있습니다. 이사를 앞두고 막막할 때 이 사이트의 순서만 따라가면 빠뜨리는 일이 없도록 쓰는 것이 목표입니다.",
        "## 글을 쓰는 원칙",
        "첫째, 모든 글은 해당 기관이나 업체의 공식 홈페이지와 공식 도움말을 직접 확인한 뒤 작성합니다. 다른 사람의 블로그 글을 옮기지 않으며, 기한·수수료·법 규정처럼 중요한 숫자는 공식 안내에 적힌 그대로 씁니다.",
        "둘째, 이용 화면을 단계별로 직접 캡처해 함께 싣습니다. 어느 메뉴를 눌러야 하는지, 어디서 자주 막히는지를 실제 화면을 따라가며 설명합니다.",
        "셋째, 글마다 내용을 확인한 날짜를 적고, 제도나 화면이 바뀌면 다시 확인해 고칩니다. 글에 적힌 내용과 실제 화면이 다르다면 공식 사이트의 최신 안내를 따라 주시고, 문의 페이지로 알려 주시면 확인 후 바로 고치겠습니다.",
        "## 연락처",
        f'궁금한 점이나 고칠 부분이 있으시면 <a href="mailto:{mail}">{mail}</a>로 보내 주세요. <a href="/contact/">문의 페이지</a>에서도 안내하고 있습니다.',
        "일부 글에는 관련 서비스로 연결되는 제휴 링크가 포함될 수 있으며, 이 경우 글 상단에 따로 표시합니다. 제휴 여부와 관계없이 글의 내용은 공식 안내와 사실을 기준으로 작성합니다.",
    ])
    static_page("contact", "문의", [
        f"{n}에 대한 문의, 글 내용 수정 요청, 제휴 제안은 아래 이메일로 보내 주세요. 보통 영업일 기준 2~3일 안에 답변드립니다.",
        f'이메일: <a href="mailto:{mail}">{mail}</a>',
        "글의 정보가 바뀌었거나 잘못된 부분을 발견하셨다면 글 주소와 함께 알려 주시면 빠르게 확인하겠습니다. 개인정보가 포함된 내용은 보내지 않으셔도 됩니다.",
    ])
    today = cfg.get("privacy_date") or datetime.now(KST).strftime("%Y년 %m월 %d일")
    static_page("privacy", "개인정보처리방침", [
        f"{n}(이하 '사이트')은 이용자의 개인정보를 중요하게 생각하며, 「개인정보 보호법」 등 관련 법령을 지킵니다. 이 방침은 사이트가 어떤 정보를 어떻게 다루는지 안내합니다.",
        "## 1. 수집하는 정보",
        "사이트는 회원가입이나 댓글 기능이 없으며, 이용자가 직접 입력하는 개인정보를 수집하지 않습니다. 다만 이용자가 이메일로 문의하는 경우 답변을 위해 이메일 주소와 문의 내용을 받게 되며, 답변 완료 후 지체 없이 삭제합니다.",
        "## 2. 자동으로 수집되는 정보와 쿠키",
        "사이트는 방문 통계를 위해 방문한 페이지 주소, 이전 페이지 주소(유입 경로와 검색어), 기기 종류(PC·모바일), 접속 국가, 방문 시각을 자체적으로 기록합니다. IP 주소는 저장하지 않으며, 같은 날 중복 방문을 구분하기 위해 IP 주소와 브라우저 정보를 날마다 바뀌는 방식으로 되돌릴 수 없게 변환한 값만 저장합니다. 이 정보로는 개인을 알아볼 수 없으며 방문 통계와 사이트 개선에만 사용합니다.",
        "화면 밝기(다크 모드) 설정은 이용자의 브라우저에만 저장됩니다. 이용자는 브라우저 설정에서 쿠키 저장을 거부하거나 삭제할 수 있습니다.",
        "## 3. 광고(Google AdSense)",
        "사이트는 Google AdSense 광고를 게재할 수 있습니다. Google을 포함한 제3자 광고 업체는 쿠키를 사용해 이용자가 이 사이트나 다른 사이트를 방문한 기록을 바탕으로 광고를 보여 줄 수 있습니다. Google의 광고 쿠키 사용 방식은 "
        '<a href="https://policies.google.com/technologies/ads" rel="noopener" target="_blank">Google 광고 정책</a>에서 확인할 수 있으며, '
        '<a href="https://adssettings.google.com" rel="noopener" target="_blank">Google 광고 설정</a>에서 맞춤 광고를 끌 수 있습니다.',
        "## 4. 제휴 링크",
        "일부 글에는 제휴 링크가 포함될 수 있습니다. 이용자가 링크를 통해 외부 사이트로 이동한 뒤 입력하는 정보는 해당 사이트의 개인정보처리방침에 따라 처리되며, 사이트는 그 정보를 받거나 보관하지 않습니다.",
        "## 5. 외부 링크와 글꼴",
        "사이트에 연결된 외부 사이트의 개인정보 처리에 대해서는 사이트가 책임지지 않으므로, 해당 사이트의 방침을 확인해 주세요. 사이트는 화면 표시를 위해 외부 글꼴 서비스(jsDelivr)를 사용하며, 이 과정에서 접속 정보가 해당 서비스에 전달될 수 있습니다.",
        "## 6. 문의",
        f'개인정보와 관련한 문의는 <a href="mailto:{mail}">{mail}</a>로 보내 주세요.',
        "## 7. 시행일",
        f"이 방침은 {today}부터 적용됩니다. 내용이 바뀌면 이 페이지에 알립니다.",
    ])
    static_page("terms", "이용약관", [
        f"이 약관은 {n}(이하 '사이트')이 제공하는 정보와 서비스를 이용하는 데 필요한 기본 사항을 정합니다. 사이트를 이용하시면 이 약관에 동의한 것으로 봅니다.",
        "## 1. 제공하는 정보",
        "사이트는 전월세 계약과 이사, 보증금 반환에 필요한 방법을 공식 안내와 실제 이용 화면을 바탕으로 정리해 제공합니다. 별도의 회원가입 없이 누구나 글을 볼 수 있습니다.",
        "## 2. 정보의 정확성",
        "사이트는 글을 작성할 때 관련 기관과 업체의 공식 안내를 확인하지만, 제도와 서비스는 수시로 바뀔 수 있습니다. 중요한 결정이나 신청 전에는 반드시 해당 기관의 최신 안내를 함께 확인해 주세요. 사이트의 정보를 이용해 생긴 결과에 대해 사이트는 법적 책임을 지지 않습니다.",
        "## 3. 저작권",
        "사이트에 실린 글과 직접 만든 이미지의 저작권은 사이트 운영자에게 있습니다. 출처를 밝힌 간단한 인용과 링크 공유는 환영하지만, 글 전체를 복사해 다른 곳에 게시하는 것은 허용하지 않습니다. 글에 포함된 각 기관·업체의 화면은 이용 방법을 안내하기 위한 목적으로만 사용합니다.",
        "## 4. 외부 링크와 광고",
        "사이트에는 공식 사이트 등 외부 사이트로 연결되는 링크와 광고가 포함될 수 있습니다. 외부 사이트의 내용과 거래에 대해서는 해당 사이트의 약관과 정책이 적용됩니다. 일부 글에는 제휴 링크가 포함될 수 있으며, 이 경우 글에 따로 표시합니다.",
        "## 5. 금지 행위",
        "사이트의 정상적인 운영을 방해하는 행위, 자동화된 방법으로 글을 대량 수집하는 행위, 다른 사람의 권리를 침해하는 행위는 허용하지 않습니다.",
        "## 6. 약관의 변경과 문의",
        f'약관이 바뀌면 이 페이지에 알립니다. 약관에 관한 문의는 <a href="mailto:{mail}">{mail}</a>로 보내 주세요.',
        f"이 약관은 {today}부터 적용됩니다.",
    ])
    write("404.html", head(f"페이지를 찾을 수 없습니다 | {NAME}", "요청한 페이지가 없습니다.", DOMAIN + "/404.html") +
          '<section class="box notfound"><h1>404</h1><p>요청하신 페이지를 찾을 수 없습니다.</p><a class="btn" href="/">홈으로 돌아가기</a></section>' + foot())


def feeds(posts):
    now = datetime.now(KST).strftime("%Y-%m-%d")
    last = posts[0]["date"] if posts else now
    urls = [(f"{DOMAIN}/", last)] + [(f"{DOMAIN}/{s}/", last) for s in ACTIVE] + \
           [(f"{DOMAIN}/{p['slug']}/", p.get("updated", p["date"])) for p in posts] + \
           [(f"{DOMAIN}/checklist/", cfg.get("checklist_date", now))] + [(f"{DOMAIN}/{s}/", cfg.get("static_date", now)) for s in ("about", "contact", "privacy", "terms")]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
         "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n"
    write("sitemap.xml", sm)

    def rfc822(d):
        return datetime.strptime(d, "%Y-%m-%d").replace(hour=9, tzinfo=KST).strftime("%a, %d %b %Y %H:%M:%S +0900")
    def rss_img(slug):
        # 핀터레스트 RSS 자동 핀용 대표 이미지 (없으면 빈 문자열)
        f = os.path.join(SITE, "images", slug, "01.jpg")
        if not os.path.exists(f):
            return ""
        u = f"{DOMAIN}/images/{slug}/01.jpg"
        return f'<enclosure url="{u}" length="{os.path.getsize(f)}" type="image/jpeg"/><media:content url="{u}" medium="image" type="image/jpeg"/>'
    items = "".join(f"""<item><title>{esc(p['title'])}</title><link>{DOMAIN}/{p['slug']}/</link>
<guid>{DOMAIN}/{p['slug']}/</guid><pubDate>{rfc822(p['date'])}</pubDate><description>{esc(p['desc'])}</description>{rss_img(p['slug'])}</item>
""" for p in posts[:20])
    write("rss.xml", f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel><title>{esc(NAME)}</title><link>{DOMAIN}/</link>
<description>{esc(cfg['description'])}</description><language>ko</language>
{items}</channel></rss>
""")
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /search/\nDisallow: /admin/\nDisallow: /api/\n\nSitemap: {DOMAIN}/sitemap.xml\n")
    client = cfg.get("ADSENSE_CLIENT", "")
    ads_path = os.path.join(SITE, "ads.txt")
    if client:
        write("ads.txt", f"google.com, {client.replace('ca-', '')}, DIRECT, f08c47fec0942fa0\n")
    elif os.path.exists(ads_path):
        os.remove(ads_path)


def clean_stale(posts):
    keep = RESERVED | set(CATS) | {p["slug"] for p in posts}
    for d in os.listdir(SITE):
        full = os.path.join(SITE, d)
        if os.path.isdir(full) and d not in keep and os.path.exists(os.path.join(full, "index.html")):
            shutil.rmtree(full)
            print(f"삭제: site/{d}/ (글 JSON 없음)")


def update_csv(posts):
    path = os.path.join(DATA, "posts.csv")
    header = ["날짜", "키워드", "제목", "slug", "카테고리", "URL", "월검색량", "경쟁", "비고"]
    rows = []
    if os.path.exists(path):
        rows = list(csv.reader(open(path, encoding="utf-8-sig")))[1:]
    have = {r[3] for r in rows if len(r) > 3}
    for p in sorted(posts, key=lambda p: (p["date"], p["slug"])):
        if p["slug"] not in have:
            rows.append([p["date"], p["kw"], p["title"], p["slug"], CATS[p["category"]],
                         f"{DOMAIN}/{p['slug']}/", p.get("volume", ""), p.get("competition", ""), p.get("note", "")])
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)


def main():
    global POSTS
    os.makedirs(SITE, exist_ok=True)
    posts = POSTS = load_posts()
    ACTIVE.update({s: n for s, n in CATS.items() if any(p["category"] == s for p in posts)})
    fails = 0
    for p in posts:
        s = post_page(p, posts)
        missing = [n for n in used_images(p) if not os.path.exists(os.path.join(SITE, img_src(p, n).split("?")[0].lstrip("/")))]
        n_title = len(p["title"])
        title_ok = 13 <= n_title <= 22                     # 제목 15~20자 내외
        qh2 = sum(1 for x in p["body"] if x.startswith("H2:") and x.rstrip().endswith("?"))   # 질문형 소제목
        ok = s["total"] >= MIN_TOTAL and not missing and title_ok
        warn = [] if s["intro"] >= MIN_INTRO else ["서론 짧음"]
        if not title_ok: warn.append(f"제목 {n_title}자(13~22자)")
        if qh2 < 3: warn.append(f"질문형 H2 {qh2}개(3개 이상)")
        if s["faq"] < 5: warn.append(f"FAQ {s['faq']}개(5개 이상 권장)")
        if s["links"] < 1: warn.append("본문 내부 링크 없음")
        if not p.get("checked"): warn.append("확인 날짜(checked) 없음")
        exp_n = sum(nospace_len(x[2:]) for x in p["body"] if x.startswith("X:"))
        exp_r = exp_n / max(1, s["total"])
        if exp_r < 0.4:
            ok = False; warn.append(f"경험 {exp_r:.0%}(40% 이상)")
        fails += (not ok)
        print(f"{p['slug']} total {s['total']} intro {s['intro']} title {n_title} qh2 {qh2} imgs {len(used_images(p))} faq {s['faq']} inlinks {s['links']} exp {exp_r:.0%}"
              + ("" if ok else "  FAIL") + (f"  이미지 없음 {missing}" if missing else "") + (f"  ({', '.join(warn)})" if warn else ""))
    home_page(posts)
    for slug, name in CATS.items():
        cat_page(slug, name, cluster(slug))
    checklist_page()
    static_pages()
    search_page()
    feeds(posts)
    clean_stale(posts)
    update_csv(posts)
    print(f"완료: 글 {len(posts)}개, 기준 미달 {fails}개")


if __name__ == "__main__":
    main()
