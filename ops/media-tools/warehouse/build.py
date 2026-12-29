"""Real-footage warehouse reel: python3 build.py spec.json out.mp4
spec: {"voice":["hf_alpha","hi"],"music_style":n,"scenes":[{"src": clip or photo,"start": seconds,"say","h","s","end"?}]}
Uses the owner's own warehouse clips and photos, a voice line per scene, captions and an end card. No generated footage."""
import sys, os, json, subprocess, shutil
H = os.path.dirname(os.path.abspath(__file__)); TTS = "/tmp/claude-0/s/958839151456/scratchpad/tts"
S = json.load(open(sys.argv[1])); out = os.path.abspath(sys.argv[2]); W = out + ".work"; os.makedirs(W, exist_ok=True); base = os.path.dirname(os.path.abspath(sys.argv[1]))
def run(*a, **k): subprocess.run(list(a), check=True, **k)
def dur(p): return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],capture_output=True,text=True).stdout)
v, lang = S.get("voice", ["af_heart", "en-us"]); seg = []; t = 0.0; fl = []; ins = []
for i, s in enumerate(S["scenes"]):
    run("python3", "say.py", v, lang, str(S.get("speed", 1.0)), f"{W}/{i}.wav", s["say"], cwd=TTS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = dur(f"{W}/{i}.wav") + 0.75; seg.append([round(t, 3), round(t + d, 3)]); ins += ["-i", f"{W}/{i}.wav"]; fl.append(f"[{i}:a]adelay={int((t+0.3)*1000)}:all=1[a{i}]"); t += d
total = t + 0.6; seg[-1][1] = round(total, 3)
run("ffmpeg","-v","error","-y",*ins,"-filter_complex",";".join(fl)+";"+"".join(f"[a{i}]" for i in range(len(seg)))+f"amix=inputs={len(seg)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]","-map","[a]","-t",f"{total:.3f}","-ar","48000",f"{W}/voice.wav")
run("python3", "/home/user/claudemainskills/skills/wan-video/scripts/reel-music.py", f"{total+0.5:.2f}", f"{W}/music.wav", str(S.get("music_style", 9)), capture_output=True)
parts = []
for i, s in enumerate(S["scenes"]):
    d = seg[i][1] - seg[i][0]; src = s["src"] if os.path.isabs(s["src"]) else os.path.join(base, s["src"]); o = f"{W}/v{i}.mp4"; n = int(round(seg[i][1] * 30)) - int(round(seg[i][0] * 30))
    if src.lower().endswith((".jpg", ".jpeg", ".png")):      # photo: slow push in
        vf = f"scale=1296:2304:force_original_aspect_ratio=increase:flags=lanczos,crop=1296:2304,zoompan=z='1+0.10*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps=30"
        run("ffmpeg","-v","error","-y","-loop","1","-i",src,"-vf",vf,"-frames:v",str(n),"-c:v","libx264","-crf","14","-pix_fmt","yuv420p",o)
    else:                                                   # the owner's phone clip, steadied and sharpened a little
        vf = "deshake=rx=32:ry=32,scale=1150:-2:flags=lanczos,crop=1080:1920,unsharp=5:5:0.7,eq=contrast=1.06:saturation=1.10,fps=30"
        run("ffmpeg","-v","error","-y","-ss",str(s.get("start", 0)),"-i",src,"-vf",vf,"-frames:v",str(n),"-an","-c:v","libx264","-crf","14","-pix_fmt","yuv420p",o)
    parts.append(o)
open(f"{W}/l.txt", "w").write("".join(f"file '{p}'\n" for p in parts)); run("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{W}/l.txt","-c","copy",f"{W}/base.mp4")
html = open(f"{H}/overlay.html").read().replace("SPEC", json.dumps(S), 1).replace("SEGS", json.dumps(seg), 1); open(f"{H}/_run.html", "w").write(html)
rec = open("/home/user/tools/north24/presenter2/rec.js").read().replace("*25", "*30").replace("f/25", "f/30"); open(f"{H}/_rec30.js", "w").write(rec)
run("node", f"{H}/_rec30.js", f"{H}/_run.html", f"{W}/ov", f"{total:.3f}", "1080", "1920")
run("ffmpeg","-v","error","-y","-i",f"{W}/base.mp4","-framerate","30","-i",f"{W}/ov/%05d.png","-i",f"{W}/voice.wav","-i",f"{W}/music.wav","-filter_complex","[0:v][1:v]overlay=0:0:format=auto[v];[3:a]volume=0.16[m];[2:a][m]amix=inputs=2:normalize=0[a]","-map","[v]","-map","[a]","-t",f"{total:.3f}","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",out)
shutil.rmtree(W); print("done", out, round(total, 2), json.dumps(seg))
