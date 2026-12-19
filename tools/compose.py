"""Put the rendered shots together: labels that follow the 3D parts, stat cards,
the opening title, then voice-over and music. Output: build/<short>/final.mp4

  python tools/compose.py examples/undersea-cable/short.json
  python tools/compose.py shorts/my-short/short.json --no-audio

Needs: Pillow, ffmpeg on PATH.
"""
import argparse
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.formats import resolution  # noqa: E402

STYLE = json.load(open(os.path.join(ROOT, "style.json")))
FADE = 0.25  # seconds for overlays to fade out
POP = 0.35   # seconds for a label / card to pop in
PUNCH = 4    # frames of zoom-punch at the start of every shot after the first


def rgb(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def font(path, size):
    return ImageFont.truetype(os.path.join(ROOT, path), size)


def alpha_at(t, t0, t1):
    if t < t0 or t > t1:
        return 0.0
    return max(0.0, min(1.0, (t - t0) / 0.08, (t1 - t) / FADE))


def ease_out_back(x):
    x = max(0.0, min(1.0, x))
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def grow_at(t, t0):
    """0 -> 1 with a little overshoot: the 'pop' every label and card has."""
    return ease_out_back((t - t0) / POP) if t >= t0 else 0.0


def draw_label(img, text, ax, ay, a, k, placed, g=1.0):
    """Navy pill + accent underline, connected to the 3D point by a thin line.
    `placed` holds the boxes already drawn this frame so labels never overlap."""
    st = STYLE["label"]
    W, H = img.size
    d = ImageDraw.Draw(img, "RGBA")
    f0 = font(st["font"], int(st["size"] * k))
    tw0, th0 = d.textbbox((0, 0), text, font=f0)[2:]
    gs = max(0.05, g)
    f = font(st["font"], max(6, int(st["size"] * k * gs)))
    tw, th = d.textbbox((0, 0), text, font=f)[2:]
    px, py = int(22 * k * gs), int(14 * k * gs)
    bw, bh = tw + 2 * px, th + 2 * py
    # put the pill above the point, on the side with more room
    side = -1 if ax > W * 0.55 else 1
    fw, fh = tw0 + 2 * int(22 * k), th0 + 2 * int(14 * k)   # full-size box: layout never jumps
    bx = ax + side * 40 * k - (bw if side < 0 else 0) + (fw - bw) / 2 * side
    by = ay - 120 * k - bh - (fh - bh) / 2
    bx = max(24 * k, min(W - bw - 24 * k, bx))
    by = max(140 * k, min(H - bh - 140 * k, by))
    for (x0, y0, x1, y1) in sorted(placed, key=lambda b: -b[1]):
        if bx < x1 and bx + bw > x0 and by < y1 and by + bh > y0:
            by = y0 - bh - 12 * k
    placed.append((bx, by, bx + bw, by + bh))
    A = int(255 * a)
    lx = bx + (bw if side < 0 else 0)
    lt = min(1.0, g * 1.4)
    d.line([(ax, ay), (ax + (lx - ax) * lt, ay + (by + bh - ay) * lt)], fill=rgb(st["fg"], A), width=max(2, int(3 * k)))
    if g < 0.3:
        r = int(7 * k)
        d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=rgb(st["underline"], A))
        return
    r = int(7 * k)
    d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=rgb(st["underline"], A), outline=rgb(st["fg"], A), width=max(1, int(2 * k)))
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=int(10 * k), fill=rgb(st["bg"], int(235 * a)))
    d.rectangle([bx + px * 0.6, by + bh - 6 * k, bx + bw - px * 0.6, by + bh - 2 * k], fill=rgb(st["underline"], A))
    d.text((bx + px, by + py - th * 0.12), text, font=f, fill=rgb(st["fg"], A))


