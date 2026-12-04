#!/usr/bin/env python3
"""Generate the complete Cyclops Knight visual asset set.

Outputs a deterministic GeckoLib/Bedrock model, animation library and four
1024px RGBA textures using only the Python standard library. The model uses
many small, rotated armour plates instead of attempting a 10,000-cube brute
force mesh, which would be wasteful for Minecraft's entity renderer.
"""
from __future__ import annotations

import json
import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/main/resources/assets/claudeinfinite"
GEO_OUT = ASSETS / "geo/cyclops_knight.geo.json"
ANIM_OUT = ASSETS / "animations/cyclops_knight.animation.json"
TEX_OUT = ASSETS / "textures/entity"
REPORT_OUT = ROOT / "docs/cyclops_knight_asset_report.json"
ATLAS = 1024
TILE = 256

MATERIALS = {
    "DARK_STEEL": (0, 0), "STEEL": (1, 0), "BRONZE": (2, 0), "CHAIN": (3, 0),
    "LEATHER": (0, 1), "CLOTH": (1, 1), "FLESH": (2, 1), "HORN": (3, 1),
    "BLADE": (0, 2), "EYE": (1, 2), "RUNE": (2, 2), "BLACK": (3, 2),
}


def r3(v):
    if isinstance(v, (list, tuple)):
        return [round(float(x), 3) for x in v]
    return round(float(v), 3)


def stable_hash(text: str) -> int:
    return zlib.crc32(text.encode("utf-8")) & 0xFFFFFFFF


class ModelBuilder:
    def __init__(self):
        self.bones = []
        self.by_name = {}
        self.cube_count = 0

    def bone(self, name, parent=None, pivot=(0, 0, 0), rotation=None, mirror=False):
        b = {"name": name, "pivot": r3(pivot)}
        if parent:
            b["parent"] = parent
        if rotation:
            b["rotation"] = r3(rotation)
        if mirror:
            b["mirror"] = True
        b["cubes"] = []
        self.bones.append(b)
        self.by_name[name] = b
        return name

    def cube(self, bone, origin, size, mat="DARK_STEEL", rotation=None, pivot=None,
             inflate=None, mirror=False):
        idx = len(self.by_name[bone]["cubes"])
        tx, ty = MATERIALS[mat]
        h = stable_hash(f"{bone}:{idx}:{mat}")
        # Every material owns a 256px tile. Jitter provides local variation while
        # retaining enough room for the largest box-UV footprint.
        u = tx * TILE + 12 + (h % 84)
        v = ty * TILE + 12 + ((h >> 9) % 84)
        c = {"origin": r3(origin), "size": r3(size), "uv": [u, v]}
        if rotation:
            c["rotation"] = r3(rotation)
            c["pivot"] = r3(pivot if pivot is not None else origin)
        if inflate is not None and abs(inflate) > 1e-6:
            c["inflate"] = round(float(inflate), 3)
        if mirror:
            c["mirror"] = True
        self.by_name[bone]["cubes"].append(c)
        self.cube_count += 1

    def mirrored_cube(self, left_bone, right_bone, origin, size, **kw):
        self.cube(left_bone, origin, size, **kw)
        ox, oy, oz = origin
        sx, sy, sz = size
        rot = kw.get("rotation")
        piv = kw.get("pivot")
        right_kw = dict(kw)
        if rot:
            right_kw["rotation"] = [rot[0], -rot[1], -rot[2]]
        if piv:
            right_kw["pivot"] = [-piv[0], piv[1], piv[2]]
        right_kw["mirror"] = True
        self.cube(right_bone, [-ox - sx, oy, oz], size, **right_kw)

    def rivet_line(self, bone, start, end, count, mat="BRONZE", radius=0.62):
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            x = start[0] + (end[0] - start[0]) * t
            y = start[1] + (end[1] - start[1]) * t
            z = start[2] + (end[2] - start[2]) * t
            self.cube(bone, [x-radius, y-radius, z-radius], [radius*2]*3, mat, inflate=0.08)

    def spike_chain(self, bone, base, direction, segments, start_size, mat="HORN", bend=(0, 0, 0)):
        x, y, z = base
        dx, dy, dz = direction
        bx, by, bz = bend
        size = start_size
        for i in range(segments):
            t = i / max(1, segments - 1)
            length = 2.8 + (1.0 - t) * 1.4
            px = x + dx * i * 2.45 + bx * i * i
            py = y + dy * i * 2.45 + by * i * i
            pz = z + dz * i * 2.45 + bz * i * i
            self.cube(bone, [px-size/2, py, pz-size/2], [size, length, size], mat,
                      rotation=[dz*18, 0, -dx*18], pivot=[px, py, pz])
            size *= 0.79


def add_armour_ring(m, bone, y, half_w, depth, strips, height, mat, front_z=-6.0):
    # A faceted ring: narrow rotated strips form a rounded silhouette.
    for side in (-1, 1):
        for i in range(strips):
            t = (i + 0.5) / strips
            x = side * (half_w - t * 2.8)
            z = front_z + (t - 0.5) * depth * 0.35
            ang = side * (8 + t * 16)
            m.cube(bone, [x-1.55, y, z], [3.1, height, depth], mat,
                   rotation=[0, ang, side*2], pivot=[x, y+height/2, 0])


