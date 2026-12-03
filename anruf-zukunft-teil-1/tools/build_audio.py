#!/usr/bin/env python3
"""Baut den kompletten Ton für Teil 1.

- Stimmen: ausschließlich die ElevenLabs-Takes aus audio/voices/
- Soundeffekte: hier prozedural erzeugt (Regen, Klingeln, Vibration,
  Rauschen, Krachen, Klopfen, Schritte, Herzschlag …) – KEINE Musik.

Ausgabe (audio/mix/):
  final_mix.wav          fertiger Mix, -14 LUFS (TikTok/Shorts), 48 kHz Stereo
  stem_stimmen.wav       nur Stimmen (bearbeitet)
  stem_sfx.wav           nur Soundeffekte
  sfx/*.wav              alle Einzeleffekte zum Nachbearbeiten

Aufruf:  python3 tools/build_audio.py
Benötigt: numpy, ffmpeg (mit rubberband-Filter)
"""
import json
import os
import subprocess
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from timeline import CUT_TO_BLACK, SFX, TOTAL, VOICES  # noqa: E402

SR = 48000
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
VOICE_DIR = os.path.join(ROOT, "audio", "voices")
OUT_DIR = os.path.join(ROOT, "audio", "mix")
SFX_DIR = os.path.join(OUT_DIR, "sfx")
rng = np.random.default_rng(213)  # 02:13


# --------------------------------------------------------------------------- utils
def t(n_sec):
    return int(round(n_sec * SR))


def db(x):
    return 10 ** (x / 20)


def spectral_filter(x, lo=None, hi=None, order=4, tilt=None):
    """Butterworth-Betragsgang im Frequenzbereich (zero-phase). x: (n,) oder (n,c)."""
    x = np.asarray(x, dtype=np.float64)
    n = x.shape[0]
    nfft = 1 << int(np.ceil(np.log2(n + 1)))
    f = np.fft.rfftfreq(nfft, 1 / SR)
    h = np.ones_like(f)
    if lo:
        with np.errstate(divide="ignore"):
            h *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-6)) ** (2 * order))
    if hi:
        h *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    if tilt is not None:  # z.B. -0.5 => rosa
        h *= np.maximum(f, 20) ** tilt
    X = np.fft.rfft(x, nfft, axis=0)
    if x.ndim == 2:
        h = h[:, None]
    y = np.fft.irfft(X * h, nfft, axis=0)[:n]
    return y


def fft_convolve(x, ir):
    n = x.shape[0] + ir.shape[0] - 1
    nfft = 1 << int(np.ceil(np.log2(n)))
    if x.ndim == 1 and ir.ndim == 2:
        x = np.stack([x, x], 1)
    X = np.fft.rfft(x, nfft, axis=0)
    H = np.fft.rfft(ir, nfft, axis=0)
    return np.fft.irfft(X * H, nfft, axis=0)[:n]


def make_ir(rt60, hi=6000, predelay=0.012, length=None):
    length = length or rt60 * 1.2
    n = t(length)
    tt = np.arange(n) / SR
    env = np.exp(-6.9 * tt / rt60)
    ir = rng.standard_normal((n, 2)) * env[:, None]
    ir = spectral_filter(ir, lo=120, hi=hi, order=2)
    ir = np.concatenate([np.zeros((t(predelay), 2)), ir])
    ir /= np.sqrt(np.sum(ir ** 2) / 2)
    return ir


def reverb(x, rt60=0.6, wet=0.2, hi=6000):
    ir = make_ir(rt60, hi=hi)
    dry = x if x.ndim == 2 else np.stack([x, x], 1)
    w = fft_convolve(x, ir)
    out = np.zeros_like(w)
    out[: dry.shape[0]] += dry * (1 - wet)
    out += w * wet
    return out


def to_stereo(x, pan=0.0):
    """pan -1 (links) … +1 (rechts), konstante Leistung."""
    if x.ndim == 2:
        return x
    a = (pan + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1) * np.sqrt(2)


def norm_peak(x, peak_db=-1.0):
    m = np.max(np.abs(x)) + 1e-12
    return x / m * db(peak_db)