def draw_stat(img, big, small, a, k, g=1.0):
    k = k * max(0.05, g)
    st = STYLE["stat"]
    W, _ = img.size
    fb, fs = font(st["font"], int(st["big"] * k)), font(st["font"], int(st["small"] * k))
    d = ImageDraw.Draw(img, "RGBA")
    bw1, bh1 = d.textbbox((0, 0), big, font=fb)[2:]
    bw2, bh2 = d.textbbox((0, 0), small, font=fs)[2:]
    pad = int(28 * k)
    w = max(bw1, bw2) + 2 * pad
    h = bh1 + bh2 + int(2.2 * pad)
    slide = int((1 - a) * 40 * k)
    x, y = W - w - int(48 * k) + slide, int(170 * k)
    A = int(255 * a)
    d.rounded_rectangle([x, y, x + w, y + h], radius=int(14 * k), fill=rgb(st["bg"], int(235 * a)))
    d.text((x + (w - bw1) / 2, y + pad * 0.7), big, font=fb, fill=rgb(st["fg"], A))
    d.text((x + (w - bw2) / 2, y + pad * 0.9 + bh1), small, font=fs, fill=rgb(st["accent"], A))
    d.rectangle([x + pad, y + h - 8 * k, x + w - pad, y + h - 3 * k], fill=rgb(st["accent"], A))


def draw_title(img, text, a, k, g=1.0):
    st = STYLE["title"]
    W, H = img.size
    f = font(st["font"], int(st["size"] * k))
    d = ImageDraw.Draw(img, "RGBA")
    box = d.multiline_textbbox((0, 0), text, font=f, align="center", spacing=int(10 * k))
    tw, th = box[2], box[3]
    x, y = (W - tw) / 2, H * (0.70 if H > W else 0.62) + (1 - min(1.0, g)) * 60 * k
    A = int(255 * a)
    d.multiline_text((x, y), text, font=f, fill=rgb(st["fg"], A), align="center", spacing=int(10 * k),
                     stroke_width=int(6 * k), stroke_fill=rgb(st["stroke"], A))


