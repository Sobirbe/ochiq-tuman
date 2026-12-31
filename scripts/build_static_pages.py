#!/usr/bin/env python3
"""Generate static, shareable district pages from published data.

Runs in CI from build_area.py (the existing workflow build step), writing
_site/district/<slug>.html plus .uzc/.kaa/.ru/.en variants. No workflow
change needed: _site is created here if absent and the staging step only
adds files. Locally: python3 scripts/build_static_pages.py --out /tmp/district
Pages are generated, never hand-edited.
"""
import argparse, csv, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://sobirbe.github.io/ochiq-tuman"
LANGS = ["uz", "uzc", "kaa", "ru", "en"]
NAME_KEY = {"uz": "name_uz_lat", "uzc": "name_uz_cyrl", "kaa": "name_kaa_lat",
            "ru": "name_ru", "en": "name_en"}
HTML_LANG = {"uz": "uz", "uzc": "uz-Cyrl", "kaa": "kaa", "ru": "ru", "en": "en"}
L = {
 "uz": dict(pop="Aholi", area="Hudud", dens="Ziçlik", comp="Kompozit indeks",
   rank="örin", key="Asosiy körsatkiçlar", ind="Körsatkiç", val="Qiymat",
   year="Yil", src="Manba", full="Töliq interaktiv profil", cite="Iqtibos",
   wage="Örtaça oylik iş haqi (söm)", unemp="Işsizlik darajasi (%)",
   births="Tuğiliş koeffitsiyenti (‰)", doctors="Şifokorlar (10 ming aholiga)",
   water="Suv taʼminoti uluşi (%)", retail="Çakana savdo, aholi jon boşiga (söm)",
   km2="km²", perkm2="kishi/km²", combined="Namangan şahri va tumani birgalikda",
   report="Tuman hisoboti (PDF)", open="Profilni oçiş",
   note="Har bir raqam yili va manbasi bilan körsatilgan. Batafsil maʼlumot interaktiv profilda.",
   srcline="Manba: SIAT (yillar jadvalda) · PM2.5 ACAG/Oçiq Mahalla, 2024 · kompozit 2025 · çegaralar © OpenStreetMap contributors (ODbL)",
   srclink="Manbalar va litsenziyalar"),
 "uzc": dict(pop="Аҳоли", area="Ҳудуд", dens="Зичлик", comp="Композит индекс",
   rank="ўрин", key="Асосий кўрсаткичлар", ind="Кўрсаткич", val="Қиймат",
   year="Йил", src="Манба", full="Тўлиқ интерактив профил", cite="Иқтибос",
   wage="Ўртача ойлик иш ҳақи (сўм)", unemp="Ишсизлик даражаси (%)",
   births="Туғилиш коэффициенти (‰)", doctors="Шифокорлар (10 минг аҳолига)",
   water="Сув таъминоти улуши (%)", retail="Чакана савдо, аҳоли жон бошига (сўм)",
   km2="км²", perkm2="киши/км²", combined="Наманган шаҳри ва тумани биргаликда",
   report="Туман ҳисоботи (PDF)", open="Профилни очиш",
   note="Ҳар бир рақам йили ва манбаси билан кўрсатилган. Батафсил маълумот интерактив профилда.",
   srcline="Манба: SIAT (йиллар жадвалда) · PM2.5 ACAG/Очиқ Маҳалла, 2024 · композит 2025 · чегаралар © OpenStreetMap contributors (ODbL)",
   srclink="Манбалар ва лицензиялар"),
 "kaa": dict(pop="Xalıq", area="Aymaq", dens="Tıǵızlıq", comp="Kompozit indeks",
   rank="orın", key="Tiykarǵı kórsetkishler", ind="Kórsetkish", val="Mánis",
   year="Jıl", src="Derek", full="Tolıq interaktiv profil", cite="Siltama",
   wage="Orta aylıq miynet haqı (som)", unemp="Jumıssızlıq dárejesi (%)",
   births="Tuwılıw koeffitsienti (‰)", doctors="Shıpakerler (10 mıń xalıqqa)",
   water="Suw támiyinleniwi úlesi (%)", retail="Bólshek sawda, jan basına (som)",
   km2="km²", perkm2="adam/km²", combined="Namangan qalası hám rayonı birgelikte",
   report="Rayon esabatı (PDF)", open="Rayon profilin ashıw",
   note="Hár bir san jılı hám deregi menen kórsetilgen. Tolıq maǵlıwmat interaktiv profilde.",
   srcline="Derek: SIAT (jıllar kestede) · PM2.5 ACAG/Ochiq Mahalla, 2024 · kompozit 2025 · shegaralar © OpenStreetMap contributors (ODbL)",
   srclink="Derekler hám licenziyalar"),
 "ru": dict(pop="Население", area="Территория", dens="Плотность", comp="Композитный индекс",
   rank="место", key="Ключевые показатели", ind="Показатель", val="Значение",
   year="Год", src="Источник", full="Полный интерактивный профиль", cite="Цитирование",
   wage="Средняя месячная зарплата (сум)", unemp="Уровень безработицы (%)",
   births="Коэффициент рождаемости (‰)", doctors="Врачи (на 10 тыс. населения)",
   water="Доля водоснабжения (%)", retail="Розничная торговля на душу населения (сум)",
   km2="км²", perkm2="чел./км²", combined="Город и район Наманган вместе",
   report="Отчёт по району (PDF)", open="Открыть профиль района",
   note="Каждая цифра показана с годом и источником. Подробнее — в интерактивном профиле.",
   srcline="Источник: SIAT (годы в таблице) · PM2.5 ACAG/Ochiq Mahalla, 2024 · композит 2025 · границы © OpenStreetMap contributors (ODbL)",
   srclink="Источники и лицензии"),
 "en": dict(pop="Population", area="Area", dens="Density", comp="Composite index",
   rank="rank", key="Key indicators", ind="Indicator", val="Value",
   year="Year", src="Source", full="Full interactive profile", cite="Citation",
   wage="Average monthly wage (UZS)", unemp="Unemployment rate (%)",
   births="Birth rate (‰)", doctors="Doctors (per 10,000 population)",
   water="Water supply share (%)", retail="Retail trade per capita (UZS)",
   km2="km²", perkm2="people/km²", combined="Namangan city and district combined",
   report="District report (PDF)", open="Open district profile",
   note="Every figure shows its year and source. See the interactive profile for detail.",
   srcline="Source: SIAT (years in table) · PM2.5 ACAG/Ochiq Mahalla, 2024 · composite 2025 · boundaries © OpenStreetMap contributors (ODbL)",
   srclink="Sources and licences"),
}
KEYS = [("wage", "wage"), ("unemployment", "unemp"), ("births_rate", "births"),
        ("doctors_rate", "doctors"), ("water_share", "water"), ("retail_pc", "retail")]

