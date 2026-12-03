package net.angeld03.claudeinfinite;

import net.angeld03.claudeinfinite.registry.ModCreativeTabs;
import net.angeld03.claudeinfinite.registry.ModEntities;
import net.angeld03.claudeinfinite.registry.ModItems;
import net.angeld03.claudeinfinite.registry.ModSounds;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Mod(ClaudeInfinite.MOD_ID)
public class ClaudeInfinite {

    public static final String MOD_ID = "claudeinfinite";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    public ClaudeInfinite(IEventBus modBus) {
        ModSounds.SOUNDS.register(modBus);
        ModEntities.ENTITIES.register(modBus);
        ModItems.ITEMS.register(modBus);
        ModCreativeTabs.TABS.register(modBus);
        LOGGER.info("[ClaudeInfinite] Loaded. The Cyclops Knight stirs...");
    }
}
