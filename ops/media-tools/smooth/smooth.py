"""Smooth frame-rate conversion with RIFE (free, CPU): python3 smooth.py in.mp4 out.mp4 [fps=25]
Wan clips are 16 fps. ffmpeg's converter makes every third frame jump; this builds each new frame at its exact time."""
import sys, os, subprocess, numpy as np, cv2, onnxruntime as ort
src, dst = sys.argv[1:3]; fps = float(sys.argv[3]) if len(sys.argv) > 3 else 25.0; F0 = float(sys.argv[4]) if len(sys.argv) > 4 else 0   # F0: treat the source as this frame rate (12.5 = slow to exactly half speed steps)
c = cv2.VideoCapture(src); f0 = F0 or c.get(cv2.CAP_PROP_FPS) or 16.0; fr = []
while True:
    ok, f = c.read()
    if not ok: break
    fr.append(f)
h, w = fr[0].shape[:2]; ph, pw = (32 - h % 32) % 32, (32 - w % 32) % 32
so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count(); s = ort.InferenceSession(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rife49.onnx"), so, providers=["CPUExecutionProvider"])
T = lambda f: np.pad(f[..., ::-1].astype(np.float32) / 255, ((0, ph), (0, pw), (0, 0)), mode="edge").transpose(2, 0, 1)[None]
t = [T(f) for f in fr]; n = int((len(fr) - 1) / f0 * fps) + 1
p = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{w}x{h}","-r",str(fps),"-i","-","-c:v","libx264","-crf","10","-pix_fmt","yuv420p",dst], stdin=subprocess.PIPE)
for k in range(n):
    x = k / fps * f0; i = min(int(x), len(fr) - 2); a = x - i
    if a < 0.02: o = fr[i]
    elif a > 0.98: o = fr[i + 1]
    else:
        y = s.run(None, {"img0": t[i], "img1": t[i + 1], "timestep": np.array([a], np.float32)})[0][0]
        o = (np.clip(y.transpose(1, 2, 0)[:h, :w, ::-1], 0, 1) * 255).round().astype(np.uint8)
    p.stdin.write(np.ascontiguousarray(o).tobytes())
p.stdin.close(); p.wait(); print("saved", dst, n, "frames at", fps)
