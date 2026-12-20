---
name: "pestle-recipe-import"
description: "Turn recipe photos, cookbook pages, pasted text or links into Pestle recipes in the Recipe Box house style: publish them to the shared Recipe Box site and feed, with .pestle files for the Mac app."
---

# Pestle recipe import (Recipe Box house style)

Turn each recipe into a spec in the house style below and publish it to the **Recipe Box**: a
GitHub Pages site with one page per recipe and an RSS feed that Pestle follows. From any phone,
anywhere, a recipe imports into Pestle in one tap (share its link to Pestle, or save it from
the feed), and the Pestle Household shares it between the two cooks.

**The link is the main import path**: it is the only one that brings the photo, and the page is
marked up so Pestle also picks up the ingredient groups and the notes. Each recipe also gets a
`.pestle` file as a backup for the Pestle Mac app. Pestle has no public spec; the .pestle format
and the page markup were worked out from real Pestle imports.

## One-time setup: the user's Pestle IDs
Each exported recipe carries the account's `posterId` and a `postDeviceUUID`. Both are set in
the script below (taken from the user's export of Dec 10, 2026). If imports start failing after
a new device or account, ask for a fresh export from the Pestle Mac app and update them.

## Steps
1. **Check the skill is current, before any recipe.** Attach and pull the Recipe Box repo
   (below), then compare its `skill/pestle-recipe-import/SKILL.md` with the saved skill (the
   copy under `/root/.claude/skills/synced/*/pestle-recipe-import/SKILL.md`, or the text loaded
   for this run): `diff` them. If they match, go on. If the repo's copy is newer, propose it as
   an update with `propose_skills` (kind improvement, the repo file as the full `skillMd`), say
   in one line what changed, and follow the repo version for this recipe without waiting on
   the card. If the saved copy has something the repo lacks, copy it into the repo (and its
   script into `make_pestle.py`), commit and push before going on.
2. **Read the source.** Cookbook photo, screenshot, pasted text or URL (fetch it). Read every
   page; a recipe can span several. If a line is cut off or unreadable, or the recipe points to
   another page ("see page 12"), ask. When the source simply gives no amount for an ingredient
   that needs one (a video, a caption, "add the broth"), estimate it (see Estimated amounts).
3. **Write a spec JSON per recipe** in the house style (shape below).
4. **Build and check:** `python3 -I make_pestle.py spec.json "out/<Recipe Name>.pestle"`
   (or run `build.py` in the Recipe Box repo, which does the same for every recipe).
   The script prints each ingredient with the amounts and units it marked, the step sections,
   then warnings. Fix every warning before publishing:
   - `AMOUNT IN STEP`: move the amount to the ingredient list (see Steps).
   - `UNIT?`: fl oz outside a drink, quarts that aren't whole, or metric outside baking ingredient lines (see Units).
   - `LINK?`: a step word Pestle will link to an ingredient. If the step means that
     ingredient, leave it; if not, reword (see Ingredient links).
5. **Publish to the Recipe Box** (details below): add the spec (and photo and source files, if
   any) to the repo,
   run `build.py`, commit and push. Reply with the recipe's link so the user can long-press it,
   tap Share, then Pestle. Send the `.pestle` file only if asked: it imports only in the
   **Pestle Mac app** (the iPhone app sends every opened file to its Paprika importer and fails
   with "unable to open the Paprika file", even for Pestle's own exports), and it has no photo.
6. **Report** what you asked about, converted, estimated or left out.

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
- **What Pestle reads from a page:** title, description, times, servings, ingredients, steps
  with their section names, and the photo come from the page's schema.org Recipe JSON-LD.
  Ingredient group headers and notes have no JSON-LD field, so `build.py` also writes them in
  the HTML markup of the WP Recipe Maker and Tasty Recipes plugins, which Pestle reads. Notes
  use WP Recipe Maker's own layout: each paragraph in a `display:block` span, with an empty one
  between (`NOTES_STYLE = "span"`); in a Dec 2026 test it was the layout that kept the bullets
  and blank lines in Pestle. `build.py` and `make_pestle.py` share one notes builder
  (`note_blocks`), so both import paths get the same notes. Don't change that markup without
  re-testing an import on the phone.
- **Auto-rebuild:** `.github/workflows/build.yml` runs `build.py` and commits the result whenever
  `recipes/`, `images/`, `sources/` or the scripts change, so the users can add or edit recipes and photos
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
    site's URL. If the download is blocked, use a stand-in (next bullet) rather than asking.
  - **No photo provided** (the source has no dish photo, or it can't be downloaded): find a
    matching one online. Only in this case; a photo from the source or the users always wins.
    1. Search Unsplash's free photos in Chrome (`unsplash.com/s/photos/<dish>?license=free`;
       its `/napi` API needs a login, so read the results page). Read each result's `alt`
       and photo link; open the best few and read the page's `og:image` (an
       `images.unsplash.com/photo-...` URL, drop the query string), the photographer's name,
       and the title ("Free Photo", not Unsplash+).
    2. Download from the workspace shell, which can reach `images.unsplash.com`:
       `curl -s -o images/<slug>.jpg "https://images.unsplash.com/photo-<id>?w=1600&fm=jpg&q=85"`.
       Shrink a few candidates to a contact sheet and look at them: pick the one closest to the
       finished dish (same kind of dish, pasta shape, topping, color). If nothing is close,
       leave the photo out and say so rather than use a misleading one.
    3. Set `"photo_credit": "<Photographer> on Unsplash"` and `"photo_stand_in": true`. The
       credit is plain text with no link: the photo is a copy kept in the repo, so it stays
       even if the original is removed from the site. Add a note:
       "* Photo is a stand-in found online (the source had none); <how it differs>."
    4. Other sites (Wikimedia Commons, food blogs) only when Unsplash has nothing close and the
       file downloads from the shell; credit the photographer and site the same way. The
       Commons API answered 429 from the workspace in Dec 2026.
  - Set `"image"` and `"photo_credit"` in the spec: the credit names where the photo is from
    ("Book Title", or the site's name). `build.py` shows it under the photo, linked to the
    source when that is a URL (plain text for stand-ins). When the source is unknown, leave `photo_credit` out and still
    add the photo.
  - The users' own dish photos replace it when sent. A photo sent later is added by editing
    the spec.
  - This is the two users' private household recipe box: unlisted, not indexed, not commercial.
    They have chosen to include credited source and stand-in photos for their own reference and
    take down any photo or source file its owner asks them to (remove the file and its `image`,
    `photo_credit`, `photo_stand_in` or `source_files` entry, then rebuild). Add the photo without
    asking again.
- **Source files:** when the users send pictures or documents of a recipe (screenshots, photos
  of cookbook pages, PDFs), keep the originals with the recipe: save them in `sources/` as
  `<slug>.pdf`, or `<slug>-1.jpg`, `<slug>-2.jpg` in page order, and list them in the spec's
  `"source_files"`. `build.py` copies them next to the page and links them under the notes
  ("Original source: PDF" or "page 1 · page 2"). Screen recordings and other videos are kept
  too, re-encoded small (`ffmpeg -c:v libx264 -preset veryfast -crf 28 -c:a aac -b:a 64k
  -movflags +faststart sources/<slug>.mp4`) and linked as "video". For a video, read the
  frames (one per second on a contact sheet) and transcribe the audio (faster-whisper
  `small.en`, passing the audio as a numpy array); take the dish photo from the clearest
  frame of the finished dish. First crop out anything personal: the user's
  own profile picture, comment boxes, status bars and other people's comments; keep only the
  recipe. A recipe from a link or pasted text gets none. A dish photo cropped from a source file
  still goes in `images/` as usual.
- **Feed icon:** `icon.png` at the repo root (512 px), copied into the site by `build.py` and
  named in the feed's `<image>` and as the pages' favicon. Pestle refreshes it only when the
  feed is removed and added again.
- The repo keeps its own copy of `make_pestle.py` (which `build.py` imports) and of this skill
  in `skill/`; when you change either, update both copies.
- The site is public (only the path is secret): keep names and other personal details out of
  specs, notes, commit messages and the README unless the users put them there.
- If a push is refused, the Claude GitHub App needs installing on the bj-recipes organization
  (github.com/apps/claude/installations/select_target); tell the user.
- A house-style change applies to every recipe: when the rules change, update the existing
  specs too, not only new ones.

## Source notes: America's Test Kitchen (americastestkitchen.com)
- WebFetch reads the whole recipe even though the page says "This is a members' feature"
  (that label is for gifting and saving). WebFetch answers with a summary, so ask it for every
  ingredient line, each step's specifics, "Before You Begin", make-ahead or storage notes, and
  anything missing. If it returns only part of a recipe, ask the user for a screenshot.
- Photo: `curl` the page and read its `og:image` (a res.cloudinary.com URL). Replace the
  transformation part (`c_fill,dpr_2.0,f_auto,...,q_auto:low`) with `c_fill,f_jpg,q_auto:good`
  to get a full-size JPEG: `f_auto` can send WebP or AVIF. Credit "America's Test Kitchen".
- Ingredient list gaps: ATK often lists "Salt and pepper" with no amounts and gives the amounts
  in the steps, and the list can leave out something the steps use (broth in White Chicken
  Chili). Read the steps for every amount and give each use its own line. "Divided" means one
  line per use.
- Times: ATK gives one "Time" figure, sometimes "X hours, plus Y cooling", with no prep/cook
  split. Quote it in the prep note ("the source gave 1 hour total") and work out prep, cook and
  total as usual.
- Servings and yields given as a range ("Serves 4 to 6", "32 to 40 pieces"): use the low number
  and add a note with the range.
- "Before You Begin" holds substitutions, equipment and heat-level tips: put them in notes.
  Skip "Why This Recipe Works".
- Make-ahead notes refer to step numbers ("through step 3"): reword them to the action
  ("through shredding the chicken"), since the steps are rewritten.
- Steps often do prep during cooking ("while the chicken browns, pulse the vegetables"): move
  it to Food Prep.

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
                  ["1/4 cup olive oil", "olive oil"]],
  "steps": ["Food Prep:", "Mince the garlic.", "Cook:", "Meatballs: Heat the olive oil ...",
            "Serve:", "Spoon the couscous onto plates ..."],
  "notes": "* Prep time estimated (source gave none).\n* Converted from grams: flour.",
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
- `notes`: one `* ` line per note. Don't add the Plan ahead items, the suggestions, the healthy
  tips or the source to `notes`; the scripts add them.

## House style
Follow it for every recipe.

### Source fidelity
- Keep every amount, time, temperature and pan size from the source. Only the units change
  (see Units).
- Keep the source's cook times. Always estimate prep time yourself (see Times), because most
  sources leave it out or understate it.

### Ingredients (one line each)
- Keep the source's ingredients and quantities.
- Group with a header line that ends in a colon: "Sauce:".
- Amount first, then the ingredient: "1 cup whole milk", "4 1/4 oz all-purpose flour".
- Cans and packages as "1 (14-oz) can crushed tomatoes", not "One (...)".
- If an amount appears only in the steps (often water), add it as an ingredient line.
- Order the list to match the order of first use, within each group.
- **Estimated amounts:** when the source gives no amount for an ingredient that needs one,
  estimate it from standard ratios for that kind of dish (look up a comparable recipe if
  unsure) and mark the line with "(est)" right after the item, before any comma:
  "1 tsp kosher salt (est)", "3 1/2 cups chicken broth (est), plus more as needed". Lines the
  source leaves open on purpose ("to taste", "for dusting", "as needed for coverage") stay as
  they are. End the notes with "* Claude provided estimates where amounts were not available
  (marked "est")." Never estimate a line that is cut off or unreadable: ask instead.
- Keep a second amount the source gives in brackets: "6 cloves garlic, minced (about 2 tbsp)",
  "2 medium onions, chopped (2 cups)".
- Put qualifiers that a step word could collide with after a comma, so they aren't part of the
  name Pestle links: "3 cups chicken broth, low-sodium" (steps say "medium-low").

### Units (US; metric only in baking ingredients; every amount in a unit Pestle's Scale or Convert handles)
The cook thinks in cups, tablespoons and teaspoons. Weights are only for things that need
precision, and baking keeps the source's own measures.
- **Default, liquid or dry: cups, tbsp, tsp.** "1/3 cup lemon juice", "1/2 cup tahini",
  "1 cup rice", "3 cups grated cheddar". Thick, spoonable things (tahini, yogurt, sour cream,
  peanut butter, cream cheese) the same. Under 1/4 cup: tbsp and tsp. An amount between cup
  marks: "1/2 cup plus 2 tbsp", never "5 fl oz".
- **Baking: the source's own measures, exactly as printed.** For baking (bread, cakes, cookies,
  pastry, pancakes and waffles, tortillas and flatbreads, pie and tart crusts, including a crust
  on a savory dish), keep every amount the source gives, grams included, in the source's order:
  "2 1/2 cups (13 3/4 oz / 390 g) whole-wheat flour", "320 g (2 1/4 cups) all-purpose flour",
  "5 tbsp unsalted butter". Don't convert, round, add or drop measures. Only write fractions
  with a slash, units as Pestle names them (cups, tbsp, tsp, oz, lb, g, mL), and temperatures
  in °F. If the source gives a single measure, keep that one. An amount split between two uses
  stays in the source's unit ("4 tbsp" and "1 tbsp" from "5 tablespoons"). Give baking
  recipes a `category` of bread, dessert, cookies, cake or pastry; the check script allows
  grams in their ingredient lines.
