#!/usr/bin/env python3
"""생활노트(책 읽는 노트) 정적 사이트 빌드.
reviews/<slug>/review.md + 사진을 읽어 site/ 를 만든다.
실행: python3 build.py          (공개 글만)
      python3 build.py --drafts (draft: true 인 글도 포함해 미리 보기)"""
import html, json, os, re, shutil, sys
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = dict(
    name="생활노트", sub="책 읽는 노트", domain="https://saenghwal-note.com",
    tagline="읽은 책을 한 권씩 적어 두는 독서 노트",
    desc="책 한 권을 읽고 표지와 목차, 기억에 남은 쪽을 사진으로 남기고, 책의 내용과 읽으며 든 생각을 적어 두는 독서 노트입니다.",
    email="byj2081316@gmail.com", adsense="ca-pub-8595603453269921",
    head_extra='<meta name="naver-site-verification" content="e56e47f73d80eacea5153eb70d714496d963c897" /><meta name="p:domain_verify" content="a77cabe2ac59b50ce2cbe1a590c44730"/>',
)
CATS = {"self": "자기계발", "economy": "경제·경영", "humanities": "인문·교양", "essay": "에세이", "novel": "소설", "science": "과학·기술", "family": "육아·가정", "etc": "그 밖의 책"}
SPINES = ["#7A2E2E", "#2F4A3A", "#2B3F5C", "#8A6A2F", "#5A3E5C", "#3D5A5C", "#6B4A32"]
DRAFTS = "--drafts" in sys.argv


def esc(s):
    return html.escape(str(s), quote=True)


def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"\[([^\]]+)\]\((/[^)\s]*|https?://[^)\s]+)\)", lambda m: f'<a href="{m.group(2)}"' + (' rel="noopener" target="_blank"' if m.group(2).startswith("http") else "") + f'>{m.group(1)}</a>', s)


def md(text, slug, imgs):
    """아주 작은 마크다운: ## 소제목, > 인용, - 목록, 1. 목록, [[img:파일|설명]], 문단."""
    out, buf, lst = [], [], None

    def flush():
        nonlocal buf, lst
        if buf:
            out.append("<p>" + "<br>".join(inline(x) for x in buf) + "</p>")
            buf = []
        if lst:
            out.append(f"<{lst[0]}>" + "".join(f"<li>{inline(x)}</li>" for x in lst[1]) + f"</{lst[0]}>")
            lst = None

    for line in text.strip().split("\n"):
        t = line.strip()
        m = re.match(r"\[\[img:([^|\]]+)\|?([^\]]*)\]\]$", t)
        if not t:
            flush()
        elif m:
            flush()
            f, cap = m.group(1).strip(), m.group(2).strip()
            assert os.path.exists(os.path.join(ROOT, "reviews", slug, f)), f"{slug}: 사진 없음 {f}"
            imgs.append(f)
            out.append(f'<figure class="shot"><a href="/images/{slug}/{f}"><img src="/images/{slug}/{f}" alt="{esc(cap)}" loading="lazy"></a><figcaption>{esc(cap)}</figcaption></figure>')
        elif t.startswith("## "):
            flush(); out.append(f"<h2>{inline(t[3:])}</h2>")
        elif t.startswith("### "):
            flush(); out.append(f"<h3>{inline(t[4:])}</h3>")
        elif t.startswith("> "):
            flush(); out.append(f"<blockquote>{inline(t[2:])}</blockquote>")
        elif re.match(r"(- |\d+\. )", t):
            kind = "ul" if t.startswith("- ") else "ol"
            if buf or (lst and lst[0] != kind):
                flush()
            lst = lst or (kind, [])
            lst[1].append(re.sub(r"^(- |\d+\. )", "", t))
        else:
            if lst:
                flush()
            buf.append(t)
    flush()
    return "\n".join(out)


