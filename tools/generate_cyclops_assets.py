#!/usr/bin/env python3
"""Generate the complete Cyclops Knight GeckoLib asset set.

The boss is still Minecraft/Bedrock geometry, so the renderer ultimately draws
boxes. The trick is not using fewer boxes: it is using many small rotated plates,
layered silhouettes, inflated armour shells and high-resolution mathematically
painted material tiles so the shape reads like a sculpted cyclops knight instead
of a vanilla block mob.

Outputs:
- src/main/resources/assets/claudeinfinite/geo/cyclops_knight.geo.json
- src/main/resources/assets/claudeinfinite/animations/cyclops_knight.animation.json
- src/main/resources/assets/claudeinfinite/textures/entity/cyclops_knight.png
- src/main/resources/assets/claudeinfinite/textures/entity/cyclops_knight_glowmask.png
- src/main/resources/assets/claudeinfinite/textures/entity/cyclops_knight_enraged.png
- src/main/resources/assets/claudeinfinite/textures/entity/cyclops_knight_enraged_glowmask.png
- docs/cyclops_knight_asset_report.json
"""
from __future__ import annotations

import json
import math
import random
import struct
import zlib
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = ROOT / "src/main/resources/assets/claudeinfinite"
GEO_OUT = ASSET_ROOT / "geo/cyclops_knight.geo.json"
ANIM_OUT = ASSET_ROOT / "animations/cyclops_knight.animation.json"
TEX_DIR = ASSET_ROOT / "textures/entity"
REPORT_OUT = ROOT / "docs/cyclops_knight_asset_report.json"

ATLAS = 1024
TILE = 256

MATERIALS = {
    "DARK_STEEL": (0, 0),
    "STEEL": (1, 0),
    "BRONZE": (2, 0),
    "CHAIN": (3, 0),
    "LEATHER": (0, 1),
    "CLOTH": (1, 1),
    "FLESH": (2, 1),
    "HORN": (3, 1),
    "BLADE": (0, 2),
    "EYE": (1, 2),
    "RUNE": (2, 2),
    "BLACK": (3, 2),
    "SHADOW": (0, 3),
    "SCAR": (1, 3),
    "BLOOD_RUNE": (2, 3),
    "EDGE": (3, 3),
}

PALETTE = {
    "DARK_STEEL": ((15, 18, 24), (43, 49, 60), (104, 114, 126)),
    "STEEL": ((48, 57, 68), (122, 135, 148), (215, 224, 232)),
    "BRONZE": ((70, 43, 19), (178, 112, 42), (255, 197, 93)),
    "CHAIN": ((28, 31, 36), (72, 79, 88), (144, 153, 162)),
    "LEATHER": ((36, 20, 13), (96, 54, 31), (171, 105, 58)),
    "CLOTH": ((42, 5, 9), (103, 14, 22), (190, 33, 42)),
    "FLESH": ((54, 51, 48), (108, 101, 91), (171, 160, 138)),
    "HORN": ((46, 36, 26), (156, 132, 91), (235, 218, 168)),
    "BLADE": ((49, 57, 67), (132, 148, 166), (238, 248, 255)),
    "EYE": ((94, 25, 2), (255, 96, 12), (255, 225, 80)),
    "RUNE": ((87, 20, 3), (255, 83, 15), (255, 216, 70)),
    "BLACK": ((2, 2, 4), (10, 11, 15), (34, 36, 44)),
    "SHADOW": ((1, 1, 2), (7, 9, 13), (22, 24, 29)),
    "SCAR": ((42, 12, 8), (138, 43, 25), (240, 139, 82)),
    "BLOOD_RUNE": ((77, 0, 18), (205, 14, 48), (255, 80, 118)),
    "EDGE": ((102, 113, 126), (184, 197, 210), (255, 255, 255)),
}


def r3(value):
    if isinstance(value, (list, tuple)):
        return [round(float(v), 3) for v in value]
    return round(float(value), 3)


def stable_hash(text: str) -> int:
    return zlib.crc32(text.encode("utf-8")) & 0xFFFFFFFF


class ModelBuilder:
    def __init__(self) -> None:
        self.bones: list[dict] = []
        self.by_name: dict[str, dict] = {}
        self.cube_count = 0

    def bone(self, name: str, parent: str | None = None, pivot=(0, 0, 0), rotation=None, mirror=False) -> str:
        bone = {"name": name, "pivot": r3(pivot)}
        if parent:
            bone["parent"] = parent
        if rotation:
            bone["rotation"] = r3(rotation)
        if mirror:
            bone["mirror"] = True
        bone["cubes"] = []
        self.bones.append(bone)
        self.by_name[name] = bone
        return name

    def cube(
        self,
        bone: str,
        origin,
        size,
        mat: str = "DARK_STEEL",
        rotation=None,
        pivot=None,
        inflate: float | None = None,
        mirror: bool = False,
    ) -> None:
        if bone not in self.by_name:
            raise KeyError(f"Unknown bone: {bone}")
        idx = len(self.by_name[bone]["cubes"])
        tile_x, tile_y = MATERIALS[mat]
        h = stable_hash(f"{bone}:{idx}:{mat}:{origin}:{size}")
        u = tile_x * TILE + 8 + (h % 156)
        v = tile_y * TILE + 8 + ((h >> 8) % 156)
        cube = {"origin": r3(origin), "size": r3(size), "uv": [int(u), int(v)]}
        if rotation:
            cube["rotation"] = r3(rotation)
            cube["pivot"] = r3(pivot if pivot is not None else origin)
        if inflate is not None and abs(inflate) > 0.00001:
            cube["inflate"] = round(float(inflate), 3)
        if mirror:
            cube["mirror"] = True
        self.by_name[bone]["cubes"].append(cube)
        self.cube_count += 1

    def mirrored_cube(self, left: str, right: str, origin, size, **kwargs) -> None:
        self.cube(left, origin, size, **kwargs)
        ox, oy, oz = origin
        sx, _sy, _sz = size
        mirrored = dict(kwargs)
        rot = kwargs.get("rotation")
        piv = kwargs.get("pivot")
        if rot:
            mirrored["rotation"] = [rot[0], -rot[1], -rot[2]]
        if piv:
            mirrored["pivot"] = [-piv[0], piv[1], piv[2]]
        mirrored["mirror"] = True
        self.cube(right, [-ox - sx, oy, oz], size, **mirrored)

    def rivets(self, bone: str, start, end, count: int, radius=0.45, mat="BRONZE") -> None:
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            x = start[0] + (end[0] - start[0]) * t
            y = start[1] + (end[1] - start[1]) * t
            z = start[2] + (end[2] - start[2]) * t
            self.cube(bone, [x - radius, y - radius, z - radius], [radius * 2, radius * 2, radius * 2], mat, inflate=0.06)

    def plate_fan(self, bone: str, y: float, half_width: float, z: float, rows: int, cols: int, mat="DARK_STEEL") -> None:
        for row in range(rows):
            row_width = half_width * 2 - row * 1.3
            for col in range(cols):
                t = (col + 0.5) / cols
                x = -row_width / 2 + t * row_width
                edge = abs(t - 0.5) * 2
                ang_y = (t - 0.5) * 24
                ang_x = -5 - row * 1.4
                self.cube(
                    bone,
                    [x - 1.05, y - row * 1.85, z - edge * 0.45],
                    [2.1, 2.35, 1.15],
                    mat,
                    rotation=[ang_x, ang_y, (t - 0.5) * 8],
                    pivot=[x, y - row * 1.85 + 1.0, z],
                    inflate=0.04,
                )


