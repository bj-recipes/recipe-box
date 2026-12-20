"""Build the Recipe Box site from recipes/*.json.

Each recipe spec uses the pestle-recipe-import shape, plus "added" (YYYY-MM-DD) and optional
"image": a repo path such as "images/<slug>.jpg" (the dish photo), "photo_stand_in": true (a photo found online,
not from the source: credit shown as plain text), and "photo_credit" when the
photo comes from the source (shown under the photo, linked to the source if it is a URL).
Optional "source_files": list of repo paths under sources/ (PDFs, photos or screenshots of the original
recipe), copied next to the page and linked from it as the original source.
Optional "plan_ahead": list of waits to start early, shown in a box under the description.
Outputs, at the repo root:
  <KEY>/index.html                 list of all recipes
  <KEY>/feed.xml                   RSS feed for Pestle's "Add New Feed"
  <KEY>/r/<slug>/index.html        one page per recipe, with schema.org Recipe JSON-LD
  <KEY>/r/<slug>/<Title>.pestle    the Pestle file, for the Mac app
The repo root has only a blank page and robots.txt, so the site is reachable only by its link.
Run: python3 build.py
"""
import glob, html, json, os, re, shutil, subprocess, sys
from datetime import datetime, timezone
from email.utils import format_datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_pestle import note_blocks, who_line, nice_date   # notes are written the same way on the page and in the .pestle file

KEY = "oh8otrqpsp3n"   # unlisted path: the site lives only here
SITE = f"https://bj-recipes.github.io/recipe-box/{KEY}"
TITLE = "Recipe Box"
DESC = "Our recipes"
HERE = os.path.dirname(os.path.abspath(__file__))

