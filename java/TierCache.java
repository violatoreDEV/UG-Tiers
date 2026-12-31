package net.ugtiers.tagger;

import net.ugtiers.tagger.model.GameMode;
import net.ugtiers.tagger.model.PlayerInfo;
import net.ugtiers.tagger.model.TierList;

import java.util.Arrays;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArrayList;

public class TierCache {
    /** How long tiers are kept before they are looked up again, so new results show without a restart. */
    private static final long KEEP_MS = 5 * 60_000;
    /** How long to wait before asking again when a lookup failed. */
    private static final long RETRY_MS = 60_000;

    private record Entry(Optional<Map<String, PlayerInfo.Ranking>> rankings, long refreshAt) {
    }

    private static final List<GameMode> GAMEMODES = new CopyOnWriteArrayList<>(GameMode.ALL);
    /** Each tier list has tiers of its own, so switching never shows tiers from the other list. */
    private static final Map<TierList, Map<UUID, Entry>> TIERS = new EnumMap<>(TierList.class);
    private static final Map<TierList, Map<String, String>> TITLES = new ConcurrentHashMap<>();

    static {
        for (TierList list : TierList.values()) {
            TIERS.put(list, new ConcurrentHashMap<>());
        }
    }

    /** Loads the gamemode names in the background, so a tier list that is down can't hold up the game. */
    public static void init() {
        for (TierList list : TierList.values()) {
            GameMode.fetchGamemodes(TierTagger.getClient(), list).whenComplete((titles, error) -> {
                if (error != null) {
                    TierTagger.getLogger().warn("Could not load the gamemodes of {}: {}", list.getName(), error.toString());
                    return;
                }
                TITLES.put(list, titles);
                if (list == TierList.UG) {
                    titles.forEach((id, title) -> {
                        if (findMode(id).isEmpty()) GAMEMODES.add(new GameMode(id, title));
                    });
                }
            });
        }
    }

    public static List<GameMode> getGamemodes() {
        return GAMEMODES;
    }

    /** The player's tiers in the selected tier list. Empty while they are still loading. */
    public static Optional<Map<String, PlayerInfo.Ranking>> getPlayerRankings(UUID uuid) {
        if (uuid.version() != 4) return Optional.empty();

        TierList list = TierTagger.getManager().getConfig().currentTierList();
        Map<UUID, Entry> cache = TIERS.get(list);
        Entry entry = cache.get(uuid);
        long now = System.currentTimeMillis();
        if (entry != null && now < entry.refreshAt()) return entry.rankings();

        // keep showing the old tiers while the new ones load
        Optional<Map<String, PlayerInfo.Ranking>> old = entry == null ? Optional.empty() : entry.rankings();
        cache.put(uuid, new Entry(old, now + RETRY_MS));
        PlayerInfo.getRankings(TierTagger.getClient(), list, uuid)
                .thenAccept(rankings -> cache.put(uuid, new Entry(Optional.ofNullable(rankings), System.currentTimeMillis() + KEEP_MS)));
        return old;
    }

    /** Looks a player up in the selected tier list. */
    public static CompletableFuture<PlayerInfo> searchPlayer(String query) {
        TierList list = TierTagger.getManager().getConfig().currentTierList();
        return PlayerInfo.search(TierTagger.getClient(), list, query).thenApply(player -> {
            if (!isFound(player)) throw new IllegalStateException("Player not found: " + query);
            return player;
        });
    }

    /** Looks a player up in every tier list. Fails if none of them has the player. */
    public static CompletableFuture<Map<TierList, PlayerInfo>> searchEverywhere(String query) {
        Map<TierList, PlayerInfo> found = new ConcurrentHashMap<>();
        CompletableFuture<?>[] searches = Arrays.stream(TierList.values())
                .map(list -> PlayerInfo.search(TierTagger.getClient(), list, query).handle((player, error) -> {
                    if (error == null && isFound(player)) found.put(list, player);
                    return player;
                }))
                .toArray(CompletableFuture[]::new);

        return CompletableFuture.allOf(searches).thenApply(done -> {
            if (found.isEmpty()) throw new IllegalStateException("Player not found: " + query);
            return new EnumMap<>(found);
        });
    }

    private static boolean isFound(PlayerInfo player) {
        return player != null && player.uuid() != null && player.rankings() != null;
    }

    public static void clearCache() {
        TIERS.values().forEach(Map::clear);
    }

    public static GameMode findNextMode(GameMode current) {
        return GAMEMODES.get((GAMEMODES.indexOf(current) + 1) % GAMEMODES.size());
    }

    public static Optional<GameMode> findMode(String id) {
        return GAMEMODES.stream().filter(m -> m.id().equalsIgnoreCase(id)).findFirst();
    }

    public static GameMode findModeOrUgly(String id) {
        return findMode(id).orElseGet(() -> new GameMode(id, id));
    }

    /** A gamemode with the name its own tier list gives it. */
    public static GameMode findModeIn(TierList list, String id) {
        String title = TITLES.getOrDefault(list, Map.of()).get(id);
        return title == null ? findModeOrUgly(id) : new GameMode(id, title);
    }

    private TierCache() {
    }
}
