"""Light-studio presenter reel: python3 build.py spec.json out.mp4
spec: {"tag","strap","dateline","ticker":[other headlines],"lines":[{"say","kick","title","body","big"?,"cap","move"? ("point"|"screen"|"hands"),"end"?}]}
Each line gets its own body-movement clip and camera framing; the wall screen behind her shows that line's panel."""
import sys, os, json, subprocess, shutil, glob, numpy as np, cv2
H = os.path.dirname(os.path.abspath(__file__)); TTS = "/tmp/claude-0/s/958839151456/scratchpad/tts"
MOVES = {"point": ("move_point_25.mp4", 0), "screen": ("move_screen_25.mp4", 54), "hands": ("move_hands_25.mp4", 0)}   # clips smoothed to 25 fps with tools/smooth; second value = first frame used
MOVES = {k: v for k, v in MOVES.items() if os.path.exists(f"{H}/{v[0]}")}; ORDER = [k for k in ("point", "screen", "hands") if k in MOVES]
ZOOM = [1.0, 1.0, 1.12]                                   # framing per line, cycles: wide, wide, closer
spec = json.load(open(sys.argv[1])); out = os.path.abspath(sys.argv[2]); W = out + ".work"; os.makedirs(W, exist_ok=True)
def run(*a, **k): subprocess.run(list(a), check=True, **k)
def dur(p): return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],capture_output=True,text=True).stdout)
L = spec["lines"]; seg = []; t = 0.3
for i, l in enumerate(L):
    run("python3", "say.py", "af_heart", "en-us", "1.0", f"{W}/{i}.wav", l["say"], cwd=TTS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = dur(f"{W}/{i}.wav"); seg.append([round(t, 3), round(t + d, 3)]); t += d + 0.35
total = seg[-1][1] + 0.7; cuts = [0.0] + [round(s[0] - 0.15, 3) for s in seg[1:]] + [total]
def rd(p):
    c = cv2.VideoCapture(p); fr = []
    while True:
        ok, f = c.read()
        if not ok: break
        fr.append(f)
    return fr
def wr(frames, path, fps, audio=None):
    h, w = frames[0].shape[:2]
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{w}x{h}","-r",str(fps),"-i","-"] + (["-i", audio] if audio else []) + ["-c:v","libx264","-crf","14","-pix_fmt","yuv420p"] + (["-c:a","aac","-b:a","192k","-shortest"] if audio else []) + [path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
# wall screen panel + overlay frames
for name, w, h in (("screen", 680, 800), ("overlay", 1080, 1920)):
    s = open(f"{H}/{name}.html").read().replace("SPEC", json.dumps(spec), 1).replace("SEGS", json.dumps(seg), 1).replace("__DUR__", f"{total:.3f}")
    open(f"{H}/_{name}.html", "w").write(s); run("node", f"{H}/rec.js", f"{H}/_{name}.html", f"{W}/{name}", f"{total:.3f}", str(w), str(h))
def quad(frames):
    """corners of the green wall screen (it runs off the right edge of the frame)"""
    m = np.median(np.stack([green(f) for f in frames[::8]]), 0) > 0.5; h, w = m.shape
    cols = [x for x in range(w) if m[:, x].sum() > 40]; xs = np.array(cols[len(cols)//2:])          # right half: nothing in front of it
    top = np.array([np.argmax(m[:, x]) for x in xs]); bot = np.array([h - 1 - np.argmax(m[::-1, x]) for x in xs])
    kt = np.polyfit(xs, top, 1); kb = np.polyfit(xs, bot, 1)
    rows = [y for y in range(h) if m[y].sum() > 40]; rows = rows[: max(8, len(rows)//5)]             # top rows: her head is below them
    xl = float(np.percentile([np.argmax(m[y]) for y in rows], 20)); xr = w + 0.0
    return np.float32([[xl, np.polyval(kt, xl)], [xr, np.polyval(kt, xr)], [xr, np.polyval(kb, xr)], [xl, np.polyval(kb, xl)]])
def green(f):
    b, g, r = [f[..., k].astype(np.float32) for k in range(3)]
    return np.clip((g - np.maximum(r, b) - 28) / 40.0, 0, 1)
# one base take for the whole reel: a different movement clip per line, hard cuts between lines like a studio edit
segf = []
for i, l in enumerate(L):
    a, b = cuts[i], cuts[i + 1]; mv = l.get("move") if l.get("move") in MOVES else ORDER[i % len(ORDER)]; clip, st = MOVES[mv]
    fr = rd(f"{H}/{clip}")[st:]; pp = fr + fr[-2:0:-1]; n = int(round(b * 25)) - int(round(a * 25))
    run("ffmpeg","-v","error","-y","-i",f"{W}/{i}.wav","-af",f"adelay={int((seg[i][0]-a)*1000)}:all=1,apad","-t",f"{b-a:.3f}","-ar","48000",f"{W}/a{i}.wav")
    wr([pp[k % len(pp)] for k in range(n + 2)], f"{W}/b{i}.mp4", 25)
    run("ffmpeg","-v","error","-y","-i",f"{W}/b{i}.mp4","-vf","scale=1080:1920:flags=lanczos","-frames:v",str(n),"-c:v","libx264","-crf","12","-pix_fmt","yuv420p",f"{W}/h{i}.mp4")
    segf.append(n)
run("ffmpeg","-v","error","-y",*sum([["-i", f"{W}/a{i}.wav"] for i in range(len(L))], []),"-filter_complex","".join(f"[{i}:a]" for i in range(len(L)))+f"concat=n={len(L)}:v=0:a=1,loudnorm=I=-15:TP=-1.5[a]","-map","[a]","-ar","48000",f"{W}/voice.wav")
open(f"{W}/l.txt", "w").write("".join(f"file 'h{i}.mp4'\n" for i in range(len(L)))); run("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{W}/l.txt","-c:v","libx264","-crf","14","-pix_fmt","yuv420p",f"{W}/base.mp4")
MODE = os.environ.get("LIPSYNC", "local"); pres = None   # default is the free local lip sync; muapi is paid and the owner said free only
if MODE == "muapi":
    try: run("python3", "/home/user/tools/muapi/lipsync_muapi.py", f"{W}/base.mp4", f"{W}/voice.wav", f"{W}/sync.mp4", os.environ.get("MU_CAP", "0.60")); pres = rd(f"{W}/sync.mp4")
    except Exception as e: print("muapi lip sync not used:", e)
if pres is None:                                         # free local fallback, one line at a time
    pres = []; MODE = "local"
    for i in range(len(L)):
        run("python3", "/home/user/tools/lipsync/lipsync.py", f"{W}/b{i}.mp4", f"{W}/a{i}.wav", f"{W}/p{i}.mp4", "--hd", stdout=subprocess.DEVNULL); pres += rd(f"{W}/p{i}.mp4")[:segf[i]]
print("lip sync:", MODE, "frames", len(pres), "expected", sum(segf), flush=True)
done = []; f0 = 0; ns = len(os.listdir(f"{W}/screen")); no = len(os.listdir(f"{W}/overlay"))
for i in range(len(L)):
    pf = [cv2.resize(f, (1080, 1920), interpolation=cv2.INTER_LANCZOS4) if f.shape[:2] != (1920, 1080) else f for f in pres[f0:f0 + segf[i]]]
    if not pf: break
    q = quad(pf); Hm = cv2.getPerspectiveTransform(np.float32([[0, 0], [680, 0], [680, 800], [0, 800]]), q); z = ZOOM[i % len(ZOOM)]
    for k, f in enumerate(pf):
        g = cv2.GaussianBlur(cv2.dilate(green(f), np.ones((5, 5), np.uint8)), (0, 0), 1.6)[..., None]
        wp = cv2.warpPerspective(cv2.imread(f"{W}/screen/{min(f0 + k, ns - 1):05d}.png"), Hm, (1080, 1920), flags=cv2.INTER_AREA).astype(np.float32)
        ff = f.astype(np.float32); spill = np.maximum(ff[..., 1] - np.maximum(ff[..., 0], ff[..., 2]), 0); ff[..., 1] -= spill * 0.9    # take the green cast off edges
        o = ff * (1 - g) + wp * g
        if z > 1: o = cv2.resize(o, None, fx=z, fy=z, interpolation=cv2.INTER_LANCZOS4); y0 = int((o.shape[0] - 1920) * 0.22); x0 = int((o.shape[1] - 1080) * 0.35); o = o[y0:y0 + 1920, x0:x0 + 1080]
        ov = cv2.imread(f"{W}/overlay/{min(f0 + k, no - 1):05d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32); al = ov[..., 3:] / 255
        done.append(np.clip(o * (1 - al) + ov[..., :3] * al, 0, 255).astype(np.uint8))
    f0 += segf[i]
wr(done, f"{W}/v.mp4", 25); run("ffmpeg","-v","error","-y","-i",f"{W}/v.mp4","-i",f"{W}/voice.wav","-c:v","libx264","-preset","slow","-crf","21","-maxrate","4500k","-bufsize","9000k","-profile:v","high","-level","4.0","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart","-shortest",out)
shutil.copy(f"{W}/voice.wav", out + ".voice.wav"); shutil.rmtree(W); print("done", out, round(total, 2), json.dumps(seg))
