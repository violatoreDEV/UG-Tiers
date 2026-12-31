# UG Tiers

A Minecraft mod that shows UG tiers next to player names and in the tab list.

## Install

1. Download the file for your Minecraft version from **Releases**.
2. Put it in your `mods` folder, together with [Fabric API](https://modrinth.com/mod/fabric-api) and [ukulib](https://modrinth.com/mod/ukulib).
3. Remove the original Tier Tagger, or keep it to see both tier lists at once.

## Settings

- **Tier List**: show UG Tiers, MCTiers or SubTiers.
- **Gamemode**: the kit whose tier you want to see. Players without a tier in that kit show nothing. **Highest tier** shows everyone's best kit.
- **Search Player**: see a player's tiers on all three lists.

New results show within about 5 minutes. Press **Clear Tiers Cache** to see them right away.

## Credits

UG Tiers is a fork of [TierTagger](https://github.com/uku3lig/TierTagger) by uku, originally created by netiyiy.
It is licensed under [MPL-2.0](LICENSE), like the original.
The kit icons are Minecraft's own items, shown from the game. Only the healing potion and the logo are our own pictures. The original mod's icons are not included.

## How it is built

`make_ug.py` turns the original source into UG Tiers, using the classes in `java/`, and `.github/workflows/build.yml` builds it for each Minecraft version.
To change the tier list address, edit `TIER_LIST_URL` in `make_ug.py`.
