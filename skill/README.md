# Recipe Box skill for Claude

This folder holds the `pestle-recipe-import` skill that writes recipes in the Recipe Box house
style and publishes them to this repository's site and Pestle feed.

## Setup (once)

1. Accept the invite to the `bj-recipes` GitHub organization.
2. In Claude, connect GitHub (Settings → Connectors) with your own GitHub account.
3. Add the skill: download `pestle-recipe-import.skill` from this folder and add it as a skill
   in Claude, or give Claude this folder's link and ask it to set the skill up.

## Use

Send Claude a cookbook photo, screenshot, pasted recipe or link, and ask it to add the recipe
to the Recipe Box. Claude replies with the recipe's link: long-press it, tap Share, then
Pestle. It also appears in the Recipe Box feed in Pestle.
