#!/usr/bin/env python3
"""Schnitt + Look + Ton für Teil 1 (9:16, 1080x1920, 30 fps).

Für jede Einstellung wird die beste vorhandene Quelle genommen:
  1. clips/SXX.mp4            fertiger KI-Clip (Kling / Lip-Sync) – bevorzugt
  2. images/startframes/SFXX_*.png   Startbild mit langsamer Kamerafahrt
  3. Vorschau-Platzhalter aus den Referenzbildern (mit kleinem Hinweis)
S02 und S13 (Handy-Displays) werden immer als exakte Grafik gerendert.

Ton: audio/mix/final_mix.wav (aus build_audio.py)

Aufruf:
  python3 tools/build_video.py                  -> video/teil1_vorschau.mp4 bzw. teil1_final.mp4
  python3 tools/build_video.py --untertitel     -> zusätzlich eingebrannte Untertitel
"""
import argparse
import glob
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import phone_ui as P  # noqa: E402
from timeline import CUT_TO_BLACK, SFX, SHOTS, SUBS, TITLE_IN, TOTAL  # noqa: E402

W, H, FPS = 1080, 1920, 30
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IMG = os.path.join(ROOT, "images")
CLIPS = os.path.join(ROOT, "clips")
rng = np.random.default_rng(2036)

SF01 = os.path.join(IMG, "startframes", "SF01_schlafzimmer_total.png")
REF = {k: os.path.join(IMG, "ref", f) for k, f in [("A", "REF_A_hauptfigur.png"), ("B", "REF_B.png"), ("C", "REF_C.png"), ("D", "REF_D.png")]}

# Kamerafahrt für Standbilder: (bild, zoom_start, zoom_ende, (cx, cy) start, (cx, cy) ende, helligkeit)
# cx/cy normiert auf das Bild (0…1); zoom relativ zur formatfüllenden Größe.
STILL_MOVES = {
    "S01": (SF01, 1.0, 1.22, (0.5, 0.5), (0.70, 0.62), 1.0),
    "S03": (REF["D"], 1.05, 1.15, (0.5, 0.4), (0.5, 0.33), 1.0),
    "S04": (REF["C"], 1.25, 1.35, (0.5, 0.33), (0.5, 0.3), 0.9),
    "S05": (REF["A"], 2.0, 2.1, (0.5, 0.27), (0.5, 0.27), 1.0),
    "S06": (REF["C"], 1.7, 2.05, (0.5, 0.3), (0.5, 0.27), 0.95),
    "S07": (REF["B"], 1.4, 1.5, (0.5, 0.33), (0.5, 0.31), 1.0),
    "S08": (SF01, 2.9, 3.5, (0.13, 0.27), (0.12, 0.27), 0.8),
    "S09": (REF["A"], 3.0, 3.3, (0.5, 0.27), (0.5, 0.26), 0.95),
    "S10": (REF["A"], 1.0, 1.08, (0.5, 0.45), (0.45, 0.42), 0.85),
    "S11": (SF01, 2.4, 3.2, (0.13, 0.28), (0.12, 0.27), 0.75),
    "S12": (REF["D"], 1.8, 2.0, (0.45, 0.31), (0.45, 0.3), 0.6),
    "S14": (REF["A"], 1.5, 1.75, (0.5, 0.33), (0.5, 0.3), 0.55),
}
# Startbild-Dateien aus ElevenLabs (SF03 … SF14), sobald generiert
STARTFRAME_MOVES = {  # zoom_start, zoom_ende
    "S01": (1.0, 1.22), "S03": (1.0, 1.06), "S04": (1.0, 1.05), "S05": (1.0, 1.04), "S06": (1.0, 1.12),
    "S07": (1.0, 1.05), "S08": (1.0, 1.15), "S09": (1.0, 1.08), "S10": (1.0, 1.03), "S11": (1.0, 1.1),
    "S12": (1.0, 1.08), "S14": (1.0, 1.06),
}


def ease(u):
    return u * u * (3 - 2 * u)


