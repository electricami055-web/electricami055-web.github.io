#!/usr/bin/env python3
"""SEO static-site builder for ElectricTechs (GitHub Pages).
Reads articles.json and generates crawlable article pages + hub + sitemap.
Reusable for daily posts: add entry to articles.json, re-run, commit, push.
"""
import json, os, re, html
from datetime import datetime

BASE = "https://electrictechsusa.com"
ROOT = os.path.dirname(os.path.abspath(__file__))
SITE_NAME = "ElectricTechs"
# Adsterra social bar PAUSED 2026-12-24 for AdSense review (user approved).
# To restore after approval: set SOCIAL_BAR back to the script below and
# re-add the script tag to index.html (backup: index.html.bak-20261224-socialbar-pause).
# SOCIAL_BAR = '<script src="https://pl29415251.profitablecpmratenetwork.com/bc/c9/c1/bcc9c1f2044fb1a300b55a62c069a50e.js"></script>'
SOCIAL_BAR = ""
GA_MEASUREMENT_ID = "G-THL3MKP9E0"  # GA4 property "ElectricTechs Website", created 2026-09-30
GA_SNIPPET = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>\n'
              f'<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}};'
              f"gtag('js',new Date());gtag('config','{GA_MEASUREMENT_ID}');</script>") if GA_MEASUREMENT_ID else ""

ADSENSE_PUBLISHER_ID = "ca-pub-8264382540836311"  # AdSense account created 2026-12-19, payment country Pakistan
ADSENSE_SNIPPET = (f'<meta name="google-adsense-account" content="{ADSENSE_PUBLISHER_ID}">\n'
                   f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_PUBLISHER_ID}" crossorigin="anonymous"></script>')

def slug_for(a):
    """Slug for an article: fixed map for legacy IDs, generated otherwise."""
    if a["id"] in SLUGS:
        return SLUGS[a["id"]]
    s = a["title"].lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return re.sub(r"-{2,}", "-", s)[:70]

SLUGS = {
    "E018": "how-to-install-a-dimmer-switch-a-beginner-s-step-by-step-guide",  # pinned 2026-11-22: title changed but URL kept — page holds 1,120 impressions/mo of ranking history
    "E000": "building-diy-rc-car-transmitter-receiver-from-scratch",
    "E001": "house-wiring-101-complete-beginners-guide",
    "E002": "top-electrical-mistakes-to-avoid-at-home",
    "E003": "must-have-electrical-tools-for-diyer",
    "E004": "smart-home-wiring-plan-before-you-pull",
    "E005": "diy-led-strip-lighting-under-cabinets",
    "E006": "how-to-use-a-multimeter-without-frying-it",
}

