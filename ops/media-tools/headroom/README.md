# Headroom output filter

Shrinks bulky command output before it is read, using the open source
[headroom](https://github.com/headroomlabs-ai/headroom) compressor (Apache 2.0).

## Restore

```bash
mkdir -p /home/user/tools/headroom && cd /home/user/tools/headroom
python3 -m venv hrenv && ./hrenv/bin/pip install "headroom-ai[proxy]" onnxruntime
cp /home/user/claudemainskills/ops/media-tools/headroom/{hr,hr.py,test_real.py} . && chmod +x hr hr.py
```

## Use

```bash
some-command | /home/user/tools/headroom/hr
```

Outputs under 3000 characters pass through unchanged. Telemetry is switched off inside the script.

## Limits

- It is lossy on long JSON lists: rows it judges repetitive are dropped and replaced by a marker.
  Do not use it on a list where every row matters (the news feed, product lists, post logs).
- Measured on 120 large outputs from the main session: 30% fewer tokens overall, 40% on JSON, 2% on plain text.
- `headroom wrap claude` cannot be applied to a managed cloud session: the session's connection to the
  model is set by the platform and cannot be re-routed from inside the session.
