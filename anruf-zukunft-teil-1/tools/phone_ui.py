"""Handy-Display-Grafiken (S02 eingehender Anruf, S13 Anruf verpasst).

Die Texte werden hier exakt gesetzt, statt sie von einem Bildmodell
"malen" zu lassen – so stimmt jede Ziffer.
"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

FONT_DIR = "/usr/share/fonts/opentype/inter"
NUMMER = "+49 151 0213 2036"         # fiktive eigene Nummer – hier zentral änderbar
VERPASST = "ANRUF VERPASST – 03.12.2036"


def font(weight, size):
    name = {"thin": "Inter-Thin", "light": "Inter-Light", "reg": "Inter-Regular", "med": "Inter-Medium", "semi": "Inter-SemiBold", "bold": "Inter-Bold"}[weight]
    return ImageFont.truetype(os.path.join(FONT_DIR, name + ".otf"), size)


def _center(d, y, text, f, fill, W):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)


def _phone_icon(d, cx, cy, r, color, down=False):
    """Einfaches Telefonhörer-Symbol."""
    ang = 135 if down else -45
    w = r * 1.1
    pts = []
    for a in range(0, 181, 15):
        rad = math.radians(a + ang)
        pts.append((cx + math.cos(rad) * w * 0.55, cy + math.sin(rad) * w * 0.55))
    d.line(pts, fill=color, width=int(r * 0.28), joint="curve")
    for a in (ang, ang + 180):
        rad = math.radians(a)
        x, y = cx + math.cos(rad) * w * 0.55, cy + math.sin(rad) * w * 0.55
        d.ellipse([x - r * 0.2, y - r * 0.2, x + r * 0.2, y + r * 0.2], fill=color)


def incoming_screen(W, H, pulse=0.0):
    img = Image.new("RGB", (W, H), (8, 10, 14))
    # sehr dunkler, leicht blauer Verlauf
    grad = Image.linear_gradient("L").resize((W, H)).point(lambda v: int(v * 0.25))
    img = Image.composite(Image.new("RGB", (W, H), (14, 22, 34)), img, grad)
    d = ImageDraw.Draw(img)
    _center(d, H * 0.13, "Eingehender Anruf", font("reg", int(W * 0.052)), (150, 158, 170), W)
    _center(d, H * 0.20, NUMMER, font("semi", int(W * 0.085)), (245, 247, 250), W)
    _center(d, H * 0.27, "Mobil", font("reg", int(W * 0.045)), (130, 138, 150), W)
    r = W * 0.105
    cy = H * 0.82
    for cx, col, down in ((W * 0.27, (235, 64, 52), True), (W * 0.73, (48, 199, 89), False)):
        if not down and pulse > 0:
            pr = r * (1 + 0.6 * pulse)
            a = int(110 * (1 - pulse))
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(ov).ellipse([cx - pr, cy - pr, cx + pr, cy + pr], outline=(48, 199, 89, a), width=int(W * 0.008))
            img.paste(ov, (0, 0), ov)
            d = ImageDraw.Draw(img)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
        _phone_icon(d, cx, cy, r * 0.6, (255, 255, 255), down)
    _center(d, cy + r * 1.25, "Ablehnen", font("reg", int(W * 0.04)), (170, 175, 185), W * 0.54)
    d.text((W * 0.73 - d.textlength("Annehmen", font=font("reg", int(W * 0.04))) / 2, cy + r * 1.25), "Annehmen", font=font("reg", int(W * 0.04)), fill=(170, 175, 185))
    return img


def lock_screen(W, H, card=1.0, glitch=0.0):
    """card: 0…1 Einblendung der Benachrichtigung (von oben)."""
    img = Image.new("RGB", (W, H), (6, 8, 12))
    grad = Image.linear_gradient("L").resize((W, H)).point(lambda v: int(255 - v * 0.8))
    img = Image.composite(Image.new("RGB", (W, H), (16, 24, 40)), img, grad)
    d = ImageDraw.Draw(img)
    _center(d, H * 0.085, "Donnerstag, 3. Dezember", font("med", int(W * 0.045)), (200, 205, 215), W)
    _center(d, H * 0.11, "02:14", font("light", int(W * 0.24)), (235, 238, 245), W)
    if card > 0:
        e = 1 - (1 - min(card, 1)) ** 3
        cw, ch = W * 0.9, H * 0.12
        x0 = (W - cw) / 2
        y0 = H * 0.36 - (1 - e) * H * 0.08
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        a = int(235 * e)
        od.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=W * 0.05, fill=(38, 42, 52, a))
        ir = ch * 0.24
        icx, icy = x0 + ch * 0.42, y0 + ch * 0.5
        od.rounded_rectangle([icx - ir, icy - ir, icx + ir, icy + ir], radius=ir * 0.45, fill=(235, 64, 52, a))
        _phone_icon(od, icx, icy, ir * 0.75, (255, 255, 255, a), True)
        tx = x0 + ch * 0.82
        tf = font("bold", int(W * 0.047))
        size = int(W * 0.047)
        while od.textlength(VERPASST, font=tf) > (x0 + cw - tx - W * 0.03) and size > 10:
            size -= 1
            tf = font("bold", size)
        od.text((tx, y0 + ch * 0.22), VERPASST, font=tf, fill=(255, 255, 255, a))
        sub = font("reg", int(W * 0.040))
        od.text((tx, y0 + ch * 0.57), NUMMER, font=sub, fill=(170, 176, 188, a))
        jw = od.textlength("jetzt", font=sub)
        od.text((x0 + cw - W * 0.035 - jw, y0 + ch * 0.57), "jetzt", font=sub, fill=(140, 146, 158, a))
        img.paste(ov, (0, 0), ov)
    if glitch > 0:
        img = _glitch(img, glitch)
    return img


def call_ended_screen(W, H):
    img = Image.new("RGB", (W, H), (10, 10, 12))
    d = ImageDraw.Draw(img)
    _center(d, H * 0.2, NUMMER, font("semi", int(W * 0.085)), (220, 222, 228), W)
    _center(d, H * 0.27, "Verbindung getrennt", font("reg", int(W * 0.05)), (235, 64, 52), W)
    return img


def _glitch(img, amount):
    import random

    random.seed(int(amount * 1000))
    W, H = img.size
    out = img.copy()
    for _ in range(int(6 + 20 * amount)):
        y = random.randint(0, H - 20)
        h = random.randint(4, int(10 + 60 * amount))
        dx = random.randint(-int(80 * amount) - 1, int(80 * amount) + 1)
        band = img.crop((0, y, W, min(H, y + h)))
        out.paste(band, (dx, y))
    r, g, b = out.split()
    r = r.transform(out.size, Image.AFFINE, (1, 0, -int(12 * amount), 0, 1, 0))
    return Image.merge("RGB", (r, g, b))


def phone_on_background(bg, screen, scale=1.0, angle=-7.0, offset=(0, 0), glow=1.0):
    """Rendert ein Smartphone (schwarzes, mattes Case) mit Display auf ein Hintergrundbild."""
    W, H = bg.size
    pw, ph = int(W * 0.66 * scale), int(W * 0.66 * scale * 2.12)
    sw_, sh_ = int(pw * 0.93), int(ph * 0.955)
    phone = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    pd = ImageDraw.Draw(phone)
    pd.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=int(pw * 0.15), fill=(14, 14, 16, 255), outline=(52, 56, 64, 255), width=max(2, pw // 200))
    scr = screen.resize((sw_, sh_), Image.LANCZOS)
    mask = Image.new("L", (sw_, sh_), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw_ - 1, sh_ - 1], radius=int(pw * 0.12), fill=255)
    sx, sy = (pw - sw_) // 2, (ph - sh_) // 2
    phone.paste(scr, (sx, sy), mask)
    isl_w, isl_h = int(pw * 0.28), int(pw * 0.075)
    pd.rounded_rectangle([(pw - isl_w) / 2, sy + pw * 0.035, (pw + isl_w) / 2, sy + pw * 0.035 + isl_h], radius=isl_h // 2, fill=(0, 0, 0, 255))
    # Glanz
    sheen = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(sheen).polygon([(0, 0), (pw * 0.55, 0), (0, ph * 0.45)], fill=18)
    phone = Image.composite(Image.new("RGBA", (pw, ph), (255, 255, 255, 255)), phone, sheen.filter(ImageFilter.GaussianBlur(pw * 0.05)))
    phone.putalpha(Image.composite(phone.getchannel("A"), Image.new("L", (pw, ph), 0), phone.getchannel("A")))
    rot = phone.rotate(angle, resample=Image.BICUBIC, expand=True)
    out = bg.convert("RGB").copy()
    cx, cy = W // 2 + offset[0], int(H * 0.5) + offset[1]
    pos = (cx - rot.width // 2, cy - rot.height // 2)
    # Lichtschein des Displays auf der Umgebung
    if glow > 0:
        gl = Image.new("RGB", (W, H), (0, 0, 0))
        gs = scr.resize((int(sw_ * 1.05), int(sh_ * 1.05))).rotate(angle, expand=True)
        gl.paste(gs, (cx - gs.width // 2, cy - gs.height // 2))
        gl = gl.filter(ImageFilter.GaussianBlur(W * 0.09))
        out = ImageChops.add(out, gl.point(lambda v: int(v * 0.9 * glow)))
    shadow = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    shadow.putalpha(rot.getchannel("A").point(lambda v: int(v * 0.7)))
    out.paste(shadow, (pos[0] + int(W * 0.02), pos[1] + int(W * 0.03)), shadow.filter(ImageFilter.GaussianBlur(W * 0.02)))
    out.paste(rot, pos, rot)
    return out
