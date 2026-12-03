package net.angeld03.claudeinfinite.registry;

import net.angeld03.claudeinfinite.ClaudeInfinite;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModCreativeTabs {

    public static final DeferredRegister<CreativeModeTab> TABS =
            DeferredRegister.create(Registries.CREATIVE_MODE_TAB, ClaudeInfinite.MOD_ID);

    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> MAIN = TABS.register("main",
            () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.claudeinfinite"))
                    .icon(() -> ModItems.CYCLOPS_KNIGHT_SPAWN_EGG.get().getDefaultInstance())
                    .displayItems((params, out) -> out.accept(ModItems.CYCLOPS_KNIGHT_SPAWN_EGG.get()))
                    .build());

    private ModCreativeTabs() {}
}
