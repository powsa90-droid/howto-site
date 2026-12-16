#!/usr/bin/env python3
"""생활노트(치수·수량 계산) 정적 사이트 빌드.
content/*.py 의 PAGES 를 읽어 site/ 를 만든다. 표와 그림은 tables.py / figures.py 가 코드로 계산해 그린다.
실행: python3 build.py"""
import html, json, os, re, sys, importlib, shutil
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from content import tables, figures, tools  # noqa: E402

SITE = dict(
    name="생활노트",
    domain="https://saenghwal-note.com",
    tagline="집과 생활의 치수·수량을 계산해 드립니다",
    desc="평수와 ㎡, TV 인치별 실제 크기, 도배지·페인트·타일 필요량, 종이·사진 규격, 돈·근·큰술 같은 생활 단위까지. 계산기와 직접 계산한 표로 정리한 생활 치수 참고서입니다.",
    email="byj2081316@gmail.com",
    adsense="ca-pub-8595603453269921",
    head_extra='<meta name="naver-site-verification" content="e56e47f73d80eacea5153eb70d714496d963c897" /><meta name="p:domain_verify" content="a77cabe2ac59b50ce2cbe1a590c44730"/>',
    launched="2026-12-16",
)
CATS = [
    dict(slug="home", name="집·인테리어", h1="집·인테리어 치수와 자재 수량",
         intro="집 넓이를 재고 평수로 바꾸는 일부터 도배지·페인트·타일을 몇 개 사야 하는지, 커튼과 침대가 방에 맞는지까지. 줄자로 잰 숫자를 넣으면 바로 답이 나오는 계산기와, 같은 계산을 미리 해 둔 표를 모았습니다."),
    dict(slug="screen", name="화면·종이·사진", h1="화면·종이·사진 크기",
         intro="TV와 모니터는 대각선 인치로만 팔고, 종이와 사진은 이름으로만 부릅니다. 실제 가로세로가 몇 cm인지, 거실 거리에는 몇 인치가 맞는지, 사진은 몇 화소가 있어야 선명하게 뽑히는지를 계산으로 풀었습니다."),
    dict(slug="units", name="단위·계량", h1="생활 단위와 계량",
         intro="금 한 돈, 고기 한 근, 간장 한 큰술, 키 5피트 10인치. 일상에서 계속 마주치지만 막상 몇 g, 몇 ml, 몇 cm인지 헷갈리는 단위를 법정 단위로 바꿔 드립니다."),
]
CAT = {c["slug"]: c for c in CATS}


def load_pages():
    pages = []
    for mod in ("pages_home", "pages_screen", "pages_units"):
        m = importlib.import_module("content." + mod)
        pages += m.PAGES
    return pages


