"""Natural voice from the free Chatterbox demo on Hugging Face: python3 cb_say.py <lang hi|en> out.wav "text" [seed] [exaggeration]
Uses the demo's own default speaker for that language. Falls back to nothing: the caller decides what to do if it fails."""
import sys, json, subprocess, urllib.request, os
H = "https://resembleai-chatterbox-multilingual-tts.hf.space/gradio_api"
def call(name, data):
    r = urllib.request.Request(f"{H}/call/{name}", data=json.dumps({"data": data}).encode(), headers={"Content-Type": "application/json"})
    eid = json.load(urllib.request.urlopen(r, timeout=60))["event_id"]
    out = subprocess.run(["curl", "-sS", "-N", "-m", "300", f"{H}/call/{name}/{eid}"], capture_output=True, text=True).stdout
    ev = None
    for line in out.splitlines():
        if line.startswith("event:"): ev = line[6:].strip()
        if line.startswith("data:") and ev == "complete": return json.loads(line[5:])
        if line.startswith("data:") and ev == "error": raise SystemExit("voice demo error: " + line[5:200])
    raise SystemExit("voice demo gave no result: " + out[-200:])
def say(lang, out, text, seed=7, ex=0.5):
    ref = call("on_language_change", [lang, None, ""])[0]
    ref = ref.get("value", ref) if isinstance(ref, dict) and "value" in ref else ref
    res = call("generate_tts_audio", [text, lang, ref, ex, 0.7, seed, 0.5])[0]
    url = res.get("url") or f"{H}/file={res['path']}"; tmp = out + ".dl"
    subprocess.run(["curl", "-sS", "-m", "120", "-o", tmp, url], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-ar", "48000", "-ac", "1", out], check=True); os.remove(tmp)
if __name__ == "__main__":
    say(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 7, float(sys.argv[5]) if len(sys.argv) > 5 else 0.5); print("saved", sys.argv[2])
