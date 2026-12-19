# STYLE.md: how every object in these shorts is built

Read this before modelling anything. The topics change from video to video (a
router, an oil well, a fuel pump, a jet engine) but the look never does. These
rules were taken from three reference videos on three unrelated topics; they
held in all of them. `engine/kit.py` implements them, so use its helpers
instead of raw Blender primitives.

## 1. Shapes: "simplified real"

- Real proportions, simplified detail. A router is a white box with vents,
  LEDs and antennas, not a scanned router and not a cartoon router.
- **No sharp edges anywhere.** Every box is bevelled (`kit.rounded_box`), every
  tube has soft ends (`kit.tube`). Bevel about 3-5% of the smallest dimension.
- Mid-poly: smooth curves, but no micro detail. If a detail is smaller than
  ~1% of the frame height, leave it out.
- Housings are **hollow** (`hollow=` wall thickness) so they can be cut open.

## 2. Detail is modelled, not painted

What makes an object read as "real" is small modelled detail, in this order:

1. **Panel lines and vents** (`kit.vents`): rows of dark slots.
2. **Fasteners** (`kit.screws`): screw heads in corners, bolts on flanges.
3. **Controls and lights** (`kit.buttons`, `kit.leds`): small, saturated.
4. **Printed text** (`kit.decal`): model numbers, warnings, scales, units.
   Real things are covered in tiny labels; add 1-3 per hero object.
5. **Brand badge** (`kit.badge`): your logo in the accent colour, on the hero
   object and on big flat surfaces (ships, trucks, tanks).

## 3. Materials: few, flat, readable

2-4 materials per object, never more than 5. Use `kit.M`:

| what | preset | notes |
|---|---|---|
| consumer devices | `M.plastic("white")`, `M.plastic("dark")` | matte, roughness ~0.55 |
| industrial kit | `M.painted("industrial_blue")`, `M.painted("safety_yellow")` | slightly glossy paint |
| pipes, frames, wires | `M.steel()`, `M.copper()` | the only shiny metals |
| seals, tyres, cables | `M.rubber()` | very matte |
| electronics | `M.pcb()` + dark chips + one copper/gold part | |
| liquids | `M.fluid("oil" / "fuel" / "water")` | flat colour, no foam |
| anything glowing | `M.glow()` | signals, LEDs, active paths only |

No photo textures. Colour does the work. Inside a machine, give each
functional part its **own saturated colour** (pink spring, green valve, yellow
fuel) so the viewer can follow it.

## 4. The section cut (the signature)

Things are shown by **cutting them open**. `kit.cutaway(obj, plane, keep)`
slices an object; every cut face gets the **cap colour** (`style.json` ->
`cap`, orange by default). Thin walls show a thin bright rim, solid parts show
a filled face. Rules:

- Cut the outer housing, never the hero part inside: the part inside stays
  whole and gets the label.
- Parts that cross the cut plane are cut too (`also=[...]`), or nothing may
  float where the half was removed.
- Animate the cut (`animate=(t0, t1)`) so the viewer sees it open.
- Same trick for buildings and rooms: a house is a "doll's house" cut, walls
  rimmed in cap colour, seen from above.

## 5. Invisible things made visible

| thing | how | helper |
|---|---|---|
| radio, Wi-Fi, sound | translucent shells growing out of the source, bright rim | `kit.wave_shells` |
| flow (fuel, current, data) | glowing dots or stripes moving along the path at constant speed | `kit.particles_along` |
| routes, links | glowing arcs that draw themselves | `globe_routes` template |
| molecules | clusters of balls, one colour per element | spheres + `M.plastic` |

Effects are white, pale blue or the accent colour, never rainbow, never
opaque.

## 6. Settings: a small world around the object

Never leave the object in a void. Give it the place where it lives, simplified:
a side table in a living room, the sea floor with sand ripples, a road with a
few cars, a refinery yard. Few colours, big shapes, soft shadows. The setting is
always lit warmer and darker than the hero object, so the hero pops.

## 7. Light and camera

- Soft daylight: sun with a wide angle (soft shadows) + sky. Interiors: add
  1-2 warm lamps.
- Lenses 35-50 mm. 3/4 view from slightly above is the default angle.
- The camera **always** moves: slow orbit or slow push-in.

## 8. On-screen graphics

Labels: navy pill, white bold text, accent underline, a thin leader line to
the part. 1-3 words. Stat cards: one big number, one short line, max two per
short. All handled by `tools/compose.py` from `style.json`.

## Checklist before rendering a new object

- [ ] Bevelled everywhere? Hollow if it will be cut?
- [ ] At least 3 kinds of modelled detail (vents/screws/lights/text/badge)?
- [ ] 2-4 materials from `kit.M`?
- [ ] Cut open with cap colour, nothing floating?
- [ ] Sitting in a simple setting, not in a void?
- [ ] Still checked from the shot's camera (`--still`)?
