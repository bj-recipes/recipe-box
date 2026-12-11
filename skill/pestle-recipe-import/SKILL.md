---
name: "pestle-recipe-import"
description: "Turn recipe photos, cookbook pages, pasted text or links into Pestle recipes in the Recipe Box house style: publish them to the shared Recipe Box site and feed, with .pestle files for the Mac app."
---

# Pestle recipe import (Recipe Box house style)

Turn each recipe into a spec in the house style below and publish it to the **Recipe Box**: a
GitHub Pages site with one page per recipe and an RSS feed that Pestle follows. From any phone,
anywhere, a recipe imports into Pestle in one tap (share its link to Pestle, or save it from
the feed), and the Pestle Household shares it between the two cooks. Each recipe also gets
a `.pestle` file for the Pestle Mac app. Pestle has no public spec; the .pestle format was worked
out from real Pestle data.

## One-time setup: the user's Pestle IDs
Each exported recipe carries the account's `posterId` and a `postDeviceUUID`. Both are set in
the script below (taken from the user's export of Dec 10, 2026). If imports start failing after
a new device or account, ask for a fresh export from the Pestle Mac app and update them.

## Steps
1. **Read the source.** Cookbook photo, screenshot, pasted text or URL (fetch it). Read every
   page; a recipe can span several. If a line is cut off or unreadable, or the recipe points to
   another page ("see page 12"), ask. Never guess an amount.
2. **Write a spec JSON per recipe** in the house style (shape below).
3. **Build and check:** `python3 -I make_pestle.py spec.json "out/<Recipe Name>.pestle"`
   (or run `build.py` in the Recipe Box repo, which does the same for every recipe).
   The script prints each ingredient with the amounts and units it marked, then the step
   sections. Check every quantity and unit lines up with its text, and that no amounts are
   left in the steps, before sending.
4. **Publish to the Recipe Box** (details below): add the spec (and photo, if any) to the repo,
   run `build.py`, commit and push. Reply with the recipe's link so the user can long-press it,
   tap Share, then Pestle. Send the `.pestle` file only if asked: it imports only in the
   **Pestle Mac app** (the iPhone app sends every opened file to its Paprika importer and fails
   with "unable to open the Paprika file", even for Pestle's own exports).
5. **Report** what you asked about, converted, estimated or left out.

## Recipe Box (GitHub Pages)
- Repo: `bj-recipes/recipe-box` (a separate GitHub organization, kept off the user's own
  account). Attach it with add_repo (push access), clone it, work on `main`. Pull before
  editing: the users also commit from the GitHub app, and a workflow commits rebuilds.
- Site: https://bj-recipes.github.io/recipe-box/oh8otrqpsp3n/ (unlisted random path; robots
  blocked, pages noindex). Feed: `.../oh8otrqpsp3n/feed.xml`. Recipe page:
  `.../oh8otrqpsp3n/r/<slug>/`, slug = title lowercased, non-alphanumerics as `-`.
- To add a recipe: write `recipes/<slug>.json` (the spec, plus `"added": "YYYY-MM-DD"`), run
  `python3 -I build.py` (needs Pillow and pillow-heif), check the recipe count it prints, then
  commit everything and `git -c push.negotiate=true push origin main`. Pages updates in a
  minute or two.
- **Auto-rebuild:** `.github/workflows/build.yml` runs `build.py` and commits the result whenever
  `recipes/`, `images/` or the scripts change, so the users can add or edit recipes and photos
  from the GitHub app. The repo uses SHA-256 objects: `actions/checkout` can't read it, so the
  workflow clones with plain `git clone`. If a rebuild fails, check the Actions runs with
  `gh api repos/bj-recipes/recipe-box/actions/runs`.
- **Photos:** `"image": "images/<file>"` in the spec (JPEG or iPhone HEIC); `build.py` shrinks
  it and puts it on the page, the index, the feed and the recipe data, so Pestle imports it.
  Every recipe gets a dish photo when the source has one, so it looks like the intended dish:
  - **Cookbook pages and screenshots** (books, e-books, social posts, recipe cards): crop just the
    dish photo (no text, page edges or fingers) from the image file and save it as
    `images/<slug>.jpg`.
  - **Web recipes:** download the page's main dish photo (its `og:image`, or the `image` in its
    Recipe JSON-LD) and save it as `images/<slug>.jpg`. Never point the spec at the other
    site's URL. If the download is blocked, ask the user to send the photo.
  - Set `"image"` and `"photo_credit"` in the spec: the credit names where the photo is from
    ("Book Title", or the site's name). `build.py` shows it under the photo, linked to the
    source when that is a URL. When the source is unknown, leave `photo_credit` out and still
    add the photo.
  - The users' own dish photos replace it when sent. A photo sent later is added by editing
    the spec.
  - This is the two users' private household recipe box: unlisted, not indexed, not commercial.
    They have chosen to include credited source photos for their own reference and handle any
    takedown request themselves (remove the image and its spec field). Add the photo without
    asking again.
- **Feed icon:** `icon.png` at the repo root (512 px), copied into the site by `build.py` and
  named in the feed's `<image>` and as the pages' favicon. Pestle refreshes it only when the
  feed is removed and added again.
- The repo keeps its own copy of `make_pestle.py`; when you change the script in this skill,
  copy it into the repo too.
- The site is public (only the path is secret): keep names and other personal details out of
  specs, notes, commit messages and the README unless the users put them there.
- If a push is refused, the Claude GitHub App needs installing on the bj-recipes organization
  (github.com/apps/claude/installations/select_target); tell the user.
- The old Claude-artifact "Recipe Box" index page is retired; don't update it.

## Spec JSON shape
```json
{
  "title": "Lamb Meatballs with Couscous",
  "description": "Start 30 minutes ahead: soak the apricots. One line saying what the dish is.",
  "plan_ahead": ["Soak the apricots in the vinegar, at least 30 minutes."],
  "servings": "4",
  "prep": 45, "cook": 20, "total": 65,
  "ingredients": ["Meatballs:", ["1 lb ground lamb", "ground lamb"],
                  ["1 1/2 tsp kosher salt", "kosher salt"], "Couscous:",
                  ["2 fl oz olive oil", "olive oil"]],
  "steps": ["Food Prep:", "Mince the garlic.", "Cook:", "Meatballs: Heat the olive oil ...",
            "Serve:", "Spoon the couscous onto plates ..."],
  "notes": "Plan ahead:\n* Soak the apricots in the vinegar, at least 30 minutes.\n\n* Prep time estimated (source gave none).\n* Converted from cups: flour.",
  "source": "Book Title, p. 169",
  "category": ["dinner"], "cuisine": ["moroccan"], "keywords": ["weeknight"]
}
```
- An ingredient is a pair `[text, short clean name]`; a group header is a bare string ending in `:`.
- A step line ending in `:` starts a section. Write the headers bare: the script adds the timing
  ("Food Prep (45 ± 10 min)", "Cook (20 ± 5 min)") from `prep` and `cook`.
- `prep`, `cook`, `total` are whole minutes; `servings` is optional text.
- `plan_ahead` (optional): one short line per wait or make-ahead task, saying what to start and
  how long it takes (see Plan ahead).

## House style
Follow it for every recipe.

### Source fidelity
- Keep every amount, time, temperature and pan size from the source.
- Keep the source's cook times. Always estimate prep time yourself (see Times), because most
  sources leave it out or understate it.

### Ingredients (one line each)
- Keep the source's ingredients and quantities; only the units change (see Units).
- Group with a header line that ends in a colon: "Sauce:".
- Amount first, then the ingredient: "8 fl oz whole milk", "4 1/4 oz all-purpose flour".
- Cans and packages as "1 (14-oz) can crushed tomatoes", not "One (...)".
- If an amount appears only in the steps (often water), add it as an ingredient line.
- Order the list to match the order of first use, within each group.

### Units (US only; no metric pairs: Pestle converts to metric itself)
- Liquids, 2 fl oz (1/4 cup) and up: fl oz ("12 fl oz chicken stock"). Over 32 fl oz: quarts.
- Dry goods measured in bulk (flour, sugar, pasta, rice, grains, nuts, chocolate, cheese,
  butter, oats, cocoa): oz by weight. Whole and half pounds as lb ("1 lb spaghetti",
  "1 1/2 lb"); otherwise oz ("20 oz"). Round to the nearest 1/4 oz, as fractions.
- Under 1/4 cup, for anything: tbsp and tsp (spices, salt, leaveners, extracts, oil for a pan).
- Keep cups for loose or chopped things where the amount is approximate: herbs, leafy greens,
  diced vegetables, berries, ice. Keep counts for things bought by the piece: "1 medium onion",
  "3 cloves garlic", "2 large eggs".
- fl oz is volume, oz is weight. Never convert dry cups at 8 oz per cup.
- Converting: from grams when the source gives them (28.35 g = 1 oz). From cups for dry goods,
  use these weights per cup: all-purpose or bread flour 4 1/4 oz, granulated sugar 7 oz, packed
  brown sugar 7 1/2 oz, confectioners' sugar 4 oz, chocolate chips 6 oz, chopped walnuts 4 oz,
  rolled oats 3 1/8 oz, butter 8 oz (1 stick = 4 oz), long-grain rice 7 oz, cocoa 3 oz, sliced
  almonds 3 oz. For anything not listed, keep the cup measure rather than guess.
- When you converted from cups, add a note bullet naming those lines: "* Converted from cups:
  flour, sugar."
- Butter: "4 oz (1 stick) unsalted butter".
- Fractions as "1 1/2" or "1/4" with a slash, never decimals or ½-style characters.

### Steps (one line each)
- Rewrite them in your own words, short and clear. Keep every time and temperature.
- No ingredient amounts in steps. Pestle's unit converter changes the ingredient list but not
  step text, so amounts in steps end up in different units from the list. Name the ingredient
  instead: "the olive oil", "the salt". If one ingredient is used in more than one place, give
  it one ingredient line per use, in the right group ("2 fl oz olive oil" under Couscous,
  "1 tbsp olive oil" under Meatballs), and refer to it by group or role ("the sauce mint",
  "the remaining oil"). Counts are fine ("shape 16 meatballs"), as are times, temperatures
  and pan sizes.
- Sections, always in this order: "Food Prep:" then "Cook:" then "Serve:" (leave out Serve if
  serving is one plain line; put it at the end of Cook instead).
- **Food Prep** (always first) gets everything that can be done before the heat goes on, one
  step per task, in the order to do them:
  1. Long lead times first: start soaks, marinades and thawing; take butter or eggs out to come
     to room temperature.
  2. Knife work, one step per ingredient or batch: "Mince the garlic.", "Shell the peas."
  3. Bowls of things that go in together, only when it saves work: three or more ingredients
     added at the same moment, or ingredients that must be mixed before they go in (egg whisked
     with oil). One step that names the bowl: "Meatball seasoning: In a small bowl, combine the
     chopped scallions, mint, cumin, salt and breadcrumbs." Later steps use the bowl's name.
     Don't pre-measure anything poured or sprinkled straight in at its step: oil or butter for
     the pan, salt and pepper to taste, water, stock, a splash of wine, one or two ingredients
     added together. Those go in from the bottle in the Cook step.
  4. Small jobs that can wait: juice the lemon, whisk the egg, boil the kettle.
  Where the source hides prep inside cooking ("add the diced onion"), move it here.
- **Cook:** the heat-on steps in order. Preheat the oven as the first Cook step, or as the last
  Food Prep step if prep ends within ~20 minutes of the oven being needed. Lead each step with
  a short label for the component when there's more than one: "Yogurt sauce: ...".
- **Serve:** resting, assembling, plating, garnishing.
- One action, or one short run of linked actions, per step. Put each step's done-cue in it:
  "until golden, 4 to 5 minutes". Call out overlap: "While the pasta cooks, ...".
- Batch identical prep: when several components need the same ingredient prepped the same way,
  do it once and split the result where it's used. Keep separate ingredient lines per component.
- Long waits get their own step, written so Pestle shows a "Heads up" warning: one of the verbs
  refrigerate, marinate, brine, soak, proof or rest, plus a duration in hours or days, or
  "overnight": "Chill: Refrigerate the dough for 2 hours." Write "refrigerate", not "chill";
  "proof", not just "rise". Pestle ignores waits in minutes, so write 60 minutes or more as
  hours with decimals: "1.5 hours" (Pestle reads "1 1/2 hours" as 2).
- Leave out headnote stories and anecdotes.

### Times (whole minutes)
- prep: your estimate of hands-on prep at an ordinary home pace: everything in Food Prep, plus
  hands-on work that isn't cooking (shaping, rolling). Rough guide: dice an onion 3 min, mince
  3 garlic cloves 2 min, chop a bunch of herbs 2 min, trim and cut 1 1/2 lb chicken 6 min,
  measure each dry ingredient 1 min. Round up to 5 min.
- cook: the source's stove/oven time.
- prep is hands-on work only: waits never count in it.
- total: start to table: prep + cook + every wait (resting, chilling, rising, soaking,
  marinating, cooling). Count overlap once: preheating runs during Food Prep, and a wait that
  runs while you do other work isn't added again.
- Add a note bullet saying what you estimated: "* Prep time estimated (source gave none)." or
  "* Prep time estimated; the source said 10 min."

### Plan ahead
Waits that must start before cooking are easy to miss in the steps, and prep time doesn't show
them. Warn about them up front:
- Every passive wait of 15 minutes or more that comes before serving goes in `plan_ahead`:
  soaking, resting, marinating, chilling, rising, cooling to room temperature, bringing butter
  or eggs to room temperature, thawing, and overnight or multi-day waits. One line each, saying
  what to start and how long: "Soak the sliced scallions in ice water, 20 minutes."
- Leave out waits during cooking that overlap with other work (a 5-minute sear, simmering while
  you do something else).
- Make the first sentence of `description` a callout using the longest lead time: "Start 30
  minutes ahead: soak the apricots and scallions and make the yogurt sauce." For overnight or
  multi-day waits: "Start the night before: ..." or "Start 2 days ahead: ...". Pestle has no
  callout field, so the description is the only place every Pestle view shows it.
- Start `notes` with a "Plan ahead:" line followed by the `plan_ahead` items as "* " bullets,
  then a blank line before the other notes, so it's in Pestle's notes too. (make_pestle.py adds
  this block itself if the notes lack it. The Recipe Box page shows it as a box under the
  description and again at the top of the page's Notes, which `build.py` marks up like the WP
  Recipe Maker and Tasty Recipes plugins: Pestle reads a web recipe's notes from that markup,
  not from the JSON-LD, which has no notes field.)
- Waits of an hour or more also keep their own "Heads up" step (see Steps).

### Other fields
- description: one line saying what the dish is, after the Plan ahead callout if there is one.
- notes: tips as short "* " bullets, one per line. The script adds "Source: ..." at the end.
- source: "<Book title>, p. <N>" for books, or the URL for web recipes. Use what the material
  shows (a running header, a title, the URL) or what the user says. If there's no book title,
  page or source at all, don't ask and don't hold the recipe back: leave `source` out, add the
  note "* Source unknown.", and publish it with its photo as usual. Missing source details are
  never a reason to ask; only unreadable amounts are.
- servings: a number as text ("4"). Non-serving yields ("1 liter") go in the description.
- category, cuisine, keywords: short lowercase tags. Don't invent cook times the source lacks.
- image (Recipe Box only): repo path of the dish photo, `images/<file>`.
- photo_credit (Recipe Box only): where the photo is from, when it isn't the users' own.

## make_pestle.py
Write this file into the working directory if it isn't there.
```python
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

def recipe(r):
    now, k = added(r), slug(r)
    note = r.get("notes", "").strip()
    plan = r.get("plan_ahead") or []
    if plan and not note.startswith("Plan ahead:"):
        note = "Plan ahead:\n" + "\n".join("* " + p for p in plan) + ("\n\n" + note if note else "")
    if r.get("source"):
        note = (note + "\n\n" if note else "") + "Source: " + r["source"]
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
```

## Format facts
- The top level is a JSON array, even for one recipe, written compactly like Pestle's own
  exports. One recipe per file unless asked.
- Every recipe carries a `postDeviceUUID` key (null when unknown). Group-header ingredients
  have no `name`. Fields are written in the same order as Pestle's export.
- Confirmed working (Dec 2026): a Flour Tortillas file built by this script imported in the
  Pestle Mac app.
- Each ingredient keeps the raw `text`. `matches` marks quantities and units as `[start, length]`
  ranges into that text. A mixed number ("1 1/2") is one quantity (1.5) over its whole span.
  A number with a unit is always marked; a bare number only at the start of the line. A range
  ("3 to 4 lb", "2-3 cloves") is one quantity at its midpoint over the whole span, as Pestle
  stores it.
- Unit names Pestle stores: `cup, tbsp, tsp, fl oz, oz, lb, g, mL, clove, stick`. Quarts get a
  quantity with no unit.
- Instructions are sections (`@type` 0) holding steps. Pestle shows section names when there
  are two or more. Single-section recipes use step `@type` 1; multi-section ones use 2 with
  `processed: false` sections (the script handles this).
- `prepTime`, `cookTime`, `totalTime` are ISO durations (`PT45M`); `recipeYield` is `"4.0"`.
- If an import fails, first check it was done in the Mac app. Then ask for a screenshot,
  compare against a fresh export from the user's own Pestle, and adjust the script.