CSS = """
:root{--bg:#0b0f14;--card:#121924;--txt:#e8edf3;--mut:#9aa7b8;--acc:#fbbf24;--line:#1f2a3a}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--txt);font-family:Inter,system-ui,-apple-system,sans-serif;line-height:1.75}
.wrap{max-width:760px;margin:0 auto;padding:0 20px}
header.site{border-bottom:1px solid var(--line);padding:14px 0;margin-bottom:28px}
header.site .wrap{display:flex;align-items:center;justify-content:space-between}
.logo{font-weight:800;font-size:20px;color:var(--txt);text-decoration:none}
.logo span{color:var(--acc)}
nav a{color:var(--mut);text-decoration:none;margin-left:18px;font-size:14px}
nav a:hover{color:var(--acc)}
.diagram{width:100%;border-radius:12px;margin:10px 0 26px;border:1px solid var(--line)}
.searchbox{width:100%;padding:14px 16px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--txt);font-size:16px;margin:18px 0}
.rel{margin:34px 0}.rel a{display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px;color:var(--txt);text-decoration:none;margin-bottom:10px}.rel a:hover{border-color:var(--acc)}
.crumb{font-size:13px;color:var(--mut);margin-bottom:14px}
.crumb a{color:var(--mut);text-decoration:none}.crumb a:hover{color:var(--acc)}
.cat{display:inline-block;background:#1a2433;color:var(--acc);font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;padding:4px 12px;border-radius:20px;margin-bottom:12px}
h1{font-size:clamp(26px,5vw,38px);line-height:1.25;font-weight:800;margin-bottom:10px}
.meta{color:var(--mut);font-size:14px;margin-bottom:20px}
.hero{width:100%;border-radius:12px;margin:6px 0 26px}
.lede{font-size:18px;color:#cdd6e2;border-left:3px solid var(--acc);padding-left:16px;margin-bottom:26px}
h2{font-size:23px;margin:34px 0 12px;font-weight:700}
p{margin-bottom:16px;color:#d5dce6}
ul,ol{margin:0 0 18px 22px;color:#d5dce6}li{margin-bottom:8px}
.disclaimer{background:#171208;border:1px solid #5a4413;border-radius:10px;padding:14px 18px;font-size:14px;color:#e8cf8f;margin:30px 0}
.author{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin:34px 0;display:flex;gap:14px;align-items:center}
.author .av{width:48px;height:48px;border-radius:50%;background:var(--acc);color:#111;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:20px}
.pn{display:flex;justify-content:space-between;gap:12px;margin:30px 0;flex-wrap:wrap}
.pn a{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px;color:var(--txt);text-decoration:none;font-size:14px;flex:1;min-width:200px}
.pn a:hover{border-color:var(--acc)}.pn small{display:block;color:var(--mut);font-size:12px}
.partsbox{background:#0f1a12;border:1px solid #2c5a34;border-radius:12px;padding:20px 22px;margin:30px 0}
.partsbox h3{margin:0 0 6px;font-size:19px;color:#7de08a}
.partsbox p.sub{margin:0 0 14px;font-size:14px;color:#9aa7b8}
.partsbox ul{list-style:none;margin:0;padding:0}
.partsbox li{margin-bottom:12px;padding-bottom:12px;border-bottom:1px solid #1d3524}
.partsbox li:last-child{margin-bottom:0;padding-bottom:0;border-bottom:none}
.partsbox a.prod{color:#ffd479;font-weight:700;text-decoration:none;font-size:16px}
.partsbox a.prod:hover{text-decoration:underline}
.partsbox .why{display:block;font-size:14px;color:#c6d2de;margin-top:2px}
.partsbox a.cta{display:inline-block;margin-top:6px;font-size:14px;font-weight:700;color:#0b0f14;background:var(--acc);padding:6px 14px;border-radius:8px;text-decoration:none}
.partsbox a.cta:hover{text-decoration:underline}
.partsbox.compact{padding:16px 20px;margin:24px 0}
.partsbox.compact li{margin-bottom:8px;padding-bottom:8px}
.partsbox.compact a.cta{margin:0 0 0 10px;padding:3px 10px;font-size:13px}
.partsbox .affdisc{margin-top:14px;font-size:12px;color:#9aa7b8}
.cards{display:grid;gap:16px;margin:20px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;text-decoration:none;color:var(--txt);display:block}
.card:hover{border-color:var(--acc)}.card img{width:100%;height:180px;object-fit:cover}
.card .b{padding:16px}.card h3{font-size:18px;margin:6px 0}.card p{font-size:14px;color:var(--mut);margin:0}
footer.site{border-top:1px solid var(--line);margin-top:44px;padding:26px 0 60px;color:var(--mut);font-size:14px}
footer.site a{color:var(--mut);text-decoration:none;margin-right:16px}footer.site a:hover{color:var(--acc)}
.faq{margin:34px 0}
.faq h3{font-size:18px;margin:20px 0 6px;font-weight:700}
.faq p{margin-bottom:12px}
table{width:100%;border-collapse:collapse;margin:20px 0;font-size:15px}
th,td{border:1px solid var(--line);padding:10px 12px;text-align:left;vertical-align:top}
th{background:#1a2433;color:var(--txt)}
td{color:#d5dce6}
"""

def esc(t): return html.escape(t or "")
def _table(block):
    """Render a markdown pipe-table block as HTML; return None if not a table."""
    rows = []
    for ln in block.split("\n"):
        ln = ln.strip()
        if not ln.startswith("|"):
            return None
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
            continue  # separator row
        rows.append(cells)
    if len(rows) < 2:
        return None
    head = "".join(f"<th>{esc(c)}</th>" for c in rows[0])
    body = ""
    for r in rows[1:]:
        body += "<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>\n"
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"

def paras(text):
    parts = [p.strip() for p in re.split(r'\n\s*\n', text.strip()) if p.strip()]
    out = []
    for p in parts:
        t = _table(p)
        out.append(t if t else f"<p>{esc(p)}</p>")
    return "\n".join(out)

def parse_date(d):
    try: return datetime.strptime(d, "%b %d, %Y").strftime("%Y-%m-%d")
    except Exception: return "2026-01-01"

def page_shell(title, desc, url, body_html, schema=None, og_image=None):
    og = f'\n<meta property="og:image" content="{og_image}"/>' if og_image else ""
    sch = f'\n<script type="application/ld+json">{json.dumps(schema)}</script>' if schema else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}"/>