def build_model():
    m = ModelBuilder()
    m.bone("root", pivot=[0, 0, 0])
    m.bone("pelvis", "root", [0, 43, 0])
    m.bone("waist", "pelvis", [0, 52, 0])
    m.bone("torso", "waist", [0, 58, 0])
    m.bone("chest", "torso", [0, 68, 0])
    m.bone("neck", "chest", [0, 76, 0])
    m.bone("head", "neck", [0, 81, 0])
    m.bone("jaw", "head", [0, 77, -2])
    m.bone("eye", "head", [0, 82, -7.6])
    m.bone("horn_l", "head", [6.5, 91, 0])
    m.bone("horn_r", "head", [-6.5, 91, 0], mirror=True)

    for side, sign in (("l", 1), ("r", -1)):
        m.bone(f"shoulder_{side}", "chest", [sign*13, 70, 0], mirror=sign < 0)
        m.bone(f"upper_arm_{side}", f"shoulder_{side}", [sign*17, 63, 0], mirror=sign < 0)
        m.bone(f"elbow_{side}", f"upper_arm_{side}", [sign*17.5, 52, 0], mirror=sign < 0)
        m.bone(f"forearm_{side}", f"elbow_{side}", [sign*17.5, 49, 0], mirror=sign < 0)
        m.bone(f"hand_{side}", f"forearm_{side}", [sign*17.5, 37, 0], mirror=sign < 0)
        m.bone(f"thigh_{side}", "pelvis", [sign*6.2, 42, 0], mirror=sign < 0)
        m.bone(f"knee_{side}", f"thigh_{side}", [sign*6.2, 26, 0], mirror=sign < 0)
        m.bone(f"shin_{side}", f"knee_{side}", [sign*6.2, 23, 0], mirror=sign < 0)
        m.bone(f"ankle_{side}", f"shin_{side}", [sign*6.2, 8, 0], mirror=sign < 0)
        m.bone(f"foot_{side}", f"ankle_{side}", [sign*6.2, 5, -1], mirror=sign < 0)

    m.bone("sword", "hand_r", [-17.5, 37, -1])
    m.bone("cape_top", "chest", [0, 72, 6])
    m.bone("cape_mid", "cape_top", [0, 58, 6.5])
    m.bone("cape_bottom", "cape_mid", [0, 43, 7])
    m.bone("cape_tail_l", "cape_bottom", [5, 29, 7])
    m.bone("cape_tail_r", "cape_bottom", [-5, 29, 7])

    # Under-armour anatomy and articulated mail.
    m.cube("pelvis", [-10, 39, -5.5], [20, 10, 11], "CHAIN", inflate=0.25)
    m.cube("waist", [-9, 49, -4.8], [18, 10, 9.6], "LEATHER", inflate=0.15)
    m.cube("torso", [-11, 54, -5.8], [22, 14, 11.6], "CHAIN", inflate=0.3)
    m.cube("chest", [-13, 63, -6.8], [26, 12, 13.6], "DARK_STEEL", inflate=0.35)
    add_armour_ring(m, "chest", 64, 13.5, 3.0, 4, 9.0, "DARK_STEEL", -8.2)

    # Layered cuirass with a raised sternum, bronze borders and engraved rune studs.
    for i in range(5):
        y = 62.5 + i * 2.15
        w = 21.5 - i * 1.2
        m.cube("chest", [-w/2, y, -8.4-i*0.08], [w, 2.4, 2.1], "STEEL",
               rotation=[-5-i*1.2, 0, 0], pivot=[0, y+1.2, -7])
        m.cube("chest", [-w/2-0.35, y+1.65, -8.8], [w+0.7, 0.72, 0.72], "BRONZE")
    m.cube("chest", [-1.2, 62.5, -10.0], [2.4, 11.5, 1.45], "RUNE", inflate=0.08)
    for sign in (-1, 1):
        for i in range(4):
            y = 64 + i * 2.15
            x = sign * (3.0 + i*0.55)
            m.cube("chest", [x-1.0, y, -9.65], [2.0, 1.2, 1.0], "BRONZE",
                   rotation=[0, 0, sign*(18+i*3)], pivot=[x, y, -9])
    m.rivet_line("chest", [-10.5, 72.3, -7.4], [10.5, 72.3, -7.4], 9)

    # Back plate, collar and gorget.
    m.cube("chest", [-11.8, 64, 5.5], [23.6, 10, 2.0], "DARK_STEEL", rotation=[5,0,0], pivot=[0,69,6])
    for i in range(3):
        m.cube("neck", [-6.5+i*0.5, 74+i*1.25, -5.5], [13-i, 2.0, 11], "BRONZE" if i == 0 else "STEEL", inflate=0.12)
    m.cube("neck", [-4.5, 75, -3.8], [9, 6, 7.6], "FLESH")

    # Belt, buckle, segmented faulds and tassets.
    m.cube("pelvis", [-12, 46.2, -6.2], [24, 3.0, 12.4], "LEATHER", inflate=0.2)
    m.cube("pelvis", [-3.1, 45.5, -7.4], [6.2, 4.5, 1.7], "BRONZE", inflate=0.16)
    m.cube("pelvis", [-1.8, 46.25, -7.8], [3.6, 3.0, 0.8], "RUNE")
    for side in (-1, 0, 1):
        for layer in range(4):
            x = side * 7.0
            y = 42.5 - layer*2.2
            w = 7.2 if side else 8.0
            rotz = side * (5 + layer*2)
            m.cube("pelvis", [x-w/2, y, -6.6], [w, 3.0, 2.0], "DARK_STEEL",
                   rotation=[-7-layer*2, 0, rotz], pivot=[x,y+1.5,-5.7])
            m.cube("pelvis", [x-w/2, y-0.15, -7.0], [w, 0.65, 0.7], "BRONZE")
    for sign in (-1, 1):
        for layer in range(3):
            x = sign*11.1
            y = 43-layer*2.5
            m.cube("pelvis", [x-2.7, y, -3.8], [5.4, 3.3, 7.6], "STEEL",
                   rotation=[0, sign*12, sign*(8+layer*3)], pivot=[x,y+1.5,0])

    # Helmet shell: overlapping facets create a curved dome.
    m.cube("head", [-6.7, 76.5, -6.2], [13.4, 12.5, 12.4], "FLESH")
    for ring, (y, radius, height) in enumerate(((78,7.7,4.4),(82,7.3,4.0),(86,6.4,3.8),(89,5.0,3.2))):
        facets = 10
        for i in range(facets):
            a = (i/facets)*math.tau
            x = math.sin(a)*radius*0.68
            z = math.cos(a)*radius*0.68
            m.cube("head", [x-2.3, y, z-2.0], [4.6, height, 4.0], "DARK_STEEL",
                   rotation=[0, math.degrees(a), 0], pivot=[x,y+height/2,z], inflate=0.12)
    # Face frame and one-eye socket.
    m.cube("head", [-7.8, 78.0, -8.1], [15.6, 8.8, 2.2], "DARK_STEEL", inflate=0.15)
    for sign in (-1,1):
        m.cube("head", [sign*3.4-(3.2 if sign<0 else 0), 80.0, -9.1], [3.2, 5.2, 1.4], "BRONZE",
               rotation=[0,0,sign*18], pivot=[sign*3.3,82.5,-8.5])
        m.cube("head", [sign*5.4-(2.0 if sign<0 else 0), 77.0, -8.7], [2.0, 8.5, 1.5], "STEEL",
               rotation=[0,0,sign*9], pivot=[sign*5.4,81,-8])
    m.cube("head", [-1.15, 75.2, -9.4], [2.3, 8.4, 1.8], "BRONZE", rotation=[-8,0,0], pivot=[0,80,-8.5])
    m.cube("eye", [-4.3, 79.1, -9.65], [8.6, 5.8, 1.05], "BLACK", inflate=0.05)
    m.cube("eye", [-3.25, 79.9, -10.0], [6.5, 4.1, 0.9], "EYE", inflate=0.12)
    m.cube("eye", [-0.72, 79.55, -10.45], [1.44, 4.8, 0.7], "BLACK")
    m.rivet_line("head", [-6.2, 87.2, -6.8], [6.2, 87.2, -6.8], 7)
    # Crown crest and rear neck guard.
    for i in range(7):
        y = 88+i*1.15
        s = 3.5-i*0.34
        m.cube("head", [-s/2, y, 1.5+i*0.18], [s, 2.5, 4.8-i*0.35], "BRONZE",
               rotation=[-8-i*2,0,0], pivot=[0,y+1,2])
    for i in range(4):
        m.cube("head", [-6.5+i*0.45, 75-i*1.25, 4.8+i*0.2], [13-i*0.9, 2.2, 2.2], "DARK_STEEL",
               rotation=[10+i*3,0,0], pivot=[0,76-i,5])

    # Jaw, tusks and teeth.
    m.cube("jaw", [-5.4, 73.0, -7.0], [10.8, 5.0, 8.5], "FLESH", rotation=[5,0,0], pivot=[0,76,-2])
    m.cube("jaw", [-6.1, 72.2, -7.5], [12.2, 3.0, 9.0], "DARK_STEEL", inflate=0.1)
    for sign in (-1,1):
        m.cube("jaw", [sign*3.8-(1.5 if sign<0 else 0), 72.0, -8.2], [1.5, 4.2, 1.5], "HORN",
               rotation=[-16,0,sign*8], pivot=[sign*3.8,74,-7])
    for i in range(5):
        m.cube("jaw", [-3.2+i*1.3, 72.0, -8.0], [0.85, 1.7+(i%2)*0.4, 0.85], "HORN")

    # Curved segmented horns.
    for sign, bone in ((1,"horn_l"),(-1,"horn_r")):
        for i in range(8):
            t=i/7
            x=sign*(6.0+i*1.45-t*t*1.5)
            y=88.5+i*1.55+t*t*2.8
            z=1.2+i*0.28
            s=4.1*(1-t*0.78)
            m.cube(bone,[x-s/2,y,z-s/2],[s,3.4,s],"HORN",
                   rotation=[-12-i*2,sign*(4+i*3),-sign*(24+i*5)],pivot=[x,y,z],mirror=sign<0)

    # Shoulder pauldrons, layered arms, elbow spikes and articulated gauntlets.
    for sign, side in ((1,"l"),(-1,"r")):
        sh=f"shoulder_{side}"; ua=f"upper_arm_{side}"; el=f"elbow_{side}"; fa=f"forearm_{side}"; hand=f"hand_{side}"
        m.cube(ua,[sign*13.5-(8 if sign<0 else 0),51.5,-4.5],[8,13,9],"CHAIN",inflate=0.2,mirror=sign<0)
        for layer in range(5):
            x=sign*(13.2+layer*1.15)
            y=69.5-layer*1.65
            w=8.0+layer*1.15
            m.cube(sh,[x-w/2,y,-6.8-layer*0.12],[w,4.2,13.6+layer*0.35],"DARK_STEEL",
                   rotation=[0,sign*(4+layer*2),-sign*(8+layer*5)],pivot=[sign*13,y+2,0],inflate=0.18,mirror=sign<0)
            m.cube(sh,[x-w/2,y+3.2,-7.3],[w,0.7,14.2],"BRONZE",mirror=sign<0)
        for i in range(3):
            x=sign*(17.5+i*2.0); y=72+i*1.3
            m.cube(sh,[x-1.1,y,-1.1],[2.2,4.5-i*0.7,2.2],"HORN",
                   rotation=[0,0,-sign*(25+i*12)],pivot=[x,y,0],mirror=sign<0)
        for layer in range(4):
            m.cube(ua,[sign*13.0-(9.0 if sign<0 else 0),58-layer*2.5,-5.0],[9.0,3.5,10.0],"STEEL",
                   rotation=[0,0,-sign*(2+layer*2)],pivot=[sign*17.5,60-layer*2.5,0],mirror=sign<0)
        m.cube(el,[sign*13.1-(8.8 if sign<0 else 0),48.5,-5.1],[8.8,5.6,10.2],"DARK_STEEL",inflate=0.25,mirror=sign<0)
        m.spike_chain(el,[sign*20.2,50,-0.6],[sign,0.35,0],4,2.4,"HORN",bend=(-sign*0.05,0.03,0))
        m.cube(fa,[sign*13.4-(8.2 if sign<0 else 0),37.0,-4.4],[8.2,13.0,8.8],"CHAIN",inflate=0.15,mirror=sign<0)
        for layer in range(5):
            y=39+layer*2.3; w=8.6-layer*0.35
            m.cube(fa,[sign*13.2-(w if sign<0 else 0),y,-5.2],[w,3.0,10.4],"STEEL",
                   rotation=[-2-layer,0,-sign*2],pivot=[sign*17.4,y,0],mirror=sign<0)
        m.cube(fa,[sign*14.4-(6.1 if sign<0 else 0),39,-6.2],[6.1,8.6,1.4],"RUNE",mirror=sign<0)
        m.cube(hand,[sign*14.1-(7 if sign<0 else 0),31.5,-4.5],[7,7,9],"DARK_STEEL",inflate=0.18,mirror=sign<0)
        for finger in range(4):
            z=-3.8+finger*2.15
            m.cube(hand,[sign*14.0-(7.2 if sign<0 else 0),30.0,z],[7.2,2.0,1.55],"STEEL",
                   rotation=[finger*1.5,0,0],pivot=[sign*17.5,31,z],mirror=sign<0)
        m.rivet_line(hand,[sign*15.0,37.2,-4.7],[sign*20.0,37.2,-4.7],4)

    # Leg armour: cuisses, poleyns, greaves, sabatons and side fins.
    for sign, side in ((1,"l"),(-1,"r")):
        th=f"thigh_{side}"; knee=f"knee_{side}"; sh=f"shin_{side}"; ankle=f"ankle_{side}"; foot=f"foot_{side}"
        m.cube(th,[sign*1.5-(10 if sign<0 else 0),24.5,-5.1],[10,18,10.2],"CHAIN",inflate=0.2,mirror=sign<0)
        for layer in range(5):
            y=35-layer*2.7; w=10.8-layer*0.28
            m.cube(th,[sign*1.1-(w if sign<0 else 0),y,-6],[w,3.7,12],"STEEL",
                   rotation=[-2-layer,0,-sign*1.8],pivot=[sign*6.3,y,0],mirror=sign<0)
            m.cube(th,[sign*2.0-(w-1.8 if sign<0 else 0),y+2.9,-6.6],[w-1.8,0.65,1.0],"BRONZE",mirror=sign<0)
        m.cube(knee,[sign*0.6-(11.2 if sign<0 else 0),21.7,-6.2],[11.2,7.0,12.4],"DARK_STEEL",inflate=0.25,mirror=sign<0)
        m.cube(knee,[sign*3.1-(6.2 if sign<0 else 0),22.8,-8.2],[6.2,4.5,2.8],"RUNE",rotation=[-12,0,0],pivot=[sign*6.2,25,-6],mirror=sign<0)
        m.spike_chain(knee,[sign*11.2,24,0],[sign,0.15,0],3,2.4,"HORN",bend=(-sign*0.04,0,0))
        m.cube(sh,[sign*2.1-(8.4 if sign<0 else 0),7.2,-4.6],[8.4,16,9.2],"CHAIN",mirror=sign<0)
        for layer in range(6):
            y=9+layer*2.25; w=9.6-layer*0.18
            m.cube(sh,[sign*1.4-(w if sign<0 else 0),y,-5.6],[w,3.0,11.2],"DARK_STEEL",
                   rotation=[2+layer*0.8,0,-sign*1.2],pivot=[sign*6.2,y,0],mirror=sign<0)
        m.cube(sh,[sign*3.3-(5.8 if sign<0 else 0),10,-6.7],[5.8,10.5,1.3],"RUNE",mirror=sign<0)
        m.cube(ankle,[sign*1.4-(9.6 if sign<0 else 0),4.0,-5.3],[9.6,5.2,10.6],"BRONZE",inflate=0.1,mirror=sign<0)
        m.cube(foot,[sign*1.0-(10.4 if sign<0 else 0),0,-8.7],[10.4,6.2,16.0],"DARK_STEEL",inflate=0.25,mirror=sign<0)
        for toe in range(4):
            x=sign*(2.2+toe*2.35)
            if sign<0: x=sign*(2.2+toe*2.35)
            m.cube(foot,[x-(2.0 if sign<0 else 0),0.15,-10.2],[2.0,3.0,5.0],"STEEL",
                   rotation=[-8,0,sign*(toe-1.5)*2],pivot=[x,1.5,-8],mirror=sign<0)

    # Greatsword: leather grip, sculpted guard, fuller, edge strips, runes and pommel.
    m.cube("sword",[-19.1,34.0,-2.2],[3.2,10.5,3.2],"LEATHER",rotation=[0,0,-4],pivot=[-17.5,38,-0.6])
    for i in range(5):
        m.cube("sword",[-19.45,34.6+i*1.9,-2.55],[3.9,0.75,3.9],"BRONZE")
    m.cube("sword",[-28.0,31.0,-2.8],[21.0,3.2,4.4],"BRONZE",rotation=[0,0,-3],pivot=[-17.5,32.5,-0.6])
    for sign in (-1,1):
        x=-17.5+sign*10.3
        m.spike_chain("sword",[x,31.2,-0.5],[sign,0.05,0],3,2.0,"HORN",bend=(-sign*0.04,0,0))
    m.cube("sword",[-21.4,-3.0,-2.15],[7.8,34.5,3.1],"BLADE")
    m.cube("sword",[-18.8,-2.5,-2.75],[2.6,33.5,4.3],"DARK_STEEL",inflate=-0.05)
    m.cube("sword",[-21.8,-2.5,-2.5],[1.15,34.0,3.8],"STEEL")
    m.cube("sword",[-14.35,-2.5,-2.5],[1.15,34.0,3.8],"STEEL")
    m.cube("sword",[-19.45,1.0,-3.0],[3.9,25.0,0.9],"RUNE")
    for i in range(6):
        m.cube("sword",[-20.2,3+i*4.0,-3.35],[5.4,0.7,0.65],"BRONZE")
    for i in range(6):
        y=-3.0-i*1.2; w=7.8-i*1.1
        m.cube("sword",[-17.5-w/2,y,-2.1],[w,1.5,3.0],"BLADE")
    m.cube("sword",[-20.2,43.6,-2.9],[5.4,4.8,4.8],"BRONZE",rotation=[0,0,8],pivot=[-17.5,45,-0.5])
    m.cube("sword",[-18.8,47.0,-1.6],[2.6,3.2,2.6],"RUNE",rotation=[0,0,45],pivot=[-17.5,48,-0.3])

    # Multi-strip cape with independent lower tails; thin overlapping strips read as cloth folds.
    cape_specs=(("cape_top",58,72,12,11.5),("cape_mid",43,59,11,10.5),("cape_bottom",28,44,10,9.5))
    for bone,y0,y1,strips,half in cape_specs:
        h=y1-y0
        for i in range(strips):
            t=(i+0.5)/strips
            x=-half+2*half*t
            fold=math.sin(t*math.pi*5)*0.65
            m.cube(bone,[x-1.25,y0,6.0+fold],[2.5,h,1.2],"CLOTH",
                   rotation=[2+abs(fold)*2,0,(t-0.5)*4],pivot=[x,y1,6.5])
        m.cube(bone,[-half-0.4,y0,5.8],[0.8,h,1.7],"BRONZE")
        m.cube(bone,[half-0.4,y0,5.8],[0.8,h,1.7],"BRONZE")
    for sign,bone in ((1,"cape_tail_l"),(-1,"cape_tail_r")):
        for i in range(5):
            x=sign*(1.2+i*1.9)
            length=13-i*1.1
            m.cube(bone,[x-(1.9 if sign<0 else 0),15+i*0.8,6.4+math.sin(i)*0.5],[1.9,length,1.1],"CLOTH",
                   rotation=[4+i*1.5,0,sign*(2+i)],pivot=[x,29,7],mirror=sign<0)

    # Final micro-detail pass: rivets along major armour seams.
    for bone, y, x0, x1, z, n in (
        ("pelvis",48.7,-10.5,10.5,-6.5,10),("chest",63.2,-11.0,11.0,-8.0,10),
        ("forearm_l",48.8,13.8,20.3,-5.3,5),("forearm_r",48.8,-20.3,-13.8,-5.3,5),
        ("shin_l",21.8,2.4,10.1,-5.7,5),("shin_r",21.8,-10.1,-2.4,-5.7,5)):
        m.rivet_line(bone,[x0,y,z],[x1,y,z],n)

    geo={
        "format_version":"1.12.0",
        "minecraft:geometry":[{
            "description":{
                "identifier":"geometry.cyclops_knight",
                "texture_width":ATLAS,"texture_height":ATLAS,
                "visible_bounds_width":7.2,"visible_bounds_height":7.2,
                "visible_bounds_offset":[0,3.0,0]
            },
            "bones":m.bones
        }]
    }
    return geo,m


