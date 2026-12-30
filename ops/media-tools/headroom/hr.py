#!/home/user/tools/headroom/hrenv/bin/python
"""Shrink a bulky command output before it is read: some-command | /home/user/tools/headroom/hr
Short outputs pass through untouched. Nothing is sent anywhere (telemetry off)."""
import os, sys
os.environ.update(HEADROOM_BEACON="off", HEADROOM_TELEMETRY="off", DO_NOT_TRACK="1", HF_HUB_DISABLE_XET="1")
import logging, warnings
warnings.filterwarnings("ignore"); logging.disable(logging.CRITICAL)
text = sys.stdin.read()
if len(text) < 3000:
    sys.stdout.write(text); sys.exit(0)
try:
    from headroom import compress
    r = compress([{"role": "user", "content": "run"},
                  {"role": "assistant", "content": None, "tool_calls": [{"id": "c", "type": "function", "function": {"name": "bash", "arguments": "{}"}}]},
                  {"role": "tool", "tool_call_id": "c", "content": text}], model="claude-sonnet-4-5")
    out = r.messages[-1]["content"]
    out = out if isinstance(out, str) else text
    sys.stdout.write(out)
    sys.stderr.write(f"\n[hr] {r.tokens_before} -> {r.tokens_after} tokens\n")
except Exception as e:
    sys.stdout.write(text); sys.stderr.write(f"\n[hr] passed through unchanged ({type(e).__name__})\n")