<link rel="canonical" href="{url}"/>
<meta property="og:type" content="article"/>
<meta property="og:title" content="{esc(title)}"/>
<meta property="og:description" content="{esc(desc)}"/>
<meta property="og:url" content="{url}"/>{og}
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{esc(title)}"/>
<meta name="twitter:description" content="{esc(desc)}"/>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet"/>
<style>{CSS}</style>{sch}
{GA_SNIPPET}
{ADSENSE_SNIPPET}
</head>
<body>
<header class="site"><div class="wrap">
<a class="logo" href="{BASE}/">&#9889; <span>Electric</span>Techs</a>
<nav><a href="{BASE}/">Home</a><a href="{BASE}/articles/">Articles</a><a href="{BASE}/tools/">Calculators</a><a href="{BASE}/about/">About</a></nav>
</div></header>
<div class="wrap">
{body_html}
</div>
<footer class="site"><div class="wrap">
<a href="{BASE}/about/">About</a><a href="{BASE}/contact/">Contact</a><a href="{BASE}/privacy-policy/">Privacy Policy</a><a href="{BASE}/terms/">Terms &amp; Disclaimer</a><a href="{BASE}/articles/">All Articles</a>
<p style="margin-top:12px">&copy; 2026 ElectricTechs. As an Amazon Associate we earn from qualifying purchases.</p>
</div></footer>
{SOCIAL_BAR}
</body>
</html>"""

SITE_AFFILIATE_TAG = "nomanahmad0e-20"  # website uses the main/default Associates tag

def parts_box(a, compact=False):
    """Affiliate 'parts you'll need' box. Reads a['parts'] = [{name, asin, why}].
    compact=True renders the short after-intro version (name + CTA only);
    the full version (with 'why' text) renders before the FAQ. Audit 2026-12-16:
    the box previously sat at ~88% of page length, after the FAQ."""
    parts = a.get("parts") or []
    parts = [p for p in parts if p.get("asin")]
    if not parts:
        return ""
    items = ""
    for p in parts:
        url = f"https://www.amazon.com/dp/{p['asin']}?tag={SITE_AFFILIATE_TAG}"
        items += f'<li><a class="prod" href="{url}" target="_blank" rel="nofollow sponsored noopener">{esc(p["name"])}</a>'
        if not compact and p.get("why"):
            items += f'<span class="why">{esc(p["why"])}</span>'
        items += f'<a class="cta" href="{url}" target="_blank" rel="nofollow sponsored noopener">Check price on Amazon &rarr;</a>'
        items += "</li>\n"
    if compact:
        return f"""<div class="partsbox compact"><h3>&#128722; Gear for this project</h3>
<ul>{items}</ul>
<p class="affdisc">As an Amazon Associate we earn from qualifying purchases.</p></div>"""
    return f"""<div class="partsbox"><h3>&#128722; Parts you'll need for this project</h3>
<p class="sub">Hand-picked gear that matches this guide — buying through these links supports the site at no extra cost to you.</p>
<ul>{items}</ul>
<p class="affdisc">As an Amazon Associate we earn from qualifying purchases.</p></div>"""

def books_box(a):
    """Affiliate 'recommended reading' box. Reads a['books'] = [{name, asin, why}]."""
    books = a.get("books") or []
    books = [b for b in books if b.get("asin")]
    if not books:
        return ""
    items = ""
    for b in books:
        url = f"https://www.amazon.com/dp/{b['asin']}?tag={SITE_AFFILIATE_TAG}"
        items += f'<li><a class="prod" href="{url}" target="_blank" rel="nofollow sponsored noopener">{esc(b["name"])}</a>'
        if b.get("why"):
            items += f'<span class="why">{esc(b["why"])}</span>'
        items += f'<a class="cta" href="{url}" target="_blank" rel="nofollow sponsored noopener">Check price on Amazon &rarr;</a>'
        items += "</li>\n"
    return f"""<div class="partsbox"><h3>&#128218; Recommended reading</h3>
<p class="sub">Books that go deeper on the topics in this guide — buying through these links supports the site at no extra cost to you.</p>
<ul>{items}</ul>
<p class="affdisc">As an Amazon Associate we earn from qualifying purchases.</p></div>"""

def faq_block(a):
    """GEO: FAQ section rendered from a['faqs'] = [{q, a}]."""
    faqs = a.get("faqs") or []
    if not faqs:
        return ""
    items = ""
    for f in faqs:
        items += f"<h3>{esc(f['q'])}</h3>\n{paras(f['a'])}\n"
    return f'<div class="faq"><h2>Frequently Asked Questions</h2>\n{items}</div>'

def article_page(a, prev_a, next_a, all_arts=None):
    slug = slug_for(a)
    url = f"{BASE}/articles/{slug}/"
    img = a["image"] if a["image"].startswith("http") else f"{BASE}/assets/{a['image']}"
    desc = (a["subtitle"] or a["introduction"])[:155]
    d_iso = parse_date(a["date"])
    body = f"""<div class="crumb"><a href="{BASE}/">Home</a> &rsaquo; <a href="{BASE}/articles/">Articles</a> &rsaquo; {esc(a['category'])}</div>