def norm_rms(x, target_db=-20.0):
    act = x[np.abs(x) > 1e-3] if np.any(np.abs(x) > 1e-3) else x
    r = np.sqrt(np.mean(act ** 2)) + 1e-12
    return x / r * db(target_db)


def env_adsr(n, a=0.005, r=0.02):
    e = np.ones(n)
    na, nr = min(t(a), n), min(t(r), n)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def place(bus, sig, start, gain=1.0):
    s = t(start)
    if s >= bus.shape[0]:
        return
    sig = to_stereo(sig)
    e = min(bus.shape[0], s + sig.shape[0])
    bus[s:e] += sig[: e - s] * gain


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    x = to_stereo(x) if x.ndim == 1 else x
    pcm = (x * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def load_audio(path, af=None):
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if af:
        cmd += ["-af", af]
    cmd += ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype="<f4").astype(np.float64)


def noise(n, ch=1):
    return rng.standard_normal((n, ch) if ch > 1 else n)


def pink(n, ch=1):
    return spectral_filter(noise(n, ch), tilt=-0.5)


def brown(n, ch=1):
    return spectral_filter(noise(n, ch), lo=15, tilt=-1.0)


def phone_band(x, drive=2.2, lo=280, hi=3500):
    y = spectral_filter(x, lo=lo, hi=hi, order=4)
    y = norm_peak(y, -3)
    return np.tanh(y * drive) / np.tanh(drive)


# --------------------------------------------------------------------------- SFX
def sfx_rain(dur):
    n = t(dur)
    bed = pink(n, 2)
    bed[:, 1] = 0.6 * bed[:, 0] + 0.8 * bed[:, 1]
    bed = spectral_filter(bed, lo=250, hi=9000, order=2)
    bed = norm_rms(bed, -30)
    # Tropfen-Vorlagen
    templ = []
    for _ in range(24):
        ln = t(rng.uniform(0.004, 0.018))
        d = noise(ln) * np.exp(-np.linspace(0, 7, ln))
        c = rng.uniform(1800, 7500)
        d = spectral_filter(np.pad(d, (0, 256)), lo=c * 0.6, hi=c * 1.4, order=2)
        templ.append(norm_peak(d, 0))
    drops = np.zeros((n, 2))
    for _ in range(int(dur * 140)):
        d = templ[rng.integers(len(templ))] * db(rng.uniform(-38, -20))
        pos = rng.integers(0, n - len(d))
        pan = rng.uniform(-0.9, 0.9)
        drops[pos : pos + len(d)] += to_stereo(d, pan)
    # schwerere Treffer an der Scheibe
    hits = np.zeros((n, 2))
    for _ in range(int(dur * 14)):
        ln = t(rng.uniform(0.02, 0.05))
        d = noise(ln) * np.exp(-np.linspace(0, 6, ln))
        d = spectral_filter(np.pad(d, (0, 512)), lo=400, hi=1600, order=2)
        pos = rng.integers(0, n - len(d))
        hits[pos : pos + len(d)] += to_stereo(norm_peak(d) * db(rng.uniform(-40, -28)), rng.uniform(-0.5, 0.5))
    rumble = norm_rms(spectral_filter(brown(n, 2), lo=25, hi=140, order=3), -36)
    gust = 1 + 0.25 * np.sin(2 * np.pi * 0.07 * np.arange(n) / SR + 1.3)
    rain = (bed + drops + hits + rumble) * gust[:, None]
    return rain


def sfx_ring(dur):
    """Elektronischer Triller-Klingelton (1 s an / 0.6 s aus) – kein Musikstück."""
    n = t(dur)
    tt = np.arange(n) / SR
    sw = (np.sin(2 * np.pi * 16 * tt) > 0).astype(float)
    sw = spectral_filter(sw, hi=400, order=2)  # weiche Umschaltung
    f = 1150 + 260 * sw
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.35 * np.sin(3 * ph) + 0.15 * np.sin(5 * ph)
    gate = ((tt % 1.6) < 1.0).astype(float)
    gate = spectral_filter(gate, hi=60, order=2)
    y = tone * gate
    y = spectral_filter(y, lo=650, hi=6500, order=3)  # kleiner Lautsprecher
    y = np.tanh(norm_peak(y, 0) * 1.6)
    return y, gate


