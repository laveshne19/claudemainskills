"""Build the North 24 presenter results reel.
python3 build.py <workdir>   (workdir holds e/1..6.wav, presA/B/C.mp4)  -> workdir/out_v3.mp4
"""
import json, os, subprocess, sys, re
W = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); GAP = 0.35; FPS = 25
def dur(p): return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],capture_output=True,text=True).stdout)
def run(*a): subprocess.run(a, check=True)
# (spoken text for timing, caption shown, cue fired at phrase start)
S = [
 [("Chandigarh has voted,", "Chandigarh has voted", None), ("and the numbers are in.", "and the numbers are in", None), ("Here is who got how many seats.", "Who got <b>how many seats?</b>", None)],
 [("Thirty one of thirty five wards are declared.", "<b>31 of 35</b> wards declared", "declared"), ("The B J P leads with seventeen seats.", "BJP leads with <b>17 seats</b>", "bjp"), ("Congress has twelve.", "Congress has <b>12</b>", "inc"), ("And the Aam Aadmi Party is down to just two.", "AAP is down to <b>just 2</b>", "aap")],
 [("Compare that with twenty twenty one.", "Compare that with <b>2021</b>", None), ("The B J P has gone from twelve to seventeen.", "BJP: <b>12 to 17</b>", "bjp"), ("Congress from eight to twelve.", "Congress: <b>8 to 12</b>", "inc"), ("And A A P has fallen from fourteen to two.", "AAP: <b>14 to 2</b>", "aap")],
 [("Now the wards.", "Now the wards", None), ("In ward one, Gurvinder Singh of the B J P", "Ward 1: <b>Gurvinder Singh</b>, BJP", "w1"), ("won by one thousand four hundred and sixty eight votes.", "won by <b>1,468 votes</b>", None), ("Ward two was the closest fight,", "Ward 2 was the closest fight", "w2"), ("won by the B J P by just five votes.", "BJP won by <b>just 5 votes</b>", None), ("Sumeri Lal took ward nine for Congress,", "<b>Sumeri Lal</b> took Ward 9 for Congress", "w9"), ("and Satnam Kaur won ward thirty for A A P.", "<b>Satnam Kaur</b> won Ward 30 for AAP", "w30")],
 [("The majority mark is eighteen,", "The majority mark is <b>18</b>", "maj"), ("and reports say the B J P and Akali Dal alliance has reached it.", "Reports say the BJP and Akali Dal alliance <b>has reached it</b>", None), ("Ward nineteen is seeing a re-poll at one booth today.", "<b>Ward 19:</b> re-poll at one booth today", "rep"), ("Turnout this time was seventy five percent.", "Turnout was <b>75%</b>", "turn")],
 [("For every ward and every update, follow North twenty four.", "", None)],
]
durs = [dur(f"{W}/e/{i}.wav") for i in range(1, 7)]
segs, t = [], 0.3
for d in durs: segs.append([round(t, 3), round(t + d + GAP, 3)]); t += d + GAP
segs[-1][1] = round(segs[-1][1] + 1.6, 3); total = segs[-1][1]
cues, caps = [], []
for (a, b), d, ph in zip(segs, durs, S):
    n = sum(len(p[0]) for p in ph); c = {}; x = 0
    for sp, cap, cue in ph:
        st = d * x / n; x += len(sp); en = d * x / n
        if cue: c[cue] = round(max(0.15, st - 0.1), 2)
        if cap: caps.append([round(a + st, 2), round(a + en + 0.05, 2), cap])
    cues.append(c)
html = open(f"{HERE}/v3.html").read().replace("SEGS", json.dumps(segs)).replace("CUESJ", json.dumps(cues)).replace("CAPSJ", json.dumps(caps)).replace("ENDT", str(segs[5][0] - 0.1))
open(f"{HERE}/v3_run.html", "w").write(html)
if "--still" in sys.argv: sys.exit(0)
# 1. presenter with lip sync, one clip per segment
clips = [c for c in ["neu61.mp4"] if os.path.exists(f"{W}/{c}")]
parts = []
for i, ((a, b), d) in enumerate(zip(segs, durs)):
    o = f"{W}/seg{i+1}.mp4"
    run("python3", "/home/user/tools/lipsync/lipsync.py", f"{W}/{clips[i % len(clips)]}", f"{W}/e/{i+1}.wav", o, "--hd")
    L = b - a + (0.3 if i == 0 else 0)
    run("ffmpeg","-v","error","-y","-i",o,"-vf",f"tpad=start_mode=clone:start_duration={0.3 if i == 0 else 0}:stop_mode=clone:stop_duration=4,fps={FPS}","-t",f"{L:.3f}","-c:v","libx264","-crf","15","-pix_fmt","yuv420p",f"{W}/segu{i+1}.mp4")
    parts.append(f"file 'segu{i+1}.mp4'")
open(f"{W}/cat.txt", "w").write("\n".join(parts))
run("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{W}/cat.txt","-c","copy",f"{W}/pres_all.mp4")
# 2. overlay frames
if "--keep-overlay" not in sys.argv: run("node", f"{HERE}/rec3.js", f"{W}/ov", str(total))
# 3. audio
ins, fl = [], []
for i, (a, b) in enumerate(segs):
    ins += ["-i", f"{W}/e/{i+1}.wav"]; fl.append(f"[{i}:a]adelay={int(a*1000)}:all=1[a{i}]")
fc = ";".join(fl) + ";" + "".join(f"[a{i}]" for i in range(6)) + "amix=inputs=6:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
run("ffmpeg","-v","error","-y",*ins,"-filter_complex",fc,"-map","[a]","-t",f"{total:.3f}","-ar","48000",f"{W}/voice.wav")
# 4. final
run("ffmpeg","-v","error","-y","-i",f"{W}/pres_all.mp4","-framerate",str(FPS),"-i",f"{W}/ov/%05d.png","-i",f"{W}/voice.wav","-filter_complex","[0:v][1:v]overlay=0:0:format=auto[v]","-map","[v]","-map","2:a","-t",f"{total:.3f}","-c:v","libx264","-crf","17","-preset","medium","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",f"{W}/out_v3.mp4")
print("done", total)