def make_bones(m: ModelBuilder) -> None:
    m.bone("root", pivot=[0, 0, 0])
    m.bone("hips", "root", [0, 42, 0])
    m.bone("torso", "hips", [0, 56, 0])
    m.bone("chest", "torso", [0, 68, 0])
    m.bone("neck", "chest", [0, 77, 0])
    m.bone("head", "neck", [0, 84, 0])
    m.bone("jaw", "head", [0, 77, -5])
    m.bone("eye", "head", [0, 84, -9])
    m.bone("horn_left", "head", [6.5, 90, 0])
    m.bone("horn_right", "head", [-6.5, 90, 0], mirror=True)

    for label, sign in (("left", 1), ("right", -1)):
        m.bone(f"shoulder_{label}", "chest", [sign * 13, 71, 0], mirror=sign < 0)
        m.bone(f"arm_{label}", f"shoulder_{label}", [sign * 18, 63, 0], mirror=sign < 0)
        m.bone(f"elbow_{label}", f"arm_{label}", [sign * 18, 52, 0], mirror=sign < 0)
        m.bone(f"forearm_{label}", f"elbow_{label}", [sign * 18, 47, 0], mirror=sign < 0)
        m.bone(f"hand_{label}", f"forearm_{label}", [sign * 18, 36, 0], mirror=sign < 0)
        m.bone(f"leg_{label}", "hips", [sign * 6, 41, 0], mirror=sign < 0)
        m.bone(f"knee_{label}", f"leg_{label}", [sign * 6, 26, 0], mirror=sign < 0)
        m.bone(f"shin_{label}", f"knee_{label}", [sign * 6, 22, 0], mirror=sign < 0)
        m.bone(f"ankle_{label}", f"shin_{label}", [sign * 6, 7, 0], mirror=sign < 0)
        m.bone(f"foot_{label}", f"ankle_{label}", [sign * 6, 4, -2], mirror=sign < 0)

    m.bone("sword", "hand_right", [-18, 36, -2])
    m.bone("cape_top", "chest", [0, 72, 6.5])
    m.bone("cape_mid", "cape_top", [0, 58, 7.2])
    m.bone("cape_bottom", "cape_mid", [0, 42, 7.8])
    m.bone("cape_tail_left", "cape_bottom", [4.8, 28, 8.3])
    m.bone("cape_tail_right", "cape_bottom", [-4.8, 28, 8.3], mirror=True)


def build_body(m: ModelBuilder) -> None:
    # Hidden volumes under the armour. These give the boss non-stickman proportions.
    m.cube("hips", [-10.5, 37.5, -5.7], [21, 11.5, 11.4], "CHAIN", inflate=0.25)
    m.cube("torso", [-11, 50, -5.8], [22, 17, 11.6], "CHAIN", inflate=0.32)
    m.cube("chest", [-13.6, 62, -7.0], [27.2, 14.2, 14.0], "DARK_STEEL", inflate=0.4)
    m.cube("neck", [-4.9, 73, -4.6], [9.8, 6.2, 9.2], "FLESH", inflate=0.16)

    # Chest armour: layered plates, bronze trims and runic sternum.
    m.plate_fan("chest", 74.2, 13.4, -8.4, rows=6, cols=9, mat="STEEL")
    m.plate_fan("chest", 72.7, 14.2, 5.6, rows=4, cols=8, mat="DARK_STEEL")
    for i in range(7):
        y = 62.2 + i * 1.9
        width = 24.0 - i * 1.4
        m.cube("chest", [-width / 2, y, -8.95], [width, 1.05, 1.05], "BRONZE", inflate=0.04)
    m.cube("chest", [-1.35, 62.3, -10.05], [2.7, 12.3, 1.15], "RUNE", inflate=0.07)
    for i in range(8):
        y = 63 + i * 1.45
        m.cube("chest", [-0.55, y, -10.45], [1.1, 0.45, 0.5], "EYE", rotation=[0, 0, 45], pivot=[0, y, -10])
    m.rivets("chest", [-11.5, 73.5, -7.7], [11.5, 73.5, -7.7], 11)
    m.rivets("chest", [-12.2, 64.0, -8.2], [-12.2, 72.0, -8.2], 5)
    m.rivets("chest", [12.2, 64.0, -8.2], [12.2, 72.0, -8.2], 5)

    # Gorget and collar.
    for i in range(4):
        width = 15.5 - i * 1.8
        y = 73.4 + i * 1.25
        m.cube("neck", [-width / 2, y, -5.8 + i * 0.15], [width, 1.7, 11.6 - i], "BRONZE" if i == 0 else "STEEL", inflate=0.1)

    # Belt, buckle, skirt faulds and tassets.
    m.cube("hips", [-12.3, 46.4, -6.5], [24.6, 3.1, 13.0], "LEATHER", inflate=0.2)
    m.cube("hips", [-3.4, 45.7, -7.8], [6.8, 4.6, 1.65], "BRONZE", inflate=0.16)
    m.cube("hips", [-2.0, 46.5, -8.25], [4.0, 2.9, 0.75], "RUNE", inflate=0.04)
    for row in range(4):
        for col in range(7):
            x = -10.5 + col * 3.5
            y = 43.5 - row * 2.15
            z = -6.7 - 0.15 * row
            m.cube("hips", [x - 1.35, y, z], [2.7, 2.6, 1.5], "DARK_STEEL", rotation=[-7 - row * 2, 0, (col - 3) * 2.5], pivot=[x, y + 1, z])
    for sign in (-1, 1):
        for row in range(4):
            m.cube("hips", [sign * 10.4 - 2.4, 43.0 - row * 2.3, -3.8], [4.8, 3.0, 7.6], "STEEL", rotation=[0, sign * 15, sign * (8 + row * 2)], pivot=[sign * 10.4, 44 - row * 2, 0])