def load():
    revs = []
    base = os.path.join(ROOT, "reviews")
    for slug in sorted(os.listdir(base)):
        fp = os.path.join(base, slug, "review.md")
        if not os.path.exists(fp):
            continue
        raw = open(fp, encoding="utf-8").read()
        _, head, body = raw.split("---", 2)
        meta = dict((k.strip(), v.strip()) for k, v in (l.split(":", 1) for l in head.strip().split("\n") if ":" in l))
        if meta.get("draft") == "true" and not DRAFTS:
            continue
        for k in ("title", "book", "author", "publisher", "category", "date", "desc", "cover"):
            assert meta.get(k), f"{slug}: {k} 없음"
        assert meta["category"] in CATS, f"{slug}: category 는 {list(CATS)} 중 하나"
        assert re.fullmatch(r"[a-z0-9-]+", slug), f"{slug}: 폴더 이름은 영문 소문자·숫자·하이픈"
        assert os.path.exists(os.path.join(base, slug, meta["cover"])), f"{slug}: 표지 사진 없음"
        imgs = [meta["cover"]]
        meta["face"] = "face.jpg" if os.path.exists(os.path.join(base, slug, "face.jpg")) else ""  # 서가용: 책만 잘라낸 표지
        meta["tags"] = [t for t in meta.get("tags", "").split() if re.fullmatch(r"#[^\s#<>\"&]+", t)]
        meta.update(slug=slug, html=md(body, slug, imgs), imgs=imgs)
        meta["chars"] = len(re.sub(r"\s|<[^>]+>", "", meta["html"]))
        revs.append(meta)
    revs.sort(key=lambda r: r["date"], reverse=True)
    return revs


def head(title, desc, path, extra="", og=None):
    url = SITE["domain"] + path
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{'article' if og else 'website'}">
<meta property="og:site_name" content="{SITE['name']}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE['domain']}{og or '/assets/og.png'}">
<link rel="icon" href="/assets/favicon.png">
<link rel="alternate" type="application/rss+xml" title="{SITE['name']}" href="/rss.xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&family=Noto+Serif+KR:wght@500;700&display=swap">
<link rel="stylesheet" href="/assets/style.css">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={SITE['adsense']}" crossorigin="anonymous"></script>
<meta name="google-adsense-account" content="{SITE['adsense']}">
{SITE['head_extra']}
{extra}</head>
<body>
<a class="skip" href="#main">본문으로 건너뛰기</a>
<header class="top"><div class="wrap top-in">
<a class="logo" href="/"><span class="logo-book" aria-hidden="true"></span><span>{SITE['name']}<small>{SITE['sub']}</small></span></a>
<nav aria-label="주 메뉴"><a href="/">서가</a>__NAV__<a href="/about/">소개</a></nav>
</div></header>
<main id="main" class="wrap">
"""


FOOT = f"""</main>
<footer class="foot"><div class="wrap foot-in">
<div><strong>{SITE['name']} · {SITE['sub']}</strong><p>읽은 책만 씁니다. 책 속 문장은 짧게 인용하고, 나머지는 제 말로 적습니다.</p></div>
<nav aria-label="사이트 안내"><a href="/about/">소개</a><a href="/contact/">문의</a><a href="/privacy/">개인정보처리방침</a><a href="/terms/">이용약관</a></nav>
</div><p class="wrap copy">© 2026 {SITE['name']}. 책 표지와 본문 사진의 저작권은 각 출판사와 저자에게 있으며, 서평을 위해 일부만 실었습니다.</p></footer>
<script>try{{var hit=JSON.stringify({{p:location.pathname,r:document.referrer}});if(!(navigator.sendBeacon&&navigator.sendBeacon('/api/hit',hit)))fetch('/api/hit',{{method:'POST',body:hit,keepalive:true}});}}catch(e){{}}</script>
</body></html>
"""


def write(path, text, nav=""):
    fp = os.path.join(ROOT, "site", path.strip("/"))
    if not path.endswith((".xml", ".txt", ".html")):
        fp = os.path.join(fp, "index.html")
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, "w", encoding="utf-8").write(text.replace("__NAV__", nav))


def card(r, i):
    return f"""<a class="book" href="/{r['slug']}/" style="--spine:{SPINES[i % len(SPINES)]}">
