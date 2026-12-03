#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_textures.py - Generador procedural de texturas del Caballero Ciclope.

Sin dependencias externas: solo biblioteca estandar (zlib, struct, json, math,
random). Lee cyclops_knight.geo.json, calcula la isla UV de cada cara de cada
cubo con el reparto box-UV de Blockbench y la pinta con:

  * ruido fBm (4 octavas) para el grano del metal
  * veteado direccional (brushed metal) por multiplicacion de ruido anisotropo
  * iluminacion por cara (up/down/north/south/east/west)
  * bisel de 1 px: luz arriba-izquierda, sombra abajo-derecha
  * remaches, aranazos, desgaste de aristas y suciedad acumulada por gravedad
  * runas emisivas generadas por bits de hash (3x5)
  * ojo del ciclope por gradiente radial con nucleo incandescente
  * capa con trama, arrugas sinusoidales y borde deshilachado (alpha)
  * version "enraged": paleta desplazada al rojo + grietas incandescentes
    trazadas por isolineas del ruido (|fbm - 0.5| < epsilon)

Salida (RGBA, 256x256 por defecto) en
src/main/resources/assets/claudeinfinite/textures/entity/ :

  cyclops_knight.png
  cyclops_knight_glowmask.png
  cyclops_knight_enraged.png
  cyclops_knight_enraged_glowmask.png

Uso:
  python tools/generate_textures.py
  python tools/generate_textures.py --check        # solo valida solapes UV
  python tools/generate_textures.py --size 512     # x2 de resolucion
  python tools/generate_textures.py --seed 1337    # otra variacion