def kenburns(img, u, z0, z1, c0, c1):
    Wi, Hi = img.size
    s0 = max(W / Wi, H / Hi)
    e = ease(u)
    z = z0 + (z1 - z0) * e
    cx = (c0[0] + (c1[0] - c0[0]) * e) * Wi
    cy = (c0[1] + (c1[1] - c0[1]) * e) * Hi
    bw, bh = W / (s0 * z), H / (s0 * z)
    x0 = min(max(cx - bw / 2, 0), Wi - bw)
    y0 = min(max(cy - bh / 2, 0), Hi - bh)
    return img.transform((W, H), Image.EXTENT, (x0, y0, x0 + bw, y0 + bh), resample=Image.BICUBIC)


_cache = {}


def load(path):
    if path not in _cache:
        _cache[path] = Image.open(path).convert("RGB")
    return _cache[path]


def find_startframe(sid):
    hits = sorted(glob.glob(os.path.join(IMG, "startframes", f"SF{sid[1:]}_*.png")))
    return hits[0] if hits else None


class ClipReader:
    def __init__(self, path):
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None

    def next(self):
        buf = self.p.stdout.read(W * H * 3)
        if len(buf) == W * H * 3:
            self.last = Image.frombuffer("RGB", (W, H), buf)
        return self.last  # bei zu kurzem Clip: letztes Bild halten

    def close(self):
        self.p.kill()