def k(*pairs):
    return {str(t): list(v) for t,v in pairs}


def anim(length, bones, loop=False, sounds=None):
    out={"loop":loop,"animation_length":length,"bones":bones}
    if sounds: out["sound_effects"]={str(t):{"effect":s} for t,s in sounds}
    return out


def build_animations():
    A={}
    A["animation.cyclops_knight.idle"]=anim(4.0,{
        "pelvis":{"position":k((0,[0,0,0]),(2,[0,-0.45,0]),(4,[0,0,0])),"rotation":k((0,[0,0,-1]),(2,[0,0,1]),(4,[0,0,-1]))},
        "torso":{"rotation":k((0,[1,0,0]),(2,[3,0,0]),(4,[1,0,0]))},
        "chest":{"scale":k((0,[1,1,1]),(2,[1.018,1.012,1.018]),(4,[1,1,1]))},
        "head":{"rotation":k((0,[0,-3,0]),(1.2,[1,2,0]),(2.6,[-1,4,0]),(4,[0,-3,0]))},
        "eye":{"scale":k((0,[1,1,1]),(1.8,[1.05,1.05,1.05]),(2.0,[0.92,0.12,1]),(2.12,[1,1,1]),(4,[1,1,1]))},
        "shoulder_l":{"rotation":k((0,[0,0,-2]),(2,[0,0,-4]),(4,[0,0,-2]))},
        "shoulder_r":{"rotation":k((0,[0,0,2]),(2,[0,0,4]),(4,[0,0,2]))},
        "forearm_r":{"rotation":k((0,[-28,0,0]),(2,[-31,0,0]),(4,[-28,0,0]))},
        "cape_top":{"rotation":k((0,[4,0,0]),(2,[7,0,0]),(4,[4,0,0]))},
        "cape_mid":{"rotation":k((0,[3,0,0]),(2.2,[9,0,0]),(4,[3,0,0]))},
        "cape_bottom":{"rotation":k((0,[2,0,0]),(2.4,[12,0,0]),(4,[2,0,0]))},
        "cape_tail_l":{"rotation":k((0,[1,0,-1]),(2.5,[8,0,3]),(4,[1,0,-1]))},
        "cape_tail_r":{"rotation":k((0,[1,0,1]),(2.3,[8,0,-3]),(4,[1,0,1]))},
    },True)
    A["animation.cyclops_knight.walk"]=anim(1.6,{
        "pelvis":{"position":k((0,[0,0,0]),(.4,[0,-1.1,0]),(.8,[0,0,0]),(1.2,[0,-1.1,0]),(1.6,[0,0,0])),"rotation":k((0,[0,0,-3]),(.8,[0,0,3]),(1.6,[0,0,-3]))},
        "torso":{"rotation":k((0,[4,7,0]),(.8,[4,-7,0]),(1.6,[4,7,0]))},
        "head":{"rotation":k((0,[-3,-4,2]),(.8,[-3,4,-2]),(1.6,[-3,-4,2]))},
        "thigh_l":{"rotation":k((0,[-30,0,0]),(.8,[26,0,0]),(1.6,[-30,0,0]))},
        "knee_l":{"rotation":k((0,[8,0,0]),(.38,[42,0,0]),(.8,[5,0,0]),(1.6,[8,0,0]))},
        "foot_l":{"rotation":k((0,[8,0,0]),(.4,[-18,0,0]),(.8,[0,0,0]),(1.6,[8,0,0]))},
        "thigh_r":{"rotation":k((0,[26,0,0]),(.8,[-30,0,0]),(1.6,[26,0,0]))},
        "knee_r":{"rotation":k((0,[5,0,0]),(.8,[8,0,0]),(1.18,[42,0,0]),(1.6,[5,0,0]))},
        "foot_r":{"rotation":k((0,[0,0,0]),(.8,[8,0,0]),(1.2,[-18,0,0]),(1.6,[0,0,0]))},
        "shoulder_l":{"rotation":k((0,[16,0,-4]),(.8,[-16,0,-4]),(1.6,[16,0,-4]))},
        "shoulder_r":{"rotation":k((0,[-10,0,4]),(.8,[10,0,4]),(1.6,[-10,0,4]))},
        "forearm_r":{"rotation":k((0,[-35,0,0]),(.8,[-30,0,0]),(1.6,[-35,0,0]))},
        "cape_top":{"rotation":k((0,[8,0,0]),(.4,[15,0,0]),(.8,[8,0,0]),(1.2,[15,0,0]),(1.6,[8,0,0]))},
        "cape_mid":{"rotation":k((0,[9,0,0]),(.5,[20,0,0]),(.9,[9,0,0]),(1.3,[20,0,0]),(1.6,[9,0,0]))},
        "cape_bottom":{"rotation":k((0,[10,0,0]),(.58,[28,0,0]),(1.0,[10,0,0]),(1.38,[28,0,0]),(1.6,[10,0,0]))},
    },True,[(.4,"entity.cyclops_knight.step"),(1.2,"entity.cyclops_knight.step")])
    A["animation.cyclops_knight.attack_swing"]=anim(1.45,{
        "pelvis":{"rotation":k((0,[0,0,0]),(.48,[0,-32,0]),(.7,[0,-38,0]),(.82,[0,52,0]),(1.15,[0,25,0]),(1.45,[0,0,0]))},
        "torso":{"rotation":k((0,[0,0,0]),(.5,[-8,-24,-4]),(.72,[-10,-30,-5]),(.84,[18,34,7]),(1.45,[0,0,0]))},
        "head":{"rotation":k((0,[0,0,0]),(.5,[-8,28,0]),(.84,[8,-18,0]),(1.45,[0,0,0]))},
        "shoulder_r":{"rotation":k((0,[0,0,3]),(.5,[-138,-28,28]),(.72,[-148,-35,32]),(.84,[18,18,0]),(1.45,[0,0,3]))},
        "upper_arm_r":{"rotation":k((0,[-8,0,6]),(.5,[-42,-12,20]),(.84,[26,14,0]),(1.45,[-8,0,6]))},
        "elbow_r":{"rotation":k((0,[0,0,0]),(.5,[-35,0,0]),(.84,[8,0,0]),(1.45,[0,0,0]))},
        "forearm_r":{"rotation":k((0,[-28,0,0]),(.5,[-82,0,0]),(.84,[-8,0,0]),(1.45,[-28,0,0]))},
        "shoulder_l":{"rotation":k((0,[0,0,-3]),(.5,[-112,35,-22]),(.84,[15,-20,0]),(1.45,[0,0,-3]))},
        "upper_arm_l":{"rotation":k((0,[5,0,-4]),(.5,[-32,25,-20]),(.84,[12,-12,0]),(1.45,[5,0,-4]))},
        "forearm_l":{"rotation":k((0,[0,0,0]),(.5,[-76,0,0]),(.84,[-18,0,0]),(1.45,[0,0,0]))},
        "sword":{"rotation":k((0,[-8,0,0]),(.5,[-28,0,-5]),(.84,[24,0,6]),(1.45,[-8,0,0]))},
        "thigh_l":{"rotation":k((0,[0,0,0]),(.5,[-18,0,-5]),(.84,[22,0,-3]),(1.45,[0,0,0]))},
        "thigh_r":{"rotation":k((0,[0,0,0]),(.5,[14,0,5]),(.84,[-24,0,3]),(1.45,[0,0,0]))},
        "cape_mid":{"rotation":k((0,[3,0,0]),(.5,[-12,0,-8]),(.95,[38,0,12]),(1.45,[3,0,0]))},
        "cape_bottom":{"rotation":k((0,[2,0,0]),(.56,[-18,0,-12]),(1.02,[52,0,18]),(1.45,[2,0,0]))},
    },False,[(.62,"entity.cyclops_knight.swing"),(.84,"entity.cyclops_knight.armor")])
    A["animation.cyclops_knight.attack_slam"]=anim(2.45,{
        "pelvis":{"position":k((0,[0,0,0]),(1.2,[0,4,0]),(1.72,[0,5,0]),(1.82,[0,-3,0]),(2.45,[0,0,0])),"rotation":k((0,[0,0,0]),(1.2,[-12,0,0]),(1.82,[10,0,0]),(2.45,[0,0,0]))},
        "torso":{"rotation":k((0,[0,0,0]),(1.2,[-22,0,0]),(1.72,[-28,0,0]),(1.82,[30,0,0]),(2.45,[0,0,0]))},
        "head":{"rotation":k((0,[0,0,0]),(1.2,[-26,0,0]),(1.82,[24,0,0]),(2.45,[0,0,0]))},
        "jaw":{"rotation":k((0,[0,0,0]),(.9,[16,0,0]),(1.9,[20,0,0]),(2.45,[0,0,0]))},
        "shoulder_l":{"rotation":k((0,[0,0,-3]),(1.2,[-170,0,-8]),(1.72,[-175,0,-8]),(1.82,[-18,0,-3]),(2.45,[0,0,-3]))},
        "shoulder_r":{"rotation":k((0,[0,0,3]),(1.2,[-170,0,8]),(1.72,[-175,0,8]),(1.82,[-18,0,3]),(2.45,[0,0,3]))},
        "forearm_l":{"rotation":k((0,[0,0,0]),(1.2,[-38,0,0]),(1.82,[-48,0,0]),(2.45,[0,0,0]))},
        "forearm_r":{"rotation":k((0,[-28,0,0]),(1.2,[-38,0,0]),(1.82,[-48,0,0]),(2.45,[-28,0,0]))},
        "sword":{"rotation":k((0,[-8,0,0]),(1.2,[0,0,0]),(1.82,[-4,0,0]),(2.45,[-8,0,0]))},
        "thigh_l":{"rotation":k((0,[0,0,0]),(1.2,[-22,0,-8]),(1.82,[18,0,-10]),(2.45,[0,0,0]))},
        "thigh_r":{"rotation":k((0,[0,0,0]),(1.2,[-22,0,8]),(1.82,[18,0,10]),(2.45,[0,0,0]))},
        "knee_l":{"rotation":k((0,[0,0,0]),(1.2,[28,0,0]),(1.82,[14,0,0]),(2.45,[0,0,0]))},
        "knee_r":{"rotation":k((0,[0,0,0]),(1.2,[28,0,0]),(1.82,[14,0,0]),(2.45,[0,0,0]))},
        "cape_top":{"rotation":k((0,[4,0,0]),(1.2,[-20,0,0]),(1.88,[44,0,0]),(2.45,[4,0,0]))},
        "cape_mid":{"rotation":k((0,[3,0,0]),(1.3,[-26,0,0]),(1.96,[60,0,0]),(2.45,[3,0,0]))},
        "cape_bottom":{"rotation":k((0,[2,0,0]),(1.4,[-32,0,0]),(2.04,[74,0,0]),(2.45,[2,0,0]))},
    },False,[(.1,"entity.cyclops_knight.armor"),(1.82,"entity.cyclops_knight.slam")])
    A["animation.cyclops_knight.roar"]=anim(2.25,{
        "pelvis":{"position":k((0,[0,0,0]),(.42,[0,-2,0]),(.78,[0,1,0]),(2.25,[0,0,0]))},
        "torso":{"rotation":k((0,[0,0,0]),(.4,[12,0,0]),(.78,[-18,0,0]),(1.85,[-14,0,0]),(2.25,[0,0,0]))},
        "head":{"rotation":k((0,[0,0,0]),(.4,[18,0,0]),(.78,[-34,0,0]),(1.0,[-38,3,0]),(1.2,[-36,-3,0]),(1.4,[-38,3,0]),(1.85,[-32,0,0]),(2.25,[0,0,0]))},
        "jaw":{"rotation":k((0,[0,0,0]),(.65,[0,0,0]),(.8,[34,0,0]),(1.85,[30,0,0]),(2.25,[0,0,0]))},
        "eye":{"scale":k((0,[1,1,1]),(.7,[1,1,1]),(1.0,[1.18,1.18,1.1]),(1.85,[1.12,1.12,1.05]),(2.25,[1,1,1]))},
        "shoulder_l":{"rotation":k((0,[0,0,-3]),(.8,[-58,0,-58]),(1.85,[-58,0,-58]),(2.25,[0,0,-3]))},
        "shoulder_r":{"rotation":k((0,[0,0,3]),(.8,[-58,0,58]),(1.85,[-58,0,58]),(2.25,[0,0,3]))},
        "cape_mid":{"rotation":k((0,[3,0,0]),(.9,[28,0,0]),(1.3,[16,0,0]),(1.75,[28,0,0]),(2.25,[3,0,0]))},
        "cape_bottom":{"rotation":k((0,[2,0,0]),(1.0,[40,0,0]),(1.4,[22,0,0]),(1.85,[40,0,0]),(2.25,[2,0,0]))},
    },False,[(.74,"entity.cyclops_knight.roar")])
    A["animation.cyclops_knight.phase_transition"]=anim(3.4,{
        "pelvis":{"position":k((0,[0,0,0]),(.6,[0,-5,0]),(1.8,[0,-5,0]),(2.2,[0,2,0]),(3.4,[0,0,0]))},
        "torso":{"rotation":k((0,[0,0,0]),(.6,[24,0,0]),(1.4,[18,0,0]),(2.1,[-20,0,0]),(3.4,[0,0,0]))},
        "head":{"rotation":k((0,[0,0,0]),(.6,[32,0,0]),(1.4,[18,0,0]),(2.1,[-42,0,0]),(2.7,[-28,0,0]),(3.4,[0,0,0]))},
        "jaw":{"rotation":k((0,[0,0,0]),(1.5,[0,0,0]),(2.0,[36,0,0]),(2.8,[32,0,0]),(3.4,[0,0,0]))},
        "eye":{"scale":k((0,[1,1,1]),(1.0,[.8,.8,1]),(1.6,[1.35,1.35,1.15]),(2.8,[1.2,1.2,1.1]),(3.4,[1,1,1]))},
        "shoulder_l":{"rotation":k((0,[0,0,-3]),(.7,[18,0,-18]),(2.0,[-72,0,-62]),(2.8,[-50,0,-45]),(3.4,[0,0,-3]))},
        "shoulder_r":{"rotation":k((0,[0,0,3]),(.7,[18,0,18]),(2.0,[-72,0,62]),(2.8,[-50,0,45]),(3.4,[0,0,3]))},
        "cape_top":{"rotation":k((0,[4,0,0]),(1.7,[-16,0,0]),(2.2,[55,0,0]),(3.4,[4,0,0]))},
        "cape_mid":{"rotation":k((0,[3,0,0]),(1.8,[-25,0,0]),(2.3,[72,0,0]),(3.4,[3,0,0]))},
        "cape_bottom":{"rotation":k((0,[2,0,0]),(1.9,[-32,0,0]),(2.4,[88,0,0]),(3.4,[2,0,0]))},
    },False,[(1.55,"entity.cyclops_knight.armor"),(1.95,"entity.cyclops_knight.roar")])
    A["animation.cyclops_knight.cinematic_spawn"]=anim(6.0,{
        "root":{"position":k((0,[0,-100,0]),(2.45,[0,-100,0]),(3.15,[0,0,0]))},
        "pelvis":{"position":k((0,[0,0,0]),(3.15,[0,-18,0]),(3.85,[0,-18,0]),(4.55,[0,0,0])),"rotation":k((0,[36,0,0]),(3.85,[40,0,0]),(4.55,[0,0,0]),(6,[0,0,0]))},
        "torso":{"rotation":k((0,[28,0,0]),(3.8,[28,0,0]),(4.55,[-8,0,0]),(5.0,[-16,0,0]),(6,[0,0,0]))},
        "head":{"rotation":k((0,[38,0,0]),(3.8,[38,0,0]),(4.45,[-8,0,0]),(5.0,[-32,0,0]),(5.65,[-26,0,0]),(6,[0,0,0]))},
        "jaw":{"rotation":k((0,[0,0,0]),(4.9,[0,0,0]),(5.08,[32,0,0]),(5.72,[28,0,0]),(6,[0,0,0]))},
        "thigh_l":{"rotation":k((0,[-58,0,0]),(3.8,[-70,0,0]),(4.55,[0,0,0]))},
        "thigh_r":{"rotation":k((0,[-58,0,0]),(3.8,[-70,0,0]),(4.55,[0,0,0]))},
        "knee_l":{"rotation":k((0,[88,0,0]),(3.8,[95,0,0]),(4.55,[0,0,0]))},
        "knee_r":{"rotation":k((0,[88,0,0]),(3.8,[95,0,0]),(4.55,[0,0,0]))},
        "shoulder_l":{"rotation":k((0,[-28,0,-10]),(3.8,[-20,0,-10]),(4.55,[-8,0,-4]),(5.0,[-68,0,-54]),(5.65,[-68,0,-54]),(6,[0,0,-3]))},
        "shoulder_r":{"rotation":k((0,[-28,0,10]),(3.8,[-20,0,10]),(4.55,[-8,0,4]),(5.0,[-68,0,54]),(5.65,[-68,0,54]),(6,[0,0,3]))},
        "cape_top":{"rotation":k((0,[-42,0,0]),(3.15,[-62,0,0]),(3.38,[44,0,0]),(4.1,[10,0,0]),(6,[4,0,0]))},
        "cape_mid":{"rotation":k((0,[-42,0,0]),(3.22,[-64,0,0]),(3.52,[62,0,0]),(4.28,[12,0,0]),(6,[3,0,0]))},
        "cape_bottom":{"rotation":k((0,[-42,0,0]),(3.3,[-66,0,0]),(3.65,[82,0,0]),(4.45,[14,0,0]),(6,[2,0,0]))},
    },False,[(3.15,"entity.cyclops_knight.slam"),(4.0,"entity.cyclops_knight.armor"),(5.0,"entity.cyclops_knight.roar")])
    A["animation.cyclops_knight.death"]=anim(4.6,{
        "pelvis":{"position":k((0,[0,0,0]),(1.2,[0,-6,0]),(2.6,[0,-22,0]),(3.5,[0,-40,0]),(4.6,[0,-40,0])),"rotation":k((0,[0,0,0]),(1.2,[8,0,0]),(2.6,[20,0,0]),(3.5,[86,0,0]),(4.6,[86,0,0]))},
        "torso":{"rotation":k((0,[0,0,0]),(1.2,[12,0,0]),(2.6,[18,0,0]),(3.5,[-8,0,0]),(4.6,[-8,0,0]))},
        "head":{"rotation":k((0,[0,0,0]),(.6,[-24,0,0]),(1.2,[10,0,0]),(2.6,[25,0,0]),(3.5,[-16,0,-8]),(4.6,[-16,0,-8]))},
        "jaw":{"rotation":k((0,[0,0,0]),(.5,[28,0,0]),(1.6,[24,0,0]),(3.5,[10,0,0]),(4.6,[10,0,0]))},
        "eye":{"scale":k((0,[1,1,1]),(1.4,[1.15,1.15,1]),(2.3,[.8,.8,1]),(3.0,[.25,.25,1]),(4.6,[.05,.05,1]))},
        "thigh_l":{"rotation":k((0,[0,0,0]),(1.2,[-45,0,-6]),(2.6,[-80,0,-8]),(3.5,[-85,0,-10]),(4.6,[-85,0,-10]))},
        "thigh_r":{"rotation":k((0,[0,0,0]),(1.2,[-40,0,6]),(2.6,[-75,0,8]),(3.5,[-85,0,10]),(4.6,[-85,0,10]))},
        "knee_l":{"rotation":k((0,[0,0,0]),(1.2,[70,0,0]),(2.6,[100,0,0]),(3.5,[10,0,0]),(4.6,[10,0,0]))},
        "knee_r":{"rotation":k((0,[0,0,0]),(1.2,[65,0,0]),(2.6,[95,0,0]),(3.5,[10,0,0]),(4.6,[10,0,0]))},
        "shoulder_l":{"rotation":k((0,[0,0,-3]),(1.2,[-20,0,-15]),(2.6,[-40,0,-25]),(3.5,[-80,0,-45]),(4.6,[-80,0,-45]))},
        "shoulder_r":{"rotation":k((0,[0,0,3]),(1.2,[-30,0,15]),(2.6,[-50,0,20]),(3.5,[-85,0,35]),(4.6,[-85,0,35]))},
        "sword":{"rotation":k((0,[-8,0,0]),(1.2,[-40,0,0]),(2.0,[-62,0,30]),(3.5,[-72,0,42]),(4.6,[-72,0,42]))},
        "cape_top":{"rotation":k((0,[4,0,0]),(1.2,[20,0,0]),(2.6,[30,0,0]),(3.5,[-90,0,0]),(4.6,[-90,0,0]))},
        "cape_mid":{"rotation":k((0,[3,0,0]),(1.3,[25,0,0]),(2.7,[40,0,0]),(3.6,[-10,0,0]),(4.6,[-10,0,0]))},
        "cape_bottom":{"rotation":k((0,[2,0,0]),(1.4,[30,0,0]),(2.8,[50,0,0]),(3.7,[-5,0,0]),(4.6,[-5,0,0]))},
    },"hold_on_last_frame",[(.2,"entity.cyclops_knight.death"),(3.4,"entity.cyclops_knight.slam")])
    return {"format_version":"1.8.0","animations":A}


