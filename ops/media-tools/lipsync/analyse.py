"""Plot mouth opening against the voice: python3 analyse.py out.png label1=video1 label2=video2 ... voice.wav
Mouth opening = height of the dark/teeth gap between the lips, from the face detector's mouth corners."""
import sys, os, subprocess, numpy as np, cv2
from scipy.io import wavfile
D = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]; wav = sys.argv[-1]; vids = [a.split("=", 1) for a in sys.argv[2:-1]]
subprocess.run(["ffmpeg","-v","error","-y","-i",wav,"-ar","16000","-ac","1","/tmp/_a.wav"],check=True); sr, a = wavfile.read("/tmp/_a.wav"); a = a.astype(np.float32) / 32768
def mouth(v):
    cap = cv2.VideoCapture(v); fps = cap.get(5); w, h = int(cap.get(3)), int(cap.get(4)); det = cv2.FaceDetectorYN.create(os.path.join(D, "yunet.onnx"), "", (w, h), 0.6, 0.3, 50); o = []
    while True:
        ok, f = cap.read()
        if not ok: break
        _, r = det.detect(f)
        if r is None: o.append(np.nan); continue
        r = max(r, key=lambda z: z[2] * z[3]); bw, bh = r[2], r[3]; mx, my = (r[10] + r[12]) / 2, (r[11] + r[13]) / 2
        x1, x2 = int(mx - 0.10 * bw), int(mx + 0.10 * bw); y1, y2 = int(my - 0.16 * bh), int(my + 0.22 * bh)
        roi = f[y1:y2, x1:x2].astype(np.float32); b, g, rr = roi[..., 0], roi[..., 1], roi[..., 2]; lum = (b + g + rr) / 3
        skin = np.median(f[int(r[1] + 0.5 * bh):int(r[1] + 0.62 * bh), int(r[0] + 0.12 * bw):int(r[0] + 0.28 * bw)].mean(2))
        gap = (lum < 0.42 * skin) | ((lum > 0.95 * skin) & (rr - b < 28))          # dark cavity or teeth
        o.append(gap.any(1).sum() / bh)                                           # gap height as share of face height
    o = np.array(o); return np.where(np.isnan(o), np.nanmedian(o), o), fps
z = lambda v: (v - v.mean()) / (v.std() + 1e-9); W, H = 1800, 260 * (len(vids) + 1); img = np.full((H, W, 3), 255, np.uint8)
T = len(a) / sr; X = lambda t: int(20 + t / T * (W - 40))
env = np.array([np.sqrt((a[i:i + 320] ** 2).mean()) for i in range(0, len(a) - 320, 320)]); env = env / env.max()
for i, e in enumerate(env): cv2.line(img, (X(i * 0.02), 240), (X(i * 0.02), int(240 - e * 200)), (120, 120, 120), 1)
cv2.putText(img, "voice loudness", (24, 30), 0, 0.7, (0, 0, 0), 2)
for k, (lab, v) in enumerate(vids):
    m, fps = mouth(v); n = min(len(m), int(T * fps)); m = m[:n]; y0 = 260 * (k + 2) - 20; mm = m / (m.max() + 1e-9)
    pts = np.array([[X(i / fps), int(y0 - mm[i] * 200)] for i in range(n)]); cv2.polylines(img, [pts], False, (200, 60, 20), 2)
    ev = np.interp(np.arange(n) / fps, np.arange(len(env)) * 0.02, env); lags = {}
    for L in range(-6, 7): lags[L] = float(np.mean(z(m)[max(0, L):n + min(0, L)] * z(ev)[max(0, -L):n + min(0, -L)]))
    best = max(lags, key=lags.get); sil = ev < 0.06; loud = ev > 0.35
    txt = f"{lab}: corr@0 {lags[0]:.2f}, best lag {best*1000/fps:+.0f} ms ({lags[best]:.2f}); open in silence {m[sil].mean()*100:.1f}, open when loud {m[loud].mean()*100:.1f}"
    cv2.putText(img, txt, (24, y0 - 215), 0, 0.62, (0, 0, 0), 2); print(txt)
cv2.imwrite(out, img)