def band(row):
    """Composite rank as its sensitivity range, never a single position."""
    lo, hi = row.get("rank_min_sensitivity"), row.get("rank_max_sensitivity")
    return f"{lo}–{hi}" if lo and hi else "—"


def slugify(s):
    # Slugs/URLs never change with orthography (ZRU-1184): fold the new
    # letters back to the pre-2027 slug form (Çilonzor -> chilonzor).
    s = s.lower().replace("‘", "").replace("’", "").replace("'", "")
    s = s.replace("ʼ", "").replace("ʻ", "")
    s = (s.replace("ö", "o").replace("ğ", "g")
           .replace("ş", "sh").replace("ç", "ch"))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def fmt(v, dec=0):
    if v is None or v == "": return "—"
    v = float(v)
    return f"{v:,.{dec}f}".replace(",", " ")

def load():
    names = json.loads((ROOT / "data/district_names.json").read_text())
    panel = {}
    for r in csv.DictReader(open(ROOT / "data/SIAT_panel.csv")):
        panel.setdefault(r["soato_code"], []).append(r)
    comp = {r["soato_code"]: r for r in csv.DictReader(open(ROOT / "data/composite.csv"))}
    pm = {}
    for r in csv.DictReader(open(ROOT / "data/pm25_district_2015_2024.csv")):
        if r["year"] == "2024": pm[r["district_code"]] = r
    area = {}
    p = ROOT / "build/district_area.json"
    if p.exists(): area = json.loads(p.read_text())
    geo = json.loads((ROOT / "data/boundary_source.geojson").read_text())
    return names, panel, comp, pm, area, geo

def latest(rows, col):
    best = None
    for r in rows:
        if r.get(col) not in (None, ""):
            if best is None or int(r["year"]) > int(best["year"]): best = r
    return best

def rings(geom):
    if geom["type"] == "Polygon": return [geom["coordinates"][0]]
    return [p[0] for p in geom["coordinates"]]

