# open-higgsfield on this machine

Source: https://github.com/wide-trace/open-higgsfield (commit b16a0ef), cloned to
`/home/user/wide-trace/open-higgsfield`, installed with `pnpm install --frozen-lockfile`, built with `pnpm build`.

## What it is

A Next.js studio (one prompt bar, 38 models: 8 image, 30 video). It is a front end only. Every
generation is sent to Higgsfield's platform API and is billed to the owner's Higgsfield platform key:

- submit: `POST https://platform.higgsfield.ai/<model path>`
- status: `GET https://platform.higgsfield.ai/requests/<id>/status`
- auth: `Authorization: Key <id>:<secret>`

The repository does not name the API address. `platform.higgsfield.ai` was inferred from the request
shape and confirmed on 28 Dec 2026: it answers `{"detail":"Invalid credentials"}` to a dummy key.

## Run the studio

    cd /home/user/wide-trace/open-higgsfield
    pnpm start --port 3210        # .env.local sets HF_API_BASE_URL

It listens on localhost inside this cloud machine, so the owner cannot open it in their own browser.
To use the screen themselves they would use openhiggsfield.ai or run the repo on their Mac.

## Generate from this session (no browser)

    python3 /home/user/tools/ohf/ohf.py <model path> '<json input>' out.mp4

`ohf.py` makes the same two calls as the studio. It never reads the key: the environment's network
secret for `platform.higgsfield.ai` (header `Authorization`, value `Key <id>:<secret>`) adds it.

Model paths are in `src/generation/catalog/` (for example `wan/v2.7/text-to-video`,
`kling-video/v3.0/std`, `bytedance/seedance-2.5`). Field names per model are in
`src/generation/to-platform.ts`.

## Not set up

- Image uploads in the studio need a Vercel Blob token (`OPEN_HIGGSFIELD_READ_WRITE_TOKEN`).
  Without it, start frames and references cannot be attached in the studio screen.
- No key is saved yet, so nothing has been generated.
