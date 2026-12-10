import json, re, sys, uuid, time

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

def matches(text):
    out = []
    for m in NUM.finditer(text):
        if m.start() > 0 and (text[m.start()-1].isalnum() or text[m.start()-1] in "/."):
            continue
        q = value(m)
        q = int(q) if q == int(q) else q   # full precision, as Pestle stores it
        num = m.group(0).rstrip()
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

def uid():
    return str(uuid.uuid4()).upper()

def ingredient(line):
    text, name = line if isinstance(line, list) else (line, line)
    out = {"id": uid(), "scale": 1, "name": name, "matches": [] if text.endswith(":") else matches(text),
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
    out, cur = [], None
    for s in r["steps"]:
        if s.rstrip().endswith(":"):
            cur = {"@type": 0, "id": uid(), "name": title(s.rstrip()[:-1].strip(), r),
                   "processed": True, "itemListElement": []}
            out.append(cur)
            continue
        if cur is None:
            cur = {"@type": 0, "id": uid(), "name": "Steps", "processed": True, "itemListElement": []}
            out.append(cur)
        cur["itemListElement"].append({"@type": STEP_TYPE, "id": uid(), "text": s,
                                       "processed": False, "itemListElement": []})
    out = [sec for sec in out if sec["itemListElement"]]
    if len(out) > 1:   # multi-section recipes in Pestle's export: steps @type 2, sections unprocessed
        for sec in out:
            sec["processed"] = False
            for st in sec["itemListElement"]: st["@type"] = 2
    return out

def recipe(r):
    now = time.time() - APPLE_EPOCH
    note = r.get("notes", "").strip()
    if r.get("source"):
        note = (note + "\n\n" if note else "") + "Source: " + r["source"]
    out = {"@type": "Recipe", "id": uid(), "name": r["title"],
           "description": r.get("description", ""), "note": note,
           "recipeCategory": r.get("category", []), "recipeCuisine": r.get("cuisine", []),
           "keywords": r.get("keywords", []), "image": [], "imageUploaded": False,
           "userCreated": True, "dateAdded": now, "dateModified": now,
           "recipeIngredient": [ingredient(l) for l in r["ingredients"]],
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