- **oz by weight only for precision:** roux and gravy flour, and coffee. Whole and half pounds
  as lb ("1 lb"), otherwise oz ("20 oz"), to the nearest 1/4 oz as fractions.
- **Drinks and cocktails:** fl oz is fine (jiggers are marked in oz).
- **Quarts** only for whole quarts of 2 or more: "2 quarts chicken broth", "3 quarts water".
  Anything else stays in cups: "6 cups water", not "1 1/2 quarts".
- **Bought by weight:** convert to cups where a cup measure is reliable: "8 oz cream cheese" →
  "1 cup cream cheese", shredded cheese at 4 oz per cup ("3 cups grated cheddar (12 oz)").
  Keep the weight for meat and fish ("3 lb chicken", "1 lb ground lamb"), whole produce bought
  by the pound (potatoes, leeks, mushrooms, green beans, kale, spinach by the bag), long pasta
  and boxes of mixed pasta shapes, and blocks like guava paste.
- Butter outside baking: tbsp or cups with the stick count, "4 tbsp (1/2 stick) unsalted
  butter", "1/2 cup (1 stick) butter". In baking, as the source prints it.
- Converting to weights (roux, gravy flour, coffee): from grams when the source gives them (28.35 g = 1 oz).
  From cups, use these weights per cup: all-purpose or bread flour 4 1/4 oz, granulated sugar
  7 oz, packed brown sugar 7 1/2 oz, confectioners' sugar 4 oz, chocolate chips 6 oz, chopped
  walnuts 4 oz, rolled oats 3 1/8 oz, butter 8 oz (1 stick = 4 oz), cocoa 3 oz, sliced almonds
  3 oz. For anything not listed, keep the cup measure rather than guess.