def frames_of(short_name, shot_id):
    d = os.path.join(ROOT, "build", short_name, shot_id, "frames")
    mp4 = os.path.join(os.path.dirname(d), "frames.mp4")
    if not os.path.isdir(d) and os.path.exists(mp4):
        # frames packed by tools/pack_frames.py on another machine: unpack them
        os.makedirs(d)
        subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-q:v", "2",
                        os.path.join(d, "%04d.jpg")], check=True)
    files = sorted(f for f in os.listdir(d) if f.endswith((".png", ".jpg")))
    if not files:
        sys.exit(f"no frames in {d} - render the shot first")
    # drafts rendered with --step leave gaps: repeat the previous frame
    nums = {int(os.path.splitext(f)[0]): f for f in files if os.path.splitext(f)[0].isdigit()}
    out, last = [], None
    for n in range(1, max(nums) + 1):
        last = nums.get(n, last)
        if last:
            out.append(os.path.join(d, last))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("short")
    ap.add_argument("--no-audio", action="store_true")
    o = ap.parse_args()
    short = json.load(open(o.short))
    name = os.path.basename(os.path.dirname(os.path.abspath(o.short)))
    fps = short.get("fps", 30)
    W, H = resolution(short)
    k = min(W, H) / 1080
    cues = []          # (seconds, sfx name, volume) for the sound-effects track
    t_shot = 0.0
    build = os.path.join(ROOT, "build", name)
    silent = os.path.join(build, "video.mp4")

    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)

    for si, shot in enumerate(short["shots"]):
        files = frames_of(name, shot["id"])
        end = shot["seconds"]
        labels = [dict({"from": 0.5, "to": end}, **lb) for lb in shot.get("labels", [])]
        stat = dict({"from": 1.0, "to": end}, **shot["stat"]) if shot.get("stat") else None
        title = shot.get("title")
        if isinstance(title, str):
            title = {"text": title, "from": 0.2, "to": min(end, 2.8)}
        if si > 0:
            cues.append((t_shot - 0.25, "whoosh", 0.5))
        for lb in labels:
            cues.append((t_shot + lb["from"], "pop", 0.35))
        if stat:
            cues.append((t_shot + stat["from"], "ding", 0.25))
        anchors = json.load(open(os.path.join(build, shot["id"], "anchors.json")))["frames"]
        n_expected = int(round(shot["seconds"] * fps))
        if len(files) < n_expected:
            print(f"warning: {shot['id']} has {len(files)} of {n_expected} frames")
        for i, path in enumerate(files):
            t = i / fps
            img = Image.open(path).convert("RGB")
            if si > 0 and i < PUNCH:
                # zoom-punch into each new shot: the cut feels like a camera move
                z = 1 + 0.08 * (1 - i / PUNCH) ** 2
                cw, ch = img.width / z, img.height / z
                img = img.crop(((img.width - cw) / 2, (img.height - ch) / 2,
                                (img.width + cw) / 2, (img.height + ch) / 2))
            if img.size != (W, H):
                img = img.resize((W, H), Image.LANCZOS)
            img = img.convert("RGBA")
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            row = anchors.get(str(i + 1), {})
            placed = []
            for lb in labels:
                a = alpha_at(t, lb["from"], lb["to"])
                p = row.get(lb["anchor"])
                if a > 0 and p and p[2] > 0 and 0 <= p[0] <= 1 and 0 <= p[1] <= 1:
                    draw_label(ov, lb["text"], p[0] * W, p[1] * H, a, k, placed, grow_at(t, lb["from"]))
            if stat:
                a = alpha_at(t, stat["from"], stat["to"])
                if a > 0:
                    draw_stat(ov, stat["big"], stat["small"], a, k, grow_at(t, stat["from"]))
            if title:
                a = alpha_at(t, title["from"], title["to"])
                if a > 0:
                    draw_title(ov, title["text"], a, k, grow_at(t, title["from"]))
            img = Image.alpha_composite(img, ov).convert("RGB")
            enc.stdin.write(img.tobytes())
        print("composed", shot["id"], len(files), "frames")
        t_shot += len(files) / fps
    enc.stdin.close()
    enc.wait()

    final = os.path.join(build, "final.mp4")
    voice = os.path.join(build, "voice.mp3")
    music = short.get("music")
    if o.no_audio:
        os.replace(silent, final)
        print("FINAL (no audio)", final)
        return
    total = t_shot
    inputs, filters, mix = ["-i", silent], [], []
    n = 1
    if os.path.exists(voice):
        inputs += ["-i", voice]
        filters.append(f"[{n}:a]volume=1.0[v]")
        mix.append("[v]")
        n += 1
    if music:
        inputs += ["-stream_loop", "-1", "-i", os.path.join(os.path.dirname(os.path.abspath(o.short)), music)]
        filters.append(f"[{n}:a]volume={short.get('music_volume', 0.18)}[m]")
        mix.append("[m]")
        n += 1
    if short.get("sfx", True):
        sfx_dir = os.path.join(ROOT, "assets", "sfx")
        if not os.path.exists(os.path.join(sfx_dir, "whoosh.wav")):
            subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sfx.py")], check=True)
        inputs += ["-stream_loop", "-1", "-i", os.path.join(sfx_dir, "room_tone.wav")]
        filters.append(f"[{n}:a]volume=0.05[rt]")
        mix.append("[rt]")
        n += 1
        for j, (t, nm, vol) in enumerate(cues):
            inputs += ["-i", os.path.join(sfx_dir, nm + ".wav")]
            ms = max(0, int(t * 1000))
            filters.append(f"[{n}:a]volume={vol},adelay={ms}|{ms}[c{j}]")
            mix.append(f"[c{j}]")
            n += 1
    if not mix:
        os.replace(silent, final)
        print("FINAL (no audio)", final)
        return
    filters.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=longest:normalize=0,"
                   f"atrim=0:{total:.3f}[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters),
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{total:.3f}", final], check=True)
    print("FINAL", final)


if __name__ == "__main__":
    main()