def esc(s):
    return html.escape(s, quote=True)


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def head(title, desc, path, extra=""):
    url = SITE["domain"] + path
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE['name']}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE['domain']}/assets/og.png">
<link rel="icon" href="/assets/favicon.png">
<link rel="alternate" type="application/rss+xml" title="{SITE['name']}" href="/rss.xml">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="/assets/style.css">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={SITE['adsense']}" crossorigin="anonymous"></script>
<meta name="google-adsense-account" content="{SITE['adsense']}">
{SITE['head_extra']}
{extra}</head>
<body>
<a class="skip" href="#main">본문으로 건너뛰기</a>
<header class="top">
<div class="wrap top-in">
<a class="logo" href="/"><span class="logo-mark" aria-hidden="true"></span>{SITE['name']}</a>
<nav aria-label="주 메뉴">{''.join(f'<a href="/{c["slug"]}/">{c["name"]}</a>' for c in CATS)}<a href="/tools/">계산기 모음</a></nav>
</div>
<div class="ruler" aria-hidden="true"></div>
</header>
<main id="main" class="wrap">
"""


FOOT = f"""</main>
<footer class="foot">
<div class="wrap foot-in">
<div><strong>{SITE['name']}</strong><p>줄자로 잰 숫자를 넣으면 답이 나오는 생활 치수 참고서. 모든 계산식과 기준을 페이지마다 공개합니다.</p></div>
<nav aria-label="분류">{''.join(f'<a href="/{c["slug"]}/">{c["name"]}</a>' for c in CATS)}<a href="/tools/">계산기 모음</a></nav>
<nav aria-label="사이트 안내"><a href="/about/">소개와 작성 원칙</a><a href="/contact/">문의·오류 제보</a><a href="/privacy/">개인정보처리방침</a><a href="/terms/">이용약관</a></nav>
</div>
<p class="wrap copy">© 2026 {SITE['name']}. 계산 결과는 참고용이며, 자재를 주문하기 전에는 제품 포장의 규격을 다시 확인해 주세요.</p>
</footer>
<script src="/assets/tools.js" defer></script>
<script>try{{var hit=JSON.stringify({{p:location.pathname,r:document.referrer}});if(!(navigator.sendBeacon&&navigator.sendBeacon('/api/hit',hit)))fetch('/api/hit',{{method:'POST',body:hit,keepalive:true}});}}catch(e){{}}</script>
</body>
</html>
"""


def write(path, text):
    fp = os.path.join(ROOT, "site", path.strip("/"), "index.html") if not path.endswith((".xml", ".txt", ".html")) else os.path.join(ROOT, "site", path.strip("/"))
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, "w", encoding="utf-8") as f:
        f.write(text)


def expand(body):
    def rep(m):
        kind, name = m.group(1), m.group(2)
        if kind == "T":
            return tables.TABLES[name]()
        if kind == "F":
            return figures.FIGS[name]()
        raise KeyError(kind)
    return re.sub(r"\[\[(T|F):([a-z0-9_]+)\]\]", rep, body)


def card(p):
    badge = '<span class="badge">계산기</span>' if p.get("tool") else '<span class="badge badge-t">표·그림</span>'
    return f'<a class="card" href="/{p["slug"]}/">{badge}<strong>{esc(p["title"])}</strong><span>{esc(p["card"])}</span></a>'


def build():
    pages = load_pages()
    slugs = [p["slug"] for p in pages]
    assert len(slugs) == len(set(slugs)), "slug 중복"
    by = {p["slug"]: p for p in pages}
    report = []

    for p in pages:
        cat = CAT[p["cat"]]
        body = expand(p["body"])
        # 내부 링크 검사
        for href in re.findall(r'href="/([a-z0-9-]+)/"', body + "".join(a for _, a in p["faq"])):
            assert href in by or href in CAT or href in ("tools", "about", "contact"), f"{p['slug']}: 깨진 링크 /{href}/"
        tool_html = tools.render(p["tool"]) if p.get("tool") else ""
        faq_html = "".join(f"<details><summary>{esc(q)}</summary><div>{a}</div></details>" for q, a in p["faq"])
        src_html = "".join(f'<li><a href="{esc(u)}" rel="noopener" target="_blank">{esc(n)}</a></li>' if u else f"<li>{esc(n)}</li>" for n, u in p["sources"])
        same = [q for q in pages if q["cat"] == p["cat"] and q["slug"] != p["slug"]]
        i = [q["slug"] for q in pages if q["cat"] == p["cat"]].index(p["slug"])
        rel = (same[i:] + same[:i])[:3]
        for s in p.get("related", []):
            if by[s] not in rel:
                rel = [by[s]] + rel[:2]
        ld = [
            {"@context": "https://schema.org", "@type": "Article", "headline": p["title"], "description": p["desc"],
             "datePublished": p.get("date", SITE["launched"]), "dateModified": p.get("updated", p.get("date", SITE["launched"])),
             "inLanguage": "ko", "mainEntityOfPage": f'{SITE["domain"]}/{p["slug"]}/',
             "author": {"@type": "Organization", "name": SITE["name"], "url": SITE["domain"] + "/about/"},
             "publisher": {"@type": "Organization", "name": SITE["name"], "url": SITE["domain"]}},
            {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in p["faq"]]},
            {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE["domain"] + "/"},
                {"@type": "ListItem", "position": 2, "name": cat["name"], "item": f'{SITE["domain"]}/{cat["slug"]}/'},
                {"@type": "ListItem", "position": 3, "name": p["title"]}]},
        ]
        extra = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in ld)
        d = p.get("updated", p.get("date", SITE["launched"]))
        page = head(f'{p["title"]} | {SITE["name"]}', p["desc"], f'/{p["slug"]}/', extra) + f"""