def sfx_vibrate(gate):
    n = len(gate)
    tt = np.arange(n) / SR
    f0 = 168 + 4 * np.sin(2 * np.pi * 3.1 * tt)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    buzz = sum(np.sin(k * ph) / k for k in range(1, 9))
    rattle = spectral_filter(noise(n), lo=180, hi=2200, order=2) * (0.5 + 0.5 * np.sin(ph)) ** 4
    y = (norm_peak(buzz) * 0.7 + norm_peak(rattle) * 0.5) * gate
    return spectral_filter(y, lo=60, hi=5000, order=2)


def sfx_rustle():
    n = t(1.1)
    e = np.zeros(n)
    for _ in range(9):
        c = rng.uniform(0, 0.9)
        w = rng.uniform(0.05, 0.2)
        e += np.exp(-0.5 * ((np.arange(n) / SR - c) / w) ** 2) * rng.uniform(0.4, 1)
    y = spectral_filter(noise(n), lo=700, hi=7000, order=2) * e
    return norm_peak(y, -1)


def sfx_pickup():
    n = t(0.25)
    y = np.zeros(n)
    k = noise(t(0.004)) * np.linspace(1, 0, t(0.004))
    y[: len(k)] += k
    th = np.sin(2 * np.pi * 90 * np.arange(t(0.08)) / SR) * np.exp(-np.linspace(0, 8, t(0.08)))
    y[t(0.01) : t(0.01) + len(th)] += th * 0.6
    return norm_peak(spectral_filter(y, lo=60, hi=8000), -1)


def sfx_line(dur):
    n = t(dur)
    y = spectral_filter(noise(n), lo=300, hi=3400, order=3) * 0.35
    y = norm_rms(y, -50)
    for _ in range(int(dur * 2.5)):  # Knacksen
        pos = rng.integers(0, n - 2000)
        ln = rng.integers(60, 600)
        y[pos : pos + ln] += noise(ln) * db(rng.uniform(-42, -30))
    return y


def sfx_static_burst():
    n = t(1.0)
    y = spectral_filter(noise(n), lo=350, hi=4200, order=2)
    gate = np.repeat(rng.uniform(0, 1, n // 480 + 1) > 0.35, 480)[:n].astype(float)
    gate = spectral_filter(gate, hi=300)
    tt = np.arange(n) / SR
    sweep = np.sin(2 * np.pi * np.cumsum(1800 - 1500 * tt) / SR) * 0.25
    y = (norm_peak(y) * gate + sweep) * np.exp(-1.2 * tt)
    return phone_band(y, drive=3)


def sfx_crash():
    n = t(1.6)
    tt = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-2 * tt) + 30) / SR) * np.exp(-4 * tt)
    burst = spectral_filter(noise(n), lo=200, hi=6000) * np.exp(-9 * tt)
    debris = np.zeros(n)
    for _ in range(40):
        c = rng.uniform(0.05, 1.0)
        ln = t(rng.uniform(0.03, 0.12))
        f = rng.uniform(2500, 7000)
        p = t(c)
        if p + ln < n:
            debris[p : p + ln] += np.sin(2 * np.pi * f * np.arange(ln) / SR) * np.exp(-np.linspace(0, 9, ln)) * rng.uniform(0.1, 0.4)
    wood = spectral_filter(noise(n), lo=300, hi=1800) * np.exp(-14 * np.maximum(tt - 0.02, 0)) * (tt > 0.02)
    y = norm_peak(boom) + 0.8 * norm_peak(burst) + 0.5 * norm_peak(debris) + 0.6 * norm_peak(wood)
    # über die Leitung gehört: verzerrt, bandbegrenzt, kurzer Aussetzer danach
    y = phone_band(y, drive=4.5, lo=220, hi=3800)
    y[t(0.55) : t(0.62)] *= 0.05
    return y


