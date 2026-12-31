package net.ugtiers.tagger.model;

import lombok.AllArgsConstructor;
import lombok.Getter;
import net.minecraft.network.chat.Component;

import java.util.Map;

@Getter
@AllArgsConstructor
public enum TierList {
    UG("UG Tiers", "@TIER_LIST_URL@", '\uEE03'),
    MCTIERS("MCTiers", "https://mctiers.net/api", '\uEE01'),
    SUBTIERS("SubTiers", "https://subtiers.net/api", '\uEE02'),
    ;

    /** OneConfig draws settings with its own font, which shows our logos as empty boxes. */
    private static final boolean PLAIN_LABELS = hasOneConfig();

    private final String name;
    private final String url;
    private final char icon;

    public Component label() {
        return Component.literal(PLAIN_LABELS ? name : icon + " " + name);
    }

    /** The UG list calls SpearMace "trident", because the original TierTagger has no spear icon. */
    public <T> Map<String, T> fixIds(Map<String, T> byMode) {
        if (this == UG && byMode != null && byMode.containsKey("trident")) {
            byMode.put("spear", byMode.remove("trident"));
        }
        return byMode;
    }

    private static boolean hasOneConfig() {
        try {
            Class.forName("org.polyfrost.oneconfig.internal.compat.UkulibCompat", false, TierList.class.getClassLoader());
            return true;
        } catch (Throwable t) {
            return false;
        }
    }
}