def build_head(m: ModelBuilder) -> None:
    m.cube("head", [-6.9, 77.4, -6.7], [13.8, 12.9, 13.4], "FLESH", inflate=0.25)
    # Helmet dome built from facets.
    for ring, (y, radius, height, facets) in enumerate(((78.3, 7.9, 3.8, 12), (82.0, 7.5, 3.6, 12), (85.3, 6.7, 3.4, 10), (88.4, 5.4, 3.0, 8))):
        for i in range(facets):
            a = i / facets * math.tau
            x = math.sin(a) * radius * 0.64
            z = math.cos(a) * radius * 0.64
            m.cube("head", [x - 2.15, y, z - 1.85], [4.3, height, 3.7], "DARK_STEEL", rotation=[0, math.degrees(a), 0], pivot=[x, y + height / 2, z], inflate=0.1)
    # Face mask and one-eyed visor.
    m.cube("head", [-8.2, 78.2, -8.95], [16.4, 8.6, 2.1], "DARK_STEEL", inflate=0.14)
    m.cube("eye", [-4.5, 80.2, -10.25], [9.0, 4.9, 0.82], "BLACK", inflate=0.04)
    m.cube("eye", [-3.25, 80.75, -10.8], [6.5, 3.75, 0.82], "EYE", inflate=0.14)
    m.cube("eye", [-0.62, 80.45, -11.25], [1.24, 4.4, 0.55], "BLACK", inflate=0.02)
    for sign in (-1, 1):
        m.cube("head", [sign * 3.35 - (3.0 if sign < 0 else 0), 80.0, -10.0], [3.0, 5.4, 1.2], "BRONZE", rotation=[0, 0, sign * 18], pivot=[sign * 3.4, 82.4, -9.2])
        m.cube("head", [sign * 6.0 - (1.7 if sign < 0 else 0), 76.6, -9.55], [1.7, 9.4, 1.1], "STEEL", rotation=[0, 0, sign * 9], pivot=[sign * 6.0, 81.0, -9])
    m.cube("head", [-1.05, 75.6, -9.75], [2.1, 8.8, 1.4], "BRONZE", rotation=[-8, 0, 0], pivot=[0, 80, -9])
    m.rivets("head", [-6.5, 87.5, -7.7], [6.5, 87.5, -7.7], 9)

    # Crest and rear neck guard.
    for i in range(8):
        y = 88.1 + i * 1.05
        size = 3.9 - i * 0.36
        m.cube("head", [-size / 2, y, 1.0 + i * 0.22], [size, 2.45, 4.8 - i * 0.36], "BRONZE", rotation=[-7 - i * 2, 0, 0], pivot=[0, y + 1, 2.0])
    for i in range(5):
        m.cube("head", [-6.8 + i * 0.45, 75.3 - i * 1.3, 5.0 + i * 0.2], [13.6 - i * 0.9, 2.2, 2.1], "DARK_STEEL", rotation=[10 + i * 3, 0, 0], pivot=[0, 76 - i, 5.2])

    # Jaw, tusks and teeth.
    m.cube("jaw", [-5.7, 73.0, -7.7], [11.4, 5.0, 8.7], "FLESH", rotation=[5, 0, 0], pivot=[0, 76, -4])
    m.cube("jaw", [-6.3, 72.1, -8.15], [12.6, 2.9, 8.8], "DARK_STEEL", inflate=0.1)
    for sign in (-1, 1):
        m.cube("jaw", [sign * 3.8 - (1.35 if sign < 0 else 0), 71.9, -8.7], [1.35, 4.2, 1.35], "HORN", rotation=[-18, 0, sign * 8], pivot=[sign * 3.8, 74, -8])
    for i in range(7):
        x = -4.1 + i * 1.35
        m.cube("jaw", [x, 72.0, -8.55], [0.72, 1.5 + (i % 2) * 0.55, 0.72], "HORN")

    # Horns with many tapering segments to look curved in silhouette.
    for sign, bone in ((1, "horn_left"), (-1, "horn_right")):
        for i in range(11):
            t = i / 10
            x = sign * (6.2 + i * 1.32 - t * t * 2.0)
            y = 88.9 + i * 1.30 + t * t * 3.4
            z = 1.0 + i * 0.33
            s = 4.0 * (1 - t * 0.78)
            m.cube(bone, [x - s / 2, y, z - s / 2], [s, 3.25, s], "HORN", rotation=[-12 - i * 1.9, sign * (5 + i * 3.0), -sign * (25 + i * 4.5)], pivot=[x, y, z], mirror=sign < 0)


def build_limbs(m: ModelBuilder) -> None:
    for label, sign in (("left", 1), ("right", -1)):
        sh, arm, elbow = f"shoulder_{label}", f"arm_{label}", f"elbow_{label}"
        fore, hand = f"forearm_{label}", f"hand_{label}"
        leg, knee, shin, ankle, foot = f"leg_{label}", f"knee_{label}", f"shin_{label}", f"ankle_{label}", f"foot_{label}"

        # Shoulder pauldrons.
        for row in range(4):
            for col in range(5):
                x = sign * (12.1 + col * 1.55)
                y = 69.7 - row * 1.7
                z = -5.2 + col * 1.8 - row * 0.1
                m.cube(sh, [x - 1.4, y, z], [2.8, 2.2, 2.8], "DARK_STEEL", rotation=[row * 4, sign * (col * 7 - 12), sign * (18 + row * 4)], pivot=[sign * 13.0, 70, 0], inflate=0.12, mirror=sign < 0)
        m.cube(sh, [sign * 18.0 - (2.2 if sign < 0 else 0), 70.0, -0.9], [2.2, 4.2, 2.2], "HORN", rotation=[10, 0, -sign * 35], pivot=[sign * 18.5, 70.5, 0], mirror=sign < 0)

        # Arms: mail core, biceps, vambraces, elbows, gauntlets and fingers.
        m.cube(arm, [sign * 14.1 - (5.2 if sign < 0 else 0), 54.0, -3.1], [5.2, 11.5, 6.2], "CHAIN", inflate=0.18, mirror=sign < 0)
        for i in range(5):
            y = 62.0 - i * 2.0
            m.cube(arm, [sign * 14.0 - (5.9 if sign < 0 else 0), y, -3.6], [5.9, 2.1, 7.2], "STEEL", rotation=[0, sign * 4, sign * (3 + i * 2)], pivot=[sign * 17.5, y + 1, 0], mirror=sign < 0)
        m.cube(elbow, [sign * 15.3 - (4.6 if sign < 0 else 0), 49.8, -3.0], [4.6, 4.6, 6.0], "BRONZE", inflate=0.12, mirror=sign < 0)
        m.cube(elbow, [sign * 18.2 - (2.0 if sign < 0 else 0), 50.5, -0.9], [2.0, 3.4, 2.0], "HORN", rotation=[0, 0, -sign * 38], pivot=[sign * 19.2, 51.8, 0], mirror=sign < 0)
        m.cube(fore, [sign * 14.2 - (5.6 if sign < 0 else 0), 38.2, -3.2], [5.6, 11.8, 6.4], "CHAIN", inflate=0.15, mirror=sign < 0)
        for i in range(6):
            y = 48.0 - i * 1.65
            width = 6.5 - i * 0.18
            m.cube(fore, [sign * 13.8 - (width if sign < 0 else 0), y, -3.65], [width, 1.9, 7.3], "DARK_STEEL", rotation=[0, sign * 3, -sign * (4 + i)], pivot=[sign * 17.3, y, 0], mirror=sign < 0)
        m.cube(hand, [sign * 14.3 - (6.0 if sign < 0 else 0), 32.0, -3.2], [6.0, 5.0, 6.4], "STEEL", inflate=0.16, mirror=sign < 0)
        for finger in range(5):
            z = -3.2 + finger * 1.45
            length = 3.8 if finger not in (0, 4) else 3.0
            m.cube(hand, [sign * 17.1 - (1.05 if sign < 0 else 0), 29.6, z], [1.05, length, 1.05], "BRONZE", rotation=[-8, 0, sign * 4], pivot=[sign * 17.6, 32, z], mirror=sign < 0)

        # Legs: thigh armour, knees, greaves and boots.
        m.cube(leg, [sign * 3.0 - (6.4 if sign < 0 else 0), 27.0, -3.5], [6.4, 15.2, 7.0], "CHAIN", inflate=0.2, mirror=sign < 0)
        for i in range(7):
            y = 39.0 - i * 1.9
            m.cube(leg, [sign * 2.55 - (7.0 if sign < 0 else 0), y, -4.0], [7.0, 2.2, 8.0], "STEEL", rotation=[0, sign * 3, sign * (3 + i * 1.5)], pivot=[sign * 6, y + 1, 0], mirror=sign < 0)
        m.cube(knee, [sign * 2.55 - (6.9 if sign < 0 else 0), 23.3, -4.2], [6.9, 5.0, 8.4], "BRONZE", inflate=0.14, mirror=sign < 0)
        m.cube(knee, [sign * 5.1 - (2.0 if sign < 0 else 0), 25.0, -5.0], [2.0, 2.1, 2.0], "HORN", rotation=[-35, 0, sign * 7], pivot=[sign * 6.1, 26, -4.2], mirror=sign < 0)
        m.cube(shin, [sign * 2.9 - (6.2 if sign < 0 else 0), 8.5, -3.45], [6.2, 14.7, 6.9], "CHAIN", inflate=0.17, mirror=sign < 0)
        for i in range(8):
            y = 21.2 - i * 1.55
            width = 6.9 - i * 0.08
            m.cube(shin, [sign * 2.5 - (width if sign < 0 else 0), y, -3.8], [width, 1.85, 7.6], "DARK_STEEL", rotation=[0, sign * 2, sign * (2 + i)], pivot=[sign * 6, y, 0], mirror=sign < 0)
        m.cube(ankle, [sign * 3.0 - (6.0 if sign < 0 else 0), 5.4, -3.3], [6.0, 3.2, 6.6], "BRONZE", inflate=0.12, mirror=sign < 0)
        m.cube(foot, [sign * 1.8 - (8.2 if sign < 0 else 0), 0.1, -7.2], [8.2, 5.2, 11.3], "DARK_STEEL", inflate=0.18, mirror=sign < 0)
        for toe in range(4):
            z = -7.8 + toe * 2.2
            m.cube(foot, [sign * 6.0 - (1.6 if sign < 0 else 0), 0.7, z], [1.6, 2.0, 1.6], "HORN", rotation=[-8, 0, sign * 10], pivot=[sign * 6.4, 2.0, z], mirror=sign < 0)