<nav class="crumb" aria-label="현재 위치"><a href="/">홈</a> › <a href="/{cat['slug']}/">{cat['name']}</a></nav>
<article class="doc">
<h1>{esc(p['title'])}</h1>
<p class="lead">{p['lead']}</p>
{tool_html}
{body}
<section class="faq"><h2>자주 묻는 질문</h2>{faq_html}</section>
<section class="basis"><h2>계산 기준과 출처</h2><p>{p['basis']}</p><ul>{src_html}</ul>
<p class="stamp">마지막 확인 <time datetime="{d}">{d.replace('-', '. ')}.</time> · 틀린 숫자를 발견하셨다면 <a href="/contact/">오류 제보</a>로 알려 주세요.</p></section>
</article>
<aside class="rel"><h2>함께 보면 좋은 계산</h2><div class="cards">{''.join(card(q) for q in rel)}</div></aside>
""" + FOOT
        write(f'/{p["slug"]}/', page)
        n = len(re.sub(r"\s", "", plain(p["lead"] + body + "".join(a for _, a in p["faq"]))))
        flag = "" if n >= 1500 and len(p["faq"]) >= 4 and 13 <= len(p["title"]) <= 34 else "  <-- 확인"
        report.append(f'{p["slug"]:28s} 글자 {n:5d} faq {len(p["faq"])} 제목 {len(p["title"])}자 desc {len(p["desc"])}{flag}')

    # 분류 페이지
    for c in CATS:
        ps = [p for p in pages if p["cat"] == c["slug"]]
        write(f'/{c["slug"]}/', head(f'{c["h1"]} | {SITE["name"]}', plain(c["intro"])[:150], f'/{c["slug"]}/') + f"""
<nav class="crumb" aria-label="현재 위치"><a href="/">홈</a> › {c['name']}</nav>
<section class="hub"><h1>{c['h1']}</h1><p class="lead">{c['intro']}</p>
<div class="cards">{''.join(card(p) for p in ps)}</div></section>
""" + FOOT)

    # 계산기 모음
    tp = [p for p in pages if p.get("tool")]
    rows = "".join(f'<tr><td><a href="/{p["slug"]}/">{esc(tools.TOOLS[p["tool"]]["title"])}</a></td><td>{esc(tools.TOOLS[p["tool"]]["inputs"])}</td><td>{esc(tools.TOOLS[p["tool"]]["outputs"])}</td></tr>' for p in tp)
    write("/tools/", head(f'계산기 모음 | {SITE["name"]}', f'생활노트의 계산기 {len(tp)}개를 한 표로 모았습니다. 평수, 도배지·페인트·타일 수량, TV 크기와 시청 거리, 사진 인화 크기, 전통 단위와 요리 계량까지 무엇을 넣으면 무엇이 나오는지 정리했습니다.', "/tools/") + f"""
<nav class="crumb" aria-label="현재 위치"><a href="/">홈</a> › 계산기 모음</nav>
<section class="hub"><h1>계산기 모음</h1>
<p class="lead">생활노트의 계산기 {len(tp)}개입니다. 모든 계산은 여러분의 브라우저 안에서만 이루어지고, 입력한 숫자는 서버로 보내거나 저장하지 않습니다. 계산식은 각 페이지의 ‘계산 기준과 출처’에 적어 두었습니다.</p>
<div class="tbl"><table><thead><tr><th>계산기</th><th>넣는 값</th><th>나오는 값</th></tr></thead><tbody>{rows}</tbody></table></div></section>
""" + FOOT)

    # 홈
    home_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE["name"], "url": SITE["domain"] + "/", "description": SITE["desc"], "inLanguage": "ko"}
    sections = "".join(f'<section class="hsec"><div class="hsec-h"><h2><a href="/{c["slug"]}/">{c["name"]}</a></h2><p>{c["intro"].split(". ")[0]}.</p></div><div class="cards">{"".join(card(p) for p in pages if p["cat"] == c["slug"])}</div></section>' for c in CATS)
    write("/", head(f'{SITE["name"]} | {SITE["tagline"]}', SITE["desc"], "/", f'<script type="application/ld+json">{json.dumps(home_ld, ensure_ascii=False)}</script>\n') + f"""