def sfx_knock():
    modes = [(92, 0.22), (178, 0.16), (262, 0.12), (405, 0.08), (690, 0.05)]
    one_n = t(0.45)
    tt = np.arange(one_n) / SR
    one = sum(np.sin(2 * np.pi * f * tt + rng.uniform(0, 6)) * np.exp(-tt / d) * rng.uniform(0.6, 1) for f, d in modes)
    tr = spectral_filter(noise(t(0.015)), lo=200, hi=2500) * np.linspace(1, 0, t(0.015))
    one[: len(tr)] += tr * 2
    one = norm_peak(one)
    seq = np.zeros(t(2.2))
    for i, (off, g) in enumerate([(0.0, 1.0), (0.37, 0.9), (0.74, 1.05)]):
        p = t(off)
        seq[p : p + one_n] += one * g
    seq = spectral_filter(seq, lo=60, hi=2400, order=2)  # Entfernung, durch den Flur
    return reverb(norm_peak(seq), rt60=0.9, wet=0.35, hi=3000)


def sfx_heartbeat(dur, bpm0=62, bpm1=118):
    n = t(dur)
    y = np.zeros(n)
    beat_n = t(0.18)
    bt = np.arange(beat_n) / SR

    def thump(f):
        return np.sin(2 * np.pi * f * bt) * np.exp(-bt / 0.045)

    pos = 0.0
    while pos < dur - 0.4:
        frac = pos / dur
        bpm = bpm0 + (bpm1 - bpm0) * frac ** 1.6
        for off, f, g in [(0.0, 52, 1.0), (0.24 * 60 / bpm * 1.1, 46, 0.7)]:
            p = t(pos + off)
            if p + beat_n < n:
                y[p : p + beat_n] += thump(f) * g * (0.35 + 0.65 * frac)
        pos += 60 / bpm
    return norm_peak(spectral_filter(y, lo=25, hi=160, order=2))


