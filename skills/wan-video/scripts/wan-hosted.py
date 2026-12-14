"""Image to video on a hosted Wan 2.2 Gradio Space (no local GPU needed).

Usage: wan-hosted.py <start.png> "<prompt>" <out.mp4> <seconds> <steps> <seed>
The Space is read from WAN_SPACE. Auth is left to the environment (for example a
proxy that injects the Hugging Face token); this script sends no credentials.
"""
import os, sys, json, subprocess, uuid
H = os.environ.get("WAN_SPACE", "https://zerogpu-aoti-wan2-2-fp8da-aoti-faster.hf.space").rstrip("/") + "/gradio_api"
NEG = "色调艳丽, 过曝, 静态, 细节模糊不清, 字幕, 风格, 作品, 画作, 画面, 静止, 整体发灰, 最差质量, 低质量, JPEG压缩残留, 丑陋的, 残缺的, 多余的手指, 画得不好的手部, 画得不好的脸部, 畸形的, 毁容的, 形态畸形的肢体, 手指融合, 静止不动的画面, 杂乱的背景, 三条腿, 背景人很多, 倒着走"
def curl(*a): return subprocess.run(["curl", "-sS", "-m", "600", *a], capture_output=True, text=True).stdout
img, prompt, out, secs, steps, seed = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
up = json.loads(curl("-F", f"files=@{img}", f"{H}/upload"))
sh = uuid.uuid4().hex[:12]
body = {"data": [{"path": up[0], "meta": {"_type": "gradio.FileData"}}, prompt, steps, NEG, secs, 1, 1, seed, False], "fn_index": 0, "session_hash": sh}
curl("-H", "Content-Type: application/json", "-d", json.dumps(body), f"{H}/queue/join")
for l in curl("-N", f"{H}/queue/data?session_hash={sh}").splitlines():
    if l.startswith("data:") and "process_completed" in l:
        d = json.loads(l[5:])
        if d.get("success"):
            subprocess.run(["curl", "-sS", "-m", "300", "-o", out, d["output"]["data"][0]["url"]]); print("saved", out)
        else:
            print("FAILED", json.dumps(d.get("output"))[:500], d.get("title")); sys.exit(2)
