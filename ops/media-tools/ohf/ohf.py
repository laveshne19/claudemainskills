"""Generate through the same platform API the open-higgsfield studio uses.
Usage: python3 ohf.py <model path> '<json input>' <out file>
  e.g. python3 ohf.py wan/v2.7/text-to-video '{"prompt":"...","aspect_ratio":"9:16","duration":5}' out.mp4
Submit is POST {base}/{model path}; status is GET {base}/requests/{id}/status (same as the studio's src/generation/platform.ts).
The key is never read here: the environment's network secret for the host adds the Authorization header.
"""
import json, os, subprocess, sys, time
BASE = os.environ.get("HF_API_BASE_URL", "https://platform.higgsfield.ai").rstrip("/")
def call(method, path, body=None):
    a = ["curl", "-sS", "-m", "60", "-X", method, "-H", "Authorization: Key placeholder:placeholder", "-w", "\n%{http_code}", BASE + path]
    if body is not None: a += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    out = subprocess.run(a, capture_output=True, text=True).stdout; txt, _, code = out.rpartition("\n")
    try: data = json.loads(txt)
    except Exception: data = {"raw": txt[:300]}
    return int(code or 0), data
model, inp, out = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3]
code, q = call("POST", "/" + model, inp)
if code >= 300 or "request_id" not in q: print("SUBMIT FAILED", code, json.dumps(q)[:400]); sys.exit(1)
rid = q["request_id"]; print("queued", rid, flush=True); t0 = time.time()
while time.time() - t0 < 900:
    time.sleep(5); code, s = call("GET", f"/requests/{rid}/status"); st = s.get("status")
    if st in ("completed", "succeeded"):
        url = (s.get("video") or {}).get("url") or (s.get("images") or [{}])[0].get("url")
        subprocess.run(["curl", "-sS", "-L", "-m", "300", "-o", out, url]); print("saved", out, "from", url.split("/")[2]); sys.exit(0)
    if st in ("failed", "nsfw", "canceled", "cancelled"): print("FAILED", st, json.dumps(s)[:400]); sys.exit(1)
print("TIMED OUT", rid); sys.exit(1)