- Converting to cups: from grams or oz, use the same table in reverse, plus: water, milk, broth
  and other thin liquids 8 fl oz per cup, long-grain or medium-grain rice 7 oz, ricotta and
  cream cheese 8 oz, shredded or grated cheese 4 oz, finely grated hard cheese (Parmesan,
  Manchego) 2 oz. Round to the nearest common measure (1/4, 1/3, 1/2, 2/3, 3/4 cup, or
  tbsp under 1/4 cup).
- When you convert, add a note bullet naming those lines: "* Converted from grams: flour,
  sugar." If rounding moved an amount noticeably, say so.
- Fractions as "1 1/2" or "1/4" with a slash, never decimals or ½-style characters.
- No metric outside baking ingredient lines: not in other recipes' ingredients, and never in
  notes, descriptions or steps ("makes about 1 quart",
  not "1 liter"). Temperatures in °F.

### Steps (one line each)
- Rewrite them in your own words, short and clear. Keep every time and temperature.
- No ingredient amounts in steps. Pestle's unit converter changes the ingredient list but not
  step text, so amounts in steps end up in different units from the list. Name the ingredient
  instead: "the olive oil", "the salt". If one ingredient is used in more than one place, give
  it one ingredient line per use, in the right group ("1/4 cup olive oil" under Couscous,
  "1 tbsp olive oil" under Meatballs), and refer to it by group or role ("the sauce mint",
  "the remaining oil"). Counts are fine ("shape 16 meatballs", "the 2 jalapeños"), as are
  times, temperatures and pan sizes.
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

