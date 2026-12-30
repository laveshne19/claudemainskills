import json, sys, time
from headroom import compress
T = "/root/.claude/projects/-home-user/785c74dc-dae9-5165-9fc6-afd8da47a2be.jsonl"
outs = []
for line in open(T, errors="ignore"):
    try: d = json.loads(line)
    except Exception: continue
    m = d.get("message") or {}
    c = m.get("content")
    if m.get("role") == "user" and isinstance(c, list):
        for b in c:
            if b.get("type") == "tool_result":
                t = b.get("content")
                if isinstance(t, list): t = "\n".join(x.get("text", "") for x in t if isinstance(x, dict))
                if isinstance(t, str) and len(t) > 1500: outs.append(t)
print("tool results over 1500 chars in this chat:", len(outs), "| total chars", sum(map(len, outs)))
sample = outs[-120:]
tb = ta = 0; kinds = {}
t0 = time.time()
for i, t in enumerate(sample):
    msgs = [{"role": "user", "content": "run it"},
            {"role": "assistant", "content": None, "tool_calls": [{"id": f"c{i}", "type": "function", "function": {"name": "bash", "arguments": "{}"}}]},
            {"role": "tool", "tool_call_id": f"c{i}", "content": t}]
    r = compress(msgs, model="claude-sonnet-4-5")
    b, a = r.tokens_before, r.tokens_after
    tb += b; ta += a
    k = "json" if t.lstrip()[:1] in "{[" else "text"
    x = kinds.setdefault(k, [0, 0]); x[0] += b; x[1] += a
print("sample of last", len(sample), "results: tokens", tb, "->", ta, f"({100*(tb-ta)/max(tb,1):.0f}% less) in {time.time()-t0:.0f}s")
for k, (b, a) in kinds.items(): print("  ", k, b, "->", a, f"({100*(b-a)/max(b,1):.0f}% less)")
