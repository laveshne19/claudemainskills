# browser-harness in the cloud container

Restore after a container rebuild:

1. Clone `https://github.com/browser-use/browser-harness` to `/home/user/browser-use/browser-harness`.
2. `python3.11 -m venv /home/user/tools/browser/bhenv && /home/user/tools/browser/bhenv/bin/pip install /home/user/browser-use/browser-harness`
3. Copy `bh` to `/home/user/tools/browser/bh` and make it executable.
4. `bh recordings disable` and `bh telemetry disable`.
5. Register the skill: write `bhenv/bin/browser-harness skill` to `~/.claude/skills/browser-harness/SKILL.md` and copy the repo's `interaction-skills/` beside it.

The launcher starts the container's own Chromium headless on port 9333 through the session proxy and points the harness at it.
