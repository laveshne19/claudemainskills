"""Original news bed: python3 bed.py <seconds> <cut times, comma separated> <out.wav>"""
import sys, numpy as np
from scipy.io import wavfile
T = float(sys.argv[1]); cuts = [float(x) for x in sys.argv[2].split(",") if x]; out = sys.argv[3]
sr = 48000; t = np.arange(int(sr * T)) / sr; rng = np.random.default_rng(7)
def hit(at, f=55, d=1.4, g=1.0):
    x = np.zeros_like(t); m = t >= at; tt = t[m] - at
    x[m] = g * (np.sin(2 * np.pi * (f * tt + 18 * (1 - np.exp(-tt * 18)) / 18)) * np.exp(-tt / d * 4) + 0.5 * rng.standard_normal(m.sum()) * np.exp(-tt * 38)); return x
drone = 0.15 * (np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 82.4 * t) + 0.4 * np.sin(2 * np.pi * 110 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * t))
pad = sum(0.045 * np.sin(2 * np.pi * f * t + np.sin(2 * np.pi * 5 * t) * 0.3) for f in [220, 261.6, 329.6]) * np.clip(t / 2.0, 0, 1)
pulse = 0.10 * np.sin(2 * np.pi * 110 * t) * (np.mod(t, 0.5) < 0.06)
x = drone + pad + pulse + hit(0.05) + sum(hit(c, f=48, g=1.1) for c in cuts)
x *= np.minimum(1, np.minimum(t / 0.05, (T - t) / 0.9)); x = np.tanh(x * 1.4) / 1.2
wavfile.write(out, sr, (np.stack([x, x], 1) * 32000).astype(np.int16))
