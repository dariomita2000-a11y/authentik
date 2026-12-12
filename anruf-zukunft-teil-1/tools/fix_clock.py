"""Korrigiert die Wecker-Anzeige in Clip S01.

Das Videomodell lässt die LED-Ziffern während der Kamerafahrt von 02:13 auf
02:15 "wandern". Dieses Skript verfolgt die rote Anzeige Bild für Bild und
setzt die korrekte Anzeige aus dem ersten Bild (02:13) passend skaliert ein.

    python3 tools/fix_clock.py   # clips/roh/V01.mp4 -> clips/S01.mp4
"""
import os
import subprocess

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "clips", "roh", "V01.mp4")
DST = os.path.join(ROOT, "clips", "S01.mp4")
W, H = 1080, 1920

# Ausschnitt des Displays im ersten Bild (Ziffern + etwas dunkler Rand)
SPRITE_BOX = (898, 1048, 1072, 1142)


def frames(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            return
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


def led_box(a):
    """Linke, obere, untere Kante der roten LED-Ziffern (robust)."""
    a = a.astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (r > 110) & (r > g * 1.7) & (r > b * 1.5)  # nur helle Ziffern, keine Spiegelung
    m[:900] = False
    m[1500:] = False
    m[:, :800] = False
    ys, xs = np.nonzero(m)
    if len(xs) < 100:
        return None
    return np.percentile(xs, 2), np.percentile(ys, 2), np.percentile(ys, 98)


def smooth(v, win=9):
    pad = win // 2
    vp = np.pad(np.asarray(v, float), pad, mode="edge")
    return np.convolve(vp, np.ones(win) / win, mode="valid")


def monotone(v):
    """Isotone Regression (Pool Adjacent Violators): bei einer Ranfahrt wächst die Anzeige nur."""
    blocks = [[x, 1] for x in v]
    i = 0
    while i < len(blocks) - 1:
        if blocks[i][0] > blocks[i + 1][0]:
            (a, na), (b, nb) = blocks[i], blocks[i + 1]
            blocks[i:i + 2] = [[(a * na + b * nb) / (na + nb), na + nb]]
            i = max(i - 1, 0)
        else:
            i += 1
    return np.concatenate([[x] * n for x, n in blocks])


def main():
    fps = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", SRC]).decode().strip()
    all_frames = list(frames(SRC))
    n = len(all_frames)

    # 1) Bewegung messen und glätten
    meas = [led_box(f) for f in all_frames]
    last = next(b for b in meas if b is not None)
    for i, b in enumerate(meas):  # Lücken mit dem letzten Messwert füllen
        meas[i] = last = b if b is not None else last
    x0 = smooth([b[0] for b in meas])
    y0 = smooth([b[1] for b in meas])
    hh = smooth(monotone([b[2] - b[1] for b in meas]), 15)

    # 2) korrektes Display aus Bild 0 ausschneiden
    sx0, sy0, sx1, sy1 = SPRITE_BOX
    sprite = Image.fromarray(all_frames[0]).crop(SPRITE_BOX)
    ref_x, ref_y, ref_h = x0[0], y0[0], hh[0]
    off_x, off_y = ref_x - sx0, ref_y - sy0

    out = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", fps, "-i", "-",
         "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-pix_fmt", "yuv420p", DST],
        stdin=subprocess.PIPE,
    )
    for i, f in enumerate(all_frames):
        s = hh[i] / ref_h
        sw, sh = int(round(sprite.width * s)), int(round(sprite.height * s))
        spr = sprite.resize((sw, sh), Image.LANCZOS)
        px, py = int(round(x0[i] - off_x * s)), int(round(y0[i] - off_y * s))
        feather = max(3, int(6 * s))
        mask = Image.new("L", (sw, sh), 0)
        mask.paste(255, (feather, feather, sw - feather, sh - feather))
        mask = mask.filter(ImageFilter.GaussianBlur(feather / 2))
        img = Image.fromarray(f)
        img.paste(spr, (px, py), mask)  # PIL schneidet am Bildrand automatisch ab
        out.stdin.write(img.tobytes())
    out.stdin.close()
    out.wait()
    print("OK:", DST, n, "Bilder")


if __name__ == "__main__":
    main()
