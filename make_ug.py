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
VERSION = "1.1.0"

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve()
TEXT_FILES = {".java", ".json", ".kts", ".kt", ".properties"}

# Icons, by the letter the mod draws them with. All kit icons are our own drawings (see draw_icons.py),
# so animated or unusual resource packs can't break them.
KITS = {
    "\uEC01": "axe", "\uEC02": "mace", "\uEC03": "nethpot", "\uEC04": "diapot", "\uEC05": "smp", "\uEC06": "sword",
    "\uEC07": "uhc", "\uEC08": "cpvp", "\uEC09": "spear", "\uEC10": "cart", "\uEC11": "diasmp",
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
        text, count = re.subn(old, lambda _: new, text, flags=re.DOTALL)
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
    if new != text:
        path.write_text(new, encoding="utf-8")

for old, new in (("com/kevin/tiertagger", "net/ugtiers/tagger"), ("net/uku3lig/tiertagger", "net/ugtiers/tagger")):
    for folder in [p for p in ROOT.rglob(old) if p.is_dir()]:
        target = Path(str(folder)[: -len(old)]) / new
        target.parent.mkdir(parents=True, exist_ok=True)
        folder.rename(target)
mixins = find("TierTagger.mixins.json")
mixins.rename(mixins.with_name("UGTiers.mixins.json"))

# 3. Our own classes: the tier lists, a fixed list of gamemodes, and tiers kept apart per tier list.
for name in ("TierList.java", "GameMode.java", "TierCache.java"):
    source = (HERE / "java" / name).read_text(encoding="utf-8")
    find(name).write_text(source.replace("@TIER_LIST_URL@", TIER_LIST_URL), encoding="utf-8")

METHOD_END = r"\n    \}\n"
edit(find("TierTaggerConfig.java"),
     (r'private String gameMode = "vanilla";', 'private String gameMode = "highest";'),
     (r"private String apiUrl = [^;]+;", 'private String tierList = "UG";'),
     (r"    public GameMode getGameMode\(\) \{.*?" + METHOD_END, """    public GameMode getGameMode() {
        return TierCache.findMode(this.gameMode).orElse(GameMode.HIGHEST);
    }

    public net.ugtiers.tagger.model.TierList currentTierList() {
        try {
            return net.ugtiers.tagger.model.TierList.valueOf(this.tierList);
        } catch (RuntimeException e) {
            return net.ugtiers.tagger.model.TierList.UG;
        }
    }

    public void selectTierList(net.ugtiers.tagger.model.TierList list) {
        this.tierList = list.name();
        net.ugtiers.tagger.TierTagger.getManager().saveConfig();
    }
"""))

# The gamemode you pick is always the one that shows. "Highest tier" is a choice in the same list.
edit(find("TierTagger.java"),
     (r"    public static Optional<PlayerInfo\.NamedRanking> getPlayerTier\(UUID uuid\) \{.*?" + METHOD_END,
      """    public static Optional<PlayerInfo.NamedRanking> getPlayerTier(UUID uuid) {
        GameMode mode = manager.getConfig().getGameMode();
        boolean showRetired = manager.getConfig().isShowRetired();

        return TierCache.getPlayerRankings(uuid).flatMap(rankings -> {
            if (mode.isHighest()) return PlayerInfo.getHighestRanking(rankings, showRetired);

            return Optional.ofNullable(rankings.get(mode.id()))
                    .filter(ranking -> showRetired || !ranking.retired())
                    .map(ranking -> ranking.asNamed(mode));
        });
    }
"""))

# 4. Lookups say which tier list they use, and an unknown player is not an error.
player_info = find("PlayerInfo.java")
text = player_info.read_text(encoding="utf-8")
for old, new, times in (
    ("(HttpClient client, ", "(HttpClient client, TierList list, ", 3),
    ("TierTagger.getManager().getConfig().getApiUrl() + ", "list.getUrl() + ", 3),
    (".GET().build()", ".timeout(java.time.Duration.ofSeconds(10)).GET().build()", 3),
    ("new TypeToken<Map<String, Ranking>>() {}))", "new TypeToken<Map<String, Ranking>>() {}))\n                .thenApply(list::fixIds)", 1),
    ("TierTagger.GSON.fromJson(s, PlayerInfo.class))", "TierTagger.GSON.fromJson(s, PlayerInfo.class))\n                .thenApply(p -> {\n                    if (p != null) list.fixIds(p.rankings);\n                    return p;\n                })", 2),
    ("getHighestRanking(Map<String, Ranking> rankings)", "getHighestRanking(Map<String, Ranking> rankings, boolean showRetired)", 1),
    (".filter(e -> e.getKey() != null)", ".filter(e -> e.getKey() != null && (showRetired || !e.getValue().retired()))", 1),
    ("getSortedTiers()", "getSortedTiers(TierList list)", 1),
    ("                .map(e -> e.getValue().asNamed(TierCache.findModeOrUgly(e.getKey())))\n                .toList()", "                .map(e -> e.getValue().asNamed(TierCache.findModeIn(list, e.getKey())))\n                .toList()", 1),
    ("return REGION_COLORS.getOrDefault(", "return this.region == null ? 0xffffff : REGION_COLORS.getOrDefault(", 1),
):
    if text.count(old) != times:
        sys.exit(f"PlayerInfo.java: expected {times} of {old!r}, found {text.count(old)}")
    text = text.replace(old, new)
# in order: profile, rankings, search
for empty in ("null", "{}", "null"):
    text = text.replace(".thenApply(HttpResponse::body)", f'.thenApply(r -> r.statusCode() == 404 ? "{empty}" : r.body())', 1)
player_info.write_text(text, encoding="utf-8")

# The settings: the tier list is a setting like the others, instead of buttons on a page of their own.
settings_screen = find("TTConfigScreen.java")
edit(settings_screen,
     (r'"TierTagger Config"', '"UG Tiers Config"'),
     (r'                    new CyclingOption<>\("ugtiers\.config\.gamemode".*?isNone\(\)\),\n',
      '                    new CyclingOption<>("ugtiers.config.tierlist", java.util.List.of(net.ugtiers.tagger.model.TierList.values()), config.currentTierList(), config::selectTierList, net.ugtiers.tagger.model.TierList::label),\n'
      '                    new CyclingOption<>("ugtiers.config.gamemode", TierCache.getGamemodes(), config.getGameMode(), m -> config.setGameMode(m.id()), m -> Component.literal(m.title())),\n'),
     (r'                    CyclingOption\.ofTranslatableEnum\("ugtiers\.config\.highest"[^\n]*\n', ""),
     (r", new TierlistTab\(\)\}|\n *builder\.addTab\([^\n]*new TierlistTab\(\)\);", "@TAB@"),
     (r"    public class TierlistTab .*?(?=    public class ColorsTab)", ""))
text = settings_screen.read_text(encoding="utf-8")
text = text.replace("new ColorsTab()@TAB@", "new ColorsTab()}").replace("@TAB@", "")
if "onOpenApiUrl" in text:
    settings_screen.write_text(text, encoding="utf-8")
    edit(settings_screen,
         (r"    private final String onOpenApiUrl;\n\n", ""),
         (r"        this\.onOpenApiUrl = [^\n]*\n", ""),
         (r"    @Override\n    public void onClose\(\) \{.*?" + METHOD_END + r"\n", ""))
else:
    settings_screen.write_text(text, encoding="utf-8")

# Searching a player shows all tier lists, with a button for each.
edit(find("PlayerSearchScreen.java"), (r"TierCache\.searchPlayer\(username\)", "TierCache.searchEverywhere(username)"))
edit(find("PlayerInfoScreen.java"),
     (r"import net\.ugtiers\.tagger\.model\.PlayerInfo;", "import net.ugtiers.tagger.model.PlayerInfo;\nimport net.ugtiers.tagger.model.TierList;"),
     (r"    private final PlayerInfo info;", "    private final java.util.Map<TierList, PlayerInfo> infos;\n    private final String playerName;\n    private TierList list;\n    private PlayerInfo info;"),
     (r"\(Screen parent, PlayerInfo info, PlayerSkinWidget skin\)", "(Screen parent, java.util.Map<TierList, PlayerInfo> infos, PlayerSkinWidget skin)"),
     (r"        this\.info = info;", """        this.infos = infos;
        this.playerName = infos.values().iterator().next().name();
        this.list = TierTagger.getManager().getConfig().currentTierList();
        if (!infos.containsKey(this.list)) this.list = infos.keySet().iterator().next();
        this.info = infos.get(this.list);"""),
     (r"        this\.addRenderableWidget\(this\.skin\);\n", """        this.addRenderableWidget(this.skin);

        int tabY = this.height / 2 - 34;
        for (TierList option : TierList.values()) {
            Button tab = Button.builder(option.label(), button -> {
                        this.list = option;
                        this.info = this.infos.get(option);
                        this.rebuildWidgets();
                    })
                    .bounds(Math.max(4, this.width / 2 - 170), tabY, 100, 20)
                    .build();
            tab.active = option != this.list;
            this.addRenderableWidget(tab);
            tabY += 24;
        }

        if (this.info == null) {
            StringWidget none = new StringWidget(Component.literal("No tiers on " + this.list.getName()).withStyle(ChatFormatting.GRAY), this.font);
            none.setX(this.width / 2 + 5);
            none.setY(this.height / 2 - 4);
            this.addRenderableWidget(none);
            return;
        }
"""),
     (r"this\.info\.getSortedTiers\(\)", "this.info.getSortedTiers(this.list)"),
     (r"""this\.info\.name\(\) \+ "'s profile", this\.width / 2, 20, 0xFFFFFFFF\);\n""",
      """this.playerName + "'s profile", this.width / 2, 20, 0xFFFFFFFF);\n        if (this.info == null) return;\n"""),
     (r"Component\.literal\(info\.region\(\)\)", 'Component.literal(info.region() == null ? "Unknown" : info.region())'))

# 5. The original's update check would tell players to download the original mod.
edit(find("TierTagger.java"), (r"\n        checkForUpdates\(\);", ""))

# 6. Pictures. The original's icons may not be used in a fork, so none of them are kept.
assets = find("icon.png").parent
if assets.name != "ugtiers":
    assets = assets.rename(assets.with_name("ugtiers"))
shutil.rmtree(assets / "textures")
shutil.copytree(HERE / "assets" / "textures", assets / "textures")
shutil.copy(HERE / "assets" / "icon.png", assets / "icon.png")
font = {"providers": [{"type": "bitmap", "file": f"ugtiers:kits/{kit}.png", "ascent": 8, "height": 8, "chars": [letter]} for letter, kit in KITS.items()]
        + [{"type": "bitmap", "file": file, "ascent": 10, "height": 12, "chars": [letter]} for letter, file in LOGOS.items()]}
find("default.json").write_text(json.dumps(font, indent=2), encoding="utf-8")

# 7. Texts and credits.
lang = find("en_us.json")
words = json.loads(lang.read_text(encoding="utf-8").replace("TierTagger", "UG Tiers"))
words["ugtiers.config.tierlist"] = "Tier List"
lang.write_text(json.dumps(words, indent=2, ensure_ascii=False), encoding="utf-8")

for name, pattern in (("gradle.properties", r"mod_version=[^\n]+"), ("BuildConfig.kt", r'MOD_VERSION: String = "[^"]+"')):
    for path in [p for p in ROOT.rglob(name) if "wrapper" not in p.parts]:
        text = path.read_text(encoding="utf-8")
        new = f"mod_version={VERSION}" if name.endswith("properties") else f'MOD_VERSION: String = "{VERSION}"'
        path.write_text(re.sub(pattern, new, text), encoding="utf-8")
info_file = find("fabric.mod.json")
info = json.loads(info_file.read_text(encoding="utf-8"))
info["name"] = "UG Tiers"
info["description"] = "Shows UG tiers next to player names. A fork of TierTagger by uku and netiyiy."
info["authors"] = ["UG Tiers", *info["authors"]]
repository = os.environ.get("GITHUB_REPOSITORY")
info["contact"] = {"sources": f"https://github.com/{repository}" if repository else "https://github.com/uku3lig/TierTagger"}
info_file.write_text(json.dumps(info, indent=2), encoding="utf-8")

print("UG Tiers source is ready in", ROOT)