"""

import argparse
import json
import math
import random
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEO_PATH = ROOT / "src/main/resources/assets/claudeinfinite/geo/cyclops_knight.geo.json"
OUT_DIR = ROOT / "src/main/resources/assets/claudeinfinite/textures/entity"


# ---------------------------------------------------------------------------
# Utilidades de color
# ---------------------------------------------------------------------------

def clamp01(v):
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def clampi(v):
    v = int(v)
    return 0 if v < 0 else (255 if v > 255 else v)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = clamp01(t)
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))


def scale(c, f):
    return (c[0] * f, c[1] * f, c[2] * f)


def smoothstep(e0, e1, x):
    if e1 == e0:
        return 0.0
    t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# Lienzo + escritor PNG (stdlib)
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 4)

    def put(self, x, y, rgb, a=255):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 4
            self.buf[i] = clampi(rgb[0])
            self.buf[i + 1] = clampi(rgb[1])
            self.buf[i + 2] = clampi(rgb[2])
            self.buf[i + 3] = clampi(a)

    def get(self, x, y):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return (0, 0, 0, 0)
        i = (y * self.w + x) * 4
        return (self.buf[i], self.buf[i + 1], self.buf[i + 2], self.buf[i + 3])

    def blend(self, x, y, rgb, alpha):
        r, g, b, a = self.get(x, y)
        if a == 0:
            return
        self.put(x, y, mix((r, g, b), rgb, alpha), a)

    def shade(self, x, y, amount):
        """amount > 0 aclara, amount < 0 oscurece (en unidades 0-255)."""
        r, g, b, a = self.get(x, y)
        if a == 0:
            return
        self.put(x, y, (r + amount, g + amount, b + amount), a)


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, canvas):
    stride = canvas.w * 4
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)  # filtro 0 (None) por scanline
        raw += canvas.buf[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    path.write_bytes(png)


# ---------------------------------------------------------------------------
# Ruido
# ---------------------------------------------------------------------------

MASK = 0xFFFFFFFF


def _hash(x, y, seed):
    n = (int(x) * 1619 + int(y) * 31337 + int(seed) * 6971) & MASK
    n = (n ^ (n >> 13)) & MASK
    n = (n * 60493) & MASK
    n = (n ^ (n >> 16)) & MASK
    n = (n * 19349663) & MASK
    n = (n ^ (n >> 15)) & MASK
    return n / MASK


def value_noise(x, y, seed):
    xi = math.floor(x)
    yi = math.floor(y)
    xf = x - xi
    yf = y - yi
    u = xf * xf * (3.0 - 2.0 * xf)
    v = yf * yf * (3.0 - 2.0 * yf)
    a = _hash(xi, yi, seed)
    b = _hash(xi + 1, yi, seed)
    c = _hash(xi, yi + 1, seed)
    d = _hash(xi + 1, yi + 1, seed)
    return lerp(lerp(a, b, u), lerp(c, d, u), v)


def fbm(x, y, seed, octaves=4, lac=2.0, gain=0.5):
    amp = 1.0
    freq = 1.0
    total = 0.0
    norm = 0.0
    for i in range(octaves):
        total += value_noise(x * freq, y * freq, seed + i * 101) * amp
        norm += amp
        amp *= gain
        freq *= lac
    return total / norm if norm else 0.0


# ---------------------------------------------------------------------------
# Paletas
# ---------------------------------------------------------------------------

BASE_PALETTE = {
    "STEEL":   dict(base=(43, 43, 51),    light=(74, 76, 88),    dark=(21, 21, 27),  spec=(150, 154, 170)),
    "BRONZE":  dict(base=(140, 106, 46),  light=(201, 154, 75),  dark=(74, 55, 24),  spec=(242, 212, 140)),
    "LEATHER": dict(base=(78, 51, 33),    light=(112, 78, 52),   dark=(42, 26, 16),  spec=(142, 104, 70)),
    "CLOTH":   dict(base=(90, 20, 32),    light=(126, 34, 48),   dark=(46, 10, 16),  spec=(150, 52, 64)),
    "CHAIN":   dict(base=(58, 58, 66),    light=(96, 98, 110),   dark=(28, 28, 34),  spec=(140, 144, 156)),
    "FLESH":   dict(base=(108, 106, 112), light=(142, 140, 146), dark=(66, 64, 70),  spec=(168, 166, 172)),
    "HORN":    dict(base=(146, 136, 118), light=(198, 186, 160), dark=(74, 68, 56),  spec=(216, 206, 182)),
    "BLADE":   dict(base=(108, 112, 124), light=(168, 174, 190), dark=(56, 58, 68),  spec=(228, 234, 246)),
    "EYE":     dict(base=(255, 90, 31),   light=(255, 210, 122), dark=(118, 28, 6),  spec=(255, 246, 214)),
}

GLOW = (255, 90, 31)
GLOW_CORE = (255, 210, 122)
GLOW_ENRAGED = (255, 42, 31)
GLOW_CORE_ENRAGED = (255, 170, 120)


def heat(c, amount):
    """Desplaza un color hacia el rojo incandescente."""
    return (c[0] + (255 - c[0]) * amount,
            c[1] + (40 - c[1]) * amount * 0.65,
            c[2] + (28 - c[2]) * amount * 0.80)


def make_palette(enraged):
    pal = {}
    for name, p in BASE_PALETTE.items():
        if not enraged:
            pal[name] = dict(p)
            continue
        if name in ("STEEL", "CHAIN", "BLADE"):
            amt = 0.16
            pal[name] = dict(
                base=heat(scale(p["base"], 0.86), amt),
                light=heat(scale(p["light"], 0.88), amt),
                dark=heat(scale(p["dark"], 0.82), amt * 0.6),
                spec=heat(p["spec"], amt * 0.5),
            )
        elif name == "BRONZE":
            pal[name] = dict(base=heat(p["base"], 0.38), light=heat(p["light"], 0.42),
                             dark=heat(p["dark"], 0.25), spec=heat(p["spec"], 0.30))
        elif name == "CLOTH":
            pal[name] = dict(base=scale(p["base"], 0.82), light=scale(p["light"], 0.84),
                             dark=scale(p["dark"], 0.78), spec=scale(p["spec"], 0.85))
        elif name == "EYE":
            pal[name] = dict(base=GLOW_ENRAGED, light=GLOW_CORE_ENRAGED,
                             dark=(96, 10, 6), spec=(255, 236, 206))
        else:
            pal[name] = dict(base=heat(p["base"], 0.10), light=heat(p["light"], 0.10),
                             dark=p["dark"], spec=p["spec"])
    return pal


# ---------------------------------------------------------------------------
# Materiales por hueso / indice de cubo
# ---------------------------------------------------------------------------

SWORD_PARTS = ["LEATHER", "BRONZE", "BRONZE", "BRONZE", "BRONZE",
               "BLADE", "BLADE", "BLADE", "BLADE", "BRONZE"]

OVERRIDES = {
    ("hips", 1): "LEATHER",
    ("neck", 0): "FLESH",
    ("neck", 1): "CHAIN",
    ("jaw", 0): "FLESH",
    ("jaw", 1): "HORN",
    ("chest", 5): "BRONZE",
}

METALS = ("STEEL", "BRONZE", "CHAIN", "BLADE")
RUNE_BONES = ("chest", "shoulder_left", "shoulder_right", "head", "hips")


def material_for(bone, idx, cube):
    if (bone, idx) in OVERRIDES:
        return OVERRIDES[(bone, idx)]
    if bone == "eye":
        return "EYE"
    if bone.startswith("horn"):
        return "HORN"
    if bone.startswith("cape"):
        return "CLOTH"
    if bone == "sword":
        return SWORD_PARTS[idx] if idx < len(SWORD_PARTS) else "BLADE"
    size = cube.get("size", [1, 1, 1])
    # Las placas finas son el ribete de bronce que rompe la silueta cubica
    if min(size) <= 3.0:
        return "BRONZE"
    return "STEEL"


# ---------------------------------------------------------------------------
# Box-UV de Blockbench
# ---------------------------------------------------------------------------

FACE_LIGHT = {"up": 1.22, "down": 0.66, "north": 1.05, "south": 0.84, "east": 0.91, "west": 0.97}
FACE_ID = {"up": 1, "down": 2, "north": 3, "south": 4, "east": 5, "west": 6}


def box_uv_faces(u, v, w, h, d):
    w = int(math.ceil(w - 1e-6))
    h = int(math.ceil(h - 1e-6))
    d = int(math.ceil(d - 1e-6))
    return {
        "up":    (u + d, v, w, d),
        "down":  (u + d + w, v, w, d),
        "east":  (u, v + d, d, h),
        "north": (u + d, v + d, w, h),
        "west":  (u + d + w, v + d, d, h),
        "south": (u + d + w + d, v + d, w, h),
    }


# ---------------------------------------------------------------------------
# Runas
# ---------------------------------------------------------------------------

def draw_glyph(cv, glow, x, y, seed, col, core):
    """Glifo de 3x5 definido por 15 bits de hash, con nucleo mas brillante."""
    bits = int(_hash(x, y, seed) * float(1 << 15))
    bits |= 0b000010000010000  # garantiza columna central visible
    for k in range(15):
        if (bits >> k) & 1:
            px = x + (k % 3)
            py = y + (k // 3)
            if cv.get(px, py)[3] == 0:
                continue
            cv.put(px, py, col)
            glow.put(px, py, col)
    if cv.get(x + 1, y + 2)[3] != 0:
        cv.put(x + 1, y + 2, core)
        glow.put(x + 1, y + 2, core)


# ---------------------------------------------------------------------------
# Pintado de una cara
# ---------------------------------------------------------------------------

def paint_face(cv, glow, rect, mat, face, bone, pal, seed, enraged, S):
    x0, y0, w, h = rect
    if w <= 0 or h <= 0:
        return

    p = pal[mat]
    fl = FACE_LIGHT.get(face, 1.0)
    rng = random.Random(seed * 131 + FACE_ID.get(face, 0))
    nf = 0.6 / S           # frecuencia base del grano
    gcol = GLOW_ENRAGED if enraged else GLOW
    gcore = GLOW_CORE_ENRAGED if enraged else GLOW_CORE

    # --- Ojo: gradiente radial, se resuelve aparte -------------------------
    if mat == "EYE":
        cx = (w - 1) / 2.0
        cy = (h - 1) / 2.0
        rmax = max(1.0, math.hypot(cx, cy))
        for j in range(h):
            for i in range(w):
                r = math.hypot(i - cx, j - cy) / rmax
                if r > 1.02:
                    col = pal["STEEL"]["dark"]
                    cv.put(x0 + i, y0 + j, col)
                    continue
                t = clamp01(1.0 - r)
                col = mix(p["base"], p["light"], t * t)
                col = mix(p["dark"], col, smoothstep(0.98, 0.72, r))
                # pupila vertical
                if abs(i - cx) <= max(0.6, w * 0.10) and r < 0.72:
                    col = mix((26, 8, 4), col, 0.18)
                    cv.put(x0 + i, y0 + j, col)
                    glow.put(x0 + i, y0 + j, scale(gcol, 0.25))
                    continue
                cv.put(x0 + i, y0 + j, col)
                glow.put(x0 + i, y0 + j, mix(gcol, gcore, t * t))
        return

    # --- Relleno general ---------------------------------------------------
    for j in range(h):
        for i in range(w):
            x = x0 + i
            y = y0 + j
            n = fbm(x * nf, y * nf, seed, 4)
            alpha = 255

            if mat in METALS:
                t = 0.26 + 0.58 * n
                # veteado: ruido muy anisotropo (metal cepillado)
                t += 0.10 * (value_noise(x * 0.85 / S, y * 0.16 / S, seed + 7) - 0.5)
                col = mix(p["dark"], p["light"], t)
                # suciedad acumulada hacia abajo de la pieza
                g = j / max(1, h - 1)
                col = mix(col, p["dark"], 0.20 * g * g)
                if mat == "BLADE":
                    cxn = (i + 0.5) / w
                    edge = min(cxn, 1.0 - cxn) * 2.0       # 0 en filo, 1 en centro
                    col = mix(col, p["spec"], 0.55 * (1.0 - edge) ** 3)
                    if abs(cxn - 0.5) < 0.14:              # canal / vaceo
                        col = mix(col, p["dark"], 0.35)
                if mat == "CHAIN":
                    if (x + y) % 2 == 0:
                        col = mix(col, p["dark"], 0.45)

            elif mat == "CLOTH":
                t = 0.32 + 0.52 * n
                t += 0.05 * ((x % 2) - 0.5)
                t += 0.10 * math.sin(x * 0.55 / S + fbm(x * 0.07, y * 0.07, seed + 3, 3) * 6.283)
                col = mix(p["dark"], p["light"], t)
                col = mix(col, p["dark"], 0.25 * (j / max(1, h - 1)))
                if bone.startswith("cape") and face in ("north", "south", "east", "west"):
                    fray = fbm(x * 0.45 / S, 11.0, seed + 11, 2)
                    cut = int(round(3.0 * S * fray))
                    if j >= h - cut:
                        alpha = 0

            elif mat == "LEATHER":
                t = 0.30 + 0.5 * n
                t += 0.09 * math.sin(y * 1.45 / S)
                col = mix(p["dark"], p["light"], t)
                if (y % max(2, int(round(4 * S)))) == 0 and (x % 2) == 0:
                    col = mix(col, p["spec"], 0.30)   # costura

            elif mat == "HORN":
                g = j / max(1, h - 1)
                col = mix(p["light"], p["dark"], 0.72 * g)
                col = mix(col, p["base"], 0.45 * n)
                col = scale(col, 1.0 + 0.07 * math.sin(x * 2.1 / S))  # estrias

            else:  # FLESH
                t = 0.28 + 0.5 * n
                col = mix(p["dark"], p["light"], t)
                if _hash(x, y, seed + 31) > 0.93:
                    col = mix(col, p["dark"], 0.5)   # poros

            col = scale(col, fl)
            cv.put(x, y, col, alpha)

    # --- Grietas incandescentes (solo fase 3, sobre metal) -----------------
    if enraged and mat in METALS:
        for j in range(h):
            for i in range(w):
                x = x0 + i
                y = y0 + j
                if cv.get(x, y)[3] == 0:
                    continue
                r = abs(fbm(x * 0.085 / S, y * 0.085 / S, 9177, 4) - 0.5)
                if r < 0.016:
                    inten = 1.0 - (r / 0.016)
                    cv.blend(x, y, mix(GLOW_ENRAGED, GLOW_CORE_ENRAGED, inten), 0.55 + 0.45 * inten)
                    glow.put(x, y, mix(GLOW_ENRAGED, GLOW_CORE_ENRAGED, inten))

    # --- Remaches ----------------------------------------------------------
    if mat in ("STEEL", "BRONZE") and w >= 7 and h >= 7:
        inset = max(1, int(round(2 * S)))
        for (rx, ry) in ((inset, inset), (w - 1 - inset, inset),
                         (inset, h - 1 - inset), (w - 1 - inset, h - 1 - inset)):
            cv.shade(x0 + rx, y0 + ry, 34)
            cv.shade(x0 + rx + 1, y0 + ry, 12)
            cv.shade(x0 + rx, y0 + ry + 1, -16)
            cv.shade(x0 + rx + 1, y0 + ry + 1, -26)

    # --- Aranazos ----------------------------------------------------------
    if mat in METALS or mat == "LEATHER":
        count = max(1, (w * h) // int(150 * S * S))
        for _ in range(count):
            sx = rng.randrange(w)
            sy = rng.randrange(h)
            dx = rng.choice((-1, 1))
            dy = rng.choice((-1, 0, 1))
            length = rng.randint(2, max(3, int(6 * S)))
            for k in range(length):
                cv.shade(x0 + sx + dx * k, y0 + sy + dy * k, 26 if k % 2 == 0 else 16)

    # --- Desgaste de aristas ----------------------------------------------
    for i in range(w):
        if _hash(x0 + i, y0, seed + 55) > 0.72:
            cv.blend(x0 + i, y0, p["spec"], 0.35)
        if _hash(x0 + i, y0 + h - 1, seed + 56) > 0.80:
            cv.blend(x0 + i, y0 + h - 1, p["spec"], 0.22)
    for j in range(h):
        if _hash(x0, y0 + j, seed + 57) > 0.74:
            cv.blend(x0, y0 + j, p["spec"], 0.30)
        if _hash(x0 + w - 1, y0 + j, seed + 58) > 0.80:
            cv.blend(x0 + w - 1, y0 + j, p["spec"], 0.22)

    # --- Bisel de 1 px: esto es lo que mata el aspecto de cubo -------------
    bw = max(1, int(round(S)))
    for j in range(h):
        for i in range(w):
            if i < bw or j < bw:
                cv.shade(x0 + i, y0 + j, 24 if (i < bw and j < bw) else 18)
            if i >= w - bw or j >= h - bw:
                cv.shade(x0 + i, y0 + j, -26 if (i >= w - bw and j >= h - bw) else -20)

    # --- Runas -------------------------------------------------------------
    gx = int(round(3 * S))
    gy = int(round(5 * S))
    if mat == "BLADE" and face in ("north", "south") and h >= 16 and w >= 4:
        step = max(gy + 2, int(round(7 * S)))
        cx = x0 + w // 2 - 1
        for yy in range(y0 + 3, y0 + h - gy - 2, step):
            draw_glyph(cv, glow, cx, yy, seed + yy, gcol, gcore)
    elif mat in ("STEEL", "BRONZE") and bone in RUNE_BONES and face in ("north", "south") \
            and w >= gx + 6 and h >= gy + 6:
        for k in range(rng.randint(1, 3)):
            rx = x0 + 2 + rng.randrange(max(1, w - gx - 4))
            ry = y0 + 2 + rng.randrange(max(1, h - gy - 4))
            draw_glyph(cv, glow, rx, ry, seed + k * 97, gcol, gcore)


# ---------------------------------------------------------------------------
# Construccion del atlas
# ---------------------------------------------------------------------------

def iter_faces(geo):
    bones = geo["minecraft:geometry"][0]["bones"]
    for bone in bones:
        name = bone.get("name", "?")
        for idx, cube in enumerate(bone.get("cubes", []) or []):
            uv = cube.get("uv")
            if not uv or not isinstance(uv, list):
                continue
            w, h, d = cube["size"]
            faces = box_uv_faces(int(uv[0]), int(uv[1]), w, h, d)
            mat = material_for(name, idx, cube)
            for fname, rect in faces.items():
                yield name, idx, mat, fname, rect


def check_overlaps(geo, size):
    occ = {}
    collisions = []
    for name, idx, mat, fname, (x, y, w, h) in iter_faces(geo):
        for j in range(h):
            for i in range(w):
                key = (x + i, y + j)
                owner = occ.get(key)
                if owner is not None and owner != (name, idx):
                    collisions.append((owner, (name, idx), key))
                occ[key] = (name, idx)
    used = len(occ)
    print("Pixeles UV ocupados: %d / %d (%.1f%% del atlas 256x256)"
          % (used, 256 * 256, 100.0 * used / (256 * 256)))
    if collisions:
        print("AVISO: %d pixeles con islas UV solapadas. Primeros casos:" % len(collisions))
        seen = set()
        for a, b, key in collisions:
            sig = (a, b)
            if sig in seen:
                continue
            seen.add(sig)
            print("   %s[%d]  <->  %s[%d]  en %s" % (a[0], a[1], b[0], b[1], key))
            if len(seen) >= 10:
                break
    else:
        print("Sin solapes de UV.")
    return len(collisions)


def build(geo, size, seed0, enraged):
    S = size / 256.0
    cv = Canvas(size, size)
    glow = Canvas(size, size)
    pal = make_palette(enraged)
    for name, idx, mat, fname, (x, y, w, h) in iter_faces(geo):
        rect = (int(round(x * S)), int(round(y * S)),
                max(1, int(round(w * S))), max(1, int(round(h * S))))
        seed = (abs(hash((name, idx))) % 100000) + seed0
        paint_face(cv, glow, rect, mat, fname, name, pal, seed, enraged, S)
    return cv, glow


def main():
    ap = argparse.ArgumentParser(description="Genera las texturas del Caballero Ciclope.")
    ap.add_argument("--size", type=int, default=256, help="lado del atlas (256, 512, 1024)")
    ap.add_argument("--seed", type=int, default=20261203, help="semilla global")
    ap.add_argument("--check", action="store_true", help="solo validar las islas UV")
    ap.add_argument("--out", type=Path, default=OUT_DIR, help="carpeta de salida")
    args = ap.parse_args()

    if args.size % 256 != 0:
        raise SystemExit("--size debe ser multiplo de 256 (256, 512, 1024...)")

    geo = json.loads(GEO_PATH.read_text(encoding="utf-8"))
    check_overlaps(geo, args.size)
    if args.check:
        return

    args.out.mkdir(parents=True, exist_ok=True)

    for enraged, stem in ((False, "cyclops_knight"), (True, "cyclops_knight_enraged")):
        cv, glow = build(geo, args.size, args.seed, enraged)
        write_png(args.out / (stem + ".png"), cv)
        write_png(args.out / (stem + "_glowmask.png"), glow)
        print("Escrito %s.png y %s_glowmask.png (%dx%d)" % (stem, stem, args.size, args.size))


if __name__ == "__main__":
    main()