<div class="cat">{esc(a['category'])}</div>
<h1>{esc(a['title'])}</h1>
<div class="meta">Published {esc(a['date'])}{(' &middot; Last updated ' + esc(a['dateModified'])) if a.get('dateModified') else ''} &middot; {esc(a['readTime'])} read &middot; By <a href="{BASE}/author/" style="color:#fbbf24">Noman Ahmad</a></div>
<img class="hero" src="{img}" alt="{esc(a['title'])}" loading="eager"/>
<div class="lede">{esc(a['introduction'])}</div>
"""
    if a.get("diagram"):
        body += f'<img class="diagram" src="{BASE}/assets/diagrams/{a["diagram"]}" alt="{esc(a["title"])} diagram" loading="lazy"/>\n'
    body += parts_box(a, compact=True)
    for s in a["sections"]:
        if s["heading"]:
            body += f"<h2>{esc(s['heading'])}</h2>\n"
        body += paras(s["body"]) + "\n"
    body += parts_box(a)
    body += faq_block(a)
    body += books_box(a)
    body += """<div class="disclaimer">&#9888;&#65039; <strong>Safety first:</strong> Electrical work can be dangerous. Always turn off power at the breaker, verify with a tester, and follow local codes. When in doubt, call a licensed electrician.</div>"""
    body += f"""<div class="author"><img src="{BASE}/assets/noman-ahmad-author.jpg" alt="Noman Ahmad, Founder and Editor of Electric Techs" width="64" height="64" loading="lazy" style="width:64px;height:64px;border-radius:50%;object-fit:cover;flex:none"/><div><strong><a href="{BASE}/author/" style="color:#e8edf3;text-decoration:none">Noman Ahmad</a></strong> <span style="color:#9aa7b8;font-size:14px">Founder &amp; Editor, Electric Techs</span><br/><span style="color:#9aa7b8;font-size:14px">DIY electronics educator. Guides are researched and verified against manufacturer documentation and NEC code references, and reviewed for safety before publication. <a href="{BASE}/author/" style="color:#fbbf24">About the author</a></span></div></div>"""
    if a.get("sources"):
        body += '<div class="faq"><h2>Sources &amp; code references</h2><ul>' + "".join(f"<li>{esc(x)}</li>" for x in a["sources"]) + "</ul></div>"
    if all_arts:
        rel=[x for x in all_arts if x["category"]==a["category"] and x["id"]!=a["id"]][:3]
        if rel:
            body += '<div class="rel"><h2>Related guides</h2>' + "".join(f'<a href="{BASE}/articles/{slug_for(x)}/">{esc(x["title"])}</a>' for x in rel) + "</div>"
    body += '<div class="pn">' 
    body += f'<a href="{BASE}/articles/{slug_for(prev_a)}/"><small>&larr; Previous</small>{esc(prev_a["title"])}</a>' if prev_a else '<span></span>'
    body += f'<a href="{BASE}/articles/{slug_for(next_a)}/" style="text-align:right"><small>Next &rarr;</small>{esc(next_a["title"])}</a>' if next_a else ''
    body += '</div>'
    article_schema = {
        "@type": "Article",
        "headline": a["title"], "description": desc, "image": img,
        "datePublished": d_iso, "dateModified": parse_date(a.get("dateModified") or a["date"]),
        "author": {"@type": "Person", "name": "Noman Ahmad", "jobTitle": "Founder & Editor", "url": BASE+"/author/", "image": BASE+"/assets/noman-ahmad-author.jpg", "worksFor": {"@type": "Organization", "name": "ElectricTechs", "url": BASE}},
        "publisher": {"@type": "Organization", "name": "ElectricTechs", "url": BASE},
        "mainEntityOfPage": url,
    }
    graph = [article_schema, {"@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":1,"name":"Home","item":BASE+"/"},
        {"@type":"ListItem","position":2,"name":"Articles","item":BASE+"/articles/"},
        {"@type":"ListItem","position":3,"name":a["category"],"item":BASE+"/categories/"+re.sub(r"[^a-z0-9]+","-",a["category"].lower()).strip("-")+"/"},
        {"@type":"ListItem","position":4,"name":a["title"],"item":url}]}]
    faqs = a.get("faqs") or []
    if faqs:
        graph.append({
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": f["q"],
                            "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in faqs],
        })
    schema = {"@context": "https://schema.org", "@graph": graph}
    return page_shell(f"{a.get('seoTitle') or a['title']} | ElectricTechs", desc, url, body, schema, img)