def build_sword_and_cape(m: ModelBuilder) -> None:
    # Giant two-handed sword attached to the right hand.
    m.cube("sword", [-19.0, 17.0, -2.5], [2.0, 40.0, 5.0], "BLADE", inflate=0.08)
    m.cube("sword", [-18.65, 18.5, -2.9], [1.3, 37.0, 0.75], "EDGE")
    m.cube("sword", [-18.65, 18.5, 2.15], [1.3, 37.0, 0.75], "EDGE")
    m.cube("sword", [-19.35, 19.4, -0.55], [2.7, 34.8, 1.1], "DARK_STEEL", inflate=0.02)
    for i in range(11):
        y = 23.0 + i * 2.65
        m.cube("sword", [-19.75, y, -0.68], [0.52, 1.15, 1.36], "RUNE", rotation=[0, 0, 45], pivot=[-19.5, y + 0.5, 0])
    m.cube("sword", [-24.6, 37.0, -1.7], [13.2, 2.5, 3.4], "BRONZE", inflate=0.12)
    for sign in (-1, 1):
        m.cube("sword", [-18.8 + sign * 6.5, 37.0, -1.2], [2.3, 4.4, 2.4], "HORN", rotation=[0, 0, sign * 38], pivot=[-18.0 + sign * 6.5, 38.5, 0])
    m.cube("sword", [-19.8, 30.5, -1.55], [3.6, 9.5, 3.1], "LEATHER", inflate=0.08)
    for i in range(5):
        m.cube("sword", [-20.0, 31.0 + i * 1.7, -1.75], [4.0, 0.55, 3.5], "BRONZE")
    m.cube("sword", [-20.9, 25.3, -2.1], [5.8, 5.8, 4.2], "BRONZE", rotation=[0, 0, 45], pivot=[-18.0, 28.1, 0], inflate=0.1)

    # Tattered cape in articulated strips.
    for row, bone in enumerate(("cape_top", "cape_mid", "cape_bottom")):
        y = 58 - row * 14
        height = 15.0 if row < 2 else 13.0
        for col in range(8):
            x = -10.8 + col * 3.1
            z = 6.7 + abs(col - 3.5) * 0.15
            rotz = (col - 3.5) * 2.0
            rotx = 5 + row * 4 + abs(col - 3.5) * 1.5
            m.cube(bone, [x, y - row * 0.7, z], [2.85, height, 1.0], "CLOTH", rotation=[rotx, 0, rotz], pivot=[0, y + height, z])
            if col in (0, 7) or (row == 2 and col % 2 == 0):
                m.cube(bone, [x + 0.5, y - 2.5, z + 0.35], [1.5, height * 0.42, 0.85], "SHADOW", rotation=[rotx + 6, 0, rotz * 1.2], pivot=[0, y + height, z])
    for label, sign in (("left", 1), ("right", -1)):
        bone = f"cape_tail_{label}"
        for i in range(5):
            m.cube(bone, [sign * (1.2 + i * 0.9) - (2.4 if sign < 0 else 0), 13.0 - i * 1.8, 8.1 + i * 0.25], [2.4, 10.5 - i * 0.7, 0.9], "CLOTH", rotation=[15 + i * 5, 0, sign * (10 + i * 4)], pivot=[sign * 3, 28, 8], mirror=sign < 0)


def build_model() -> tuple[dict, int, int]:
    m = ModelBuilder()
    make_bones(m)
    build_body(m)
    build_head(m)
    build_limbs(m)
    build_sword_and_cape(m)

    geometry = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.cyclops_knight",
                    "texture_width": ATLAS,
                    "texture_height": ATLAS,
                    "visible_bounds_width": 5.8,
                    "visible_bounds_height": 6.4,
                    "visible_bounds_offset": [0, 2.8, 0],
                },
                "bones": m.bones,
            }
        ],
    }
    return geometry, len(m.bones), m.cube_count


def key(*values):
    return {str(round(t, 3)): list(v) for t, v in values}


