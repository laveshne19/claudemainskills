"""Chatterbox multilingual voice on this machine (free, no quota): cbenv/bin/python cb_local.py jobs.json
jobs.json: [{"text": "...", "lang": "hi" or "en", "out": "line.wav", "ref": optional reference voice file, "exaggeration": 0.5, "cfg": 0.5, "seed": 7}]
The model loads once and speaks every line. Output is 48 kHz mono wav, trimmed of silence at both ends."""
import sys, json, os, time, subprocess, torch, torchaudio
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
H = os.path.dirname(os.path.abspath(__file__)); torch.set_num_threads(os.cpu_count())
jobs = json.load(open(sys.argv[1])); t0 = time.time(); m = ChatterboxMultilingualTTS.from_pretrained(device="cpu"); print("model loaded", round(time.time() - t0), "s", flush=True)
for j in jobs:
    t1 = time.time(); torch.manual_seed(j.get("seed", 7)); ref = j.get("ref") or f"{H}/refs/{j.get('lang', 'en')}.flac"
    for attempt in range(4):                              # the model sometimes babbles on after the sentence: a line far too long for its text is made again
        if attempt: torch.manual_seed(j.get("seed", 7) + 13 * attempt)
        w = m.generate(j["text"], language_id=j.get("lang", "en"), audio_prompt_path=ref, exaggeration=j.get("exaggeration", 0.5), cfg_weight=j.get("cfg", 0.5), temperature=j.get("temperature", 0.7))
        if w.shape[-1] / m.sr <= len(j["text"]) * 0.105 + 2.0: break
        print("too long for its text, again:", round(w.shape[-1] / m.sr, 1), "s", flush=True)
    tmp = j["out"] + ".raw.wav"; torchaudio.save(tmp, w, m.sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse", "-ar", "48000", "-ac", "1", j["out"]], check=True); os.remove(tmp)
    print("saved", j["out"], "audio", round(w.shape[-1] / m.sr, 2), "s in", round(time.time() - t1), "s", flush=True)