def thumbnail(geo, code, region_code, lang, by_code, slugs, panel, comp, name, rname):
    """Region thumbnail with live sibling links (v1.2.1): every sibling
    polygon is an <a> to that district's static page in the same language,
    with a title/aria-label carrying name + population (year) + composite
    score/rank (2025) — the same facts as the profile neighbour tooltip.
    The combined Namangan polygon links to its first candidate and names
    both districts; the selected district itself is not a link."""
    t = L[lang]
    suffix = "" if lang == "uz" else f".{lang}"
    def label_for(codes):
        out = []
        for c in codes:
            d = by_code[c]
            nm = d.get(NAME_KEY[lang]) or d["name_uz_lat"]
            parts = [nm]
            pop = latest(panel.get(c, []), "population")
            if pop:
                parts.append(f"{t['pop']}: {fmt(pop['population'])} ({pop['year']})")
            cc = comp.get(c, {})
            if cc.get("composite_score"):
                parts.append(f"{t['comp']}: {fmt(cc['composite_score'], 1)} · "
                             f"{t['rank']} {band(cc)}/"
                             f"{cc.get('n_scored', '206')} (2025)")
            out.append(" · ".join(parts))
        return "; ".join(out)
    feats = geo["features"]
    mine = [f for f in feats if code in f["properties"]["soato_candidates"]]
    sibs = [f for f in feats if any(c[:4] == region_code for c in f["properties"]["soato_candidates"])]
    pts = [p for f in sibs for r in rings(f["geometry"]) for p in r]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    W, H = 560, 340
    sc = min(W / (x1 - x0 or 1), H / (y1 - y0 or 1)) * 0.96
    ox, oy = (W - (x1 - x0) * sc) / 2, (H - (y1 - y0) * sc) / 2
    def path(f):
        out = []
        for r in rings(f["geometry"]):
            step = max(1, len(r) // 220)
            seg = r[::step]
            out.append("M" + "L".join(f"{ox+(p[0]-x0)*sc:.1f},{H-(oy+(p[1]-y0)*sc):.1f}" for p in seg) + "Z")
        return "".join(out)
    sib_parts = []
    for f in sibs:
        codes = f["properties"]["soato_candidates"]
        if code in codes:
            continue
        lab = html.escape(label_for(codes), quote=True)
        href = html.escape(f"{slugs[codes[0]]}{suffix}.html", quote=True)
        aria = html.escape(f"{label_for(codes)}. {t['open']}", quote=True)
        sib_parts.append(
            f'<a href="{href}" tabindex="0" aria-label="{aria}">'
            f'<title>{lab}</title><path class="sib" d="{path(f)}"/></a>')
    sib = "".join(sib_parts)
    own = html.escape(label_for([code]), quote=True)
    me = "".join(f'<path class="me" d="{path(f)}"><title>{own}</title></path>'
                 for f in mine)
    aria_svg = html.escape(f"{name} — {rname}", quote=True)
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{aria_svg}" '
            f'style="width:100%;height:auto;background:#ede9df;'
            f'border:1px solid #5a7186;border-radius:6px">{sib}{me}</svg>')

