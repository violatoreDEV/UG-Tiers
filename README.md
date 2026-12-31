# UG Tiers

A Minecraft mod that shows UG tiers next to player names and in the tab list.

## Install

1. Download the file for your Minecraft version from **Releases**.
2. Put it in your `mods` folder, together with [Fabric API](https://modrinth.com/mod/fabric-api) and [ukulib](https://modrinth.com/mod/ukulib).
3. Remove the original Tier Tagger, or keep it to see both tier lists at once.

You can switch between UG Tiers, MCTiers and SubTiers in the mod's settings, under **Tierlists**.

## Credits

UG Tiers is a fork of [TierTagger](https://github.com/uku3lig/TierTagger) by uku, originally created by netiyiy.
It is licensed under [MPL-2.0](LICENSE), like the original.
The item icons are Minecraft's own textures, loaded from the game. The original mod's icons are not included.

## How it is built

`make_ug.py` turns the original source into UG Tiers, and `.github/workflows/build.yml` builds it for each Minecraft version.
To change the tier list address, edit `TIER_LIST_URL` in `make_ug.py`.
