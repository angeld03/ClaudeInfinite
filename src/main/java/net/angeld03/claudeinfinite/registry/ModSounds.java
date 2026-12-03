package net.angeld03.claudeinfinite.registry;

import net.angeld03.claudeinfinite.ClaudeInfinite;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModSounds {

    public static final DeferredRegister<SoundEvent> SOUNDS =
            DeferredRegister.create(Registries.SOUND_EVENT, ClaudeInfinite.MOD_ID);

    public static final DeferredHolder<SoundEvent, SoundEvent> CYCLOPS_ROAR      = reg("entity.cyclops_knight.roar");
    public static final DeferredHolder<SoundEvent, SoundEvent> CYCLOPS_AMBIENT   = reg("entity.cyclops_knight.ambient");
    public static final DeferredHolder<SoundEvent, SoundEvent> CYCLOPS_HURT      = reg("entity.cyclops_knight.hurt");
    public static final DeferredHolder<SoundEvent, SoundEvent> CYCLOPS_DEATH     = reg("entity.cyclops_knight.death");
    public static final DeferredHolder<SoundEvent, SoundEvent> CYCLOPS_STEP      = reg("entity.cyclops_knight.step");
    public static final DeferredHolder<SoundEvent, SoundEvent> CYCLOPS_SWING     = reg("entity.cyclops_knight.swing");
    public static final DeferredHolder<SoundEvent, SoundEvent> CYCLOPS_SLAM      = reg("entity.cyclops_knight.slam");
    public static final DeferredHolder<SoundEvent, SoundEvent> CYCLOPS_ARMOR     = reg("entity.cyclops_knight.armor");
    public static final DeferredHolder<SoundEvent, SoundEvent> CYCLOPS_MUSIC     = reg("music.cyclops_knight");

    private static DeferredHolder<SoundEvent, SoundEvent> reg(String name) {
        return SOUNDS.register(name, () -> SoundEvent.createVariableRangeEvent(
                ResourceLocation.fromNamespaceAndPath(ClaudeInfinite.MOD_ID, name)));
    }

    private ModSounds() {}
}
