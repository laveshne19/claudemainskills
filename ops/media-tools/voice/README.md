# Voice

- `cb_local.py`: Chatterbox multilingual voice on the machine itself (free, no quota). Setup: `python3.11 -m venv cbenv && cbenv/bin/pip install chatterbox-tts faster-whisper`, run with `HF_HUB_DISABLE_XET=1`. Reference speaker samples go in `refs/hi.flac` and `refs/en.flac` (the demo's default samples).
- `hear.py`: transcribes a voice line with faster-whisper so the words and pauses can be checked against the script.
- `cb_say.py`: the same voice through the hosted demo; needs a Hugging Face token saved for its host.
