package com.cogstocosmos.dungeons.world;

import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Layouts of the active runs by slot. Written on the server thread by the run manager, read by the chunk generator
 * on world generation threads.
 */
public final class DungeonLayouts {
    private static final Map<Integer, RunLayout> BY_SLOT = new ConcurrentHashMap<>();
    /** Slots in which chunks generated while no run owned them: those chunks are void and stay so until cleanup. */
    private static final Set<Integer> SPOILED = ConcurrentHashMap.newKeySet();

    private DungeonLayouts() {
    }

    public static void put(RunLayout layout) {
        BY_SLOT.put(layout.slot(), layout);
    }

    public static void remove(int slot) {
        BY_SLOT.remove(slot);
    }

    public static RunLayout get(int slot) {
        return BY_SLOT.get(slot);
    }

    /** Called by the chunk generator for a chunk of a slot that has no run. */
    public static void markSpoiled(int slot) {
        SPOILED.add(slot);
    }

    public static boolean isSpoiled(int slot) {
        return SPOILED.contains(slot);
    }

    public static void clear() {
        SPOILED.clear();
        BY_SLOT.clear();
    }
}
