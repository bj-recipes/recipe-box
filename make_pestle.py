import json, re, sys, uuid, time, calendar

POSTER = "aH1waEbSiseao2VFHzar0t4Ru7f2"   # user's Pestle posterId, from one of their exports
DEVICE = "CEB6B752-3243-475F-B083-9D2C1095A55A"   # postDeviceUUID from the same export
APPLE_EPOCH = 978307200   # Pestle dates = seconds since 2001-01-01 UTC
STEP_TYPE = 1   # step @type with one section; with two or more Pestle uses 2 (0 = section)

# Unit names as Pestle stores them. Longer patterns first ("fl oz" before "oz").
UNITS = [(r"fl\.? ?oz|fluid ounces?", "fl oz"), (r"cups?", "cup"),
         (r"tablespoons?|tbsp", "tbsp"), (r"teaspoons?|tsp", "tsp"),
         (r"ounces?|oz", "oz"), (r"pounds?|lbs?", "lb"), (r"ml", "mL"),
         (r"grams?|g", "g"), (r"cloves?", "clove"), (r"sticks?", "stick")]
UFRAC = "½¼¾⅓⅔⅛"
FRAC = {"½": .5, "¼": .25, "¾": .75, "⅓": 1/3, "⅔": 2/3, "⅛": .125}
NUM = re.compile(r"(\d+) (\d+)/(\d+)|(\d+)/(\d+)|(\d+(?:\.\d+)?) ?([" + UFRAC + r"])?|([" + UFRAC + r"])")

def u16(s):  # ranges are [start, length] in UTF-16 units
    return len(s.encode("utf-16-le")) // 2

def value(m):
    g = m.groups()
    if g[0]: return int(g[0]) + int(g[1]) / int(g[2])
    if g[3]: return int(g[3]) / int(g[4])
    if g[5]: return float(g[5]) + FRAC.get(g[6], 0)
    return FRAC[g[7]]

RANGE = re.compile(r"\s*(?:to|-|–)\s*")

def matches(text):
    out, skip = [], -1
    for m in NUM.finditer(text):
        if m.start() < skip:
            continue
        if m.start() > 0 and (text[m.start()-1].isalnum() or text[m.start()-1] in "/."):
            continue
        q, num = value(m), m.group(0).rstrip()
        r = RANGE.match(text, m.start() + len(num))   # "3 to 4 lb", "2-3 cloves": one quantity at the
        m2 = NUM.match(text, r.end()) if r else None   # midpoint over the whole span, as Pestle does
        if m2:
            q = (q + value(m2)) / 2
            num = text[m.start():m2.start()] + m2.group(0).rstrip()
            skip = m.start() + len(num)
        q = int(q) if q == int(q) else q   # full precision, as Pestle stores it
        qr = [u16(text[:m.start()]), u16(num)]
        rest, um = text[m.start() + len(num):], None
        for pat, unit in UNITS:
            um = re.match(r"([ -]?)(" + pat + r")(?![A-Za-z])", rest, re.I)
            if um:
                s = m.start() + len(num) + len(um.group(1))
                out.append({"quantityUnitMatch": {"_0": {"quantity": q, "range": qr},
                            "_1": {"unit": unit, "range": [u16(text[:s]), u16(um.group(2))]}}})
                break
        if not um and m.start() == 0:  # a bare count only at the start ("3 scallions"), not "1/2 inch"
            out.append({"quantityMatch": {"_0": {"quantity": q, "range": qr}}})
    return out

ID_NS = uuid.UUID("6f1d2c3e-8a4b-5c6d-9e0f-1a2b3c4d5e6f")   # fixed namespace for stable ids

def uid(*parts):   # same recipe text -> same id, so rebuilding unchanged recipes changes nothing
    return str(uuid.uuid5(ID_NS, "|".join(str(p) for p in parts))).upper()

def slug(r):
    return re.sub(r"[^a-z0-9]+", "-", r["title"].lower()).strip("-")

def ingredient(line, key):
    text, name = line if isinstance(line, list) else (line, line)
    out = {"id": uid(key, text), "scale": 1, "name": name, "matches": [] if text.endswith(":") else matches(text),
           "text": text, "displayPlain": False, "processed": True}
    if text.endswith(":"): del out["name"]   # group headers carry no name in Pestle's export
    return out