def hub_page(arts):
    cards = ""
    for a in arts:
        slug = slug_for(a)
        img = a["image"] if a["image"].startswith("http") else f"{BASE}/assets/{a['image']}"
        cards += f"""<a class="card" href="{BASE}/articles/{slug}/"><img src="{img}" alt="{esc(a['title'])}" loading="lazy"/><div class="b"><div class="cat">{esc(a['category'])}</div><h3>{esc(a['title'])}</h3><p>{esc((a['subtitle'] or '')[:120])}</p></div></a>\n"""
    body = f"""<div class="crumb"><a href="{BASE}/">Home</a> &rsaquo; Articles</div>
<h1>All Articles</h1>
<p style="color:#9aa7b8">Wiring guides, DIY electronics, tool reviews and safety tips &mdash; explained simply.</p>
<input class="searchbox" id="q" type="search" placeholder="Search guides - try GFCI, dimmer, multimeter..." aria-label="Search articles"/>
<div class="cards" id="cards">{cards}</div>
<script>var q=document.getElementById('q');function filt(){{var v=q.value.toLowerCase();document.querySelectorAll('#cards .card').forEach(function(c){{c.style.display=c.textContent.toLowerCase().includes(v)?'':'none'}})}}q.addEventListener('input',filt);var p=new URLSearchParams(location.search).get('q');if(p){{q.value=p;filt()}}</script>"""
    schema = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "ElectricTechs Articles", "url": f"{BASE}/articles/"}
    return page_shell("All Articles | ElectricTechs", "Browse all ElectricTechs guides: wiring, DIY electronics, tools, safety tips and smart home tech.", f"{BASE}/articles/", body, schema)

def simple_page(title, desc, url, h1, paragraphs):
    body = f"<h1>{esc(h1)}</h1>\n" + "\n".join(
        f"<h2>{esc(p[3:])}</h2>" if p.startswith("## ") else f"<p>{esc(p)}</p>"
        for p in paragraphs)
    return page_shell(title, desc, url, body)

