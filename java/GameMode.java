package net.ugtiers.tagger.model;

import com.google.gson.JsonObject;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.TextColor;
import net.minecraft.network.chat.contents.objects.AtlasSprite;
import net.minecraft.resources.Identifier;
import net.ugtiers.tagger.TierTagger;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;

public record GameMode(String id, String title) {
    public static final GameMode HIGHEST = new GameMode("highest", "Highest tier");

    /**
     * Every gamemode that can be picked. The order never changes and does not depend on the tier list,
     * because some settings menus remember the names once and then pick by position.
     */
    public static final List<GameMode> ALL = List.of(
            HIGHEST,
            new GameMode("vanilla", "CPVP"),
            new GameMode("sword", "Sword"),
            new GameMode("axe", "Axe"),
            new GameMode("mace", "Mace"),
            new GameMode("spear", "SpearMace"),
            new GameMode("uhc", "UHC"),
            new GameMode("nethop", "NethPot"),
            new GameMode("pot", "DiaPot"),
            new GameMode("minecart", "Cart"),
            new GameMode("smp", "SMP"),
            new GameMode("dia_smp", "DiaSmp"),
            new GameMode("trident", "Trident (SubTiers)"),
            new GameMode("bed", "Bed (SubTiers)"),
            new GameMode("bow", "Bow (SubTiers)"),
            new GameMode("creeper", "Creeper (SubTiers)"),
            new GameMode("debuff", "DeBuff (SubTiers)"),
            new GameMode("dia_crystal", "Diamond Vanilla (SubTiers)"),
            new GameMode("elytra", "Elytra (SubTiers)"),
            new GameMode("manhunt", "Manhunt (SubTiers)"),
            new GameMode("og_vanilla", "OG Vanilla (SubTiers)"),
            new GameMode("speed", "Speed (SubTiers)")
    );

    /** The gamemodes a tier list has, as id and title. */
    public static CompletableFuture<Map<String, String>> fetchGamemodes(HttpClient client, TierList list) {
        final HttpRequest request = HttpRequest.newBuilder(URI.create(list.getUrl() + "/v2/mode/list"))
                .timeout(Duration.ofSeconds(10)).GET().build();

        return client.sendAsync(request, HttpResponse.BodyHandlers.ofString())
                .thenApply(r -> {
                    Map<String, String> titles = new LinkedHashMap<>();
                    TierTagger.GSON.fromJson(r.body(), JsonObject.class).entrySet()
                            .forEach(e -> titles.put(e.getKey(), e.getValue().getAsJsonObject().get("title").getAsString()));
                    return list.fixIds(titles);
                });
    }

    public boolean isHighest() {
        return this.id.equals(HIGHEST.id);
    }

    /** The Minecraft item that stands for this kit, or null if it has none. */
    private String item() {
        return switch (this.id) {
            case "axe" -> "diamond_axe";
            case "mace" -> "mace";
            case "nethop", "neth_pot" -> "netherite_helmet";
            case "smp" -> "ender_pearl";
            case "sword" -> "diamond_sword";
            case "uhc" -> "lava_bucket";
            case "vanilla" -> "end_crystal";
            case "spear" -> "diamond_spear";
            case "minecart" -> "tnt_minecart";
            case "dia_smp" -> "diamond_chestplate";
            default -> null;
        };
    }

    private TextColor color() {
        return switch (this.id) {
            case "axe" -> TextColor.fromLegacyFormat(ChatFormatting.GREEN);
            case "mace", "minecart" -> TextColor.fromLegacyFormat(ChatFormatting.GRAY);
            case "nethop", "neth_pot" -> TextColor.fromRgb(0x7d4a40);
            case "pot" -> TextColor.fromRgb(0xff4040);
            case "smp" -> TextColor.fromRgb(0x3fd6c6);
            case "sword" -> TextColor.fromRgb(0xa4fdf0);
            case "uhc" -> TextColor.fromLegacyFormat(ChatFormatting.RED);
            case "vanilla" -> TextColor.fromLegacyFormat(ChatFormatting.LIGHT_PURPLE);
            case "spear" -> TextColor.fromRgb(0x4aedd9);
            case "dia_smp" -> TextColor.fromRgb(0x8df3e6);
            default -> TextColor.fromLegacyFormat(ChatFormatting.WHITE);
        };
    }

    /**
     * The kit's icon as text. It is the real item from the game's item atlas, so it looks the same as in the
     * inventory, also with resource packs that animate items.
     */
    public Optional<Component> icon() {
        // The game colors potions while drawing them, so there is no red potion picture to use.
        if (this.id.equals("pot")) return Optional.of(Component.literal("\uEC04"));

        String item = this.item();
        if (item == null) return Optional.empty();
        return Optional.of(Component.object(new AtlasSprite(
                Identifier.withDefaultNamespace("items"), Identifier.withDefaultNamespace("item/" + item))));
    }

    public Component asStyled(boolean withDefaultDot) {
        Component name = Component.literal(this.title).withStyle(s -> s.withColor(this.color()));
        Optional<Component> icon = this.icon();
        if (icon.isPresent()) {
            return Component.empty().append(icon.get()).append(Component.literal(" ")).append(name);
        }
        return withDefaultDot ? Component.literal("• ").append(name) : name;
    }
}
