# Texturas del Caballero Cíclope

Coloca aquí:

| Archivo | Tamaño | Uso |
|---|---|---|
| `cyclops_knight.png` | 256x256 | Textura base (fases 1 y 2) |
| `cyclops_knight_enraged.png` | 256x256 | Fase 3: runas y ojo al rojo, grietas en la armadura |
| `cyclops_knight_glowmask.png` | 256x256 | Capa emisiva (GeckoLib la carga automáticamente con sufijo `_glowmask`): ojo, runas de la hoja, gemas del yelmo |

## Mapa UV (regiones principales)

| Región UV | Pieza |
|---|---|
| 0,0 – 60,60 | Cadera, cinturón, faldones |
| 60,0 – 120,60 | Torso / abdomen |
| 0,60 – 120,120 | Peto, placas pectorales, gola |
| 120,0 – 160,60 | Muslos |
| 160,0 – 190,60 | Espinillas |
| 190,0 – 256,60 | Botas |
| 80,100 – 130,150 | Cabeza / yelmo base |
| 130,100 – 190,150 | Corona del yelmo, cresta, nasal |
| 160,100 – 190,150 | Ojo (iris + pupila) y mandíbula |
| 190,100 – 256,150 | Cuernos |
| 0,140 – 40,210 | Hombreras |
| 40,140 – 100,210 | Brazos, antebrazos, manos |
| 100,140 – 200,210 | Mandoble: empuñadura, guarda, hoja, punta |
| 0,210 – 150,256 | Capa (3 segmentos) |

## Paleta recomendada

- Acero oscuro pavonado: `#2B2B33` base, `#4A4C58` luz, `#15151B` sombra
- Bronce del ribete: `#8C6A2E` / `#C99A4B`
- Cuero del cinturón y correas: `#4E3321`
- Capa: granate `#5A1420`, forro `#2E0A10`
- Ojo: naranja incandescente `#FF5A1F` con núcleo `#FFD27A`
- Runas de la hoja: `#FF5A1F` (fase 3: `#FF2A1F`)

Pinta todas las aristas con una línea de luz de 1px en el borde superior/izquierdo y 1px de sombra en el inferior/derecho: con las piezas a 0.2-0.4 de `inflate` esto crea el efecto biselado que elimina el aspecto de cubo.
