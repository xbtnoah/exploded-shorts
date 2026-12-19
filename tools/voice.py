"""Voice-over for every shot, then tell you how long each one is so the shot
lengths in short.json can match the voice.

  python tools/voice.py examples/undersea-cable/short.json
  python tools/voice.py short.json --fit     # also rewrites "seconds" to fit the voice

Default engine: edge-tts (free, no key; pip install edge-tts, needs internet).
Use your own recording instead: drop build/<short>/voice.mp3 in place and skip this.
"""
import argparse
import asyncio
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return float(out.strip() or 0)


async def speak(text, voice, path):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate="+8%").save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("short")
    ap.add_argument("--fit", action="store_true", help="set each shot's seconds = voice + 0.5")
    o = ap.parse_args()
    short = json.load(open(o.short))
    name = os.path.basename(os.path.dirname(os.path.abspath(o.short)))
    build = os.path.join(ROOT, "build", name)
    os.makedirs(build, exist_ok=True)
    voice = short.get("voice", "en-US-AndrewNeural")

    parts = []
    for shot in short["shots"]:
        text = shot.get("voiceover", "").strip()
        path = os.path.join(build, f"vo_{shot['id']}.mp3")
        if text:
            asyncio.run(speak(text, voice, path))
            d = duration(path)
        else:
            d = 0.0
        need = round(d + 0.5, 1)
        flag = "" if need <= shot["seconds"] else f"  <- voice is longer than the shot ({shot['seconds']} s)"
        print(f"{shot['id']}: voice {d:.1f} s{flag}")
        if o.fit and need > 0:
            shot["seconds"] = need
        parts.append((path if text else None, shot["seconds"]))

    if o.fit:
        json.dump(short, open(o.short, "w"), indent=2, ensure_ascii=False)
        print("updated seconds in", o.short)

    # one voice track: each shot's line starts at the start of that shot
    inputs, filt, t, n = [], [], 0.0, 0
    for path, secs in parts:
        if path:
            inputs += ["-i", path]
            filt.append(f"[{n}:a]adelay={int(t * 1000)}|{int(t * 1000)}[a{n}]")
            n += 1
        t += secs
    if n:
        mix = "".join(f"[a{i}]" for i in range(n))
        subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex",
                        ";".join(filt) + f";{mix}amix=inputs={n}:normalize=0[out]",
                        "-map", "[out]", os.path.join(build, "voice.mp3")], check=True)
        print("voice track:", os.path.join(build, "voice.mp3"))


if __name__ == "__main__":
    main()