<section class="hero">
<p class="eyebrow">생활 치수 참고서</p>
<h1>줄자로 잰 숫자를 넣으면<br>답이 나옵니다</h1>
<p class="lead">65인치 TV는 가로가 몇 cm일까요? 3×4m 방에 도배지는 몇 롤이 필요할까요? 생활노트는 집과 생활에서 마주치는 치수와 수량 문제를 계산기 {len(tp)}개와 직접 계산한 표, 축척을 맞춘 그림으로 풀어 둔 곳입니다.</p>
{figures.FIGS['hero']()}
</section>
{sections}
<section class="how"><h2>이 사이트의 숫자는 이렇게 만듭니다</h2>
<div class="how-g">
<div><h3>식을 먼저 공개합니다</h3><p>모든 페이지 아래에 어떤 식으로 계산했는지 적습니다. 결과만 믿으라고 하지 않고, 직접 검산할 수 있게 합니다.</p></div>
<div><h3>표는 코드로 계산합니다</h3><p>환산표와 수량표는 손으로 옮겨 적지 않고 계산식에서 바로 뽑습니다. 계산기와 표가 같은 식을 쓰므로 서로 어긋나지 않습니다.</p></div>
<div><h3>규격은 발행 기관을 확인합니다</h3><p>지폐·동전 크기는 한국은행, 계량 단위는 국가기술표준원처럼 규격을 정한 곳의 자료를 확인하고 링크를 남깁니다.</p></div>
</div><p><a class="more" href="/about/">소개와 작성 원칙 전체 보기 →</a></p></section>
""" + FOOT)

    # 고정 페이지
    from content import static
    for path, (title, desc, body) in static.pages(SITE, len(pages), len(tp)).items():
        write(path, head(f'{title} | {SITE["name"]}', desc, path) + f'<article class="doc static"><h1>{title}</h1>{body}</article>' + FOOT)
    with open(os.path.join(ROOT, "site", "404.html"), "w", encoding="utf-8") as f:
        f.write(head(f'페이지를 찾을 수 없습니다 | {SITE["name"]}', "찾으시는 페이지가 없습니다.", "/404.html", '<meta name="robots" content="noindex">\n') + f"""
<section class="hub"><h1>페이지를 찾을 수 없습니다</h1>
<p class="lead">생활노트는 2026년 12월에 ‘생활 치수와 수량 계산’ 사이트로 새로 꾸렸습니다. 예전 전월세·이사 글은 더 이상 제공하지 않습니다. 아래에서 필요한 계산을 찾아보세요.</p>
<div class="cards">{''.join(card(p) for p in pages[:6])}</div><p><a class="more" href="/">전체 목록 보기 →</a></p></section>
""" + FOOT)

    # sitemap, rss, robots
    urls = ["/"] + [f'/{c["slug"]}/' for c in CATS] + ["/tools/"] + [f'/{p["slug"]}/' for p in pages] + ["/about/", "/contact/", "/privacy/", "/terms/"]
    today = date.today().isoformat()
    write("/sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f'<url><loc>{SITE["domain"]}{u}</loc><lastmod>{by[u.strip("/")].get("updated", by[u.strip("/")].get("date", SITE["launched"])) if u.strip("/") in by else today}</lastmod></url>\n' for u in urls) + "</urlset>\n")
    write("/rss.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{SITE["name"]}</title><link>{SITE["domain"]}/</link><description>{esc(SITE["desc"])}</description><language>ko</language>\n' + "".join(
        f'<item><title>{esc(p["title"])}</title><link>{SITE["domain"]}/{p["slug"]}/</link><guid>{SITE["domain"]}/{p["slug"]}/</guid><description>{esc(p["desc"])}</description></item>\n' for p in pages) + "</channel></rss>\n")
    write("/robots.txt", f"User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /api/\n\nSitemap: {SITE['domain']}/sitemap.xml\n")
    for f in ("style.css", "tools.js"):
        shutil.copy(os.path.join(ROOT, "content", "assets", f), os.path.join(ROOT, "site", "assets", f))
    print("\n".join(report))
    print(f"완료: 본문 {len(pages)}쪽, 계산기 {len(tp)}개, 전체 URL {len(urls)}개")


if __name__ == "__main__":
    build()