<span class="book-cover"><img src="/images/{r['slug']}/{r['cover']}" alt="{esc(r['book'])} 표지" loading="lazy"></span>
<span class="book-meta"><em>{CATS[r['category']]}</em><strong>{esc(r['title'])}</strong><span>{esc(r['book'])} · {esc(r['author'])}</span></span></a>"""


COMMON_TAGS = {"#책리뷰", "#독서기록", "#책읽는노트"}


def shelf_tags(r, n=4):
    """서가에서 책 아래에 보일 태그: 책 제목·지은이·공통 태그를 빼고 앞에서 n개"""
    own = {"#" + re.sub(r"\s", "", x).lower() for x in [r["book"]] + r["author"].split(",")}
    return [t for t in r["tags"] if t not in COMMON_TAGS and t.lower() not in own][:n]


def face_card(r):
    img = f'<img src="/images/{r["slug"]}/{r["face"]}" alt="{esc(r["book"])} 표지" loading="lazy">' if r["face"] else f'<img class="sq" src="/images/{r["slug"]}/{r["cover"]}" alt="{esc(r["book"])} 표지" loading="lazy">'
    tags = shelf_tags(r)
    return f"""<a class="fb" href="/{r['slug']}/"><span class="fb-stand">{img}</span>
<span class="fb-cap"><strong>{esc(r['book'])}</strong><span class="fb-by">{esc(r['author'])}</span>{f'<span class="tags">{"".join(f"<span>{esc(t)}</span>" for t in tags)}</span>' if tags else ''}</span></a>"""


def build():
    revs = load()
    used = [c for c in CATS if sum(r["category"] == c for r in revs) >= 1]
    nav = "".join(f'<a href="/{c}/">{CATS[c]}</a>' for c in used)
    for d in os.listdir(os.path.join(ROOT, "site")):  # 지난 빌드의 글·분류 폴더를 비운다
        if d not in ("admin", "assets") and os.path.isdir(os.path.join(ROOT, "site", d)):
            shutil.rmtree(os.path.join(ROOT, "site", d))
    for i, r in enumerate(revs):
        os.makedirs(os.path.join(ROOT, "site", "images", r["slug"]), exist_ok=True)
        for f in r["imgs"] + ([r["face"]] if r["face"] else []):
            shutil.copy(os.path.join(ROOT, "reviews", r["slug"], f), os.path.join(ROOT, "site", "images", r["slug"], f))
        same = [x for x in revs if x["category"] == r["category"] and x is not r][:3] or [x for x in revs if x is not r][:3]
        stars = ""
        if r.get("rating"):
            n = int(r["rating"])
            stars = f'<dt>별점</dt><dd aria-label="5점 만점에 {n}점">{"★" * n}{"☆" * (5 - n)}</dd>'
        info = "".join(f"<dt>{k}</dt><dd>{esc(r[v])}</dd>" for k, v in (("책", "book"), ("지은이", "author"), ("펴낸 곳", "publisher"), ("펴낸 해", "year"), ("쪽수", "pages"), ("읽은 때", "read")) if r.get(v))
        ld = {"@context": "https://schema.org", "@type": "Review", "headline": r["title"], "description": r["desc"], "datePublished": r["date"],
              "dateModified": r.get("updated", r["date"]), "inLanguage": "ko", "image": f'{SITE["domain"]}/images/{r["slug"]}/{r["cover"]}',
              "itemReviewed": {"@type": "Book", "name": r["book"], "author": {"@type": "Person", "name": r["author"]}, "publisher": r["publisher"]},
              "author": {"@type": "Person", "name": SITE["name"] + " 운영자", "url": SITE["domain"] + "/about/"},
              "publisher": {"@type": "Organization", "name": SITE["name"], "url": SITE["domain"]}}
        if r.get("rating"):
            ld["reviewRating"] = {"@type": "Rating", "ratingValue": int(r["rating"]), "bestRating": 5}
        write(f'/{r["slug"]}/', head(f'{r["title"]} | {SITE["name"]}', r["desc"], f'/{r["slug"]}/', f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n', f'/images/{r["slug"]}/{r["cover"]}') + f"""