### Ingredient links and timers in steps
Pestle highlights words in steps: a word found in any ingredient's name links to that
ingredient, and a number next to "seconds", "minutes" or "hours" becomes a timer. Write steps
so every highlight is right:
- Don't use a word from one ingredient's name for something else. "Vegetable mix" links to
  vegetable oil, "medium-low" to low-sodium broth, "golden brown" to brown butter, "a heavy
  knife" to heavy cream. Name the bowl or component after what's in it ("Chile mix:",
  "Chiles:"), describe the knife or color another way, or move the ingredient's qualifier after
  a comma in its line (see Ingredients). Section labels count too.
- Shorthand that means the ingredient is fine and wanted: "the chicken", "the poblanos",
  "the broth", "a few unmelted chips".
- Counts of actions aren't durations: "pulse 10 to 12 times", not "10 to 12 one-second
  pulses" (that becomes a 12-second timer). For a range of times Pestle times the higher one;
  that's fine.
- The build prints `LINK?` for words to check; it can't tell meaning, so judge each one.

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
- The scripts put the `plan_ahead` items at the top of the notes under "Plan ahead:"; the page
  also shows them as a box under the description. Don't repeat them in `notes`.
- Waits of an hour or more also keep their own "Heads up" step (see Steps).

### Notes
- In the spec, one `* ` line per note: tips, substitutions, storage, what you estimated or
  converted. Short, one idea each.
