"""Check a voice line by transcribing it: cbenv/bin/python hear.py <lang hi|en> file.wav [more.wav ...]
Prints what the recogniser heard, the speaking time and any long silences, so a line can be compared with its script."""
import sys, os
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
from faster_whisper import WhisperModel
m = WhisperModel("small", device="cpu", compute_type="int8")
for f in sys.argv[2:]:
    seg, info = m.transcribe(f, language=sys.argv[1], word_timestamps=True); seg = list(seg); words = [w for s in seg for w in s.words]
    gaps = [round(b.start - a.end, 2) for a, b in zip(words, words[1:]) if b.start - a.end > 0.6]
    print(os.path.basename(f), "|", round(info.duration, 2), "s |", " ".join(s.text.strip() for s in seg), "| pauses over 0.6 s:", gaps)
