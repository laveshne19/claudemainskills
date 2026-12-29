"""Lip sync a video to a voice track on CPU with Wav2Lip (ONNX).
Usage: python3 lipsync.py <video.mp4> <voice.wav> <out.mp4> [--hd]
The video is smoothed to 25 fps and looped back and forth to cover the voice length.
--hd also enlarges to 1080x1920 and sharpens the face (GFPGAN). Output has no audio.
Each frame hears the voice from 80 ms before it to 120 ms after it, as the model was trained.
"""
import sys, os, subprocess, numpy as np, cv2, onnxruntime as ort
from scipy import signal
from scipy.io import wavfile
D = os.path.dirname(os.path.abspath(__file__))
SR, NFFT, HOP, NMEL = 16000, 800, 200, 80
W_STD = float(os.environ.get("W_STD", 0.6)); GF_W = float(os.environ.get("GF_W", 0.9))
EYE_LO, EYE_HI = float(os.environ.get("EYE_LO", -2)), float(os.environ.get("EYE_HI", -1))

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
    wav_f = a.copy(); mel = melspec(a)
    HD = "--hd" in sys.argv
    v25 = out + ".25.mp4"
    _c = cv2.VideoCapture(vid); _fps = _c.get(cv2.CAP_PROP_FPS); _c.release()       # clips already at 25 fps are left alone
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-vf", "null" if abs(_fps - 25) < 0.2 else "minterpolate=fps=25:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1", "-c:v", "libx264", "-crf", "10", v25], check=True)
    cap = cv2.VideoCapture(v25); fps = cap.get(cv2.CAP_PROP_FPS); frames = []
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
    sess = ort.InferenceSession(os.path.join(D, "wav2lip.onnx"), providers=["CPUExecutionProvider"])
    sess2 = ort.InferenceSession(os.path.join(D, "wav2lip_gan.onnx"), providers=["CPUExecutionProvider"])
    OW, OH = (1080, 1920) if HD else (w, h)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OW}x{OH}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "13", "-pix_fmt", "yuv420p", "-an", out], stdin=subprocess.PIPE)
    if HD:
        so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count()
        gf = ort.InferenceSession(os.path.join(D, "gfpgan_1.4.onnx"), so, providers=["CPUExecutionProvider"]); gname = gf.get_inputs()[0].name
        sc = OH / h; xo = (w * sc - OW) / 2
        yy, xx = np.mgrid[0:512, 0:512]; fm = np.clip(1.25 - np.sqrt(((xx - 256) / 150.0) ** 2 + ((yy - 275) / 195.0) ** 2), 0, 1)
        fm = (cv2.GaussianBlur(np.clip(fm * 4, 0, 1).astype(np.float32), (0, 0), 12) * GF_W)[..., None]
        up = np.clip((305 - yy) / 45.0, 0, 1).astype(np.float32)[..., None]      # 1 above the nose, 0 below
        eyeD = []
    def emit(f, box):
        if HD:
            f = cv2.resize(f, (int(round(w * sc)), OH), interpolation=cv2.INTER_LANCZOS4)[:, int(xo):int(xo) + OW]
            f = cv2.addWeighted(f, 1.35, cv2.GaussianBlur(f, (0, 0), 2), -0.35, 0)
            x1, y1, x2, y2 = box * sc; x1 -= xo; x2 -= xo
            cx, cy = (x1 + x2) / 2, y1 + (y2 - y1) * 0.50; S = int(max(x2 - x1, y2 - y1) * 1.75); a, b = int(cx - S / 2), int(cy - S / 2)
            if a >= 0 and b >= 0 and a + S <= OW and b + S <= OH:
                c = cv2.resize(f[b:b + S, a:a + S], (512, 512), interpolation=cv2.INTER_CUBIC)
                o = gf.run(None, {gname: ((c[:, :, ::-1].astype(np.float32) / 255 - 0.5) / 0.5).transpose(2, 0, 1)[None]})[0][0]
                o = ((o.transpose(1, 2, 0).clip(-1, 1) + 1) * 127.5)[:, :, ::-1]
                e = cv2.GaussianBlur(c[185:260, 130:382].mean(2).astype(np.float32), (0, 0), 3)
                if not eyeD: emit.ref = e                                         # first frame: eyes open
                d = float(np.abs(e - emit.ref).mean()); eyeD.append(d)
                k = float(np.clip((EYE_HI - d) / (EYE_HI - EYE_LO), 0, 1))       # blink: keep her own eyes
                m = fm * (1 - up * (1 - k))
                bl = cv2.resize((o * m + c * (1 - m)).astype(np.uint8), (S, S), interpolation=cv2.INTER_AREA)
                f[b:b + S, a:a + S] = bl
        enc.stdin.write(np.ascontiguousarray(f).tobytes())
    mask = np.zeros((96, 96), np.float32); mask[50:, 5:91] = 1; mask = cv2.GaussianBlur(mask, (0, 0), 3); mask[60:90, 12:84] = 1; mask = mask[..., None]
    step = 80.0 / fps; B = 32
    # speaking weight per frame: in pauses the mouth returns to the clip's own closed mouth
    hop = SR / fps; rms = np.array([np.sqrt((wav_f[max(0, int((i - 1.0) * hop)):max(1, int((i + 2.0) * hop))] ** 2).mean() + 1e-12) if int((i - 1.0) * hop) < len(wav_f) else 0.0 for i in range(n)])
    ref = np.percentile(rms, 90) + 1e-9; sp = np.clip((rms / ref - 0.04) / 0.10, 0, 1); sp = sp * sp * (3 - 2 * sp)
    sp = np.maximum.reduce([sp, np.r_[sp[1:], sp[-1]], np.r_[sp[0], sp[:-1]] * 0.6]) if os.environ.get("GATE", "1") == "1" else np.ones(n)
    for s in range(0, n, B):
        idx = list(range(s, min(n, s + B))); crops, mels, meta = [], [], []
        for i in idx:
            f = seq[i % len(seq)].copy(); x1, y1, x2, y2 = [int(round(v)) for v in boxes[i % len(seq)]]
            x1, y1, x2, y2 = max(0, x1), max(0, y1), min(w, x2), min(h, y2)
            c = cv2.resize(f[y1:y2, x1:x2], (96, 96), interpolation=cv2.INTER_CUBIC)
            m0 = int(i * step) - 6; lo = max(0, -m0); m = mel[:, max(0, m0):m0 + 16]
            if lo: m = np.pad(m, ((0, 0), (lo, 0)), constant_values=-4)
            if m.shape[1] < 16: m = np.pad(m, ((0, 0), (0, 16 - m.shape[1])), constant_values=-4)
            crops.append(c); mels.append(m); meta.append((f, x1, y1, x2, y2))
        c = np.array(crops, np.float32) / 255.0; mk = c.copy(); mk[:, 48:] = 0
        vin = np.concatenate([mk, c], 3).transpose(0, 3, 1, 2)
        feed = {"mel": np.array(mels)[:, None], "vid": vin}
        g = (W_STD * sess.run(None, feed)[0] + (1 - W_STD) * sess2.run(None, feed)[0]).transpose(0, 2, 3, 1)   # sync model + sharper model
        for (f, x1, y1, x2, y2), gi, ci, i in zip(meta, g, c, idx):
            gi = gi * sp[i] + ci * (1 - sp[i]); bl = gi * mask + ci * (1 - mask)
            p = cv2.resize((np.clip(bl, 0, 1) * 255).astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_LANCZOS4)
            f[y1:y2, x1:x2] = p; emit(f, np.array([x1, y1, x2, y2], float))
    enc.stdin.close(); enc.wait(); os.remove(v25)
    if HD and eyeD: print("eye diff pct", np.percentile(eyeD, [5, 25, 50, 75, 90, 95, 100]).round(1).tolist())
    print("saved", out, "frames", n, "fps", fps, "box", boxes[0].round().tolist())

main()