def margin(minutes):  # 20%, rounded up to 5 min, at least 5
    return max(5, -(-int(minutes) // 25) * 5)

def title(header, r):
    field = {"food prep": "prep", "prep": "prep", "cook": "cook"}.get(header.lower())
    minutes = r.get(field) if field else None
    return f"{header} ({minutes} ± {margin(minutes)} min)" if minutes else header

def sections(r):
    out, cur, k = [], None, slug(r)
    for n, s in enumerate(r["steps"]):
        if s.rstrip().endswith(":"):
            cur = {"@type": 0, "id": uid(k, "section", n, s), "name": title(s.rstrip()[:-1].strip(), r),
                   "processed": True, "itemListElement": []}
            out.append(cur)
            continue
        if cur is None:
            cur = {"@type": 0, "id": uid(k, "section", "Steps"), "name": "Steps", "processed": True, "itemListElement": []}
            out.append(cur)
        cur["itemListElement"].append({"@type": STEP_TYPE, "id": uid(k, "step", n, s), "text": s,
                                       "processed": False, "itemListElement": []})
    out = [sec for sec in out if sec["itemListElement"]]
    if len(out) > 1:   # multi-section recipes in Pestle's export: steps @type 2, sections unprocessed
        for sec in out:
            sec["processed"] = False
            for st in sec["itemListElement"]: st["@type"] = 2
    return out

def added(r):   # Pestle date from the spec's "added" (YYYY-MM-DD), so rebuilds keep it
    try: return calendar.timegm(time.strptime(r["added"], "%Y-%m-%d")) + 12 * 3600 - APPLE_EPOCH
    except (KeyError, ValueError): return time.time() - APPLE_EPOCH

def note_blocks(r):
    """Notes as (heading, [items]) blocks: Plan ahead, the tips, Claude's suggestions, healthy tips, Source, Added by. Shared with build.py."""
    tips, plan = [], r.get("plan_ahead") or []
    for blk in r.get("notes", "").strip().split("\n\n"):
        lines = [ln.strip() for ln in blk.split("\n") if ln.strip()]
        if lines and lines[0].rstrip(":").lower() == "plan ahead":   # old specs repeat plan_ahead here
            plan = plan or [ln.lstrip("*•- ").strip() for ln in lines[1:]]
            continue
        tips += [ln.lstrip("*•- ").strip() for ln in lines]
    out = []
    if plan: out.append(("Plan ahead:", plan))
    if tips: out.append((None, tips))
    if r.get("suggestions"): out.append(("Claude's suggestions:", r["suggestions"]))
    ht = r.get("healthy_tips") or []
    if ht: out.append(("Healthy tips:" if len(ht) > 1 else "Healthy tip:", ht))
    if r.get("source"): out.append(("Source: " + r["source"], []))
    for line in who_lines(r): out.append((line, []))
    return out

def nice_date(d):   # "2026-12-20" -> "Dec 20, 2026"
    try: return time.strftime("%b %d, %Y", time.strptime(d, "%Y-%m-%d")).replace(" 0", " ")
    except (TypeError, ValueError): return d or ""

def who_lines(r):
    """['Added by Jensen on Dec 20, 2026', 'Modified by Brandon on Dec 22, 2026'], one line each. Shared with build.py."""
    parts = []
    if r.get("added_by") or r.get("added"):
        parts.append("Added" + (" by " + r["added_by"] if r.get("added_by") else "")
                     + (" on " + nice_date(r["added"]) if r.get("added") else ""))
    if r.get("modified") and (r.get("modified"), r.get("modified_by")) != (r.get("added"), r.get("added_by")):
        parts.append("Modified" + (" by " + r["modified_by"] if r.get("modified_by") else "") + " on " + nice_date(r["modified"]))
    return parts

def note_text(r):   # one note per paragraph, "• " bullets, Source last
    paras = []
    for head, items in note_blocks(r):
        if head: paras.append(head)
        paras += ["• " + i for i in items]
    return "\n\n".join(paras)

def recipe(r):
    now, k = added(r), slug(r)
    note = note_text(r)
    out = {"@type": "Recipe", "id": uid(k), "name": r["title"],
           "description": r.get("description", ""), "note": note,
           "recipeCategory": r.get("category", []), "recipeCuisine": r.get("cuisine", []),
           "keywords": r.get("keywords", []), "image": [], "imageUploaded": False,
           "userCreated": True, "dateAdded": now, "dateModified": now,
           "recipeIngredient": [ingredient(l, f"{k}|ingredient|{n}") for n, l in enumerate(r["ingredients"])],
           "recipeInstructions": sections(r)}
    if POSTER: out["posterId"] = POSTER
    out["postDeviceUUID"] = DEVICE or None   # Pestle exports always carry this key
    if r.get("servings"): out["recipeYield"] = f"{float(r['servings']):.1f}"
    for key, field in (("prepTime", "prep"), ("cookTime", "cook"), ("totalTime", "total")):
        if r.get(field): out[key] = f"PT{int(r[field])}M"
    order = ["id", "keywords", "name", "recipeYield", "userCreated", "recipeIngredient", "posterId",
             "note", "dateModified", "recipeCuisine", "image", "description", "recipeCategory",
             "imageUploaded", "postDeviceUUID", "@type", "recipeInstructions", "dateAdded",
             "totalTime", "prepTime", "cookTime"]   # same order as Pestle's own export
    return {k: out[k] for k in order if k in out}

STOP = set("the and or for with plus extra fresh ground large medium small whole dried minced chopped "
           "finely sliced diced kosher sea fine about into from your any one two all few splash roughly lightly "
           "packed warm cold cooking softened melted".split())

def words(t):
    return [w for w in re.split(r"[^a-zà-ÿ]+", t.lower()) if w]

def stem(w):
    return w[:-2] if w.endswith("es") and len(w) > 4 else w[:-1] if w.endswith("s") and len(w) > 3 else w

GENERIC = set("chile chiles pepper peppers leaves leaf breasts breast thighs thigh legs drumsticks cheese beans "
              "paste powder flakes seeds stalks stalk sprigs halves fillets steaks florets wedges zest juice "
              "extract sauce stock broth shoulder loin roast chops bread water".split())

def link_warnings(r):
    """Step words Pestle may link to the wrong ingredient. Pestle links any step word found in an
    ingredient's name, so a word that names an ingredient only as a modifier ("vegetable" in
    vegetable oil, "low" in low-sodium broth, "juice" in lime juice) gets linked wherever a step
    uses it for something else ("vegetable mix", "medium-low", "Juice the limes"). Flags such
    words once per recipe; reword the step or the ingredient line if the use isn't that ingredient."""
    key, mods = set(), {}
    for i in r["ingredients"]:
        if isinstance(i, str): continue
        text = re.sub(r"\(.*?\)", "", i[0].split(",")[0])
        text = re.sub(r"^[\d\s/.-]+(to [\d\s/.-]+)?", "", text)   # amount
        text = re.sub(r"^(cups?|tbsp|tsp|fl oz|oz|lb|quarts?|cloves?|sticks?|pinch|cans?|packages?)\b\s*", "", text)
        for n in {i[1], text}:
            ws = [stem(w) for w in words(n) if w not in STOP and len(w) > 2]
            if not ws: continue
            key.add(ws[-1])
            if len(ws) > 1 and ws[-1] in {stem(g) for g in GENERIC}: key.add(ws[-2])
            for w in ws[:-1]: mods.setdefault(w, set()).add((" ".join(words(n)), ws[-1]))
    out = {}
    for n, s in enumerate(x for x in r["steps"] if not x.rstrip().endswith(":")):
        raw = words(s); tw = [stem(w) for w in raw]
        for k, w in enumerate(tw):
            if w in mods and w not in key and not any(h in tw[k+1:k+3] for _, h in mods[w]):
                out.setdefault(raw[k], (sorted(m for m, _ in mods[w]), []))[1].append(n + 1)
    return [f'LINK? "{w}" from {", ".join(m)}: steps {", ".join(map(str, dict.fromkeys(st)))}'
            for w, (m, st) in out.items()]

DRINKS = {"drink", "drinks", "cocktail", "cocktails", "beverage", "beverages"}
BAKING = {"bread", "breads", "dessert", "desserts", "cookies", "cookie", "cake", "cakes", "pastry", "baking"}
METRIC = re.compile(r"\b\d+(?:\.\d+)?\s?(?:g|grams?|kg|ml|mL|l|liters?|litres?|cm|mm)\b|°C|\bliters?\b|\blitres?\b")

def unit_warnings(r):
    """House-style unit checks: fl oz only in drinks, quarts only whole, metric only in baking ingredients."""
    cats = {c.lower() for c in r.get("category", [])}
    out, drink, baking = [], bool(DRINKS & cats), bool(BAKING & cats)
    for i in r["ingredients"]:
        t = i if isinstance(i, str) else i[0]
        if re.search(r"\bfl\.? ?oz\b", t) and not drink: out.append(f"UNIT? fl oz outside a drink: {t}")
        if re.search(r"\d+/\d+ quarts?\b|\bquarts? \(", t): out.append(f"UNIT? quarts that aren't whole: {t}")
    ings = [] if baking else [i if isinstance(i, str) else i[0] for i in r["ingredients"]]
    for t in [r.get("description", ""), r.get("notes", "")] + r["steps"] + ings:
        if METRIC.search(t): out.append(f"UNIT? metric: {t[:70]}")
    return out

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    rec = recipe(json.load(open(src)))
    json.dump([rec], open(dst, "w"), ensure_ascii=False, separators=(",", ":"))
    for i in rec["recipeIngredient"]:  # check: print what each range points at
        t, parts = i["text"], []
        b = t.encode("utf-16-le")
        cut = lambda a, l: b[2*a:2*(a+l)].decode("utf-16-le")
        for m in i["matches"]:
            for v in m.values():
                s = cut(*v["_0"]["range"])
                if "_1" in v:
                    s += " " + cut(*v["_1"]["range"]) + "→" + v["_1"]["unit"]
                parts.append(f"{v['_0']['quantity']}={s}")
        print(f"{t[:50]:50} | {'; '.join(parts)}")
    for sec in rec["recipeInstructions"]:
        print(f"\n[{sec['name']}] {len(sec['itemListElement'])} steps")
    amt = re.compile(r"\b\d+(?: \d+/\d+|/\d+)? ?(cups?|tbsp|tsp|fl oz|oz|lb|g|ml)\b", re.I)
    for sec in rec["recipeInstructions"]:
        for st in sec["itemListElement"]:
            if amt.search(st["text"]):
                print("AMOUNT IN STEP:", st["text"][:70])
    spec = json.load(open(src))
    for w in link_warnings(spec) + unit_warnings(spec):
        print(w)
