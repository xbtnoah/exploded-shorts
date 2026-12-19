# CLAUDE.md: how to make a short with this repo

You (Claude) turn a topic like "how a microwave works" into a finished vertical
3D explainer short in the "exploded view" style: clean stylised 3D, parts that
split apart or peel open, labels that follow the parts, a stat card or two, a
voice-over. Work through the steps in order. Do not skip the checks.

## 0. Set up (first time only)

```bash
pip install -r requirements.txt        # Pillow, edge-tts
ffmpeg -version                        # must exist
blender --version                      # 4.2 or newer; tested on 5.3
```
No Blender on PATH? `pip install bpy` also works, then use `python` instead of
`blender -b -P ... --` in every command below.

## 1. Research and write the script

- One topic, one question in the title: "How X actually works", "What's inside X".
- Find 1-3 facts you can source. Every number on screen must come from a
  source you actually read; put the links in `"sources"`. No source, no number.
- 3 to 5 shots, 25 to 50 seconds in total. One idea per shot.
- Voice-over: short spoken sentences, max ~25 words per shot. First line is
  the hook (a surprising fact or a question), not an intro.

## 2. Pick a template for each shot

| template | use it for | look |
|---|---|---|
| `globe_routes` | anything that travels between places | night-blue Earth, glowing arcs drawing themselves |
| `layered_cutaway` | cables, pipes, wires, tubes, anything with rings | layers peel back one by one, inner ones stick out |
| `exploded_stack` | phones, laptops, cards, batteries, flat devices | the device splits into floating layers |
| `xray_box` | buildings, factories, data centres, machines in a case | walls turn to glass, insides show |
| `signal_waves` | Wi-Fi, 5G, Bluetooth, radio, sound | transmitter in a doll's-house room, wave shells, packet streams to devices |
| `mechanism` | engines, gearboxes, pumps, fans, turbines, clocks | gears mesh, pistons pump, blades spin, housing cut open |
| `terrain_section` | oil and gas, water wells, mines, geothermal, metro | a block of ground cut open: strata, reservoir, well, rising flow |
| `orbits` | GPS, Starlink, satellites, the Moon | Earth with orbit rings, satellites, beams down to a point |
| `custom` | anything else | your own scene built from `engine/kit.py` |

Every template takes `"setting"` where it makes sense: `studio`, `room`
(living room, doll's-house cut), `street` (city), `seabed` (sand, weeds, deep
water). The environments live in `engine/env.py`.

All parameters are documented at the top of each file in `engine/templates/`.

**The topic needs its own objects** (a router, a fuel pump, an oil rig)? Use the
`custom` template: write `shorts/<slug>/<name>_scene.py` with a
`build(params, seconds)` function, and build every object with the helpers in
`engine/kit.py`. **Read `docs/STYLE.md` first** and follow its checklist: that
file is what keeps a new object in the same visual style as everything else.
`examples/style-test/router_scene.py` is a complete small example (a router on
a table, cut open with the orange section rim, sending Wi-Fi waves).

Which technique fits which topic:

| topic is about... | show it with |
|---|---|
| what's inside a device | `exploded_stack`, or `custom` + `kit.cutaway` |
| a cable, pipe, wire, hose | `layered_cutaway` |
| signals: Wi-Fi, radio, phone, sound | `signal_waves`, or `custom` + `kit.wave_shells` |
| something flowing: fuel, water, current, data | `custom` + `kit.particles_along` (loops at constant speed) |
| moving parts | `mechanism` |
| underground | `terrain_section` |
| space, satellites | `orbits` |
| a building or plant | `xray_box`, or a doll's-house cut with `kit.cutaway` |
| global movement: cables, flights, shipping | `globe_routes` |

## 3. Write `shorts/<slug>/short.json`

Copy `examples/wifi/short.json` and edit. Top level: `title`, `format`
(`shorts` 1080x1920 default, `youtube` 1920x1080, `square`, `shorts-4k`,
`youtube-4k`), `fps`, `voice`, `sources`, optional `music`, `"sfx": false` to
turn the sound effects off. Per shot: `id`, `template`, `seconds`, `say` (the
voice-over line), `params`, and optionally `labels` (each points at an anchor =
a part name; `from`/`to` in seconds, `to` defaults to the end of the shot),
`stat` (one big number + a short line) and `title` (first shot only; a plain
string is fine).

## 4. Voice, then fit shot lengths to it

```bash
python tools/voice.py shorts/<slug>/short.json --fit
```
This writes `build/<slug>/voice.mp3` and sets each shot's `seconds` to its line
+0.5 s. Then move each label's and stat's `from`/`to` so they appear while the
voice talks about that part. No internet or you want your own voice? Record
`build/<slug>/voice.mp3` yourself and skip this step.

## 5. Check every shot as a still BEFORE rendering

```bash
blender -b -P engine/render_shot.py -- shorts/<slug>/short.json s1 --scale 50 --still 2.0
```
Open `build/<slug>/s1/still.png` and look at it. Check: the subject fills the
frame, nothing important is cut off, colours read clearly on a phone. Fix the
params (camera `lens`, sizes, `gap`, `face`...) and re-check. Do this for every
shot and for a moment late in each shot too (the end of the explode / peel).

## 6 + 7. Render and compose: one command

```bash
python make.py shorts/<slug>                 # voice -> every shot -> final.mp4, 1080p
python make.py shorts/<slug> --preview       # quick draft at half size
python make.py shorts/<slug> --format youtube
python make.py shorts/<slug> --shots s2      # re-render one shot, then re-compose
```
`make.py` finds Blender by itself (Windows, macOS, Linux, or `pip install bpy`).
Default engine is EEVEE: fast on any GPU. No GPU: `--engine CYCLES --preview`;
for long shots render by hand with `engine/render_shot.py ... --frames 1-60`
(and `--step 2` for a quick draft), then `python make.py shorts/<slug> --skip-render`.

Compose adds: labels that pop in and follow the parts, stat cards, the title,
a zoom-punch on every cut, sound effects made in code (whoosh on cuts, pop on
labels, ding on stat cards, quiet room tone), the voice and optional music
(`"music": "track.mp3"` next to short.json, kept quiet).

## 8. Final check (always)

Pull 6-8 frames from `final.mp4` and look at them: labels sit next to the right
parts and don't overlap, numbers match the sources, nothing is cut off. Then
hand over the file and the list of sources.

## Style rules (what makes it look like this)

- Stylised, not photoreal: clean shapes, soft light, few materials.
- The camera never stops: slow orbit or slow push-in in every shot.
- Show by taking things apart: explode, peel, x-ray. Never just a static object.
- Labels: 1-3 words, only on the part the voice is talking about right now.
- Max two stat cards per short. One number each.
- Hard cuts between shots, a new shot every 4-8 seconds.
- Colours live in `style.json`. Change `accent` to make it your own brand.