- The scripts write them for Pestle as: "Plan ahead:" and its items (if any), then each note,
  then "Claude's suggestions:" and "Healthy tips:" with their items (if any), then "Source: ..." last, every item starting with "• " and a blank line between items. Both
  the page and the .pestle file get exactly this.

### Claude's suggestions
Add `"suggestions"` only when you know a change that would make the dish significantly better;
many recipes need none, so leave the field out rather than pad it. One short line each, at most
two or three, shown after the notes under "Claude's suggestions:". Healthy tips go in their
own field, `"healthy_tips"`, shown under their own heading ("Healthy tip:" or "Healthy tips:"),
so the lines themselves never start with "Healthy tip".
- Technique tips: a step that clearly improves the result (resting, dry-brining, separating,
  chilling, warming, a classic finishing touch), written as a plain, natural sentence ("Salt the
  steaks the night before..."). Don't start them all with "Consider" or any other stock word.
  Skip anything that only nudges the result.
- Healthy tips (`healthy_tips`): only for everyday dishes (chili, soups, weeknight pastas and skillets), a
  swap that keeps a similar flavor and texture but makes the dish fit a weeknight rotation, such
  as 93/7 lean ground beef or half ground turkey, milk for cream where the dish already has body,
  or less oil where it isn't doing work. Never for indulgent or special-occasion food (mac and
  cheese, fried chicken, desserts, holiday dishes): people make those to be rich.
- Don't repeat what the recipe or its notes already say, and don't add amounts to steps.