def build_animations() -> dict:
    animations = {
        "animation.cyclops_knight.idle": {
            "loop": True,
            "animation_length": 4.0,
            "bones": {
                "hips": {"position": key((0, [0, 0, 0]), (2, [0, -0.55, 0]), (4, [0, 0, 0]))},
                "torso": {"rotation": key((0, [1, 0, 0]), (2, [3.5, 0, 0]), (4, [1, 0, 0]))},
                "chest": {"rotation": key((0, [2, 0, 0]), (2, [5, 0, 0]), (4, [2, 0, 0]))},
                "head": {"rotation": key((0, [0, 0, 0]), (1.3, [1.5, -4, 0]), (2.6, [-1, 3, 0]), (4, [0, 0, 0]))},
                "jaw": {"rotation": key((0, [0, 0, 0]), (3.0, [4, 0, 0]), (3.4, [0, 0, 0]))},
                "shoulder_left": {"rotation": key((0, [0, 0, -3]), (2, [0, 0, -6]), (4, [0, 0, -3]))},
                "shoulder_right": {"rotation": key((0, [0, 0, 3]), (2, [0, 0, 6]), (4, [0, 0, 3]))},
                "arm_left": {"rotation": key((0, [6, 0, -5]), (2, [10, 0, -8]), (4, [6, 0, -5]))},
                "arm_right": {"rotation": key((0, [-12, 0, 8]), (2, [-9, 0, 10]), (4, [-12, 0, 8]))},
                "forearm_right": {"rotation": key((0, [-35, 0, 0]), (2, [-32, 0, 0]), (4, [-35, 0, 0]))},
                "sword": {"rotation": key((0, [-10, 0, 0]), (2, [-12, 0, 0]), (4, [-10, 0, 0]))},
                "cape_top": {"rotation": key((0, [4, 0, 0]), (2, [7, 0, 0]), (4, [4, 0, 0]))},
                "cape_mid": {"rotation": key((0, [3, 0, 0]), (2.2, [9, 0, 0]), (4, [3, 0, 0]))},
                "cape_bottom": {"rotation": key((0, [2, 0, 0]), (2.35, [12, 0, 0]), (4, [2, 0, 0]))},
            },
        },
        "animation.cyclops_knight.walk": {
            "loop": True,
            "animation_length": 1.6,
            "bones": {
                "hips": {"position": key((0, [0, 0, 0]), (0.4, [0, -1.15, 0]), (0.8, [0, 0, 0]), (1.2, [0, -1.15, 0]), (1.6, [0, 0, 0])), "rotation": key((0, [0, 0, -3]), (0.8, [0, 0, 3]), (1.6, [0, 0, -3]))},
                "torso": {"rotation": key((0, [0, 8, 0]), (0.8, [0, -8, 0]), (1.6, [0, 8, 0]))},
                "chest": {"rotation": key((0, [6, -4, 0]), (0.8, [6, 4, 0]), (1.6, [6, -4, 0]))},
                "head": {"rotation": key((0, [-4, 0, 2]), (0.8, [-4, 0, -2]), (1.6, [-4, 0, 2]))},
                "leg_left": {"rotation": key((0, [-32, 0, 0]), (0.8, [28, 0, 0]), (1.6, [-32, 0, 0]))},
                "shin_left": {"rotation": key((0, [10, 0, 0]), (0.4, [40, 0, 0]), (0.8, [8, 0, 0]), (1.6, [10, 0, 0]))},
                "foot_left": {"rotation": key((0, [8, 0, 0]), (0.4, [-14, 0, 0]), (0.8, [0, 0, 0]), (1.6, [8, 0, 0]))},
                "leg_right": {"rotation": key((0, [28, 0, 0]), (0.8, [-32, 0, 0]), (1.6, [28, 0, 0]))},
                "shin_right": {"rotation": key((0, [8, 0, 0]), (0.8, [10, 0, 0]), (1.2, [40, 0, 0]), (1.6, [8, 0, 0]))},
                "foot_right": {"rotation": key((0, [0, 0, 0]), (0.8, [8, 0, 0]), (1.2, [-14, 0, 0]), (1.6, [0, 0, 0]))},
                "shoulder_left": {"rotation": key((0, [18, 0, -5]), (0.8, [-18, 0, -5]), (1.6, [18, 0, -5]))},
                "shoulder_right": {"rotation": key((0, [-10, 0, 5]), (0.8, [10, 0, 5]), (1.6, [-10, 0, 5]))},
                "cape_top": {"rotation": key((0, [10, 0, 0]), (0.4, [16, 0, 0]), (0.8, [10, 0, 0]), (1.2, [16, 0, 0]), (1.6, [10, 0, 0]))},
                "cape_mid": {"rotation": key((0, [8, 0, 0]), (0.5, [20, 0, 0]), (0.9, [8, 0, 0]), (1.3, [20, 0, 0]), (1.6, [8, 0, 0]))},
                "cape_bottom": {"rotation": key((0, [6, 0, 0]), (0.6, [26, 0, 0]), (1.0, [6, 0, 0]), (1.4, [26, 0, 0]), (1.6, [6, 0, 0]))},
            },
            "sound_effects": {"0.4": {"effect": "entity.cyclops_knight.step"}, "1.2": {"effect": "entity.cyclops_knight.step"}},
        },
        "animation.cyclops_knight.attack_swing": {
            "loop": False,
            "animation_length": 1.4,
            "bones": {
                "hips": {"rotation": key((0, [0, 0, 0]), (0.5, [0, -35, 0]), (0.75, [0, 45, 0]), (1.1, [0, 30, 0]), (1.4, [0, 0, 0]))},
                "torso": {"rotation": key((0, [0, 0, 0]), (0.5, [-6, -20, 0]), (0.75, [14, 25, 0]), (1.4, [0, 0, 0]))},
                "chest": {"rotation": key((0, [0, 0, 0]), (0.5, [-8, -18, -5]), (0.75, [18, 20, 6]), (1.4, [0, 0, 0]))},
                "head": {"rotation": key((0, [0, 0, 0]), (0.5, [-10, 30, 0]), (0.75, [8, -15, 0]), (1.4, [0, 0, 0]))},
                "shoulder_right": {"rotation": key((0, [0, 0, 5]), (0.5, [-160, -30, 30]), (0.7, [-160, -30, 30]), (0.85, [20, 20, 0]), (1.4, [0, 0, 5]))},
                "arm_right": {"rotation": key((0, [-12, 0, 8]), (0.5, [-40, -10, 20]), (0.85, [20, 10, 0]), (1.4, [-12, 0, 8]))},
                "forearm_right": {"rotation": key((0, [-35, 0, 0]), (0.5, [-90, 0, 0]), (0.85, [-10, 0, 0]), (1.4, [-35, 0, 0]))},
                "shoulder_left": {"rotation": key((0, [0, 0, -5]), (0.5, [-120, 40, -20]), (0.85, [10, -20, 0]), (1.4, [0, 0, -5]))},
                "forearm_left": {"rotation": key((0, [0, 0, 0]), (0.5, [-80, 0, 0]), (0.85, [-20, 0, 0]), (1.4, [0, 0, 0]))},
                "sword": {"rotation": key((0, [-10, 0, 0]), (0.5, [-30, 0, 0]), (0.85, [20, 0, 0]), (1.4, [-10, 0, 0]))},
                "cape_mid": {"rotation": key((0, [3, 0, 0]), (0.5, [-10, 0, 0]), (0.9, [35, 0, 0]), (1.4, [3, 0, 0]))},
                "cape_bottom": {"rotation": key((0, [2, 0, 0]), (0.6, [-15, 0, 0]), (1.0, [45, 0, 0]), (1.4, [2, 0, 0]))},
            },
            "sound_effects": {"0.65": {"effect": "entity.cyclops_knight.swing"}},
        },
        "animation.cyclops_knight.attack_slam": {
            "loop": False,
            "animation_length": 2.4,
            "bones": {
                "hips": {"position": key((0, [0, 0, 0]), (1.2, [0, 6, 0]), (1.8, [0, -3, 0]), (2.4, [0, 0, 0])), "rotation": key((0, [0, 0, 0]), (1.2, [-10, 0, 0]), (1.8, [8, 0, 0]), (2.4, [0, 0, 0]))},
                "torso": {"rotation": key((0, [0, 0, 0]), (1.2, [-18, 0, 0]), (1.8, [22, 0, 0]), (2.4, [0, 0, 0]))},
                "chest": {"rotation": key((0, [0, 0, 0]), (1.2, [-25, 0, 0]), (1.8, [30, 0, 0]), (2.4, [0, 0, 0]))},
                "head": {"rotation": key((0, [0, 0, 0]), (1.2, [-30, 0, 0]), (1.8, [20, 0, 0]), (2.4, [0, 0, 0]))},
                "jaw": {"rotation": key((0, [0, 0, 0]), (1.0, [18, 0, 0]), (1.9, [24, 0, 0]), (2.4, [0, 0, 0]))},
                "shoulder_right": {"rotation": key((0, [0, 0, 5]), (1.2, [-175, 0, 10]), (1.75, [-175, 0, 10]), (1.8, [-20, 0, 5]), (2.4, [0, 0, 5]))},
                "shoulder_left": {"rotation": key((0, [0, 0, -5]), (1.2, [-175, 0, -10]), (1.75, [-175, 0, -10]), (1.8, [-20, 0, -5]), (2.4, [0, 0, -5]))},
                "sword": {"rotation": key((0, [-10, 0, 0]), (1.2, [0, 0, 0]), (1.8, [-5, 0, 0]), (2.4, [-10, 0, 0]))},
                "leg_left": {"rotation": key((0, [0, 0, 0]), (1.2, [-25, 0, -8]), (1.8, [20, 0, -10]), (2.4, [0, 0, 0]))},
                "leg_right": {"rotation": key((0, [0, 0, 0]), (1.2, [-25, 0, 8]), (1.8, [20, 0, 10]), (2.4, [0, 0, 0]))},
                "cape_top": {"rotation": key((0, [4, 0, 0]), (1.2, [-20, 0, 0]), (1.85, [40, 0, 0]), (2.4, [4, 0, 0]))},
                "cape_mid": {"rotation": key((0, [3, 0, 0]), (1.3, [-25, 0, 0]), (1.95, [55, 0, 0]), (2.4, [3, 0, 0]))},
                "cape_bottom": {"rotation": key((0, [2, 0, 0]), (1.4, [-30, 0, 0]), (2.05, [65, 0, 0]), (2.4, [2, 0, 0]))},
            },
            "sound_effects": {"0.1": {"effect": "entity.cyclops_knight.armor"}, "1.8": {"effect": "entity.cyclops_knight.slam"}},
        },
        "animation.cyclops_knight.roar": {
            "loop": False,
            "animation_length": 2.2,
            "bones": {
                "hips": {"position": key((0, [0, 0, 0]), (0.4, [0, -2, 0]), (0.8, [0, 1, 0]), (2.2, [0, 0, 0]))},
                "torso": {"rotation": key((0, [0, 0, 0]), (0.4, [12, 0, 0]), (0.8, [-18, 0, 0]), (1.8, [-14, 0, 0]), (2.2, [0, 0, 0]))},
                "chest": {"rotation": key((0, [0, 0, 0]), (0.4, [14, 0, 0]), (0.8, [-22, 0, 0]), (1.8, [-18, 0, 0]), (2.2, [0, 0, 0]))},
                "head": {"rotation": key((0, [0, 0, 0]), (0.4, [20, 0, 0]), (0.8, [-35, 0, 0]), (1.0, [-38, 3, 0]), (1.2, [-36, -3, 0]), (1.6, [-38, 3, 0]), (2.2, [0, 0, 0]))},
                "jaw": {"rotation": key((0, [0, 0, 0]), (0.8, [32, 0, 0]), (1.8, [30, 0, 0]), (2.2, [0, 0, 0]))},
                "shoulder_right": {"rotation": key((0, [0, 0, 5]), (0.8, [-60, 0, 60]), (1.8, [-60, 0, 60]), (2.2, [0, 0, 5]))},
                "shoulder_left": {"rotation": key((0, [0, 0, -5]), (0.8, [-60, 0, -60]), (1.8, [-60, 0, -60]), (2.2, [0, 0, -5]))},
                "sword": {"rotation": key((0, [-10, 0, 0]), (0.8, [-30, 0, -20]), (1.8, [-30, 0, -20]), (2.2, [-10, 0, 0]))},
            },
            "sound_effects": {"0.75": {"effect": "entity.cyclops_knight.roar"}},
        },
        "animation.cyclops_knight.phase_transition": {
            "loop": False,
            "animation_length": 3.0,
            "bones": {
                "root": {"position": key((0, [0, 0, 0]), (0.15, [0, 0.7, 0]), (0.3, [0, 0, 0]), (0.45, [0, 0.7, 0]), (0.6, [0, 0, 0]))},
                "chest": {"rotation": key((0, [0, 0, 0]), (0.6, [-18, 0, 0]), (1.2, [-24, 0, 0]), (2.2, [-10, 0, 0]), (3.0, [0, 0, 0]))},
                "head": {"rotation": key((0, [0, 0, 0]), (0.6, [-30, 0, 0]), (1.8, [-38, 0, 0]), (3.0, [0, 0, 0]))},
                "jaw": {"rotation": key((0, [0, 0, 0]), (0.6, [30, 0, 0]), (2.4, [32, 0, 0]), (3.0, [0, 0, 0]))},
                "cape_top": {"rotation": key((0, [4, 0, 0]), (0.6, [35, 0, 0]), (1.6, [18, 0, 0]), (3.0, [4, 0, 0]))},
                "cape_mid": {"rotation": key((0, [3, 0, 0]), (0.7, [55, 0, 0]), (1.7, [20, 0, 0]), (3.0, [3, 0, 0]))},
            },
            "sound_effects": {"0.4": {"effect": "entity.cyclops_knight.roar"}, "1.8": {"effect": "entity.cyclops_knight.armor"}},
        },
        "animation.cyclops_knight.cinematic_spawn": {
            "loop": False,
            "animation_length": 6.0,
            "bones": {
                "root": {"position": key((0, [0, -95, 0]), (2.5, [0, -95, 0]), (3.2, [0, 0, 0]))},
                "hips": {"rotation": key((0, [35, 0, 0]), (3.2, [45, 0, 0]), (4.6, [0, 0, 0]), (6.0, [0, 0, 0])), "position": key((0, [0, 0, 0]), (3.2, [0, -18, 0]), (3.8, [0, -18, 0]), (4.6, [0, 0, 0]))},
                "torso": {"rotation": key((0, [30, 0, 0]), (3.2, [30, 0, 0]), (4.6, [-6, 0, 0]), (5.0, [-14, 0, 0]), (6.0, [0, 0, 0]))},
                "head": {"rotation": key((0, [40, 0, 0]), (3.8, [38, 0, 0]), (4.4, [-6, 0, 0]), (5.0, [-30, 0, 0]), (6.0, [0, 0, 0]))},
                "jaw": {"rotation": key((0, [0, 0, 0]), (4.9, [0, 0, 0]), (5.1, [30, 0, 0]), (5.7, [28, 0, 0]), (6.0, [0, 0, 0]))},
                "leg_left": {"rotation": key((0, [-60, 0, 0]), (3.2, [-70, 0, 0]), (4.6, [0, 0, 0]))},
                "leg_right": {"rotation": key((0, [-60, 0, 0]), (3.2, [-70, 0, 0]), (4.6, [0, 0, 0]))},
                "shin_left": {"rotation": key((0, [90, 0, 0]), (3.2, [95, 0, 0]), (4.6, [0, 0, 0]))},
                "shin_right": {"rotation": key((0, [90, 0, 0]), (3.2, [95, 0, 0]), (4.6, [0, 0, 0]))},
                "shoulder_right": {"rotation": key((0, [-30, 0, 10]), (4.6, [-10, 0, 5]), (5.0, [-70, 0, 55]), (5.6, [-70, 0, 55]), (6.0, [0, 0, 5]))},
                "shoulder_left": {"rotation": key((0, [-30, 0, -10]), (4.6, [-10, 0, -5]), (5.0, [-70, 0, -55]), (5.6, [-70, 0, -55]), (6.0, [0, 0, -5]))},
                "sword": {"rotation": key((0, [0, 0, 0]), (4.6, [-10, 0, 0]), (5.0, [-35, 0, -25]), (5.6, [-35, 0, -25]), (6.0, [-10, 0, 0]))},
                "cape_top": {"rotation": key((0, [-40, 0, 0]), (3.2, [-60, 0, 0]), (3.4, [40, 0, 0]), (4.0, [10, 0, 0]), (6.0, [4, 0, 0]))},
                "cape_mid": {"rotation": key((0, [-40, 0, 0]), (3.25, [-60, 0, 0]), (3.5, [55, 0, 0]), (4.2, [12, 0, 0]), (6.0, [3, 0, 0]))},
                "cape_bottom": {"rotation": key((0, [-40, 0, 0]), (3.3, [-60, 0, 0]), (3.6, [70, 0, 0]), (4.4, [14, 0, 0]), (6.0, [2, 0, 0]))},
            },
            "sound_effects": {"3.2": {"effect": "entity.cyclops_knight.slam"}, "4.0": {"effect": "entity.cyclops_knight.armor"}, "5.0": {"effect": "entity.cyclops_knight.roar"}},
        },
        "animation.cyclops_knight.death": {
            "loop": "hold_on_last_frame",
            "animation_length": 4.5,
            "bones": {
                "hips": {"position": key((0, [0, 0, 0]), (1.2, [0, -6, 0]), (2.6, [0, -22, 0]), (3.4, [0, -40, 0]), (4.5, [0, -40, 0])), "rotation": key((0, [0, 0, 0]), (1.2, [8, 0, 0]), (2.6, [20, 0, 0]), (3.4, [85, 0, 0]), (4.5, [85, 0, 0]))},
                "torso": {"rotation": key((0, [0, 0, 0]), (1.2, [12, 0, 0]), (2.6, [18, 0, 0]), (3.4, [-6, 0, 0]), (4.5, [-6, 0, 0]))},
                "head": {"rotation": key((0, [0, 0, 0]), (0.6, [-25, 0, 0]), (1.2, [10, 0, 0]), (2.6, [25, 0, 0]), (3.4, [-15, 0, -8]), (4.5, [-15, 0, -8]))},
                "jaw": {"rotation": key((0, [0, 0, 0]), (0.5, [28, 0, 0]), (1.6, [24, 0, 0]), (3.4, [10, 0, 0]), (4.5, [10, 0, 0]))},
                "leg_left": {"rotation": key((0, [0, 0, 0]), (1.2, [-45, 0, -6]), (2.6, [-80, 0, -8]), (3.4, [-85, 0, -10]), (4.5, [-85, 0, -10]))},
                "leg_right": {"rotation": key((0, [0, 0, 0]), (1.2, [-40, 0, 6]), (2.6, [-75, 0, 8]), (3.4, [-85, 0, 10]), (4.5, [-85, 0, 10]))},
                "shoulder_right": {"rotation": key((0, [0, 0, 5]), (1.2, [-30, 0, 15]), (2.6, [-50, 0, 20]), (3.4, [-85, 0, 35]), (4.5, [-85, 0, 35]))},
                "shoulder_left": {"rotation": key((0, [0, 0, -5]), (1.2, [-20, 0, -15]), (2.6, [-40, 0, -25]), (3.4, [-80, 0, -45]), (4.5, [-80, 0, -45]))},
                "sword": {"rotation": key((0, [-10, 0, 0]), (1.2, [-40, 0, 0]), (2.0, [-60, 0, 30]), (3.4, [-70, 0, 40]), (4.5, [-70, 0, 40]))},
                "cape_top": {"rotation": key((0, [4, 0, 0]), (1.2, [20, 0, 0]), (2.6, [30, 0, 0]), (3.4, [-90, 0, 0]), (4.5, [-90, 0, 0]))},
                "cape_mid": {"rotation": key((0, [3, 0, 0]), (1.3, [25, 0, 0]), (2.7, [40, 0, 0]), (3.5, [-10, 0, 0]), (4.5, [-10, 0, 0]))},
            },
            "sound_effects": {"0.2": {"effect": "entity.cyclops_knight.death"}, "3.3": {"effect": "entity.cyclops_knight.slam"}},
        },
    }
    return {"format_version": "1.8.0", "animations": animations}


