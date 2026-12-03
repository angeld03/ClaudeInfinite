# Texturas del Caballero Cíclope

**Las texturas se generan con matemáticas, no se pintan a mano.** Desde la raíz del repositorio:

```bash
python tools/generate_textures.py
```

Solo necesita Python 3.8+ (sin pip, sin Pillow). En unos segundos escribe en esta misma carpeta:

| Archivo | Tamaño | Uso |
|---|---|---|
| `cyclops_knight.png` | 256x256 | Textura base (fases 1 y 2) |
| `cyclops_knight_glowmask.png` | 256x256 | Emisivo de la base: ojo y runas |
| `cyclops_knight_enraged.png` | 256x256 | Fase 3: paleta al rojo + grietas incandescentes |
| `cyclops_knight_enraged_glowmask.png` | 256x256 | Emisivo de la fase 3 |

GeckoLib carga los `_glowmask` automáticamente a través de `AutoGlowingGeoLayer`.

## Opciones

```bash
python tools/generate_textures.py --check       # valida solapes de islas UV, no escribe nada
python tools/generate_textures.py --size 512    # atlas x2 (hay que cambiar texture_width/height en el .geo.json)
python tools/generate_textures.py --seed 1337   # otra variación de desgaste, arañazos y runas
```

## Cómo funciona

El script lee `geo/cyclops_knight.geo.json`, y para cada cubo reconstruye el reparto box-UV de Blockbench:

```
up    = (u+d,     v    , w, d)      north = (u+d,     v+d, w, h)
down  = (u+d+w,   v    , w, d)      west  = (u+d+w,   v+d, d, h)
east  = (u,       v+d  , d, h)      south = (u+d+w+d, v+d, w, h)
```

Sobre cada rectángulo aplica, en este orden:

1. **Ruido fBm** de 4 octavas (value noise + smoothstep) para el grano del material.
2. **Veteado anisótropo** (`value_noise(x*0.85, y*0.16)`) que imita el acero cepillado.
3. **Luz por cara**: `up` x1.22, `down` x0.66, `north` x1.05, `south` x0.84, laterales x0.91-0.97.
4. **Suciedad por gravedad**: oscurecimiento cuadrático hacia el borde inferior de la pieza.
5. **Remaches** en las cuatro esquinas con luz arriba-izquierda y sombra abajo-derecha.
6. **Arañazos** deterministas (uno por cada ~150 px de área) y **desgaste de aristas**.
7. **Bisel de 1 px**: +18/+24 arriba-izquierda, -20/-26 abajo-derecha. Esto, sumado al `inflate` de 0.2-0.4 de las piezas del modelo, es lo que elimina el aspecto de cubo.
8. **Runas emisivas** de 3x5 px generadas con 15 bits de hash, en la hoja del mandoble, el peto, las hombreras y el yelmo.
9. En la fase 3, **grietas incandescentes** trazadas por la isolínea `|fbm(x,y) - 0.5| < 0.016`, que recorre toda la armadura de forma continua.

Materiales por hueso: acero pavonado, ribete de bronce (toda pieza con una dimensión <= 3), cuero del cinturón y la empuñadura, cota de malla en el cuello, piel gris en cuello y mandíbula, cuerno en astas y dientes, acero pulido en la hoja y capa de tela con trama, arrugas sinusoidales y borde deshilachado por alpha.

## Paleta

- Acero oscuro pavonado: `#2B2B33` base, `#4A4C58` luz, `#15151B` sombra
- Bronce del ribete: `#8C6A2E` / `#C99A4B`
- Cuero: `#4E3321`
- Capa: granate `#5A1420`, forro `#2E0A10`
- Ojo: naranja incandescente `#FF5A1F` con núcleo `#FFD27A`
- Runas: `#FF5A1F` (fase 3: `#FF2A1F`)

## Mapa UV (regiones principales)

| Región UV | Pieza |
|---|---|
| 0,0 - 60,60 | Cadera, cinturón, faldones |
| 60,0 - 120,60 | Torso / abdomen |
| 0,60 - 120,120 | Peto, placas pectorales, gola |
| 120,0 - 160,60 | Muslos |
| 160,0 - 190,60 | Espinillas |
| 190,0 - 256,60 | Botas |
| 80,100 - 130,150 | Cabeza / yelmo base |
| 130,100 - 190,150 | Corona del yelmo, cresta, nasal |
| 160,100 - 190,150 | Ojo y mandíbula |
| 190,100 - 256,150 | Cuernos |
| 0,140 - 40,210 | Hombreras |
| 40,140 - 100,210 | Brazos, antebrazos, manos |
| 100,140 - 200,210 | Mandoble: empuñadura, guarda, hoja, punta |
| 0,210 - 150,256 | Capa (3 segmentos) |

## Retoque manual

Si quieres repintar algo a mano, abre el `.geo.json` en Blockbench, carga el PNG generado y pinta encima. Vuelve a ejecutar el script **solo** si no te importa perder esos retoques: sobrescribe los cuatro archivos.