def sfx_step(creak=False):
    n = t(0.7)
    tt = np.arange(n) / SR
    y = np.sin(2 * np.pi * 68 * tt) * np.exp(-tt / 0.05)
    y += spectral_filter(noise(n), hi=350) * np.exp(-tt / 0.03) * 0.8
    if creak:
        cn = t(0.45)
        ct = np.arange(cn) / SR
        f = 300 - 60 * ct / 0.45 + 15 * rng.standard_normal(cn).cumsum() / np.sqrt(cn)
        saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
        grains = (rng.uniform(0, 1, cn // 240 + 1) > 0.3).repeat(240)[:cn]
        c = spectral_filter(saw * grains, lo=280, hi=2600) * np.sin(np.pi * ct / 0.45)
        y[t(0.05) : t(0.05) + cn] += norm_peak(c) * 0.35
    return reverb(norm_peak(y), rt60=0.7, wet=0.2)


def sfx_drop():
    y = np.zeros(t(1.0))
    g = noise(t(0.14))
    g = np.round(g * 3) / 3  # Bitcrush
    g *= np.repeat(rng.uniform(0, 1, len(g) // 300 + 1) > 0.4, 300)[: len(g)]
    y[: len(g)] += g
    bt = np.arange(t(0.12)) / SR
    beep = np.sin(2 * np.pi * 425 * bt) * env_adsr(len(bt), 0.004, 0.01)
    for k in range(3):
        p = t(0.36 + 0.2 * k)
        y[p : p + len(beep)] += beep * 0.5
    return phone_band(y, drive=1.5)


def sfx_notify():
    gate = np.zeros(t(0.7))
    gate[: t(0.18)] = 1
    gate[t(0.3) : t(0.48)] = 1
    gate = spectral_filter(gate, hi=80)
    return sfx_vibrate(gate) * 0.8


def sfx_roomtone(dur):
    return norm_rms(spectral_filter(brown(t(dur), 2), lo=30, hi=220, order=2), -52)


# --------------------------------------------------------------------------- Stimmen
def voice(fname, role):
    path = os.path.join(VOICE_DIR, fname)
    if role in ("zukunft", "zukunft_panik"):
        # etwas tiefer / älter, dann Telefonleitung + leichte Verzerrung
        x = load_audio(path, "rubberband=pitch=0.93:formant=preserved")
        x = norm_rms(x, -20)
        y = phone_band(x, drive=2.6 if role == "zukunft" else 3.2, lo=300, hi=3400)
        # gelegentliche digitale Aussetzer = "Verbindung aus der Zukunft"
        for _ in range(3 if role == "zukunft" else 5):
            p = rng.integers(t(0.3), max(t(0.31), len(y) - t(0.3)))
            ln = rng.integers(t(0.015), t(0.05))
            y[p : p + ln] *= rng.uniform(0.0, 0.3)
        y = norm_rms(y, -20)
        return to_stereo(y, 0.08)
    if role == "erzaehler":
        x = load_audio(path, "rubberband=pitch=0.96:formant=preserved")
        x = spectral_filter(norm_rms(x, -19), lo=70, hi=12000, order=2)
        return reverb(x, rt60=1.4, wet=0.12, hi=5000)
    if role == "jung":
        x = norm_rms(load_audio(path), -19)
        return reverb(spectral_filter(x, lo=90), rt60=0.5, wet=0.12, hi=7000)
    if role == "jung_ruf":
        x = norm_rms(load_audio(path), -18)
        return reverb(spectral_filter(x, lo=90), rt60=1.1, wet=0.28, hi=6000)
    if role == "fluestern":
        pitch = 0.95 if "tief" in fname else 1.0
        x = load_audio(path, f"rubberband=pitch={pitch}:formant=preserved")
        x = norm_rms(spectral_filter(x, lo=140, hi=11000), -21)
        pan = -0.35 if "tief" in fname else 0.35
        return to_stereo(x, pan)
    raise ValueError(role)


# --------------------------------------------------------------------------- Mix
def automation(points, n):
    """points: [(zeit, wert_dB), …] linear interpoliert -> lineare Verstärkung."""
    xs = np.array([p[0] for p in points]) * SR
    ys = np.array([p[1] for p in points])
    return db(np.interp(np.arange(n), xs, ys))


def main():
    os.makedirs(SFX_DIR, exist_ok=True)
    N = t(TOTAL)
    vbus = np.zeros((N, 2))
    sbus = np.zeros((N, 2))

    # --- Stimmen
    voice_env = np.zeros(N)
    for fname, start, role in VOICES:
        v = voice(fname, role)
        g = {"zukunft": 1.0, "zukunft_panik": 1.05, "erzaehler": 1.0, "jung": 0.95, "jung_ruf": 1.0, "fluestern": 1.25}[role]
        place(vbus, v, start, g)
        s = t(start)
        voice_env[s : s + len(v)] = 1
    voice_env = spectral_filter(voice_env, hi=3)  # weiches Ducking
    duck = 1 - 0.6 * np.clip(voice_env, 0, 1)

    # --- Regen (hell im Schlafzimmer, gedämpft im Flur)
    rain = sfx_rain(TOTAL)
    rain_muff = spectral_filter(rain, hi=1400, order=2) * 1.3
    write_wav(os.path.join(SFX_DIR, "regen_60s.wav"), norm_peak(rain, -3))
    bright = automation([(0, -60), (0.25, 0), (29.6, 0), (29.9, -60), (33.3, -60), (33.6, -2), (41.3, -2), (41.6, -60), (58.9, -60)], N)
    muff = automation([(0, -60), (29.6, -60), (29.9, -2), (33.3, -2), (33.6, -60), (41.3, -60), (41.6, -3), (51.8, -5), (54.3, -12), (57.1, -16), (58.9, -16)], N)
    sbus += (rain * bright[:, None] + rain_muff * muff[:, None]) * duck[:, None] * 0.9
    sbus += sfx_roomtone(TOTAL)

    # --- Klingeln + Vibration
    r0, r1 = SFX["ring"]
    ring, gate = sfx_ring(r1 - r0)
    vib = sfx_vibrate(gate)
    write_wav(os.path.join(SFX_DIR, "klingeln.wav"), norm_peak(ring, -3))
    write_wav(os.path.join(SFX_DIR, "vibration.wav"), norm_peak(vib, -3))
    ringlvl = automation([(0, -21), (4.9, -21), (5.6, -8), (6.0, -4), (8.3, -4), (8.6, -24), (12.3, -24), (12.4, -60)], len(ring))
    ring_room = reverb(ring * ringlvl, rt60=0.7, wet=0.3)
    place(sbus, ring_room, r0, db(-6))
    vlvl = automation([(0, -15), (4.9, -15), (5.6, -6), (6.0, -2), (8.3, -2), (8.6, -18), (12.4, -60)], len(vib))
    place(sbus, to_stereo(vib * vlvl, 0.3), r0, db(-6))

    place(sbus, to_stereo(sfx_rustle(), -0.2), SFX["rustle"], db(-16))
    place(sbus, to_stereo(sfx_pickup(), 0.1), SFX["pickup"], db(-12))

    # --- Telefonleitung
    l0, l1 = SFX["line"]
    line = sfx_line(l1 - l0)
    place(sbus, to_stereo(line, 0.08), l0, 1.0)
    sb = sfx_static_burst()
    write_wav(os.path.join(SFX_DIR, "stoergeraeusch.wav"), norm_peak(sb, -3))
    place(sbus, to_stereo(sb, 0.08), SFX["static_burst"], db(-14))

    cr = sfx_crash()
    write_wav(os.path.join(SFX_DIR, "krachen_telefon.wav"), norm_peak(cr, -3))
    place(sbus, to_stereo(cr, 0.08), SFX["crash"], db(-5))

    kn = sfx_knock()
    write_wav(os.path.join(SFX_DIR, "klopfen.wav"), norm_peak(kn, -3))
    place(sbus, kn, SFX["knock"], db(-9))

    h0, h1 = SFX["heartbeat"]
    hb = sfx_heartbeat(h1 - h0)
    write_wav(os.path.join(SFX_DIR, "herzschlag.wav"), norm_peak(hb, -3))
    place(sbus, hb, h0, db(-13))

    for i, st in enumerate(SFX["steps"]):
        place(sbus, sfx_step(creak=(i == 1)), st, db(-15))
    write_wav(os.path.join(SFX_DIR, "schritt_knarren.wav"), norm_peak(sfx_step(True), -3))

    dr = sfx_drop()
    write_wav(os.path.join(SFX_DIR, "verbindung_abbruch.wav"), norm_peak(dr, -3))
    place(sbus, to_stereo(dr, 0.08), SFX["drop"], db(-12))
    place(sbus, to_stereo(sfx_notify(), 0.1), SFX["notify"], db(-16))

    # leises, tiefes Rauschen, das bis zum Schnitt anschwillt (Sounddesign, keine Musik)
    swell = spectral_filter(brown(N, 2), lo=20, hi=90, order=3)
    swell = norm_rms(swell, -34) * automation([(0, -60), (44.0, -60), (50.0, -14), (54.3, -8), (57.0, -2), (57.1, -80)], N)[:, None]
    sbus += swell

    # --- harter Schnitt auf Schwarz: völlige Stille
    cut = t(CUT_TO_BLACK)
    vbus[cut:] = 0
    sbus[cut:] = 0
    fade = t(0.004)
    vbus[cut - fade : cut] *= np.linspace(1, 0, fade)[:, None]
    sbus[cut - fade : cut] *= np.linspace(1, 0, fade)[:, None]

    mix = vbus + sbus
    peak = np.max(np.abs(mix))
    pre = os.path.join(OUT_DIR, "_premix.wav")
    write_wav(pre, mix / peak * db(-3))
    write_wav(os.path.join(OUT_DIR, "stem_stimmen.wav"), vbus / peak * db(-3))
    write_wav(os.path.join(OUT_DIR, "stem_sfx.wav"), sbus / peak * db(-3))

    # --- Lautheit: -14 LUFS, True Peak -1 dB (2 Durchgänge)
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", pre, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    js = json.loads(m[m.rindex("{") : m.rindex("}") + 1])
    af = (
        "loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:"
        f"measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
        f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}"
    )
    out = os.path.join(OUT_DIR, "final_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", pre, "-af", af, "-ar", str(SR), "-c:a", "pcm_s16le", out], check=True)
    os.remove(pre)
    print("OK:", out)


if __name__ == "__main__":
    main()