def main():
    arts = json.load(open(os.path.join(ROOT, "articles.json")))
    # 1. article pages
    for idx, a in enumerate(arts):
        slug = slug_for(a)
        d = os.path.join(ROOT, "articles", slug)
        os.makedirs(d, exist_ok=True)
        prev_a = arts[idx - 1] if idx > 0 else None
        next_a = arts[idx + 1] if idx < len(arts) - 1 else None
        open(os.path.join(d, "index.html"), "w").write(article_page(a, prev_a, next_a, arts))
    # 2. hub
    os.makedirs(os.path.join(ROOT, "articles"), exist_ok=True)
    open(os.path.join(ROOT, "articles", "index.html"), "w").write(hub_page(arts))
    # 2b. category hubs + author page
    cats={}
    for a in arts: cats.setdefault(a["category"],[]).append(a)
    for cat,items in cats.items():
        cslug=re.sub(r"[^a-z0-9]+","-",cat.lower()).strip("-")
        dd=os.path.join(ROOT,"categories",cslug); os.makedirs(dd,exist_ok=True)
        cards="".join(f'<a class="card" href="{BASE}/articles/{slug_for(x)}/"><div class="b"><h3>{esc(x["title"])}</h3><p>{esc((x["subtitle"] or "")[:120])}</p></div></a>' for x in items)
        body=f'<div class="crumb"><a href="{BASE}/">Home</a> &rsaquo; <a href="{BASE}/articles/">Articles</a> &rsaquo; {esc(cat)}</div><h1>{esc(cat)}</h1><p>{len(items)} guides in this category.</p><div class="cards">{cards}</div>'
        sch={"@context":"https://schema.org","@type":"CollectionPage","name":cat,"url":f"{BASE}/categories/{cslug}/"}
        open(os.path.join(dd,"index.html"),"w").write(page_shell(f"{cat} Guides | ElectricTechs",f"ElectricTechs {cat} guides, explained simply with safety first.",f"{BASE}/categories/{cslug}/",body,sch))
    dd=os.path.join(ROOT,"author"); os.makedirs(dd,exist_ok=True)
    abody=f"""<div class="crumb"><a href="{BASE}/">Home</a> &rsaquo; Author</div>
<div style="display:flex;gap:22px;align-items:center;flex-wrap:wrap;margin-bottom:18px"><img src="{BASE}/assets/noman-ahmad-author.jpg" alt="Noman Ahmad, Founder and Editor of Electric Techs" width="160" height="160" style="width:160px;height:160px;border-radius:50%;object-fit:cover;border:3px solid #fbbf24"/><div><h1 style="margin-bottom:4px">Noman Ahmad</h1><p style="color:#fbbf24;font-weight:700;margin:0">Founder &amp; Editor, Electric Techs</p></div></div>
<p>I am Noman Ahmad, founder and editor of Electric Techs and a DIY electronics educator. I publish practical house-wiring, electrical-tool, DIY-electronics and smart-home guides, plus daily short-form project videos: Facebook @electrictechsusa (about 119K followers, Dec 2026), Instagram @electrictechsusa (about 22K followers, Dec 2026), TikTok @electrictechusa and YouTube @Electrictechs.</p>
<h2>How I work</h2>
<p>Every guide is researched against manufacturer documentation, the National Electrical Code (NEC) and established trade practice, then written and edited for clarity. I use digital tools, including AI assistance, in drafting and production, and every article is reviewed before publication for accuracy and safety, with code references cited where they matter.</p>
<p>To be clear about my role: I am an educator and editor, not a licensed electrician, and I do not claim licences or credentials I do not hold. Mains-wiring work that needs a permit or exceeds your skill level belongs to a licensed electrician in your area.</p>
<h2>Corrections</h2>
<p>Found an error? Email electrictechnew@gmail.com with the article link. Reader corrections are checked and, when right, applied with a Last updated date on the article.</p>"""
    asch={"@context":"https://schema.org","@type":"ProfilePage","name":"Noman Ahmad","url":BASE+"/author/","mainEntity":{"@type":"Person","name":"Noman Ahmad","jobTitle":"Founder & Editor","description":"DIY electronics educator and founder/editor of Electric Techs. Guides are researched and verified against manufacturer documentation and NEC code references.","image":BASE+"/assets/noman-ahmad-author.jpg","url":BASE+"/author/","worksFor":{"@type":"Organization","name":"ElectricTechs","url":BASE},"sameAs":["https://www.instagram.com/electrictechsusa/","https://www.facebook.com/electrictechsusa","https://www.tiktok.com/@electrictechusa","https://www.youtube.com/@Electrictechs"]}}
    open(os.path.join(dd,"index.html"),"w").write(page_shell("Noman Ahmad, Founder & Editor | ElectricTechs","Noman Ahmad is the founder and editor of Electric Techs and a DIY electronics educator. Guides are verified against manufacturer documentation and NEC references.",BASE+"/author/",abody,asch,BASE+"/assets/noman-ahmad-author.jpg"))
    # 3. trust pages
    trust = {
        "about": ("About | ElectricTechs", "About ElectricTechs — practical DIY electrical and electronics guides, explained simply.", "About ElectricTechs",
                  ["ElectricTechs is an independent publisher of practical guides on house wiring, electrical tools, DIY electronics, safety and smart home tech. Our goal is simple: explain electrical work clearly enough that a beginner can understand it, respect its risks, and know when a job belongs to a licensed electrician instead.",
                   "## What we publish",
                   "Step-by-step how-to guides, tool and product comparisons with real specifications, safety explainers, and answers to the electrical questions homeowners and hobbyists actually ask. Every guide is structured the same way — what it is, why it matters, how to do it safely, and the mistakes to avoid — so you can find the answer fast.",
                   "## How our content is made",
                   "Guides are researched against manufacturer documentation, electrical codes and established trade practice, then written and edited for clarity. We use digital tools, including AI assistance, in drafting and production, and every article is reviewed before publication for accuracy and safety. Specifications, ratings and prices change, so always confirm details with the manufacturer before you buy or install anything.",
                   "## Safety comes first",
                   "Electricity can kill. Our guides are educational and are not a substitute for a licensed electrician, your local electrical code, or the instructions that came with your equipment. Always switch power off at the breaker, verify it is off with a tester, and if a project is beyond your skill level, hire a professional. See our Terms & Disclaimer page for the full statement.",
                   "## Follow along",
                   "We also publish daily short-form tips and project videos: Instagram @electrictechsusa, Facebook @electrictechsusa, TikTok @electrictechusa and YouTube @Electrictechs. Questions, corrections and topic suggestions are welcome via the Contact page — reader corrections make the guides better."]),
        "contact": ("Contact | ElectricTechs", "Contact the ElectricTechs team by email or social media.", "Contact Us",
                    ["Have a question about a guide, a correction, a topic suggestion, or a business inquiry? We read every message.",
                     "## Email",
                     "electrictechnew@gmail.com — the fastest way to reach us for corrections, privacy questions and business inquiries. Please include the article title or link if your message is about a specific guide.",
                     "## Social media",
                     "Instagram @electrictechsusa, Facebook @electrictechsusa, TikTok @electrictechusa, YouTube @Electrictechs.",
                     "We aim to reply within a few days. We cannot provide personalised electrical advice for your specific installation — for anything involving your home's wiring, please consult a licensed electrician in your area."]),
        "privacy-policy": ("Privacy Policy | ElectricTechs", "Privacy Policy for ElectricTechs — cookies, Google AdSense, analytics and affiliate links.", "Privacy Policy",
                    ["Last updated: December 24, 2026.",
                     "This policy explains what information electrictechsusa.com collects, how third-party services on this site use cookies, and the choices you have.",
                     "## Information we collect",
                     "We do not ask you to create an account and we do not collect personal information directly through this website. If you email us, we receive your email address and the contents of your message, and we use them only to reply. Like most websites, our hosting and analytics tools automatically record standard technical data such as pages viewed, approximate location, device and browser type, and referring pages.",
                     "## Cookies and advertising",
                     "This site displays advertising from third-party networks, including Google AdSense and Adsterra. Third-party vendors, including Google, use cookies to serve ads based on your prior visits to this website and other websites. Google's use of advertising cookies enables it and its partners to serve ads to you based on your visit to this site and/or other sites on the Internet.",
                     "You may opt out of personalised advertising by visiting Google Ads Settings at https://www.google.com/settings/ads. You can also opt out of some third-party vendors' use of cookies for personalised advertising at https://www.aboutads.info/choices/. In addition, you can disable or delete cookies at any time in your browser settings; some site features may then work differently.",
                     "## Analytics",
                     "We use Google Analytics to understand how visitors use the site — which guides are read, approximate location, and device type — so we can improve our content. Google Analytics uses cookies. You can opt out using Google's Analytics opt-out browser add-on or by disabling cookies in your browser.",
                     "## Affiliate links",
                     "Some links on this site are affiliate links, including Amazon Associates links. If you buy through them we may earn a commission at no extra cost to you. As an Amazon Associate we earn from qualifying purchases. Affiliate partners may set cookies to attribute a purchase; their own privacy policies govern that data.",
                     "## Third-party links",
                     "Our guides link to external websites such as manufacturers, retailers and reference sources. We are not responsible for the privacy practices or content of those sites.",
                     "## Children's privacy",
                     "This site is intended for a general adult audience and is not directed at children under 13. We do not knowingly collect personal information from children.",
                     "## Your choices and rights",
                     "Depending on where you live, you may have rights to access, correct or delete personal information we hold about you (for example, an email you sent us). To exercise those rights, contact us at electrictechnew@gmail.com.",
                     "## Changes to this policy",
                     "We may update this policy as the site and its advertising partners change. The date at the top shows the latest revision.",
                     "## Contact",
                     "Questions about this policy: electrictechnew@gmail.com or via the Contact page."]),
        "terms": ("Terms & Disclaimer | ElectricTechs", "Terms of use and electrical safety disclaimer for ElectricTechs guides.", "Terms & Disclaimer",
                  ["Last updated: December 24, 2026. By using electrictechsusa.com you agree to these terms.",
                   "## Educational content only",
                   "ElectricTechs publishes general educational information about electrical work, tools and DIY electronics. Our guides are not professional advice, are not a substitute for a licensed electrician, and do not replace your local electrical code, permit requirements, or manufacturer instructions. Electrical work is dangerous and can cause injury, death, fire and property damage if done incorrectly.",
                   "## Your responsibility",
                   "You are solely responsible for deciding whether a project is within your skill level, for following applicable codes and laws, and for verifying specifications, ratings and instructions with the manufacturer before buying or installing any product. Always turn power off at the breaker and verify it is off with a tester before touching wiring. When in doubt, hire a licensed electrician.",
                   "## Accuracy",
                   "We work to keep guides accurate and current, and we correct errors readers report. Even so, content is provided as-is without warranties of any kind, and specifications, prices and product availability change without notice.",
                   "## Affiliate disclosure",
                   "Some links are affiliate links, including Amazon Associates links, and we may earn a commission on qualifying purchases at no extra cost to you. Recommendations are based on specifications and suitability for the task described; a commission never changes the safety guidance in a guide.",
                   "## Advertising",
                   "This site displays third-party advertising. Advertisers are responsible for their own products, claims and privacy practices, as described in our Privacy Policy.",
                   "## Intellectual property",
                   "Unless otherwise stated, the text and original media on this site belong to ElectricTechs. You may share links to our guides; please do not republish full articles without permission. Product names and trademarks belong to their respective owners.",
                   "## Limitation of liability",
                   "To the fullest extent permitted by law, ElectricTechs is not liable for any loss or damage arising from the use of, or reliance on, information published on this site.",
                   "## Contact",
                   "Questions about these terms: electrictechnew@gmail.com."]),
    }
    for slug, (t, dsc, h1, ps) in trust.items():
        dd = os.path.join(ROOT, slug)
        os.makedirs(dd, exist_ok=True)
        open(os.path.join(dd, "index.html"), "w").write(simple_page(t, dsc, f"{BASE}/{slug}/", h1, ps))
    # 4. sitemap
    urls = [("", "2027-01-01"), ("articles/", "2027-01-01"), ("about/", "2026-09-29"), ("author/", "2027-01-01"),
            ("contact/", "2026-12-24"), ("privacy-policy/", "2026-12-24"), ("terms/", "2026-12-24"),
            ("tools/", "2026-12-29")] + [(f"categories/{re.sub(r'[^a-z0-9]+','-',c.lower()).strip('-')}/", "2027-01-01") for c in cats]
    for a in arts:
        urls.append((f"articles/{slug_for(a)}/", parse_date(a["date"])))
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for path, lm in urls:
        sm += f"  <url><loc>{BASE}/{path}</loc><lastmod>{lm}</lastmod><changefreq>weekly</changefreq></url>\n"
    sm += "</urlset>\n"
    open(os.path.join(ROOT, "sitemap.xml"), "w").write(sm)
    # 5. robots.txt — explicitly allow AI crawlers (GEO: AI engines must be able to read the site)
    ai_bots = ["GPTBot", "ChatGPT-User", "OAI-SearchBot", "ClaudeBot", "Claude-Web",
               "PerplexityBot", "Perplexity-User", "Google-Extended", "CCBot",
               "Applebot-Extended", "Meta-ExternalAgent", "cohere-ai", "Bytespider"]
    robots = "".join(f"User-agent: {b}\nAllow: /\n\n" for b in ai_bots)
    robots += "User-agent: *\nAllow: /\n\nSitemap: https://electrictechsusa.com/sitemap.xml\n"
    open(os.path.join(ROOT, "robots.txt"), "w").write(robots)
    open(os.path.join(ROOT, "ads.txt"), "w").write("google.com, pub-8264382540836311, DIRECT, f08c47fec0942fa0\n")
    # 5b. llms.txt — GEO: a plain-language map of the site for AI models
    llms = ["# ElectricTechs", "",
            "> Practical DIY electrical and electronics guides — house wiring, electrical tools, safety, smart home and beginner projects — written by hands-on electricians and explained simply, with real specs, product comparisons and step-by-step instructions.",
            "",
            "## Key pages",
            f"- [All Articles]({BASE}/articles/): every guide on the site",
            f"- [About ElectricTechs]({BASE}/about/): who runs the site",
            f"- [Contact]({BASE}/contact/): how to reach the team",
            f"- [Privacy Policy]({BASE}/privacy-policy/): cookies, advertising and affiliate disclosure",
            f"- [Terms & Disclaimer]({BASE}/terms/): electrical safety disclaimer and terms of use",
            "", "## Articles"]
    for a in arts:
        sub = (a.get("subtitle") or "").strip()
        llms.append(f"- [{a['title']}]({BASE}/articles/{slug_for(a)}/)" + (f": {sub}" if sub else ""))
    open(os.path.join(ROOT, "llms.txt"), "w").write("\n".join(llms) + "\n")
    # 6. remove popunder + social bar from index.html
    # (social bar paused 2026-12-24 for AdSense review; see SOCIAL_BAR above)
    idx = os.path.join(ROOT, "index.html")
    h = open(idx).read()
    h2 = re.sub(r'\s*<!-- Adsterra Popunder Script -->\s*<script src="https://pl29415249\.profitablecpmratenetwork\.com/[^"]+"></script>', '', h)
    h2 = re.sub(r'\s*<!-- Adsterra Social Bar Script -->\s*<script src="https://pl29415251\.profitablecpmratenetwork\.com/[^"]+"></script>', '', h2)
    if h2 != h:
        open(idx, "w").write(h2)
        print("adsterra scripts removed from index.html")
    else:
        print("adsterra patterns NOT found in index.html (already clean)")
    print(f"built {len(arts)} articles + hub + trust pages + sitemap")

if __name__ == "__main__":
    main()
