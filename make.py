"""One command: voice -> render every shot -> compose -> build/<short>/final.mp4

  python make.py examples/wifi                      # full quality, 1080p
  python make.py examples/wifi --preview            # fast draft: 50% size, preview samples
  python make.py examples/wifi --shots w1 w2        # only some shots
  python make.py examples/wifi --format youtube     # 1920x1080 instead of vertical
  python make.py examples/wifi --no-voice           # skip edge-tts (offline, or own voice.mp3)

Finds Blender by itself: `pip install bpy` (Python 3.11/3.13), the BLENDER
environment variable, blender on PATH, or the usual install folders on
Windows / macOS / Linux.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def find_blender():
    try:
        import bpy  # noqa: F401
        return [sys.executable]
    except Exception:
        pass
    cands = [os.environ.get("BLENDER"), shutil.which("blender")]
    cands += sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe"), reverse=True)
    cands += ["/Applications/Blender.app/Contents/MacOS/Blender"]
    cands += sorted(glob.glob("/opt/blender*/blender"), reverse=True)
    for c in cands:
        if c and os.path.exists(c):
            return [c, "-b", "--python-exit-code", "1", "-P"]
    sys.exit("Blender not found. Install Blender 4.2+ (blender.org) or set BLENDER=<path to blender>")


def run(cmd):
    print(">", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=ROOT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="folder with short.json, e.g. examples/wifi")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--engine", default=None, help="EEVEE (default, needs a GPU) | CYCLES | WORKBENCH")
    ap.add_argument("--shots", nargs="*")
    ap.add_argument("--format", default=None, help="shorts | youtube | square | shorts-4k | youtube-4k")
    ap.add_argument("--no-voice", action="store_true")
    ap.add_argument("--skip-render", action="store_true", help="only re-compose")
    o = ap.parse_args()

    short_path = os.path.abspath(os.path.join(o.folder, "short.json"))
    short = json.load(open(short_path))
    if o.format:
        # write a sibling json so the original stays untouched
        short.pop("resolution", None)
        short["format"] = o.format
        tmp_dir = os.path.join(os.path.dirname(short_path))
        short_path = os.path.join(tmp_dir, f"short.{o.format}.json")
        json.dump(short, open(short_path, "w"), indent=2)
        print("format:", o.format)

    if not o.no_voice and any(s.get("say") for s in short["shots"]):
        try:
            import edge_tts  # noqa: F401
            run([sys.executable, "tools/voice.py", short_path, "--fit"])
            short = json.load(open(short_path))
        except ImportError:
            print("edge-tts not installed (pip install edge-tts) - continuing without voice")

    if not o.skip_render:
        bl = find_blender()
        engine = o.engine or ("CYCLES" if bl == [sys.executable] and not o.preview else "EEVEE")
        for shot in short["shots"]:
            if o.shots and shot["id"] not in o.shots:
                continue
            frames = os.path.join(ROOT, "build", os.path.basename(os.path.dirname(short_path)), shot["id"], "frames")
            shutil.rmtree(frames, ignore_errors=True)
            extra = ["--engine", engine, "--quality", "preview" if o.preview else "final"]
            if o.preview:
                extra += ["--scale", "50"]
            script = os.path.join("engine", "render_shot.py")
            if bl == [sys.executable]:
                run([sys.executable, script, short_path, shot["id"], *extra])
            else:
                run([*bl, script, "--", short_path, shot["id"], *extra])

    run([sys.executable, "tools/compose.py", short_path])
    name = os.path.basename(os.path.dirname(short_path))
    print("\nDone:", os.path.join(ROOT, "build", name, "final.mp4"))


if __name__ == "__main__":
    main()
