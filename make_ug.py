"""Turns the source of TierTagger (https://github.com/uku3lig/TierTagger, MPL-2.0) into UG Tiers.

Usage: python3 make_ug.py <folder with the TierTagger source>
It works for the branches 1.21.11, 26.1, 26.2, 26.3 and 26.4.
"""
import json
import os
import re
import shutil
import sys
from pathlib import Path

TIER_LIST_URL = "http://78.154.103.9:17140"

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve()
TEXT_FILES = {".java", ".json", ".kts", ".kt", ".properties"}

# Icons, by the letter the mod draws them with. These point to Minecraft's own item pictures.
ICONS = {
    "\uEC01": "minecraft:item/diamond_axe.png",         # axe
    "\uEC02": "minecraft:item/mace.png",                # mace
    "\uEC03": "minecraft:item/netherite_helmet.png",    # nethpot
    "\uEC04": "ugtiers:healing_potion.png",             # diapot
    "\uEC05": "minecraft:item/ender_pearl.png",         # smp
    "\uEC06": "minecraft:item/diamond_sword.png",       # sword
    "\uEC07": "minecraft:item/lava_bucket.png",         # uhc
    "\uEC08": "minecraft:item/end_crystal.png",         # cpvp
    "\uEC09": "minecraft:item/diamond_spear.png",       # spearmace
    "\uED01": "minecraft:item/clock_00.png",            # the rest are only used by SubTiers
    "\uED02": "minecraft:item/bow.png",
    "\uED03": "minecraft:item/creeper_banner_pattern.png",
    "\uED04": "minecraft:item/fermented_spider_eye.png",
    "\uED05": "minecraft:item/diamond.png",
    "\uED06": "minecraft:item/diamond_chestplate.png",  # diasmp
    "\uED07": "minecraft:item/elytra.png",
    "\uED08": "minecraft:item/compass_00.png",
    "\uED09": "minecraft:item/tnt_minecart.png",        # cart
    "\uED10": "minecraft:item/golden_apple.png",
    "\uED11": "minecraft:item/sugar.png",
    "\uED12": "minecraft:item/trident.png",
}
LOGOS = {"\uEE01": "minecraft:item/name_tag.png", "\uEE02": "minecraft:item/name_tag.png", "\uEE03": "ugtiers:ug.png"}


def find(name):
    found = [p for p in ROOT.rglob(name) if "build" not in p.relative_to(ROOT).parts]
    if len(found) != 1:
        sys.exit(f"Expected one {name}, found {len(found)}")
    return found[0]


def edit(path, *changes):
    """Makes each change exactly once, and stops if the original code looks different."""
    text = path.read_text(encoding="utf-8")
    for old, new in changes:
        text, count = re.subn(old, lambda _: new, text)
        if count != 1:
            sys.exit(f"{path.name}: expected 1 match for {old!r}, found {count}")
    path.write_text(text, encoding="utf-8")


# 1. The project: only the Fabric version is built.
settings = find("settings.gradle.kts")
if "include(" in settings.read_text(encoding="utf-8"):
    edit(settings, (r'include\("common", "fabric", "neoforge"\)', 'include("common", "fabric")'))
    shutil.rmtree(ROOT / "neoforge")

# 2. Names, so the mod can be installed next to the original one.
for path in list(ROOT.rglob("*")):
    if not path.is_file() or path.suffix not in TEXT_FILES or ".git" in path.parts:
        continue
    text = path.read_text(encoding="utf-8")
    new = re.sub(r"com\.kevin\.tiertagger|net\.uku3lig\.tiertagger", "net.ugtiers.tagger", text)
    new = re.sub(r"tier-tagger|tiertagger", "ugtiers", new)
    new = new.replace("TierTagger.mixins.json", "UGTiers.mixins.json")
    if path.suffix == ".java":
        # Letters of its own for the icons, so they don't clash with the original mod's icons.
        new = re.sub(r"\\uE([789])(\d\d)", lambda m: "\\uE" + {"7": "C", "8": "D", "9": "E"}[m[1]] + m[2], new)
    if new != text:
        path.write_text(new, encoding="utf-8")

for old, new in (("com/kevin/tiertagger", "net/ugtiers/tagger"), ("net/uku3lig/tiertagger", "net/ugtiers/tagger")):
    for folder in [p for p in ROOT.rglob(old) if p.is_dir()]:
        target = Path(str(folder)[: -len(old)]) / new
        target.parent.mkdir(parents=True, exist_ok=True)
        folder.rename(target)
mixins = find("TierTagger.mixins.json")
mixins.rename(mixins.with_name("UGTiers.mixins.json"))

# 3. UG Tiers in the list of tier lists, selected by default.
edit(find("TierList.java"),
     (r'    MCTIERS\(', f'    UG("UG Tiers", "{TIER_LIST_URL}", \'\\uEE03\'),\n    MCTIERS('))
edit(find("TierTaggerConfig.java"),
     (r"private String apiUrl = [^;]+;", f'private String apiUrl = "{TIER_LIST_URL}";'))
edit(find("TTConfigScreen.java"), (r'"TierTagger Config"', '"UG Tiers Config"'))

# 4. The bot sends SpearMace with the id "trident", because the original mod has an icon for that.
edit(find("GameMode.java"),
     (r"case \"trident\" -> Pair\.of\('\\uED12', TextColor\.fromRgb\(0x579b8c\)\);",
      "case \"trident\" -> Pair.of(this.title.toLowerCase(java.util.Locale.ROOT).contains(\"spear\") ? '\\uEC09' : '\\uED12', TextColor.fromRgb(0x579b8c));"))

# 5. The original's update check would tell players to download the original mod.
edit(find("TierTagger.java"), (r"\n        checkForUpdates\(\);", ""))

# 6. Pictures. The original's icons may not be used in a fork, so none of them are kept.
assets = find("icon.png").parent
if assets.name != "ugtiers":
    assets = assets.rename(assets.with_name("ugtiers"))
shutil.rmtree(assets / "textures")
shutil.copytree(HERE / "assets" / "textures", assets / "textures")
shutil.copy(HERE / "assets" / "icon.png", assets / "icon.png")
font = {"providers": [{"type": "bitmap", "file": file, "ascent": 8, "height": 8, "chars": [letter]} for letter, file in ICONS.items()]
        + [{"type": "bitmap", "file": file, "ascent": 10, "height": 12, "chars": [letter]} for letter, file in LOGOS.items()]}
find("default.json").write_text(json.dumps(font, indent=2), encoding="utf-8")

# 7. Texts and credits.
lang = find("en_us.json")
lang.write_text(lang.read_text(encoding="utf-8").replace("TierTagger", "UG Tiers"), encoding="utf-8")
info_file = find("fabric.mod.json")
info = json.loads(info_file.read_text(encoding="utf-8"))
info["name"] = "UG Tiers"
info["description"] = "Shows UG tiers next to player names. A fork of TierTagger by uku and netiyiy."
info["authors"] = ["UG Tiers", *info["authors"]]
repository = os.environ.get("GITHUB_REPOSITORY")
info["contact"] = {"sources": f"https://github.com/{repository}" if repository else "https://github.com/uku3lig/TierTagger"}
info_file.write_text(json.dumps(info, indent=2), encoding="utf-8")

print("UG Tiers source is ready in", ROOT)