class Canvas:
    def __init__(self,w,h): self.w=w; self.h=h; self.buf=bytearray(w*h*4)
    def put(self,x,y,c,a=255):
        if 0<=x<self.w and 0<=y<self.h:
            i=(y*self.w+x)*4
            self.buf[i:i+4]=bytes(max(0,min(255,int(v))) for v in (*c,a))


def chunk(tag,data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)


def write_png(path,cv):
    raw=bytearray(); stride=cv.w*4
    for y in range(cv.h): raw.append(0); raw.extend(cv.buf[y*stride:(y+1)*stride])
    hdr=struct.pack(">IIBBBBB",cv.w,cv.h,8,6,0,0,0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",hdr)+chunk(b"IDAT",zlib.compress(bytes(raw),9))+chunk(b"IEND",b""))


def h01(x,y,s=0):
    n=(x*374761393+y*668265263+s*1442695041)&0xffffffff
    n=(n^(n>>13))*1274126177&0xffffffff
    return ((n^(n>>16))&0xffffffff)/4294967295.0


def noise(x,y,s=0):
    x0=math.floor(x); y0=math.floor(y); fx=x-x0; fy=y-y0
    sx=fx*fx*(3-2*fx); sy=fy*fy*(3-2*fy)
    a=h01(x0,y0,s); b=h01(x0+1,y0,s); c=h01(x0,y0+1,s); d=h01(x0+1,y0+1,s)
    return (a+(b-a)*sx)*(1-sy)+(c+(d-c)*sx)*sy


def fbm(x,y,s=0):
    total=0; amp=.55; freq=1; norm=0
    for i in range(5): total+=noise(x*freq,y*freq,s+i*97)*amp; norm+=amp; amp*=.5; freq*=2.03
    return total/norm


def mix(a,b,t): return tuple(a[i]+(b[i]-a[i])*max(0,min(1,t)) for i in range(3))

PALETTES={
 "DARK_STEEL":((18,20,27),(66,71,84),(7,8,12)), "STEEL":((61,66,78),(151,159,177),(25,28,36)),
 "BRONZE":((105,65,22),(224,169,70),(49,26,8)), "CHAIN":((39,43,52),(127,134,149),(16,18,23)),
 "LEATHER":((58,29,18),(128,75,43),(25,12,8)), "CLOTH":((55,4,14),(139,20,39),(22,1,6)),
 "FLESH":((66,68,76),(144,142,151),(35,36,42)), "HORN":((78,67,52),(214,199,165),(35,28,21)),
 "BLADE":((61,72,91),(215,227,241),(22,28,39)), "EYE":((115,17,2),(255,205,79),(38,2,0)),
 "RUNE":((89,12,2),(255,171,43),(25,1,0)), "BLACK":((4,4,7),(18,16,21),(0,0,0)),
}


def texture_set(enraged=False):
    cv=Canvas(ATLAS,ATLAS); glow=Canvas(ATLAS,ATLAS)
    for mat,(tx,ty) in MATERIALS.items():
        base,light,dark=PALETTES[mat]
        x0=tx*TILE; y0=ty*TILE
        for py in range(TILE):
            for px in range(TILE):
                x=x0+px; y=y0+py
                n=fbm(px*.027,py*.027,stable_hash(mat)&65535)
                grain=h01(px,py,71)-.5
                edge=min(px,py,TILE-1-px,TILE-1-py)
                t=.22+.63*n+.07*grain
                col=mix(dark,light,t)
                if mat in ("DARK_STEEL","STEEL","BLADE","BRONZE"):
                    brush=math.sin((px*.73+noise(px*.06,py*.03,9)*14))*0.045
                    col=mix(dark,light,t+brush)
                    if (px+2*py)%97==0 or (2*px+py)%173==0: col=mix(col,light,.38)
                    if py%64 in (0,1) or px%64 in (0,1): col=mix(col,light,.22)
                elif mat=="CHAIN":
                    ring=((px%12-6)**2+(py%12-6)**2)
                    col=mix(dark,light,.82 if 12<ring<29 else .2+n*.25)
                elif mat=="LEATHER":
                    col=mix(dark,light,.3+n*.45+math.sin(py*.5)*.04)
                    if px%48 in (0,1): col=mix(col,(205,142,77),.35)
                elif mat=="CLOTH":
                    weave=((px%4==0)+(py%4==0))*.08
                    fold=(math.sin(px*.09+noise(px*.02,py*.02,3)*5)+1)*.09
                    col=mix(dark,light,.23+n*.42+weave+fold)
                elif mat=="FLESH":
                    col=mix(dark,light,.28+n*.5)
                    if h01(px,py,91)>.985: col=mix(col,(35,28,32),.7)
                elif mat=="HORN":
                    bands=(math.sin(py*.18+noise(px*.04,py*.03,4)*3)+1)*.14
                    col=mix(dark,light,.24+n*.38+bands)
                elif mat=="EYE":
                    dx=(px-128)/128; dy=(py-128)/100; rr=math.sqrt(dx*dx+dy*dy)
                    col=mix(dark,light,max(0,1-rr)**1.8)
                    if abs(dx)<.11 and rr<.83: col=mix((8,0,0),col,.12)
                elif mat=="RUNE":
                    lines=(abs(math.sin(px*.105)+math.sin(py*.137))<.12 or abs(math.sin((px+py)*.083))<.055)
                    col=mix(dark,light,.9 if lines else .18+n*.2)
                if enraged and mat in ("DARK_STEEL","STEEL","BRONZE","CHAIN","BLADE"):
                    crack=abs(fbm(px*.035,py*.035,777)-.5)<.018
                    col=mix(col,(255,35,8),.8 if crack else .12)
                    if crack: glow.put(x,y,(255,70,15),255)
                if edge<2: col=mix(col,light,.35)
                cv.put(x,y,col,255)
                if mat in ("EYE","RUNE"):
                    g=(255,45,10) if enraged else (255,116,24)
                    glow.put(x,y,mix(g,(255,230,150),max(0,min(1,(sum(col)/3-70)/160))),255)
    return cv,glow


def validate(geo,animations):
    bones=geo["minecraft:geometry"][0]["bones"]
    names={b["name"] for b in bones}
    assert len(names)==len(bones),"Duplicate bone name"
    for b in bones:
        if "parent" in b: assert b["parent"] in names,f"Missing parent {b['parent']}"
        for c in b.get("cubes",[]):
            assert all(v>0 for v in c["size"]),f"Non-positive cube in {b['name']}"
            assert 0<=c["uv"][0]<ATLAS and 0<=c["uv"][1]<ATLAS
    for aname,a in animations["animations"].items():
        unknown=set(a.get("bones",{}))-names
        assert not unknown,f"{aname}: unknown bones {sorted(unknown)}"
    required={"animation.cyclops_knight.idle","animation.cyclops_knight.walk","animation.cyclops_knight.attack_swing","animation.cyclops_knight.attack_slam","animation.cyclops_knight.roar","animation.cyclops_knight.cinematic_spawn","animation.cyclops_knight.death"}
    assert required<=set(animations["animations"])


def main():
    geo,builder=build_model(); animations=build_animations(); validate(geo,animations)
    GEO_OUT.parent.mkdir(parents=True,exist_ok=True); ANIM_OUT.parent.mkdir(parents=True,exist_ok=True); TEX_OUT.mkdir(parents=True,exist_ok=True); REPORT_OUT.parent.mkdir(parents=True,exist_ok=True)
    GEO_OUT.write_text(json.dumps(geo,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    ANIM_OUT.write_text(json.dumps(animations,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for enraged,stem in ((False,"cyclops_knight"),(True,"cyclops_knight_enraged")):
        cv,glow=texture_set(enraged)
        write_png(TEX_OUT/f"{stem}.png",cv); write_png(TEX_OUT/f"{stem}_glowmask.png",glow)
    report={"generator":"tools/generate_cyclops_assets.py","deterministic":True,"atlas":[ATLAS,ATLAS],"bones":len(builder.bones),"cubes":builder.cube_count,"animations":len(animations["animations"]),"materials":list(MATERIALS),"textures":["cyclops_knight.png","cyclops_knight_glowmask.png","cyclops_knight_enraged.png","cyclops_knight_enraged_glowmask.png"]}
    REPORT_OUT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))

if __name__=="__main__": main()