# ----------------------------------------------------------------------------- Look
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIGNETTE = np.clip(1 - 0.55 * _r ** 2.2, 0.25, 1)[..., None]
_fy = np.clip((yy[:, :1] / H - 0.64) / 0.15, 0, 1)
FLOOR_SHADE = (1 - 0.98 * _fy * _fy * (3 - 2 * _fy))[..., None].astype(np.float32)
GRAIN = [rng.standard_normal((H // 2, W // 2)).astype(np.float32) for _ in range(12)]


def grade(arr, t, vignette_extra=0.0):
    a = arr.astype(np.float32) / 255
    # leichtes S-Kurve + kühle Schatten / minimal warme Lichter
    a = a * a * (3 - 2 * a) * 0.35 + a * 0.65
    lum = a.mean(axis=2, keepdims=True)
    shadow = np.clip(1 - lum * 2.2, 0, 1)
    a = a + shadow * np.array([-0.012, 0.004, 0.02], np.float32)
    a = a * 0.97 + 0.012  # angehobene, "filmische" Schwärzen
    v = VIGNETTE if vignette_extra <= 0 else np.clip(VIGNETTE - vignette_extra * _r[..., None] ** 1.5, 0.0, 1)
    a = a * v
    g = GRAIN[int(t * FPS) % len(GRAIN)]
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]
    a = a + g * 0.028 * (0.6 + 0.4 * (1 - lum))
    return (np.clip(a, 0, 1) * 255).astype(np.uint8)


def shake(img, t, events, amp=14):
    dx = dy = 0.0
    for t0, dur, a in events:
        if t0 <= t < t0 + dur:
            k = 1 - (t - t0) / dur
            dx += math.sin(t * 91) * a * k
            dy += math.cos(t * 77) * a * k
    if dx == 0 and dy == 0:
        return img
    z = 1.04
    bw, bh = W / z, H / z
    x0 = (W - bw) / 2 + dx
    y0 = (H - bh) / 2 + dy
    return img.transform((W, H), Image.EXTENT, (x0, y0, x0 + bw, y0 + bh), resample=Image.BILINEAR)


def rgb_glitch(img, amount, seed):
    if amount <= 0:
        return img
    r = np.random.default_rng(seed)
    a = np.asarray(img).copy()
    for _ in range(int(4 + 14 * amount)):
        y = r.integers(0, H - 40)
        h = r.integers(6, int(20 + 120 * amount))
        a[y : y + h] = np.roll(a[y : y + h], r.integers(-int(60 * amount) - 1, int(60 * amount) + 1), axis=1)
    s = int(10 * amount) + 1
    a[..., 0] = np.roll(a[..., 0], s, axis=1)
    a[..., 2] = np.roll(a[..., 2], -s, axis=1)
    return Image.fromarray(a)


# ----------------------------------------------------------------------------- Texte
def title_card(alpha):
    img = Image.new("RGB", (W, H), (0, 0, 0))
    if alpha <= 0:
        return img
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(os.path.join(P.FONT_DIR, "Inter-Light.otf"), 64)
    text = "FORTSETZUNG FOLGT …"
    spacing = 10
    widths = [d.textlength(c, font=f) for c in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = (W - total) / 2
    c = int(235 * alpha)
    for ch, w in zip(text, widths):
        d.text((x, H / 2 - 40), ch, font=f, fill=(c, c, c))
        x += w + spacing
    return img


def draw_sub(img, t):
    for s0, s1, text in SUBS:
        if s0 <= t < s1:
            d = ImageDraw.Draw(img)
            f = ImageFont.truetype(os.path.join(P.FONT_DIR, "Inter-SemiBold.otf"), 50)
            words, lines, cur = text.split(), [], ""
            for w_ in words:
                test = (cur + " " + w_).strip()
                if d.textlength(test, font=f) > W * 0.8:
                    lines.append(cur)
                    cur = w_
                else:
                    cur = test
            lines.append(cur)
            y = H * 0.70
            for ln in lines:
                tw = d.textlength(ln, font=f)
                d.text(((W - tw) / 2, y), ln, font=f, fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
                y += 66
    return img


def placeholder_label(img, sid):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(os.path.join(P.FONT_DIR, "Inter-Medium.otf"), 26)
    d.text((40, H - 70), f"VORSCHAU · {sid} · KI-Clip folgt", font=f, fill=(150, 150, 150))
    return img


# ----------------------------------------------------------------------------- Handy-Einstellungen
def phone_bg_bedroom():
    bg = load(SF01).crop((500, 1050, 1152, 2048)).resize((W, H)).filter(ImageFilter.GaussianBlur(28))
    return ImageEnhance.Brightness(bg).enhance(0.55)


def phone_bg_hallway():
    bg = load(REF["A"]).resize((W, H)).filter(ImageFilter.GaussianBlur(42))
    return ImageEnhance.Brightness(bg).enhance(0.3)


def ring_gate(t):
    r0, r1 = SFX["ring"]
    return r0 <= t < r1 and ((t - r0) % 1.6) < 1.0


def frame_S02(t, u):
    bg = PH_BG["bed"]
    jit = (0, 0)
    if ring_gate(t):
        jit = (int(rng.integers(-4, 5)), int(rng.integers(-4, 5)))
    pulse = ((t - 6.0) % 1.2) / 1.2
    scr = P.incoming_screen(1179, 2556, pulse)
    sc = 1.0 + 0.12 * ease(u)
    return P.phone_on_background(bg, scr, scale=sc, angle=-7 + 1.5 * u, offset=(jit[0], 60 + jit[1]))


def frame_S13(t, u):
    bg = PH_BG["hall"]
    lt = t - 51.8
    if lt < 0.45:
        scr = P._glitch(P.call_ended_screen(1179, 2556), 0.6 if lt < 0.15 else 0.15)
    else:
        scr = P.lock_screen(1179, 2556, card=min(1, (lt - 0.55) / 0.35) if lt > 0.55 else 0)
    sc = 1.25 + 0.2 * ease(u)
    drift = (int(10 * math.sin(t * 1.3)), int(330 + 8 * math.cos(t * 1.1)))
    return P.phone_on_background(bg, scr, scale=sc, angle=3 - 1.5 * u, offset=drift, glow=1.2)


PH_BG = {}


# ----------------------------------------------------------------------------- Hauptschleife
# AAC erzeugt sonst ~2 dB Überschwinger über dem True Peak des Mixes (−1,4 dBTP -> +0,5 dBTP)
AUDIO_LIMIT = "aresample=48000,alimiter=limit=0.78:attack=2:release=60:level=disabled"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--untertitel", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    PH_BG["bed"] = phone_bg_bedroom()
    PH_BG["hall"] = phone_bg_hallway()
    audio = os.path.join(ROOT, "audio", "mix", "final_mix.wav")
    os.makedirs(os.path.join(ROOT, "video"), exist_ok=True)

    sources, missing = {}, []
    for sid, s0, s1, _ in SHOTS:
        clip = os.path.join(CLIPS, f"{sid}.mp4")
        if sid in ("S02", "S13", "S15"):
            sources[sid] = ("gfx", None)
        elif os.path.exists(clip):
            sources[sid] = ("clip", clip)
        elif find_startframe(sid):
            sources[sid] = ("start", find_startframe(sid))
            missing.append(sid)
        else:
            sources[sid] = ("still", None)
            missing.append(sid)
    final = not missing
    out = args.out or os.path.join(ROOT, "video", ("teil1_final" if final else "teil1_vorschau") + ("_untertitel" if args.untertitel else "") + ".mp4")
    print("Quellen:", {k: v[0] for k, v in sources.items()})

    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
         "-profile:v", "high", "-af", AUDIO_LIMIT, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{TOTAL}", out],
        stdin=subprocess.PIPE,
    )

    shakes = [(SFX["static_burst"], 0.25, 6), (SFX["crash"], 0.6, 26), (SFX["knock"], 0.12, 3), (SFX["knock"] + 0.37, 0.12, 3),
              (SFX["knock"] + 0.74, 0.12, 4), (SFX["drop"], 0.2, 8)]
    glitches = [(SFX["static_burst"], 0.18, 0.6), (SFX["crash"], 0.22, 1.0), (SFX["drop"], 0.15, 0.7)]

    n_frames = int(round(TOTAL * FPS))
    readers = {}
    for i in range(n_frames):
        t = i / FPS
        shot = next(s for s in SHOTS if s[1] <= t < s[2]) if t < SHOTS[-1][2] else SHOTS[-1]
        sid, s0, s1, _ = shot
        u = (t - s0) / (s1 - s0)
        kind, src = sources[sid]

        if sid == "S15" or t >= CUT_TO_BLACK:
            a = 0.0
            if t >= TITLE_IN:
                a = min(1, (t - TITLE_IN) / 0.45) * (0.93 + 0.07 * math.sin(t * 37))
            frame = np.asarray(title_card(a))
            enc.stdin.write(frame.tobytes())
            continue
        if sid == "S02":
            img = frame_S02(t, u)
        elif sid == "S13":
            img = frame_S13(t, u)
        elif kind == "clip":
            if sid not in readers:
                readers[sid] = ClipReader(src)
            img = readers[sid].next()
        elif kind == "start" and STILL_MOVES.get(sid, (None,))[0] == src:
            pth, z0, z1, c0, c1, br = STILL_MOVES[sid]
            img = kenburns(load(src), u, z0, z1, c0, c1)
        elif kind == "start":
            z0, z1 = STARTFRAME_MOVES.get(sid, (1.0, 1.05))
            img = kenburns(load(src), u, z0, z1, (0.5, 0.5), (0.5, 0.5))
        else:
            pth, z0, z1, c0, c1, br = STILL_MOVES[sid]
            img = kenburns(load(pth), u, z0, z1, c0, c1)
            if br != 1.0:
                img = ImageEnhance.Brightness(img).enhance(br)

        # Effekte
        if sid == "S01":  # Display-Licht pulsiert mit dem Klingeln
            if ring_gate(t):
                img = ImageEnhance.Brightness(img).enhance(1.0 + 0.06 * (0.5 + 0.5 * math.sin(t * 2 * math.pi * 2)))
        img = shake(img, t, shakes)
        for g0, gd, ga in glitches:
            if g0 <= t < g0 + gd:
                img = rgb_glitch(img, ga * (1 - (t - g0) / gd), i)
        if t < 0.18:  # sofort rein – nur ein Hauch Abblende
            img = ImageEnhance.Brightness(img).enhance(t / 0.18)

        vig = 0.0
        if sid == "S14":
            vig = 0.5 * ease(u)  # Dunkelheit kriecht von den Rändern herein
        frame = grade(np.asarray(img), t, vig)
        if sid == "S11":  # Boden im Schatten: das Videomodell hat ihm Schuhe angezogen – er ist barfuß
            frame = (frame * FLOOR_SHADE).astype(np.uint8)
        img = Image.fromarray(frame)
        if kind in ("still", "start") and sid not in ("S02", "S13"):
            img = placeholder_label(img, sid)
        if args.untertitel:
            img = draw_sub(img, t)
        enc.stdin.write(np.asarray(img).tobytes())
        if i % 150 == 0:
            print(f"  {t:5.1f}s / {TOTAL}s  ({sid}, {kind})", flush=True)

    for r in readers.values():
        r.close()
    enc.stdin.close()
    enc.wait()
    print("OK:", out)


if __name__ == "__main__":
    main()
