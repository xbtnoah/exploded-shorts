# exploded-shorts

Make 3D "how it actually works" shorts with Claude + Blender: devices that split
into layers, cables that peel open, routers that send waves through a cut-open
room, gears and pistons, the ground cut open down to an oil reservoir,
satellites over a globe - plus labels that follow the parts, stat cards,
sound effects and a voice-over. 1080p vertical by default, or horizontal / 4K.

Inspired by the 3D explainer style that is blowing up on YouTube right now
(channels like Exploded Works pull 600k-870k views per video with it).
This repo is an independent toolkit, not affiliated with any channel.

![preview](docs/preview.jpg)

## How it works

```
topic -> Claude writes short.json -> voice -> Blender renders each shot -> compose -> final.mp4
```

- `engine/templates/` - 8 scene types written in Python for Blender:
  `exploded_stack`, `layered_cutaway`, `xray_box`, `globe_routes`,
  `signal_waves`, `mechanism`, `terrain_section`, `orbits` (+ `custom`)
- `engine/kit.py` - the style kit: rounded parts, vents, screws, LEDs, printed
  text, cut-open sections with the orange rim, wave shells, particle flows
- `engine/env.py` - environments: studio, living room, street, seabed, clouds
- `docs/STYLE.md` - the style rules Claude follows for any new object
- `make.py` - one command from short.json to final.mp4
- `engine/render_shot.py` - renders one shot and records where every part is on
  screen, frame by frame (so labels can follow it)
- `tools/voice.py` - free voice-over (edge-tts) and fits shot lengths to it
- `tools/compose.py` - labels, stat cards, title, cut effects, voice, music -> `final.mp4`
- `tools/sfx.py` - whoosh / pop / ding / room tone, generated in code (no licences)
- `style.json` - every colour and font in one place; change `accent` to make it yours
- `CLAUDE.md` - the step-by-step Claude follows to make a short from a topic

## Quick start with Claude Code

```bash
git clone https://github.com/xbtnoah/exploded-shorts && cd exploded-shorts
pip install -r requirements.txt
claude
> make a short about how a microwave oven works
```
Claude reads `CLAUDE.md`, researches the topic, writes the shot list, checks
every shot as a still, renders, composes and shows you the result.

## Run an example

Needs Blender 4.2+ (tested on 5.3), Python 3.10+, ffmpeg.

**Windows** (PowerShell):
```powershell
winget install Gyan.FFmpeg          # once
pip install -r requirements.txt
python make.py examples\wifi
# -> build\wifi\final.mp4
```

**macOS / Linux**:
```bash
brew install ffmpeg                 # or: sudo apt install ffmpeg
pip install -r requirements.txt
python make.py examples/wifi
```

`make.py` finds Blender in its usual install folder; otherwise set
`BLENDER=<path to blender>`. Options: `--preview` (fast draft), `--format youtube`
(1920x1080), `--format shorts-4k`, `--shots w2` (one shot), `--no-voice`.

Examples: `examples/wifi` (How Wi-Fi works), `examples/undersea-cable`
(How the internet crosses oceans), `examples/template-tests` (gears, oil well,
GPS satellites).

**No terminal? Render from inside Blender.** Open Blender -> Scripting tab ->
Python console, paste one line (fix the path), press Enter:
```python
exec(open(r"C:\Users\you\Documents\exploded-shorts\tools\gpu_render.py").read())
```
It renders every shot of `examples/wifi` on your GPU in the background
(progress in `build/wifi/render.log`). Then run `python make.py examples/wifi --skip-render`.

## What was tested

Every template and environment was rendered on Blender 5.3.1 (Cycles, CPU) and
checked frame by frame; the Wi-Fi example went end to end through `make.py`
(render -> labels -> sound effects -> final.mp4), see `docs/preview.mp4`.
EEVEE is the default because it is fastest on a normal GPU; with no GPU use
`--engine CYCLES`. The voice step (edge-tts) needs internet access.

## Credits

- Coastlines: Natural Earth via `world-atlas` (public domain / ISC), see `assets/textures/`
- Font: Inter (SIL Open Font License), see `assets/fonts/`

MIT licence for the code.