class Image:
    def __init__(self, w: int, h: int, color=(0, 0, 0, 0)) -> None:
        self.w = w
        self.h = h
        self.px = [color] * (w * h)

    def set(self, x: int, y: int, c) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y * self.w + x] = tuple(max(0, min(255, int(v))) for v in c)

    def get(self, x: int, y: int):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[y * self.w + x]
        return (0, 0, 0, 0)

    def rect(self, x0: int, y0: int, x1: int, y1: int, c) -> None:
        for y in range(max(0, y0), min(self.h, y1)):
            off = y * self.w
            for x in range(max(0, x0), min(self.w, x1)):
                self.px[off + x] = c

    def line(self, x0: int, y0: int, x1: int, y1: int, c, width=1) -> None:
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            for yy in range(y - width, y + width + 1):
                for xx in range(x - width, x + width + 1):
                    if (xx - x) ** 2 + (yy - y) ** 2 <= width * width:
                        self.set(xx, yy, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def circle(self, cx: int, cy: int, r: int, c, fill=True) -> None:
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if (fill and d2 <= r * r) or (not fill and r * r - r * 3 <= d2 <= r * r + r * 3):
                    self.set(x, y, c)

    def save_png(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = bytearray()
        for y in range(self.h):
            raw.append(0)
            for r, g, b, a in self.px[y * self.w:(y + 1) * self.w]:
                raw.extend((r, g, b, a))
        def chunk(kind: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        data = bytearray(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
        data.extend(chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0)))
        data.extend(chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
        data.extend(chunk(b"IEND", b""))
        path.write_bytes(bytes(data))


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def clamp_color(c):
    return tuple(max(0, min(255, int(v))) for v in c)


def shade_material(mat: str, x: int, y: int, rng: random.Random, enraged=False):
    lo, mid, hi = PALETTE[mat]
    u = (x % TILE) / (TILE - 1)
    v = (y % TILE) / (TILE - 1)
    grain = (math.sin(u * 37.0 + v * 11.0) + math.sin(u * 13.0 - v * 31.0) + math.sin((u + v) * 47.0)) / 3
    scratches = 0.0
    if mat in {"DARK_STEEL", "STEEL", "BLADE", "BRONZE"}:
        scratches = 0.24 if ((x * 7 + y * 3) % 61 == 0 or (x * 5 - y * 11) % 89 == 0) else 0
    t = 0.38 + 0.20 * grain + 0.18 * (1 - abs(u - 0.5) * 2) + scratches
    c = mix(lo, hi, max(0, min(1, t)))
    if mat == "CHAIN":
        ring = ((x // 8 + y // 8) % 2 == 0 and (x % 16 in range(3, 12) or y % 16 in range(3, 12)))
        c = mix(c, hi if ring else lo, 0.33)
    elif mat == "CLOTH":
        fold = 0.5 + 0.5 * math.sin(u * 8 * math.pi + math.sin(v * 8))
        c = mix(lo, hi, 0.18 + 0.40 * fold + 0.18 * (1 - v))
        if (x + y * 3) % 97 == 0:
            c = mix(c, (20, 3, 5), 0.7)
    elif mat == "FLESH":
        pore = 0.05 if (x * 13 + y * 17) % 29 == 0 else 0
        c = mix(lo, hi, 0.34 + 0.22 * grain + pore)
    elif mat == "HORN":
        bands = 0.5 + 0.5 * math.sin(v * 12 * math.pi + u * 2)
        c = mix(lo, hi, 0.2 + 0.56 * bands)
    elif mat in {"EYE", "RUNE", "BLOOD_RUNE"}:
        pulse = 0.5 + 0.5 * math.sin((u - 0.5) ** 2 * 20 + v * 16)
        c = mix(mid, hi, 0.35 + 0.45 * pulse)
    elif mat == "BLACK":
        c = mix(lo, mid, 0.15 + 0.18 * grain)
    if enraged and mat in {"DARK_STEEL", "STEEL", "CHAIN", "BLACK", "FLESH", "CLOTH"}:
        c = clamp_color((c[0] + 28, int(c[1] * 0.70), c[2] + 22))
    return (*c, 255)


def draw_runes(img: Image, ox: int, oy: int, color, glow=False) -> None:
    rng = random.Random(9001 + ox + oy)
    for i in range(18):
        cx = ox + 20 + rng.randrange(0, 216)
        cy = oy + 18 + rng.randrange(0, 218)
        size = rng.randrange(7, 18)
        kind = i % 4
        if kind == 0:
            img.line(cx, cy - size, cx, cy + size, color, 1 if not glow else 3)
            img.line(cx - size // 2, cy, cx + size // 2, cy, color, 1 if not glow else 3)
        elif kind == 1:
            img.line(cx - size, cy + size, cx, cy - size, color, 1 if not glow else 3)
            img.line(cx, cy - size, cx + size, cy + size, color, 1 if not glow else 3)
        elif kind == 2:
            img.circle(cx, cy, size // 2, color, fill=False)
            img.line(cx, cy - size, cx, cy + size, color, 1 if not glow else 2)
        else:
            img.line(cx - size, cy, cx + size, cy, color, 1 if not glow else 3)
            img.line(cx - size // 2, cy - size, cx + size // 2, cy + size, color, 1 if not glow else 3)


def generate_textures(enraged=False, glow=False) -> Image:
    img = Image(ATLAS, ATLAS, (0, 0, 0, 0 if glow else 255))
    rng = random.Random(424242 + (17 if enraged else 0) + (99 if glow else 0))
    for mat, (tx, ty) in MATERIALS.items():
        ox, oy = tx * TILE, ty * TILE
        if glow:
            base = (0, 0, 0, 0)
            img.rect(ox, oy, ox + TILE, oy + TILE, base)
            if mat in {"EYE", "RUNE", "BLOOD_RUNE"}:
                color = (255, 70, 15, 230) if not enraged else (255, 24, 95, 240)
                for y in range(oy, oy + TILE):
                    for x in range(ox, ox + TILE):
                        u = (x - ox - 128) / 128
                        v = (y - oy - 128) / 128
                        radial = max(0.0, 1.0 - math.sqrt(u * u + v * v))
                        pulse = 0.35 + 0.65 * radial
                        if mat == "EYE":
                            img.set(x, y, (255, int(90 + 130 * pulse), int(18 + 70 * pulse), int(120 + 110 * pulse)))
                        else:
                            if ((x - ox) // 9 + (y - oy) // 7) % 5 == 0:
                                img.set(x, y, color)
                draw_runes(img, ox, oy, (255, 180 if not enraged else 80, 50 if not enraged else 160, 255), glow=True)
            continue
        for y in range(oy, oy + TILE):
            for x in range(ox, ox + TILE):
                img.set(x, y, shade_material(mat, x, y, rng, enraged=enraged))
        # Tile-specific overlays.
        if mat in {"DARK_STEEL", "STEEL", "BLADE"}:
            for _ in range(75):
                x = ox + rng.randrange(8, TILE - 8)
                y = oy + rng.randrange(8, TILE - 8)
                length = rng.randrange(8, 32)
                img.line(x, y, x + rng.randrange(-length, length), y + rng.randrange(-length // 3, length // 3 + 1), (210, 220, 228, 120), 1)
            for i in range(0, TILE, 32):
                img.line(ox + i, oy, ox + i - 40, oy + TILE, (255, 255, 255, 38), 1)
        if mat == "BRONZE":
            for _ in range(42):
                img.circle(ox + rng.randrange(12, 244), oy + rng.randrange(12, 244), rng.randrange(2, 5), (255, 206, 99, 255), fill=True)
        if mat == "CHAIN":
            for y in range(oy + 8, oy + TILE - 8, 16):
                for x in range(ox + 8, ox + TILE - 8, 16):
                    img.circle(x, y, 5, (176, 185, 195, 255), fill=False)
        if mat in {"RUNE", "BLOOD_RUNE"}:
            draw_runes(img, ox, oy, (255, 205, 70, 255) if not enraged else (255, 90, 155, 255))
        if mat == "EYE":
            img.circle(ox + 128, oy + 128, 84, (255, 115, 16, 255), fill=True)
            img.circle(ox + 128, oy + 128, 52, (255, 210, 58, 255), fill=True)
            img.circle(ox + 128, oy + 128, 16, (0, 0, 0, 255), fill=True)
            img.line(ox + 128, oy + 45, ox + 128, oy + 211, (12, 8, 8, 255), 5)
        if mat == "CLOTH":
            for _ in range(18):
                x = ox + rng.randrange(0, TILE)
                img.line(x, oy, x - rng.randrange(-28, 29), oy + TILE, (22, 0, 4, 90), 1)
    return img


def write_textures() -> None:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    outputs = [
        ("cyclops_knight.png", generate_textures(False, False)),
        ("cyclops_knight_glowmask.png", generate_textures(False, True)),
        ("cyclops_knight_enraged.png", generate_textures(True, False)),
        ("cyclops_knight_enraged_glowmask.png", generate_textures(True, True)),
    ]
    for name, img in outputs:
        img.save_png(TEX_DIR / name)
    mcmeta = {"texture": {"blur": True, "clamp": False}}
    for name in ("cyclops_knight.png.mcmeta", "cyclops_knight_enraged.png.mcmeta"):
        (TEX_DIR / name).write_text(json.dumps(mcmeta, indent=2) + "\n", encoding="utf-8")


def validate(geo: dict, animations: dict, expected_bones: int, expected_cubes: int) -> None:
    geometry = geo["minecraft:geometry"][0]
    bones = geometry["bones"]
    bone_names = {bone["name"] for bone in bones}
    assert len(bone_names) == len(bones), "Duplicate bone name in geometry"
    assert len(bones) == expected_bones
    assert sum(len(b.get("cubes", [])) for b in bones) == expected_cubes
    assert expected_cubes >= 450, f"Model lost detail: only {expected_cubes} cubes"
    for bone in bones:
        parent = bone.get("parent")
        assert parent is None or parent in bone_names, f"Missing parent {parent} for {bone['name']}"
    required = {
        "animation.cyclops_knight.idle",
        "animation.cyclops_knight.walk",
        "animation.cyclops_knight.attack_swing",
        "animation.cyclops_knight.attack_slam",
        "animation.cyclops_knight.roar",
        "animation.cyclops_knight.phase_transition",
        "animation.cyclops_knight.cinematic_spawn",
        "animation.cyclops_knight.death",
    }
    assert required <= set(animations["animations"]), sorted(required - set(animations["animations"]))
    missing = sorted({
        bone_name
        for animation in animations["animations"].values()
        for bone_name in animation.get("bones", {})
        if bone_name not in bone_names
    })
    assert not missing, f"Animations reference missing bones: {missing}"
    for name in (
        "cyclops_knight.png",
        "cyclops_knight_glowmask.png",
        "cyclops_knight_enraged.png",
        "cyclops_knight_enraged_glowmask.png",
    ):
        data = (TEX_DIR / name).read_bytes()
        assert data[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10]), name
        assert struct.unpack(">II", data[16:24]) == (ATLAS, ATLAS), name


def main() -> None:
    GEO_OUT.parent.mkdir(parents=True, exist_ok=True)
    ANIM_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)

    geo, bone_count, cube_count = build_model()
    animations = build_animations()
    GEO_OUT.write_text(json.dumps(geo, indent=2) + "\n", encoding="utf-8")
    ANIM_OUT.write_text(json.dumps(animations, indent=2) + "\n", encoding="utf-8")
    write_textures()
    validate(geo, animations, bone_count, cube_count)

    report = {
        "asset": "Cyclops Knight boss",
        "minecraft": "1.21.1",
        "loader": "NeoForge",
        "animation_runtime": "GeckoLib",
        "bones": bone_count,
        "cubes": cube_count,
        "texture_size": [ATLAS, ATLAS],
        "textures": 4,
        "animations": len(animations["animations"]),
        "design_notes": [
            "Layered rotated armour plates instead of a single block body.",
            "Faceted helmet, segmented horns, one glowing eye, tattered cloth and rune blade.",
            "High-resolution mathematical material atlas: brushed steel, bronze, chainmail, horn, flesh, cloth, eye and runes.",
            "Glow masks isolate the eye and runes for GeckoLib AutoGlowingGeoLayer.",
        ],
    }
    REPORT_OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Generated Cyclops Knight: {bone_count} bones, {cube_count} cubes, {len(animations['animations'])} animations, 4 textures.")


if __name__ == "__main__":
    main()
