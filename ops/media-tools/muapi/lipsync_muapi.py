"""MuAPI lip sync: python3 lipsync_muapi.py video.mp4 voice.wav out.mp4 [max_usd]
Stages both files at a temporary public address, asks MuAPI for the price first and stops if it is above max_usd
(default 0.60), then runs sync-lipsync and downloads the result. The key is added by the session proxy."""
import sys, os, json, time, subprocess, urllib.request
API = "https://api.muapi.ai/api/v1"; SPACE = "https://zerogpu-aoti-wan2-2-fp8da-aoti-faster.hf.space"; MODEL = os.environ.get("MU_LIPSYNC", "sync-lipsync")
def call(path, body=None):
    r = urllib.request.Request(API + path, data=json.dumps(body).encode() if body is not None else None, headers={"Authorization": "Bearer placeholder", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=90))
def stage(p):
    h = p + ".hdr"; o = subprocess.run(["curl", "-sS", "-m", "300", "-D", h, "-F", f"files=@{p}", SPACE + "/gradio_api/upload"], capture_output=True, text=True, check=True).stdout
    rep = [l.split()[1] for l in open(h) if l.lower().startswith("x-proxied-replica")][0].split("-", 1)[1]; os.remove(h)
    return f"{SPACE}/--replicas/{rep}/gradio_api/file={json.loads(o)[0]}"
def main(video, wav, out, cap=0.60):
    mp3 = out + ".in.mp3"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-ar", "44100", "-ac", "1", "-b:a", "128k", mp3], check=True)
    body = {"video_url": stage(video), "audio_url": stage(mp3)}; os.remove(mp3)
    cost = call(f"/models/{MODEL}/estimate-cost", body)["cost"]
    if cost > cap: raise SystemExit(f"estimate ${cost} is above the ${cap} limit, not run")
    job = call(f"/{MODEL}", body); rid = job["request_id"]; print("job", rid, "cost", job.get("cost", {}).get("amount_usd", cost), flush=True)
    for _ in range(120):
        time.sleep(10); r = call(f"/predictions/{rid}/result")
        if r.get("status") == "completed": break
        if r.get("status") in ("failed", "error", "canceled"): raise SystemExit("muapi failed: " + str(r.get("error"))[:200])
    else: raise SystemExit("muapi timed out")
    subprocess.run(["curl", "-sS", "-m", "300", "-o", out, r["outputs"][0]], check=True)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "spend.log"), "a") as f: f.write(json.dumps({"when": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), "model": MODEL, "usd": cost, "out": out}) + "\n")
    print("saved", out, "usd", cost)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 0.60)
