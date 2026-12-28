"""Presenter news reel: python3 build.py spec.json out.mp4
spec: {"tag","strap","dateline","lines":[{"say": spoken text, "title","body","big"(optional),"cap": caption html, "end": true on the last line}]}
Voice (Kokoro) -> one lip-synced HD presenter take -> transparent overlay frames -> final 1080x1920 reel."""
import sys, os, json, subprocess, shutil
H = os.path.dirname(os.path.abspath(__file__)); TTS = "/tmp/claude-0/s/958839151456/scratchpad/tts"
spec = json.load(open(sys.argv[1])); out = os.path.abspath(sys.argv[2]); W = out + ".work"; os.makedirs(W, exist_ok=True)
def run(*a, **k): subprocess.run(list(a), check=True, **k)
def dur(p): return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],capture_output=True,text=True).stdout)
seg = []; t = 0.3; ins = []; fl = []
for i, l in enumerate(spec["lines"]):
    w = f"{W}/{i}.wav"; run("python3", "say.py", "af_heart", "en-us", "1.0", w, l["say"], cwd=TTS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = dur(w); seg.append([round(t, 3), round(t + d, 3)]); ins += ["-i", w]; fl.append(f"[{i}:a]adelay={int(t*1000)}:all=1[a{i}]"); t += d + 0.3
total = seg[-1][1] + 0.6
run("ffmpeg","-v","error","-y",*ins,"-filter_complex",";".join(fl)+";"+"".join(f"[a{i}]" for i in range(len(seg)))+f"amix=inputs={len(seg)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]","-map","[a]","-t",f"{total:.3f}","-ar","48000",f"{W}/voice.wav")
run("python3", "/home/user/tools/lipsync/lipsync.py", f"{H}/calm_studio.mp4", f"{W}/voice.wav", f"{W}/pres.mp4", "--hd")
html = open(f"{H}/overlay.html").read().replace("SPEC", json.dumps(spec), 1).replace("SEGS", json.dumps(seg), 1); open(f"{H}/_run.html", "w").write(html)
run("node", f"{H}/rec.js", f"{W}/ov", f"{total:.3f}")
run("ffmpeg","-v","error","-y","-i",f"{W}/pres.mp4","-framerate","25","-i",f"{W}/ov/%05d.png","-i",f"{W}/voice.wav","-filter_complex","[0:v][1:v]overlay=0:0:format=auto[v]","-map","[v]","-map","2:a","-t",f"{total:.3f}","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",out)
shutil.copy(f"{W}/voice.wav", out + ".voice.wav"); shutil.rmtree(W); print("done", out, round(total, 2), json.dumps(seg))