### Hybrid recipes
When the users ask to compare a recipe with another one and borrow from it ("use the borrowed
tweaks", "make a hybrid"), work the changes into the recipe itself: its ingredients, steps,
times, plan-ahead and description. Don't park them in `suggestions`. Add a first note naming it
a hybrid and listing what came from where, and credit both sources in `source` (the second
with its URL). Either source's dish photo counts as a source photo, so it replaces a stand-in.

### Other fields
- description: one line saying what the dish is, after the Plan ahead callout if there is one.
- source: "<Book title>, p. <N>" for books, or the URL for web recipes. Use what the material
  shows (a running header, a title, the URL) or what the user says. If there's no book title,
  page or source at all, don't ask and don't hold the recipe back: leave `source` out, add the
  note "* Source unknown.", and publish it with its photo as usual. Missing source details are
  never a reason to ask; only unreadable amounts are.
- servings: a number as text ("4"). Non-serving yields ("1 quart") go in the description.
- category, cuisine, keywords: short lowercase tags. Use "drinks" as the category for drinks
  and cocktails (the unit check reads it). Don't invent cook times the source lacks.
- suggestions: optional list of technique tips; healthy_tips: optional list of healthy swaps
  (see Claude's suggestions).
- added_by (Recipe Box only): who added the recipe, "Jensen" or "Brandon". With `added` it
  shows after the source in the notes and in the page footer: "Added by Jensen on Dec 20, 2026".
  It's whoever's Claude is adding it: Jensen and Brandon each use this skill from their own
  Claude account, and both commit as "Claude", so git can't tell them apart. Go by the session's
  user (their name in the profile or memory). Jensen's sessions are Jensen unless he says the
  recipe is Brandon's, and the same the other way. If a session's user is unclear, ask. These
  first names are the users' choice to show on the site.
- modified, modified_by (Recipe Box only): set both whenever you change an existing recipe
  (date as YYYY-MM-DD, and who asked for the change). They show on their own line under the added line:
  "Added by Jensen on Dec 10, 2026" then "Modified by Brandon on Dec 22, 2026". Skip them on the day
  a recipe is added. The same session rule applies as for added_by. In Jensen's
  sessions it's Jensen unless he says the recipe is from Brandon; if a session's user is unclear,
  ask. This is the one name the users chose to show on the site.
- image (Recipe Box only): repo path of the dish photo, `images/<file>`.
- photo_credit (Recipe Box only): where the photo is from, when it isn't the users' own.
- photo_stand_in (Recipe Box only): true for a photo found online rather than from the source;
  its credit shows as plain text.
- source_files (Recipe Box only): repo paths of the original pictures or documents the users
  sent, under `sources/`; the page links them.

## make_pestle.py
Write this file into the working directory if it isn't there. In the Recipe Box repo, use the
repo's copy (`build.py` imports its notes builder).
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
```

## Format facts
- The top level is a JSON array, even for one recipe, written compactly like Pestle's own
  exports. One recipe per file unless asked.
- Every recipe carries a `postDeviceUUID` key (null when unknown). Group-header ingredients
  have no `name`. Fields are written in the same order as Pestle's export.
- Confirmed working (Dec 2026): a Flour Tortillas file built by this script imported in the
  Pestle Mac app; the White Chicken Chili file showed groups, sections and notes correctly.
- Each ingredient keeps the raw `text`. `matches` marks quantities and units as `[start, length]`
  ranges into that text. A mixed number ("1 1/2") is one quantity (1.5) over its whole span.
  A number with a unit is always marked; a bare number only at the start of the line. A range
  ("3 to 4 lb", "2-3 cloves") is one quantity at its midpoint over the whole span, as Pestle
  stores it.
- Unit names Pestle stores: `cup, tbsp, tsp, fl oz, oz, lb, g, mL, clove, stick`. Quarts get a
  quantity with no unit in the .pestle file (Pestle's own link import does read "quarts").
- Instructions are sections (`@type` 0) holding steps. Pestle shows section names when there
  are two or more. Single-section recipes use step `@type` 1; multi-section ones use 2 with
  `processed: false` sections (the script handles this).
- `prepTime`, `cookTime`, `totalTime` are ISO durations (`PT45M`); `recipeYield` is `"4.0"`.
- The `note` field keeps line breaks: the notes come through as separate paragraphs.
- If an import fails, first check it was done in the Mac app. Then ask for a screenshot,
  compare against a fresh export from the user's own Pestle, and adjust the script.
