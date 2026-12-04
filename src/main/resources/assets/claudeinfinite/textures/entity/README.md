# Caballero Cíclope: modelo y texturas generativos

El paquete visual completo se genera de forma determinista con Python 3.12 y sin dependencias externas:

```bash
python tools/generate_cyclops_assets.py
```

El generador sobrescribe:

- `geo/cyclops_knight.geo.json`
- `animations/cyclops_knight.animation.json`
- `textures/entity/cyclops_knight.png`
- `textures/entity/cyclops_knight_glowmask.png`
- `textures/entity/cyclops_knight_enraged.png`
- `textures/entity/cyclops_knight_enraged_glowmask.png`
- `docs/cyclops_knight_asset_report.json`

## Decisión de detalle

El modelo no usa 10.000 cubos porque eso dispararía caras, transformaciones y coste de render para una sola entidad. Usa varios cientos de piezas pequeñas y rotadas, distribuidas donde cambian la silueta: casco facetado, cuernos segmentados, peto laminado, hombreras, remaches, dedos, grebas, capa por tiras y mandoble. Las piezas microscópicas que no cambian la silueta se resuelven en la textura 1024x1024.

## Materiales matemáticos

El atlas tiene doce regiones procedurales: acero oscuro, acero pulido, bronce, malla, cuero, tela, piel, cuerno, hoja, ojo, runas y negro. Emplea fBm de cinco octavas, ruido estable, metal cepillado, trama, anillos de malla, poros, estrías, arañazos, desgaste y grietas emisivas para la fase enfurecida.

## Animaciones incluidas

- `idle`
- `walk`
- `attack_swing`
- `attack_slam`
- `roar`
- `phase_transition`
- `cinematic_spawn`
- `death`

Los nombres que ya usa `CyclopsKnightEntity` se conservan, por lo que no hace falta cambiar el controlador para las animaciones existentes. `phase_transition` queda lista para activarla desde Java al cambiar de fase.

## Edición manual

El GeoJSON se puede importar en Blockbench como modelo Bedrock/GeckoLib. Si se retoca el JSON o los PNG a mano, no se debe volver a ejecutar el generador porque reemplaza esos cambios. Para cambiar el diseño de forma reproducible, edita `tools/generate_cyclops_assets.py` y regenera.