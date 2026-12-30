"""Real-footage warehouse reel: python3 build.py spec.json out.mp4
spec: {"voice":["hf_alpha","hi"],"music_style":n,"scenes":[{"src": clip or photo,"start": seconds,"say","h","s","end"?}]}
Uses the owner's own warehouse clips and photos, a voice line per scene, captions and an end card. No generated footage."""
import sys, os, json, subprocess, shutil
H = os.path.dirname(os.path.abspath(__file__)); TTS = "/tmp/claude-0/s/958839151456/scratchpad/tts"
S = json.load(open(sys.argv[1])); out = os.path.abspath(sys.argv[2]); W = out + ".work"; os.makedirs(W, exist_ok=True); base = os.path.dirname(os.path.abspath(sys.argv[1]))
def run(*a, **k): subprocess.run(list(a), check=True, **k)
def fps_of(p):
    a, b = subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=avg_frame_rate","-of","csv=p=0",p],capture_output=True,text=True).stdout.strip().split("/"); return float(a) / float(b)
def dur(p): return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],capture_output=True,text=True).stdout)
v, lang = S.get("voice", ["af_heart", "en-us"]); seg = []; t = 0.0; fl = []; ins = []
if v == "chatterbox":                                     # natural voice, runs on this machine (tools/voice/cb_local.py)
    json.dump([{"text": s["say"], "lang": lang, "out": f"{W}/{i}.wav", "seed": S.get("seed", 7), "exaggeration": S.get("exaggeration", 0.5)} for i, s in enumerate(S["scenes"])], open(f"{W}/jobs.json", "w"), ensure_ascii=False)
    run("/home/user/tools/voice/cbenv/bin/python", "/home/user/tools/voice/cb_local.py", f"{W}/jobs.json", env={**os.environ, "HF_HUB_DISABLE_XET": "1"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for i, s in enumerate(S["scenes"]):
    if v != "chatterbox": run("python3", "say.py", v, lang, str(S.get("speed", 1.0)), f"{W}/{i}.wav", s["say"], cwd=TTS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = max(dur(f"{W}/{i}.wav") + s.get("gap", 0.55), s.get("min", 0)); seg.append([round(t, 3), round(t + d, 3)]); ins += ["-i", f"{W}/{i}.wav"]; fl.append(f"[{i}:a]adelay={int((t+0.2)*1000)}:all=1[a{i}]"); t += d
total = t + 0.6; seg[-1][1] = round(total, 3)
run("ffmpeg","-v","error","-y",*ins,"-filter_complex",";".join(fl)+";"+"".join(f"[a{i}]" for i in range(len(seg)))+f"amix=inputs={len(seg)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]","-map","[a]","-t",f"{total:.3f}","-ar","48000",f"{W}/voice.wav")
run("python3", "/home/user/claudemainskills/skills/wan-video/scripts/reel-music.py", f"{total+0.5:.2f}", f"{W}/music.wav", str(S.get("music_style", 9)), capture_output=True)
parts = []
for i, s in enumerate(S["scenes"]):
    d = seg[i][1] - seg[i][0]; src = s.get("src") or s["photos"][0]; src = src if os.path.isabs(src) else os.path.join(base, src); o = f"{W}/v{i}.mp4"; n = int(round(seg[i][1] * 30)) - int(round(seg[i][0] * 30))
    if s.get("photos"):                                       # quick-cut run of the owner's photos, one beat each
        ph = [p if os.path.isabs(p) else os.path.join(base, p) for p in s["photos"]]; each = [n // len(ph) + (1 if k < n % len(ph) else 0) for k in range(len(ph))]; pp = []
        for k, (p, m) in enumerate(zip(ph, each)):
            q = f"{W}/v{i}_{k}.mp4"; pp.append(q)
            run("ffmpeg","-v","error","-y","-loop","1","-i",p,"-vf",f"scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840,zoompan=z='1.04+0.06*on/{m}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={m}:s=1080x1920:fps=30","-frames:v",str(m),"-c:v","libx264","-crf","14","-pix_fmt","yuv420p",q)
        open(f"{W}/p{i}.txt", "w").write("".join(f"file '{q}'\n" for q in pp)); run("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{W}/p{i}.txt","-c","copy",o)
    elif src.lower().endswith((".jpg", ".jpeg", ".png")):      # photo: slow push in
        vf = f"scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840,zoompan=z='1+0.08*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps=30"
        run("ffmpeg","-v","error","-y","-loop","1","-i",src,"-vf",vf,"-frames:v",str(n),"-c:v","libx264","-crf","14","-pix_fmt","yuv420p",o)
    else:                                                   # the owner's phone clip. No stabiliser: it made the motion uneven.
        # 60 fps phone clips play at half speed, one real frame per output frame: smooth, calm pans. Other clips play at normal speed.
        sp = s.get("speed", 0.5 if abs(fps_of(src) - 60) < 2 else 1.0)
        vf = f"setpts=PTS/{sp},fps=30,scale=1150:-2:flags=lanczos,crop=1080:1920,unsharp=5:5:0.6,eq=contrast=1.05:saturation=1.08"
        run("ffmpeg","-v","error","-y","-ss",str(s.get("start", 0)),"-i",src,"-vf",vf,"-frames:v",str(n),"-an","-c:v","libx264","-crf","14","-pix_fmt","yuv420p",o)
    parts.append(o)
open(f"{W}/l.txt", "w").write("".join(f"file '{p}'\n" for p in parts)); run("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{W}/l.txt","-c","copy",f"{W}/base.mp4")
html = open(f"{H}/overlay.html").read().replace("SPEC", json.dumps(S), 1).replace("SEGS", json.dumps(seg), 1); open(f"{H}/_run.html", "w").write(html)
rec = open("/home/user/tools/north24/presenter2/rec.js").read().replace("*25", "*30").replace("f/25", "f/30"); open(f"{H}/_rec30.js", "w").write(rec)
run("node", f"{H}/_rec30.js", f"{H}/_run.html", f"{W}/ov", f"{total:.3f}", "1080", "1920")
run("ffmpeg","-v","error","-y","-i",f"{W}/base.mp4","-framerate","30","-i",f"{W}/ov/%05d.png","-i",f"{W}/voice.wav","-i",f"{W}/music.wav","-filter_complex",f"[0:v][1:v]overlay=0:0:format=auto[v];[3:a]volume={S.get("music_vol", 0.2)}[m];[2:a][m]amix=inputs=2:normalize=0[a]","-map","[v]","-map","[a]","-t",f"{total:.3f}","-c:v","libx264","-preset","slow","-crf","21","-maxrate","4500k","-bufsize","9000k","-profile:v","high","-level","4.0","-r","30","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",out)   # light enough to play smoothly on any phone
shutil.copy(f"{W}/voice.wav", out + ".voice.wav"); shutil.rmtree(W); print("done", out, round(total, 2), json.dumps(seg))
