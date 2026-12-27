"""Measure lip sync offset: python3 measure.py <video> <voice.wav> [start_seconds_of_voice_in_video]
Prints the lag (video mouth vs voice loudness) with the best match, in milliseconds. 0 is perfect."""
import sys, os, subprocess, numpy as np, cv2
from scipy.io import wavfile
D = os.path.dirname(os.path.abspath(__file__))
M = os.environ.get("LIPSYNC_MODELS", os.path.expanduser("~/.cache/wan-video/lipsync"))
vid, wav = sys.argv[1:3]; off = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
tmp = "/tmp/_m.wav"; subprocess.run(["ffmpeg","-v","error","-y","-i",wav,"-ar","16000","-ac","1",tmp],check=True)
sr, a = wavfile.read(tmp); a = a.astype(np.float32) / 32768
cap = cv2.VideoCapture(vid); fps = cap.get(cv2.CAP_PROP_FPS); cap.set(cv2.CAP_PROP_POS_MSEC, off * 1000)
w, h = int(cap.get(3)), int(cap.get(4)); det = cv2.FaceDetectorYN.create(os.path.join(M, "yunet.onnx"), "", (w, h), 0.6, 0.3, 50)
n = int(len(a) / sr * fps); op = []
for i in range(n):
    ok, f = cap.read()
    if not ok: break
    _, r = det.detect(f)
    if r is None or len(r) == 0: op.append(np.nan); continue
    r = max(r, key=lambda z: z[2] * z[3]); x, y, bw, bh = r[:4]
    mx = (r[10] + r[12]) / 2; my = (r[11] + r[13]) / 2            # mouth corners
    x1, x2 = int(mx - 0.16 * bw), int(mx + 0.16 * bw); y1, y2 = int(my - 0.10 * bh), int(my + 0.16 * bh)
    g = cv2.cvtColor(f[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY).astype(float)
    skin = np.percentile(cv2.cvtColor(f[int(y + 0.45 * bh):int(y + 0.6 * bh), int(x + 0.15 * bw):int(x + 0.3 * bw)], cv2.COLOR_BGR2GRAY), 50)
    op.append((g < 0.45 * skin).mean())                              # share of dark (open mouth) pixels
op = np.array(op); op = np.where(np.isnan(op), np.nanmean(op), op)
hop = int(sr / fps); env = np.array([np.sqrt((a[i * hop:(i + 1) * hop] ** 2).mean() + 1e-9) for i in range(len(op))])
z = lambda v: (v - v.mean()) / (v.std() + 1e-9); o, e = z(op), z(env); best = []
for lag in range(-8, 9):
    c = np.mean(o[max(0, lag):len(o) + min(0, lag)] * e[max(0, -lag):len(e) + min(0, -lag)]); best.append((c, lag))
c, lag = max(best); print(f"fps {fps:.0f}  best lag {lag*1000/fps:+.0f} ms (corr {c:.2f});  corr at 0: {dict((l,c) for c,l in best)[0]:.2f}")
