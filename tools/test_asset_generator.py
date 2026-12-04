#!/usr/bin/env python3
"""Validate the Cyclops Knight procedural asset generator without extra packages."""
from __future__ import annotations

import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/main/resources/assets/claudeinfinite"
GEO = ASSETS / "geo/cyclops_knight.geo.json"
ANIM = ASSETS / "animations/cyclops_knight.animation.json"
TEXTURES = ASSETS / "textures/entity"
REPORT = ROOT / "docs/cyclops_knight_asset_report.json"

EXPECTED_ANIMATIONS = {
    "animation.cyclops_knight.idle",
    "animation.cyclops_knight.walk",
    "animation.cyclops_knight.attack_swing",
    "animation.cyclops_knight.attack_slam",
    "animation.cyclops_knight.roar",
    "animation.cyclops_knight.phase_transition",
    "animation.cyclops_knight.cinematic_spawn",
    "animation.cyclops_knight.death",
}
EXPECTED_TEXTURES = (
    "cyclops_knight.png",
    "cyclops_knight.png.mcmeta",
    "cyclops_knight_glowmask.png",
    "cyclops_knight_enraged.png",
    "cyclops_knight_enraged.png.mcmeta",
    "cyclops_knight_enraged_glowmask.png",
)


def png_dimensions(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG signature: {path}"
    return struct.unpack(">II", data[16:24])


def main() -> None:
    subprocess.run([sys.executable, str(ROOT / "tools/generate_cyclops_assets.py")], check=True)

    geo = json.loads(GEO.read_text(encoding="utf-8"))
    animation_file = json.loads(ANIM.read_text(encoding="utf-8"))
    report = json.loads(REPORT.read_text(encoding="utf-8"))

    geometry = geo["minecraft:geometry"][0]
    description = geometry["description"]
    bones = geometry["bones"]
    bone_names = [bone["name"] for bone in bones]
    cube_count = sum(len(bone.get("cubes", ())) for bone in bones)

    assert description["identifier"] == "geometry.cyclops_knight"
    assert description["texture_width"] == 1024
    assert description["texture_height"] == 1024
    assert len(bone_names) == len(set(bone_names)), "Duplicate bone names"
    assert cube_count >= 350, f"Model density regressed: {cube_count} cubes"

    parents = {bone["name"]: bone.get("parent") for bone in bones}
    for name, parent in parents.items():
        assert parent is None or parent in parents, f"Missing parent {parent!r} for {name!r}"

    animations = animation_file["animations"]
    assert EXPECTED_ANIMATIONS <= set(animations), sorted(EXPECTED_ANIMATIONS - set(animations))
    unknown_bones = sorted({
        bone_name
        for animation in animations.values()
        for bone_name in animation.get("bones", {})
        if bone_name not in parents
    })
    assert not unknown_bones, f"Animations reference missing bones: {unknown_bones}"

    for filename in EXPECTED_TEXTURES:
        path = TEXTURES / filename
        assert path.is_file(), f"Missing generated texture asset: {path}"
        if path.suffix == ".png":
            assert png_dimensions(path) == (1024, 1024), f"Wrong texture dimensions: {path}"
        else:
            metadata = json.loads(path.read_text(encoding="utf-8"))
            assert metadata.get("texture", {}).get("blur") is True

    assert report["bones"] == len(bones)
    assert report["cubes"] == cube_count
    assert report["textures"] == 4
    assert report["animations"] >= len(EXPECTED_ANIMATIONS)

    print(f"Validated Cyclops Knight: {len(bones)} bones, {cube_count} cubes, {len(animations)} animations.")


if __name__ == "__main__":
    main()