def main(out_dir):
    names, panel, comp, pm, area, geo = load()
    regions = {r["code"]: r for r in names["regions"]}
    districts = names["districts"]
    assert len(districts) == 206, len(districts)
    slugs, seen = {}, {}
    for d in districts:
        s = slugify(d["name_en"])
        if s in seen: s = f"{s}-{slugify(regions[d['region_code']]['name_en'])}"
        if s in seen: s = f"{s}-{d['soato_code']}"
        seen[s] = d["soato_code"]; slugs[d["soato_code"]] = s
    by_code = {d["soato_code"]: d for d in districts}
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    urls = []
    for d in districts:
        code, slug = d["soato_code"], slugs[d["soato_code"]]
        reg = regions[d["region_code"]]
        rows = panel.get(code, [])
        pop = latest(rows, "population")
        a = area.get(code, {}).get("area_km2")
        dens = (float(pop["population"]) / a) if pop and a else None
        c = comp.get(code, {})
        pmr = pm.get(code) or (pm.get("1714401+1714212") if code in ("1714401", "1714212") else None)
        for lang in LANGS:
            t = L[lang]
            name = d.get(NAME_KEY[lang]) or d["name_uz_lat"]
            rname = reg.get(NAME_KEY[lang]) or reg["name_uz_lat"]
            suffix = "" if lang == "uz" else f".{lang}"
            url = f"{BASE}/district/{slug}{suffix}.html"
            urls.append(url)
            hreflang = "".join(
                f'<link rel="alternate" hreflang="{HTML_LANG[l]}" href="{BASE}/district/{slug}'
                f'{"" if l=="uz" else "."+l}.html">' for l in LANGS)
            cards = [(t["pop"], f"{fmt(pop['population']) if pop else '—'} ({pop['year'] if pop else ''})"),
                     (t["area"], f"{fmt(a,1)} {t['km2']}" if a else "—"),
                     (t["dens"], f"{fmt(dens)} {t['perkm2']}" if dens else "—"),
                     (f"PM2.5 2024 ({t['combined']})" if code in ("1714401", "1714212") else "PM2.5 2024",
                      f"{fmt(pmr['pm25_population_weighted_ugm3'],1)} µg/m³" if pmr else "—"),
                     (t["comp"], f"{fmt(c.get('composite_score'),1)} · {t['rank']} {band(c)}/206")]
            cards_html = "".join(f'<div class="card"><span>{html.escape(k)}</span><strong>{html.escape(v)}</strong></div>' for k, v in cards)
            trs = ""
            for col, lab in KEYS:
                r = latest(rows, col)
                if r:
                    dec = 1 if col in ("unemployment", "births_rate", "doctors_rate", "water_share") else 0
                    trs += (f"<tr><td>{html.escape(t[lab])}</td><td>{fmt(r[col],dec)}</td>"
                            f"<td>{r['year']}</td><td>SIAT</td></tr>")
            brand = "Oçiq Tuman" if lang == "uz" else "Ochiq Tuman"
            desc = f"{name}, {rname}: {t['pop'].lower()} {fmt(pop['population']) if pop else ''} ({pop['year'] if pop else ''}), {brand}."
            page = f"""<!DOCTYPE html>
<html lang="{HTML_LANG[lang]}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(name)} — {html.escape(rname)} | {brand}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">{hreflang}
<meta property="og:title" content="{html.escape(name)} | {brand}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:type" content="article"><meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/og-image.png">
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:0 auto;padding:20px;color:#10283d;background:#f7f9fb}}
h1,h2{{text-align:center}} .sub{{text-align:center;color:#5a7186}} .cards{{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin:16px 0}}
.card{{background:#fff;border:1px solid #d9dee3;border-radius:8px;padding:10px 14px;text-align:center;min-width:130px}}
.card span{{display:block;color:#5a7186;font-size:.85em}} table{{width:100%;border-collapse:collapse;background:#fff}}
td,th{{border:1px solid #d9dee3;padding:8px;text-align:left}} a{{color:#1d5fa8}}
.sib{{fill:#aecadd;stroke:#5a7186;stroke-width:.7;cursor:pointer;transform-box:fill-box;transform-origin:center;transition:transform .16s ease,fill .16s ease,stroke .16s ease,filter .16s ease}}
.me{{fill:#e07b24;stroke:#10283d;stroke-width:1.4}}
a:hover .sib,a:focus-visible .sib{{fill:#f3c98b;stroke:#b3402e;stroke-width:1.6;transform:translateY(-2px) scale(1.025);filter:drop-shadow(0 3px 3px rgba(21,52,78,.35))}}
a:focus{{outline:none}}
@media (prefers-reduced-motion:reduce){{.sib{{transition:none}}}}
@media print{{a .sib{{transform:none;filter:none}}}}</style></head>
<body><h1>{html.escape(name)}</h1><p class="sub">{html.escape(rname)}</p>
{thumbnail(geo, code, d['region_code'], lang, by_code, slugs, panel, comp, name, rname)}
<div class="cards">{cards_html}</div>
<h2>{html.escape(t['key'])}</h2>
<table><tr><th>{t['ind']}</th><th>{t['val']}</th><th>{t['year']}</th><th>{t['src']}</th></tr>{trs}</table>
<p>{html.escape(t['note'])}</p>
<p><a href="{BASE}/?soato={code}&amp;lang={lang}">{html.escape(t['full'])} →</a></p>
<p><a href="{BASE}/?soato={code}&amp;lang={lang}&amp;report=district">{html.escape(t['report'])} →</a></p>
<p><small>{html.escape(t['srcline'])} · <a href="{BASE}/?sector=datacentre&amp;lang={lang}#sources">{html.escape(t['srclink'])} →</a></small></p>
</body></html>"""
            (out / f"{slug}{suffix}.html").write_text(page, encoding="utf-8")
    # former-name alias redirects
    cross = json.loads((ROOT / "data/admin_crosswalk.json").read_text())
    for code, info in cross.get("aliases", {}).items():
        if code not in slugs: continue
        for alias in [info.get("former_name")] + info.get("aliases", []):
            if not alias: continue
            s = slugify(alias)
            if s in seen: continue
            seen[s] = code  # first (new-orthography) alias wins the slug
            target = f"{BASE}/district/{slugs[code]}.html"
            (out / f"{s}.html").write_text(
                f'<!DOCTYPE html><html><head><meta charset="utf-8">'
                f'<link rel="canonical" href="{target}">'
                f'<meta http-equiv="refresh" content="0;url={target}">'
                f'<title>{html.escape(alias)} → Ochiq Tuman</title></head>'
                f'<body><a href="{target}">{html.escape(alias)}</a></body></html>', encoding="utf-8")
    (out / "index.json").write_text(json.dumps(
        {c: slugs[c] for c in slugs}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"static pages: {len(districts)} districts x {len(LANGS)} languages, {len(urls)} urls")
    return slugs, urls

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(ROOT / "_site/district"))
    main(ap.parse_args().out)
