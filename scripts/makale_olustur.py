#!/usr/bin/env python3
"""icerik/makaleler/*.md dosyalarından makaleler/ altındaki statik sayfaları üretir.

Kullanım:  pip install markdown  &&  python3 scripts/makale_olustur.py

Her .md dosyasının başında şu alanlar olur (--- ile çevrili):
  baslik, tarih (YYYY-MM-DD), ozet, etiketler [a, b], linkedin, gorsel (aynı klasördeki görsel dosyası)
Metinde "[doğrula" işareti kalırsa betik durur; doğrulanmamış içerik yayına girmez.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

import markdown

KOK = Path(__file__).resolve().parent.parent
KAYNAK = KOK / "icerik" / "makaleler"
CIKTI = KOK / "makaleler"
SITE = "https://cemilcomert.com"
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def oku(yol):
    metin = yol.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", metin, re.S)
    if not m:
        sys.exit(f"{yol.name}: baştaki --- alanları eksik")
    meta = {}
    for satir in m.group(1).splitlines():
        if ":" not in satir:
            continue
        k, v = satir.split(":", 1)
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            v = [x.strip().strip('"') for x in v[1:-1].split(",") if x.strip()]
        else:
            v = v.strip('"')
        meta[k.strip()] = v
    govde = m.group(2)
    if "[doğrula" in govde:
        sys.exit(f"{yol.name}: içinde [doğrula] işareti var, önce doğrulayın")
    govde = re.sub(r"^# .*\n", "", govde.lstrip(), count=1)
    meta["slug"] = yol.stem
    meta["html"] = markdown.markdown(govde, extensions=["tables"])
    meta["kaynak"] = yol
    return meta


def tarih_tr(t):
    y, a, g = t.split("-")
    return f"{int(g)} {AYLAR[int(a) - 1]} {y}"


CSS = """
:root{--bg:#EDF1F6;--paper:#F8FAFC;--ink:#0E1A2B;--muted:#52617A;--line:#C6D0DE;--accent:#0B5FA5;--accent-soft:#DCEAF7;--grid:rgba(14,26,43,.05);
--display:"Newsreader",Georgia,serif;--body:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0A1220;--paper:#0F1A2D;--ink:#E7EEF8;--muted:#97A7BF;--line:#25364F;--accent:#6BB6F2;--accent-soft:#16314E;--grid:rgba(231,238,248,.045);color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background-color:var(--bg);background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);background-size:32px 32px;color:var(--ink);font:400 17px/1.7 var(--body)}
a{color:var(--accent)}
.wrap{max-width:760px;margin:0 auto;padding:0 20px}
.top{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.top .wrap{max-width:1080px;display:flex;align-items:center;gap:20px;height:64px}
.brand{font-family:var(--mono);font-weight:500;font-size:.85rem;letter-spacing:.08em;text-decoration:none;color:var(--ink)}
.nav{display:flex;gap:24px;margin-left:auto;font-weight:500}
.nav a{color:var(--muted);text-decoration:none}.nav a:hover,.nav a[aria-current]{color:var(--ink)}
.kicker{font-family:var(--mono);font-size:.78rem;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);margin:48px 0 12px}
h1{font:400 clamp(2rem,5.5vw,3.1rem)/1.12 var(--display);letter-spacing:-.01em;margin:0 0 16px}
h2{font:500 1.6rem/1.25 var(--display);margin:40px 0 10px}
.lead{color:var(--muted);font-size:1.05rem;margin:0 0 24px}
.meta{font-family:var(--mono);font-size:.8rem;color:var(--muted);border-top:1px solid var(--ink);border-bottom:1px solid var(--line);padding:10px 0;display:flex;gap:18px;flex-wrap:wrap}
article img{max-width:100%;height:auto;border:1px solid var(--line);margin:20px 0;display:block}
article img.kapak{width:100%;margin:28px 0 8px}
article blockquote{margin:20px 0;padding:14px 20px;border-left:3px solid var(--accent);background:var(--accent-soft);font-family:var(--mono);font-size:.92rem}
article blockquote p{margin:0}
article table{width:100%;border-collapse:collapse;margin:16px 0;font-size:.95rem;background:var(--paper)}
article th,article td{border:1px solid var(--line);padding:9px 12px;text-align:left}
article th{font-weight:600}
.liste{list-style:none;padding:0;margin:24px 0 64px}
.liste li{border-bottom:1px solid var(--line);padding:22px 0}
.liste a.t{font:400 1.55rem/1.25 var(--display);text-decoration:none;color:var(--ink)}
.liste a.t:hover{color:var(--accent)}
.liste p{margin:6px 0 0;color:var(--muted)}
.liste .d{font-family:var(--mono);font-size:.78rem;color:var(--muted)}
.son{margin:48px 0 72px;padding-top:16px;border-top:1px solid var(--line);font-size:.95rem;color:var(--muted)}
@media (max-width:560px){.nav{gap:14px;font-size:.92rem}article table{font-size:.86rem}article th,article td{padding:7px 8px}}
"""


def sayfa(baslik, aciklama, url, govde, og_gorsel=None, og_tur="website"):
    og = og_gorsel or f"{SITE}/assets/og-image.png"
    e = html.escape
    return f"""<!DOCTYPE html>
<html lang="tr"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(baslik)}</title>
<meta name="description" content="{e(aciklama)}">
<link rel="canonical" href="{url}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<meta property="og:type" content="{og_tur}">
<meta property="og:site_name" content="Cemil Cömert">
<meta property="og:title" content="{e(baslik)}">
<meta property="og:description" content="{e(aciklama)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="tr_TR">
<meta property="og:image" content="{og}">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&amp;family=IBM+Plex+Sans:wght@400;500;600&amp;family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&amp;display=swap" rel="stylesheet">
<style>{CSS}</style>
</head><body>
<div class="top"><div class="wrap">
  <a class="brand" href="/">CC</a>
  <nav class="nav"><a href="/">Ana sayfa</a><a href="/makaleler/" aria-current="page">Makaleler</a><a href="/#contact">İletişim</a></nav>