<nav class="crumb" aria-label="현재 위치"><a href="/">서가</a> › <a href="/{r['category']}/">{CATS[r['category']]}</a></nav>
<article class="review">
<header class="rv-head" style="--spine:{SPINES[i % len(SPINES)]}">
<div class="rv-cover"><img src="/images/{r['slug']}/{r['cover']}" alt="{esc(r['book'])} 표지"></div>
<div class="rv-info"><p class="rv-cat">{CATS[r['category']]}</p><h1>{esc(r['title'])}</h1><p class="rv-desc">{esc(r['desc'])}</p>
<dl>{info}{stars}</dl><p class="rv-date">적은 날 <time datetime="{r['date']}">{r['date'].replace('-', '. ')}.</time></p></div>
</header>
<div class="rv-body">
{r['html']}
{f'<p class="tags rv-tags">{"".join(f"<span>{esc(t)}</span>" for t in r["tags"])}</p>' if r["tags"] else ''}
</div>
</article>
{f'<aside class="more"><h2>이어서 읽을 노트</h2><div class="shelf">{"".join(card(x, revs.index(x)) for x in same)}</div></aside>' if same else ''}
""" + FOOT, nav)
    for c in used:
        rs = [r for r in revs if r["category"] == c]
        write(f"/{c}/", head(f'{CATS[c]} 책 노트 | {SITE["name"]}', f'{CATS[c]} 분야에서 읽은 책 {len(rs)}권의 독서 노트입니다.', f"/{c}/") + f"""
<section class="hub"><p class="eyebrow">분류</p><h1>{CATS[c]}</h1><p class="lead">이 분야에서 읽고 적은 노트 {len(rs)}권입니다.</p>
<div class="shelf">{''.join(card(r, revs.index(r)) for r in rs)}</div></section>
""" + FOOT, nav)
    front, older = revs[:8], revs[8:]  # 서가에는 최근 8권(한 줄 4권), 그 앞의 책은 아래 목록으로
    blanks = "".join(f'<span class="fb fb-blank" aria-hidden="true"><span class="fb-stand">{"<em>다음 책을<br>읽는 중</em>" if k == 0 else ""}</span></span>' for k in range(-len(front) % 4))
    old = f'<div class="older"><h3>먼저 꽂아 둔 책</h3><ul>{"".join(f"""<li><a href="/{r["slug"]}/">{esc(r["book"])}</a> <span>{esc(r["author"])}</span></li>""" for r in older)}</ul></div>' if older else ""
    shelf = f'<div class="bay">{"".join(face_card(r) for r in front)}{blanks}</div>{old}' if revs else '<div class="empty"><p>첫 번째 노트를 쓰고 있습니다. 곧 서가에 꽂아 두겠습니다.</p></div>'
    home_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": f'{SITE["name"]} · {SITE["sub"]}', "url": SITE["domain"] + "/", "description": SITE["desc"], "inLanguage": "ko"}
    write("/", head(f'{SITE["name"]} | {SITE["tagline"]}', SITE["desc"], "/", f'<script type="application/ld+json">{json.dumps(home_ld, ensure_ascii=False)}</script>\n') + f"""
