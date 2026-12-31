package net.ugtiers.tagger.model;

import com.google.gson.JsonObject;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.TextColor;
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

    /** The kit's icon, or 0 if it has none. */
    private char iconLetter() {
        return switch (this.id) {
            case "axe" -> '\uEC01';
            case "mace" -> '\uEC02';
            case "nethop", "neth_pot" -> '\uEC03';
            case "pot" -> '\uEC04';
            case "smp" -> '\uEC05';
            case "sword" -> '\uEC06';
            case "uhc" -> '\uEC07';
            case "vanilla" -> '\uEC08';
            case "spear" -> '\uEC09';
            case "minecart" -> '\uEC10';
            case "dia_smp" -> '\uEC11';
            default -> 0;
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

    public Optional<Character> icon() {
        char letter = this.iconLetter();
        return letter == 0 ? Optional.empty() : Optional.of(letter);
    }

    public Component asStyled(boolean withDefaultDot) {
        Component name = Component.literal(this.title).withStyle(s -> s.withColor(this.color()));
        if (this.icon().isPresent()) {
            return Component.literal(this.iconLetter() + " ").append(name);
        }
        return withDefaultDot ? Component.literal("• ").append(name) : name;
    }
}