</div></div>
<main class="wrap">
{govde}
</main>
</body></html>
"""


def main():
    makaleler = sorted((oku(p) for p in KAYNAK.glob("*.md")), key=lambda m: m["tarih"], reverse=True)
    if CIKTI.exists():
        shutil.rmtree(CIKTI)
    CIKTI.mkdir()
    e = html.escape
    for m in makaleler:
        klasor = CIKTI / m["slug"]
        klasor.mkdir()
        url = f"{SITE}/makaleler/{m['slug']}/"
        kapak, og = "", None
        if m.get("gorsel"):
            g = KAYNAK / m["gorsel"]
            shutil.copy(g, klasor / g.name)
            kapak = f'<img class="kapak" src="{g.name}" alt="{e(m["baslik"])}">'
            og = url + g.name
        # metin içi görseller: aynı klasördeki dosyalar sayfanın yanına kopyalanır
        for ad in re.findall(r'<img[^>]*\ssrc="([^"/:]+)"', m["html"]):
            shutil.copy(KAYNAK / ad, klasor / ad)
        etiket = " · ".join(m.get("etiketler", []))
        li = f'<span><a href="{e(m["linkedin"])}" rel="noopener">LinkedIn\'de tartış</a></span>' if m.get("linkedin") else ""
        ld = '<script type="application/ld+json">' + json.dumps({
            "@context": "https://schema.org", "@type": "Article", "headline": m["baslik"],
            "datePublished": m["tarih"], "inLanguage": "tr",
            "author": {"@type": "Person", "name": "Cemil Cömert", "url": f"{SITE}/"}},
            ensure_ascii=False) + "</script>"
        govde = f"""<div class="kicker">Makale</div>
<h1>{e(m['baslik'])}</h1>
<p class="lead">{e(m.get('ozet', ''))}</p>
<div class="meta"><span>{tarih_tr(m['tarih'])}</span><span>{e(etiket)}</span>{li}</div>
<article>{kapak}
{m['html']}
</article>
<div class="son">Cemil Cömert · <a href="/makaleler/">Tüm makaleler</a> · <a href="/">cemilcomert.com</a></div>
{ld}"""
        (klasor / "index.html").write_text(
            sayfa(f"{m['baslik']} | Cemil Cömert", m.get("ozet", ""), url, govde, og, "article"), encoding="utf-8")

    satirlar = "\n".join(
        f'<li><div class="d">{tarih_tr(m["tarih"])}</div><a class="t" href="/makaleler/{m["slug"]}/">{e(m["baslik"])}</a><p>{e(m.get("ozet", ""))}</p></li>'
        for m in makaleler)
    govde = f"""<div class="kicker">Makaleler</div>
<h1>Finans, veri ve dönüşüm üzerine notlar</h1>
<p class="lead">Sahada denediğim yöntemler, rakamların arkasındaki kararlar ve bu kararların insan tarafı.</p>
<ul class="liste">
{satirlar}
</ul>"""
    (CIKTI / "index.html").write_text(
        sayfa("Makaleler | Cemil Cömert", "Cemil Cömert'in finans, FP&A, işletme sermayesi ve dijital dönüşüm üzerine makaleleri.",
              f"{SITE}/makaleler/", govde), encoding="utf-8")

    # sitemap: makale satırlarını yeniden yaz
    sm = KOK / "sitemap.xml"
    s = sm.read_text(encoding="utf-8")
    s = re.sub(r"\s*<url><loc>https://cemilcomert\.com/makaleler/[^<]*</loc>(?:<lastmod>[^<]*</lastmod>)?</url>", "", s)
    ekler = f"\n  <url><loc>{SITE}/makaleler/</loc></url>" + "".join(
        f"\n  <url><loc>{SITE}/makaleler/{m['slug']}/</loc><lastmod>{m['tarih']}</lastmod></url>" for m in makaleler)
    s = s.replace("\n</urlset>", ekler + "\n</urlset>")
    sm.write_text(s, encoding="utf-8")
    print(f"{len(makaleler)} makale üretildi.")


if __name__ == "__main__":
    main()
