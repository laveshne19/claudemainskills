"""Lip sync a video to a voice track on CPU with Wav2Lip (ONNX).
Usage: python3 lipsync.py <video.mp4> <voice.wav> <out.mp4> [--loop]
The video is looped back and forth to cover the voice length. Output has no audio.
"""
import sys, os, subprocess, numpy as np, cv2, onnxruntime as ort
from scipy import signal
from scipy.io import wavfile
D = os.path.dirname(os.path.abspath(__file__))
SR, NFFT, HOP, NMEL = 16000, 800, 200, 80

def mel_basis():
    def hz2mel(f): return 2595 * np.log10(1 + f / 700.0)
    def mel2hz(m): return 700 * (10 ** (m / 2595.0) - 1)
    # librosa (slaney) filterbank, as used by Wav2Lip
    f_sp = 200.0 / 3; min_log_hz = 1000.0; min_log_mel = min_log_hz / f_sp; logstep = np.log(6.4) / 27.0
    def h2m(f):
        f = np.asarray(f, float); m = f / f_sp
        return np.where(f >= min_log_hz, min_log_mel + np.log(np.maximum(f, 1e-9) / min_log_hz) / logstep, m)
    def m2h(m):
        m = np.asarray(m, float); f = f_sp * m
        return np.where(m >= min_log_mel, min_log_hz * np.exp(logstep * (m - min_log_mel)), f)
    fft = np.linspace(0, SR / 2, NFFT // 2 + 1)
    pts = m2h(np.linspace(h2m(55), h2m(7600), NMEL + 2))
    w = np.zeros((NMEL, len(fft)))
    for i in range(NMEL):
        lo = (fft - pts[i]) / (pts[i + 1] - pts[i]); hi = (pts[i + 2] - fft) / (pts[i + 2] - pts[i + 1])
        w[i] = np.maximum(0, np.minimum(lo, hi))
    return w * (2.0 / (pts[2:] - pts[:-2]))[:, None]

def melspec(wav):
    wav = signal.lfilter([1, -0.97], [1], wav)
    pad = NFFT // 2
    y = np.pad(wav, pad, mode="reflect")
    win = signal.get_window("hann", NFFT, fftbins=True)
    n = 1 + (len(y) - NFFT) // HOP
    fr = np.lib.stride_tricks.as_strided(y, (n, NFFT), (y.strides[0] * HOP, y.strides[0]))
    S = np.abs(np.fft.rfft(fr * win, axis=1)).T
    m = 20 * np.log10(np.maximum(1e-5, mel_basis() @ S)) - 20
    return np.clip(8 * ((m + 100) / 100) - 4, -4, 4).astype(np.float32)

def main():
    vid, wav, out = sys.argv[1:4]
    tmp = out + ".16k.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-ar", str(SR), "-ac", "1", tmp], check=True)
    sr, a = wavfile.read(tmp); os.remove(tmp)
    a = a.astype(np.float32) / 32768.0
    mel = melspec(a)
    cap = cv2.VideoCapture(vid); fps = cap.get(cv2.CAP_PROP_FPS); frames = []
    while True:
        ok, f = cap.read()
        if not ok: break
        frames.append(f)
    h, w = frames[0].shape[:2]
    n = int(np.ceil(len(a) / SR * fps)) + int(fps * 0.5)
    seq = frames + frames[-2:0:-1]                      # ping-pong
    det = cv2.FaceDetectorYN.create(os.path.join(D, "yunet.onnx"), "", (w, h), 0.6, 0.3, 50)
    boxes = []
    for f in seq:
        _, r = det.detect(f)
        if r is None or len(r) == 0: boxes.append(boxes[-1] if boxes else None); continue
        x, y, bw, bh = max(r, key=lambda z: z[2] * z[3])[:4]
        boxes.append([x - 0.02 * bw, y + 0.0 * bh, x + 1.02 * bw, y + 1.07 * bh])
    first = next(b for b in boxes if b is not None)
    boxes = np.array([b if b is not None else first for b in boxes], float)
    k = 5; padb = np.pad(boxes, ((k // 2, k // 2), (0, 0)), mode="edge")
    boxes = np.stack([padb[i:i + k].mean(0) for i in range(len(boxes))])
    sess = ort.InferenceSession(os.path.join(D, "wav2lip_gan.onnx"), providers=["CPUExecutionProvider"])
    tmpv = out + ".raw.mp4"
    vw = cv2.VideoWriter(tmpv, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    mask = np.zeros((96, 96), np.float32); mask[50:, 5:91] = 1; mask = cv2.GaussianBlur(mask, (0, 0), 3); mask[60:90, 12:84] = 1; mask = mask[..., None]
    step = 80.0 / fps; B = 32
    for s in range(0, n, B):
        idx = list(range(s, min(n, s + B))); crops, mels, meta = [], [], []
        for i in idx:
            f = seq[i % len(seq)].copy(); x1, y1, x2, y2 = [int(round(v)) for v in boxes[i % len(seq)]]
            x1, y1, x2, y2 = max(0, x1), max(0, y1), min(w, x2), min(h, y2)
            c = cv2.resize(f[y1:y2, x1:x2], (96, 96), interpolation=cv2.INTER_CUBIC)
            m0 = int(i * step); m = mel[:, m0:m0 + 16]
            if m.shape[1] < 16: m = np.pad(m, ((0, 0), (0, 16 - m.shape[1])), constant_values=-4)
            crops.append(c); mels.append(m); meta.append((f, x1, y1, x2, y2))
        c = np.array(crops, np.float32) / 255.0; mk = c.copy(); mk[:, 48:] = 0
        vin = np.concatenate([mk, c], 3).transpose(0, 3, 1, 2)
        g = sess.run(None, {"mel": np.array(mels)[:, None], "vid": vin})[0].transpose(0, 2, 3, 1)
        for (f, x1, y1, x2, y2), gi, ci in zip(meta, g, c):
            bl = gi * mask + ci * (1 - mask)
            p = cv2.resize((np.clip(bl, 0, 1) * 255).astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_LANCZOS4)
            f[y1:y2, x1:x2] = p; vw.write(f)
    vw.release()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmpv, "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", "-an", out], check=True)
    os.remove(tmpv); print("saved", out, "frames", n, "fps", fps, "box", boxes[0].round().tolist())

main()
