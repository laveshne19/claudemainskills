# Original backing track, synthesized from scratch (no samples), so it is free to use.
# Usage: reel-music.py <seconds> <out.wav> [style]
# style is any integer; each one gives a different tempo, key, chords and groove,
# so two reels in a row never share the same tune.
import numpy as np, wave, sys
sr = 44100
dur = float(sys.argv[1])
style = int(sys.argv[3]) if len(sys.argv) > 3 else 0
STYLES = [
    # name, bpm, root shift, chord set, bass hits, arp order, kick beats, swing, pad level
    ("warm",    100,  0, [[57,60,64,67],[53,57,60,64],[48,52,55,59],[55,59,62,65]], [0,1.5,2.5,3], [0,2,1,3,2,3,1,2], [0,1,2,3], 0.0, 0.045),
    ("upbeat",  118,  2, [[48,52,55,59],[55,59,62,64],[57,60,64,67],[53,57,60,64]], [0,0.75,1.5,2.5,3.25], [0,1,2,3,2,1,2,3], [0,1,2,3], 0.0, 0.035),
    ("calm",     84, -3, [[53,57,60,64],[57,60,64,67],[50,53,57,60],[55,59,62,65]], [0,2.5], [0,2,3,2,1,2,3,1], [0,2], 0.0, 0.06),
    ("groove",  108,  5, [[45,48,52,55],[50,53,57,60],[43,47,50,53],[48,52,55,59]], [0,0.75,2,2.75,3.5], [3,1,2,0,3,2,1,2], [0,1.5,2,3.5], 0.08, 0.04),
    ("bright",  126, -1, [[48,52,55,60],[53,57,60,65],[45,48,52,57],[55,59,62,67]], [0,1,2,3], [0,3,2,3,1,3,2,3], [0,1,2,3], 0.0, 0.03),
    ("lofi",     90,  3, [[50,53,57,60],[55,58,62,65],[48,52,55,58],[53,57,60,64]], [0,1.5,3], [1,3,0,2,3,1,2,0], [0,2.5], 0.12, 0.055),
]
name, bpm, shift, chords, bass_hits, arp, kicks, swing, padlv = STYLES[style % len(STYLES)]
beat = 60 / bpm
n = int(sr * dur); t = np.arange(n) / sr
out = np.zeros(n)
rng = np.random.default_rng(style + 3)

def env(length, a=0.01, r=0.3):
    e = np.ones(length); ai = max(1, int(a * sr)); ri = max(1, min(int(r * sr), length - ai))
    e[:ai] = np.linspace(0, 1, ai); e[-ri:] = np.linspace(1, 0, ri) ** 2
    return e

def add(sig, start):
    i = int(start * sr)
    if i >= n or i < 0: return
    sig = sig[:n - i]; out[i:i + len(sig)] += sig

note = lambda m: 440 * 2 ** ((m + shift - 69) / 12)
bar = beat * 4
for b in range(int(dur / bar) + 1):
    ch = chords[b % 4]; L = int(bar * sr); tt = np.arange(L) / sr
    pad = sum(np.sin(2*np.pi*note(m)*tt) + 0.35*np.sin(2*np.pi*note(m)*2*tt + 0.4) + 0.5*np.sin(2*np.pi*note(m)*1.004*tt) for m in ch)
    add(pad * env(L, 0.25, 0.6) * padlv, b * bar)
    bf = note(ch[0] - 24)
    for off in bass_hits:
        Lb = int(beat * 0.9 * sr); tb = np.arange(Lb) / sr
        add((np.sin(2*np.pi*bf*tb) + 0.3*np.sin(2*np.pi*bf*2*tb)) * env(Lb, 0.005, 0.25) * 0.22, b*bar + off*beat)
    for k in range(8):   # plucked arpeggio; odd styles use a softer, bell-like pluck
        m = ch[arp[k]] + 12; Lp = int(beat * 0.5 * sr); tp = np.arange(Lp) / sr
        tone = np.sin(2*np.pi*note(m)*tp) + (0.4*np.sin(2*np.pi*note(m)*3*tp) if style % 2 else 0)
        add(tone * np.exp(-tp * (6 if style % 2 else 9)) * 0.10, b*bar + (k + (swing if k % 2 else 0)) * beat/2)
    if b >= 1:           # drums come in after the first bar
        for k in kicks:
            Lk = int(0.28 * sr); tk = np.arange(Lk) / sr
            add(np.sin(2*np.pi*(48 + 90*np.exp(-tk*28))*tk) * np.exp(-tk*11) * 0.55, b*bar + k*beat)
        for k in (1, 3):
            Ls = int(0.16 * sr); ts = np.arange(Ls) / sr
            add(rng.standard_normal(Ls)*np.exp(-ts*32)*0.13 + np.sin(2*np.pi*190*ts)*np.exp(-ts*30)*0.1, b*bar + k*beat)
        for k in range(8):
            Lh = int(0.05 * sr); th = np.arange(Lh) / sr; h = np.diff(rng.standard_normal(Lh), prepend=0)
            add(h * np.exp(-th*90) * (0.05 if k % 2 else 0.03), b*bar + (k + (swing if k % 2 else 0)) * beat/2)
out *= np.clip(t / 0.4, 0, 1) * np.clip((dur - t) / 1.5, 0, 1)
out = np.tanh(out * 1.6); out /= np.abs(out).max() / 0.85
st = np.stack([out, np.roll(out, int(0.012 * sr)) * 0.96], 1)
w = wave.open(sys.argv[2], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((st * 32767).astype('<i2').tobytes()); w.close()
print(name, bpm)