def margin(m):
    return max(5, -(-int(m) // 25) * 5)

def hm(m):
    m = int(m)
    return f"{m // 60} hr {m % 60} min".replace(" 0 min", "") if m >= 60 else f"{m} min"

def section_name(h, r):
    f = {"food prep": "prep", "prep": "prep", "cook": "cook"}.get(h.lower())
    return f"{h} ({r[f]} ± {margin(r[f])} min)" if f and r.get(f) else h

def sections(r):
    out, cur = [], None
    for s in r["steps"]:
        if s.rstrip().endswith(":"):
            cur = {"name": section_name(s.rstrip()[:-1].strip(), r), "steps": []}
            out.append(cur)
        else:
            if cur is None:
                cur = {"name": "Steps", "steps": []}
                out.append(cur)
            cur["steps"].append(s)
    return [c for c in out if c["steps"]]

def groups(r):
    out, cur = [], {"name": "", "items": []}
    out.append(cur)
    for i in r["ingredients"]:
        if isinstance(i, str):
            cur = {"name": i.rstrip(":"), "items": []}
            out.append(cur)
        else:
            cur["items"].append(i[0])
    return [g for g in out if g["items"]]

def slug(r):
    return re.sub(r"[^a-z0-9]+", "-", r["title"].lower()).strip("-")

def jsonld(r, url):
    d = {"@context": "https://schema.org", "@type": "Recipe", "name": r["title"],
         "description": r.get("description", ""), "url": url,
         "datePublished": r.get("added", ""),
         "recipeCategory": r.get("category", []), "recipeCuisine": r.get("cuisine", []),
         "keywords": ", ".join(r.get("keywords", [])),
         "recipeIngredient": [i[0] for i in r["ingredients"] if not isinstance(i, str)],
         "recipeInstructions": [{"@type": "HowToSection", "name": s["name"],
                                 "itemListElement": [{"@type": "HowToStep", "text": t} for t in s["steps"]]}
                                for s in sections(r)]}
    if r.get("servings"): d["recipeYield"] = str(r["servings"])
    for k, f in (("prepTime", "prep"), ("cookTime", "cook"), ("totalTime", "total")):
        if r.get(f): d[k] = f"PT{int(r[f])}M"
    if r.get("source"): d["isBasedOn"] = r["source"]
    if r.get("_img"): d["image"] = [r["_img"]]
    return json.dumps(d, ensure_ascii=False, indent=1).replace("</", "<\\/")

CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#171513);--ink:light-dark(#1a1a1a,#ece9e4);--mut:light-dark(#5e5a55,#a8a29b);--acc:light-dark(#c8371e,#e8664c);--rule:light-dark(#e3dfd9,#34302c);--chip:light-dark(#f3efe9,#26221f)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 -apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif;overflow-x:clip}
main{max-width:740px;margin:0 auto;padding:clamp(28px,5vw,64px) max(5vw,18px)}
a{color:var(--acc)}
h1{font-size:clamp(34px,6vw,50px);line-height:1.05;font-weight:800;margin:0 0 10px;text-wrap:balance}
h2{font-size:22px;margin:36px 0 8px;padding-top:14px;border-top:2px solid var(--ink)}
h3{font-size:17px;color:var(--acc);margin:22px 0 6px}
.lede{color:var(--mut);margin:0 0 18px}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:0;border-top:1px solid var(--rule);margin:0 0 8px}
.facts div{padding:8px 0;border-bottom:1px solid var(--rule)}.facts b{display:block;font-size:13px;color:var(--mut);font-weight:600}
ul,ol{padding-left:1.4em;margin:6px 0}li{margin:6px 0}ol li::marker{color:var(--acc);font-weight:700}
.notes{color:var(--mut);font-size:16px}.notes p{margin:0 0 10px}
.note-head{margin:14px 0 2px}
.tag{background:var(--chip);padding:2px 8px;font-size:14px;white-space:nowrap}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
.back{font-size:15px;display:inline-block;margin-bottom:20px}
.small{font-size:14px;color:var(--mut)}
.list{list-style:none;padding:0;border-top:2px solid var(--ink)}
.list li{border-bottom:1px solid var(--rule);margin:0}
.list a{display:block;padding:16px 0;color:inherit;text-decoration:none}
.list .n{font-size:22px;font-weight:700;line-height:1.2}.list a:hover .n{color:var(--acc)}
.list .d{color:var(--mut);font-size:15px;margin:4px 0 8px}
.hero{width:100%;aspect-ratio:4/3;object-fit:cover;display:block;margin:0 0 18px;background:var(--chip)}
.plan{border-left:4px solid var(--acc);background:var(--chip);padding:12px 16px 10px;margin:0 0 20px}
.plan b{display:block;color:var(--acc);font-size:15px;letter-spacing:.02em;text-transform:uppercase}
.plan ul{margin:4px 0 0}.plan li{margin:4px 0}
.credit{font-size:13px;color:var(--mut);margin:-12px 0 18px}
.list a{display:grid;grid-template-columns:1fr auto;gap:14px;align-items:center}
.thumb{width:84px;height:84px;object-fit:cover;background:var(--chip)}
.meta{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:14px}.meta span{white-space:nowrap}
"""

NOTES_STYLE = "span"   # how note paragraphs are marked up; "span" tested best in Pestle (Dec 2026)

def notes_html(paras, style=None):
    style = style or NOTES_STYLE
    if style == "br":     # one block, paragraphs split by blank lines
        return "<p>" + "<br><br>".join(paras) + "</p>"
    if style == "span":   # WP Recipe Maker's own layout: block spans with a blank one between
        return '<span style="display:block"></span>'.join(f'<span style="display:block">{p}</span>' for p in paras)
    return "\n".join(f"<p>{p}</p>" for p in paras)   # "p": one <p> per note

def page(title, body, head="", image=None):
    if image: head = f'<meta property="og:image" content="{html.escape(image)}">\n' + head
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex,nofollow">'
            f'<title>{html.escape(title)}</title>\n'
            f'<link rel="alternate" type="application/rss+xml" title="{TITLE}" href="{SITE}/feed.xml">\n'
            f'<link rel="icon" type="image/png" href="{SITE}/icon.png">'
            f'<link rel="apple-touch-icon" href="{SITE}/icon.png">\n'
            f'{head}<style>{CSS}</style></head><body><main>\n{body}\n</main></body></html>\n')

def recipe_page(r, url, pestle_name):
    e = html.escape
    facts = []
    if r.get("servings"): facts.append(("Servings", r["servings"]))
    for lab, f in (("Prep", "prep"), ("Cook", "cook"), ("Total", "total")):
        if r.get(f): facts.append((lab, hm(r[f])))
    b = [f'<a class="back" href="{SITE}/">← Recipe Box</a>']
    if r.get("_img"):
        b.append(f'<img class="hero" src="{e(r["_img"])}" alt="{e(r["title"])}">')
        if r.get("photo_credit"):
            cr, src = e(r["photo_credit"]), r.get("source", "")
            if src.startswith("http") and not r.get("photo_stand_in"): cr = f'<a href="{e(src)}">{cr}</a>'
            b.append(f'<p class="credit">Photo: {cr}</p>')
    b.append(f'<h1>{e(r["title"])}</h1>')
    if r.get("description"): b.append(f'<p class="lede">{e(r["description"])}</p>')
    if r.get("plan_ahead"):
        b.append('<div class="plan"><b>Plan ahead</b><ul>'
                 + "".join(f"<li>{e(p)}</li>" for p in r["plan_ahead"]) + "</ul></div>")
    if facts: b.append('<div class="facts">' + "".join(f'<div><b>{e(k)}</b>{e(str(v))}</div>' for k, v in facts) + '</div>')
    tags = r.get("category", []) + r.get("cuisine", []) + r.get("keywords", [])
    if tags: b.append('<div class="tags">' + "".join(f'<span class="tag">{e(t)}</span>' for t in tags) + '</div>')
    # Ingredients, marked up like the WP Recipe Maker and Tasty Recipes plugins so recipe apps
    # (Pestle included) pick up the group headers, which the JSON-LD has no field for.
    b.append('<div class="wprm-recipe-ingredients-container tasty-recipes-ingredients">'
             '<h2 class="wprm-recipe-header">Ingredients</h2><div class="tasty-recipes-ingredients-body">')
    for g in groups(r):
        b.append('<div class="wprm-recipe-ingredient-group">')
        if g["name"]: b.append(f'<h3 class="wprm-recipe-group-name wprm-recipe-ingredient-group-name">{e(g["name"])}</h3>')
        b.append('<ul class="wprm-recipe-ingredients">' + "".join(
            f'<li class="wprm-recipe-ingredient"><span class="wprm-recipe-ingredient-name">{e(i)}</span></li>'
            for i in g["items"]) + "</ul></div>")
    b.append("</div></div>")
    b.append("<h2>Instructions</h2>")
    for s in sections(r):
        b.append(f'<h3>{e(s["name"])}</h3><ol>' + "".join(f"<li>{e(t)}</li>" for t in s["steps"]) + "</ol>")
    # Notes: Plan ahead, tips, then Source, one note per paragraph with "• ", marked up like the
    # WP Recipe Maker and Tasty Recipes plugins: Pestle reads a web recipe's notes from that markup,
    # not from the JSON-LD, which has no notes field.
    paras = []
    for head, items in note_blocks(r):
        if head:
            h = e(head)
            if head.startswith("Source: http"): h = f'Source: <a href="{e(r["source"])}">{e(r["source"])}</a>'
            paras.append(f"<strong>{h}</strong>" if head in ("Plan ahead:", "Claude's suggestions:", "Healthy tip:", "Healthy tips:") else h)
        paras += ["• " + e(x) for x in items]
    if paras:
        b.append('<div class="wprm-recipe-notes-container tasty-recipes-notes">'
                 '<h2 class="wprm-recipe-header wprm-recipe-notes-header">Notes</h2>'
                 '<div class="wprm-recipe-notes tasty-recipes-notes-body notes">' + notes_html(paras) + "</div></div>")
    if r.get("source_files"):
        links = []
        vids = (".mp4", ".mov", ".m4v")
        imgs = [f for f in r["source_files"] if not f.lower().endswith((".pdf",) + vids)]
        for f in r["source_files"]:
            base = os.path.basename(f)
            if f.lower().endswith(".pdf"): lab = "PDF"
            elif f.lower().endswith(vids): lab = "video"
            else: lab = f"page {imgs.index(f) + 1}" if len(imgs) > 1 else "photo"
            links.append(f'<a href="src/{e(base)}">{lab}</a>')
        b.append('<p class="small">Original source: ' + " · ".join(links) + "</p>")
    foot = []
    if who_line(r): foot.append(e(who_line(r)))
    elif r.get("added"): foot.append(f'Added {e(nice_date(r["added"]))}')
    foot.append(f'<a href="{e(pestle_name)}" download>Pestle file for the Mac app</a>')
    b.append('<p class="small">' + " · ".join(foot) + "</p>")
    return page(r["title"], "\n".join(b), f'<script type="application/ld+json">\n{jsonld(r, url)}\n</script>\n', r.get("_img"))

def main():
    os.chdir(HERE)
    os.makedirs(KEY, exist_ok=True)
    recs = []
    for f in sorted(glob.glob("recipes/*.json")):
        r = json.load(open(f, encoding="utf-8"))
        r["_slug"] = slug(r)
        recs.append(r)
    for r in recs:
        d = f"{KEY}/r/{r['_slug']}"
        os.makedirs(d, exist_ok=True)
        url = f"{SITE}/r/{r['_slug']}/"
        r["_img"] = None
        if r.get("image"):
            src = r["image"]
            ext = ".jpg"
            try:   # shrink phone photos: longest side 1600 px, JPEG
                from PIL import Image, ImageOps
                try:   # iPhone photos are HEIC
                    from pillow_heif import register_heif_opener
                    register_heif_opener()
                except ImportError:
                    pass
                im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
                im.thumbnail((1600, 1600))
                im.save(f"{d}/photo.jpg", quality=85)
            except ImportError:
                ext = os.path.splitext(src)[1].lower() or ".jpg"
                shutil.copyfile(src, f"{d}/photo{ext}")
            r["_img"] = f"{SITE}/r/{r['_slug']}/photo{ext}"
        if r.get("source_files"):   # the original pages, linked from the recipe page
            os.makedirs(f"{d}/src", exist_ok=True)
            for f in r["source_files"]:
                shutil.copyfile(f, f"{d}/src/{os.path.basename(f)}")
        pname = re.sub(r"[^A-Za-z0-9 ]+", "", r["title"]).strip() + ".pestle"
        open(f"{d}/index.html", "w", encoding="utf-8").write(recipe_page(r, url, pname))
        spec = {k: v for k, v in r.items() if not k.startswith("_")}
        tmp = f"{d}/.spec.json"
        json.dump(spec, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "make_pestle.py"), tmp, f"{d}/{pname}"], check=True, stdout=subprocess.DEVNULL)
        os.remove(tmp)
    # index
    e = html.escape
    newest = sorted(recs, key=lambda r: (r.get("added", ""), r["title"]), reverse=True)
    rows = "".join(
        f'<li><a href="{SITE}/r/{r["_slug"]}/"><div><div class="n">{e(r["title"])}</div>'
        f'<div class="d">{e(r.get("description", ""))}</div><div class="meta">'
        + (f'<span>{e(hm(r["total"]))} total</span>' if r.get("total") else "")
        + (f'<span>Serves {e(str(r["servings"]))}</span>' if r.get("servings") else "")
        + "".join(f'<span class="tag">{e(t)}</span>' for t in r.get("category", []) + r.get("cuisine", []))
        + "</div></div>" + (f'<img class="thumb" src="{e(r["_img"])}" alt="">' if r.get("_img") else "")
        + "</a></li>" for r in sorted(recs, key=lambda r: r["title"].lower()))
    body = (f'<h1>{TITLE}</h1><p class="lede">{e(DESC)}. In Pestle, add <b>{SITE}/feed.xml</b> as a feed, '
            f'or open a recipe and share it to Pestle.</p>'
            f'<p class="small">{len(recs)} recipe{"s" if len(recs) != 1 else ""}</p><ul class="list">{rows}</ul>')
    open(f"{KEY}/index.html", "w", encoding="utf-8").write(page(TITLE, body))
    # feed
    def rfc(dstr):
        try: dt = datetime.strptime(dstr, "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
        except Exception: dt = datetime.now(timezone.utc)
        return format_datetime(dt)
    items = "".join(
        f"<item><title>{e(r['title'])}</title><link>{SITE}/r/{r['_slug']}/</link>"
        f"<guid isPermaLink=\"true\">{SITE}/r/{r['_slug']}/</guid><pubDate>{rfc(r.get('added', ''))}</pubDate>"
        f"<description>{e(r.get('description', ''))}</description>"
        + "".join(f"<category>{e(t)}</category>" for t in r.get("category", []))
        + (f'<enclosure url="{e(r["_img"])}" type="image/{"png" if r["_img"].endswith(".png") else "jpeg"}" length="0"/>' if r.get("_img") else "")
        + "</item>\n" for r in newest)
    last = rfc(newest[0].get("added", "")) if newest else format_datetime(datetime.now(timezone.utc))
    feed = (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
            f'<title>{TITLE}</title><link>{SITE}/</link><description>{e(DESC)}</description><language>en-us</language>\n'
            f'<atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>\n'
            f'<image><url>{SITE}/icon.png</url><title>{TITLE}</title><link>{SITE}/</link></image>\n'
            f'<lastBuildDate>{last}</lastBuildDate>\n{items}</channel>\n</rss>\n')
    open(f"{KEY}/feed.xml", "w", encoding="utf-8").write(feed)
    if os.path.exists("icon.png"): shutil.copyfile("icon.png", f"{KEY}/icon.png")
    open(".nojekyll", "w").close()
    print(f"built {len(recs)} recipe(s)")

if __name__ == "__main__":
    main()