<section class="hero">
<p class="eyebrow">한 권의 책, 한 번의 기록</p>
<h1>읽은 책은 지나가도,<br>생각은 남도록.</h1>
<p class="lead">한 권의 책을 다 읽고 나면, 이야기는 끝나도<br>마음에 남은 문장은 쉽게 사라지지 않습니다.</p>
<p class="lead">책이 건넨 말과 그때의 생각을 조용히 적어둡니다.</p>
</section>
<section class="hsec"><h2>서가 <small>{len(revs)}권</small></h2>{shelf}</section>
<section class="how"><h2>이 노트를 쓰는 방식</h2><div class="how-g">
<div><h3><span class="no">01</span>마지막 장을 덮은 책만</h3><p>훑어본 책은 서가에 꽂지 않아요.<br>처음부터 끝까지 읽은 책만, 그날의 날짜와 함께 기록합니다.</p></div>
<div><h3><span class="no">02</span>사진을 담다</h3><p>표지와 목차, 그리고 마음이 오래 머문 페이지.<br>책을 펼쳤을 때의 분위기까지 함께 전하고 싶어 직접 찍어 실어요.</p></div>
<div><h3><span class="no">03</span>책의 목소리와 나의 마음</h3><p>저자가 전한 이야기와 읽으며 떠오른 생각을 나눠 적어요.<br>좋았던 순간만이 아니라, 고개를 갸웃하게 만든 부분까지 솔직하게 남깁니다.</p></div>
</div></section>
""" + FOOT, nav)
    from src import static
    for path, (title, desc, body) in static.pages(SITE).items():
        write(path, head(f'{title} | {SITE["name"]}', desc, path) + f'<article class="static"><h1>{title}</h1>{body}</article>' + FOOT, nav)
    write("/404.html", head(f'페이지를 찾을 수 없습니다 | {SITE["name"]}', "찾으시는 페이지가 없습니다.", "/404.html", '<meta name="robots" content="noindex">\n') + f"""
<section class="hub"><h1>페이지를 찾을 수 없습니다</h1><p class="lead">생활노트는 2026년 12월부터 책 읽는 노트로 바뀌었습니다. 예전 글은 더 이상 제공하지 않습니다.</p><p><a class="btn" href="/">서가로 가기</a></p></section>
""" + FOOT, nav)
    urls = ["/"] + [f"/{c}/" for c in used] + [f'/{r["slug"]}/' for r in revs] + ["/about/", "/contact/", "/privacy/", "/terms/"]
    lm = {f'/{r["slug"]}/': r.get("updated", r["date"]) for r in revs}
    write("/sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f'<url><loc>{SITE["domain"]}{u}</loc><lastmod>{lm.get(u, date.today().isoformat())}</lastmod></url>\n' for u in urls) + "</urlset>\n")
    write("/rss.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{SITE["name"]} · {SITE["sub"]}</title><link>{SITE["domain"]}/</link><description>{esc(SITE["desc"])}</description><language>ko</language>\n' + "".join(f'<item><title>{esc(r["title"])}</title><link>{SITE["domain"]}/{r["slug"]}/</link><guid>{SITE["domain"]}/{r["slug"]}/</guid><pubDate>{r["date"]}</pubDate><description>{esc(r["desc"])}</description></item>\n' for r in revs) + "</channel></rss>\n")
    write("/robots.txt", f"User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /api/\n\nSitemap: {SITE['domain']}/sitemap.xml\n")
    shutil.copy(os.path.join(ROOT, "src", "style.css"), os.path.join(ROOT, "site", "assets", "style.css"))
    for r in revs:
        warn = [w for ok, w in ((r["chars"] >= 1500, "본문 1,500자 미만"), (len(r["imgs"]) >= 3, "사진 3장 미만(표지·목차·본문)"), ("내 생각" in r["html"] or "생각" in r["html"], "생각 소제목 없음"), (len(r["desc"]) >= 60, "소개 글 60자 미만")) if not ok]
        print(f'{r["slug"]:30s} 글자 {r["chars"]:5d} 사진 {len(r["imgs"])} {" | ".join(warn)}')
    print(f"완료: 노트 {len(revs)}권, 분류 {len(used)}개, URL {len(urls)}개" + (" (초안 포함 미리 보기)" if DRAFTS else ""))


if __name__ == "__main__":
    build()
