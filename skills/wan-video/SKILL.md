---
name: wan-video
description: Generate AI video with the open-source Wan2.2 models (text-to-video, image-to-video, speech-driven talking video, character animation and replacement). Covers installing Wan2.2 on a GPU machine, running it on a rented GPU when there is none, writing prompts that Wan follows, and making product videos from a product catalogue. Use when the user asks to make, generate, or animate a video, a product clip, a reel, an ad, or a talking presenter.
origin: community
---

# Wan2.2 Video Generation

Wan2.2 is Alibaba's open video model family (Apache-2.0). This skill wraps the
official repo at <https://github.com/Wan-Video/Wan2.2> so a video request turns
into one command, whatever the type of video.

> **Drift-prone skill.** Model names, VRAM needs, and rented-GPU tool names
> change. Check `generate.py --help` and the live tool descriptions before
> promising a model, a price, or a render time.

## When to Use

- "Make a video of ...", "animate this photo", "turn this product image into a clip"
- Product videos, reels, and ad shots for items in the product catalogue
- A presenter or character that speaks or sings to an audio track
- Moving a character with the motion from another video, or swapping a person in a video

Do not use it for screen recordings, code explainers, or motion graphics with
exact text. `manim-video`, `remotion-video-creation`, and `ui-demo` do those
better. Use `video-editing` to cut, caption, and join the clips this skill makes.

## How It Works

### 1. Pick the model

| The user wants | Task | Inputs | Output | VRAM |
|---|---|---|---|---|
| A scene from a description | `t2v` (T2V-A14B) | prompt | 5 s, 480p or 720p, 16 fps | 80 GB |
| A still image brought to life | `i2v` (I2V-A14B) | image, prompt | 5 s, 480p or 720p, 16 fps | 80 GB |
| Either of the above, fast or on a small GPU | `ti2v` (TI2V-5B) | prompt, optional image | 5 s, 720p, 24 fps | 24 GB |
| A person talking or singing to audio | `s2v` (S2V-14B) | image, audio, prompt | as long as the audio | 80 GB |
| A character copying a driving video | `animate` (Animate-14B) | preprocessed folder | follows the source video | 80 GB |

Default to `ti2v`. Move to the 14B models when the user wants the best quality
and the hardware allows it. For a real product, always start from its photo
(`i2v` or `ti2v --image`), never from text alone, or the product will be invented.

One run makes one clip of about five seconds. Longer videos are several clips
joined in the edit. For continuity, save the last frame of a clip with ffmpeg
and pass it as `--image` to the next one.

### 2. Pick where it runs

Wan2.2 needs an NVIDIA GPU. Check with `nvidia-smi` before anything else.

**A GPU machine is available.** Install once, then generate:

```bash
bash skills/wan-video/scripts/setup.sh ti2v-5B      # code, Python env, weights
node skills/wan-video/scripts/wan-generate.js --task ti2v --prompt "..." --image shot.jpg
```

`setup.sh` clones the repo at a pinned commit into `$WAN_HOME`
(default `~/.cache/wan-video`), builds a Python 3.11 environment, installs the
dependencies with `flash_attn` as an optional last step, and downloads the
weights for the models named on the command line. Set `WAN_EXTRAS="s2v animate"`
for the speech and animation requirement sets. Weights are large (tens of GB
per model), so download only what the job needs.

The Wan2.2 code touches CUDA as soon as it is imported, so on a machine with
no GPU `setup.sh` can only confirm the dependencies and `generate.py` will not
start at all. That is expected, not a broken install.

**No GPU (cloud sessions, laptops).** Use a rented GPU. With the Higgsfield
connector: `gpu_list_models` lists the open models it can host (Wan 2.2 T2V is
`wan-2-2-t2v-a14b`), `gpu_list_gpus` gives the hourly price, and `gpu_generate`
runs a prompt. A rented box bills by the second until it is stopped, so show
the user the hourly price and get a yes before renting, and stop the box when
the batch is done. For models the catalogue does not host, rent a box and run
`setup.sh` and `wan-generate.js` on it.

If neither exists, say so plainly and offer the hosted generators the user has
connected. Do not pretend a render happened.

**No GPU and no budget: a hosted Wan 2.2 Space.** Public Hugging Face Spaces run
Wan 2.2 image to video on free ZeroGPU hardware. A free account gets a few
minutes of GPU time a day, enough for three or four 3 second clips at 480 x 832.

```bash
python3 skills/wan-video/scripts/wan-hosted.py start.png "slow push in, the product keeps its exact shape" clip.mp4 3 4 42
python3 skills/wan-video/scripts/reel-music.py 15 music.wav   # original backing track, no samples
```

`wan-hosted.py` uploads the start frame, queues the job and downloads the mp4.
Set `WAN_SPACE` to use a different Space. Quota cost grows with seconds, steps
and frame size, so keep clips short; the Space returns the time until the quota
refills when it runs out. Always look at the frames before using a clip, since
the model can change the shape of a product.

### 3. Write the prompt

Read [references/prompting.md](references/prompting.md) before writing one. In
short: describe subject, setting, motion, camera, and light in plain sentences,
80 to 120 words, one continuous shot. Describe what moves. Wan cannot render
readable text, logos, or prices, so leave those for the edit.

### 4. Run it

```bash
node skills/wan-video/scripts/wan-generate.js --task <task> [options]
```

| Option | Meaning |
|---|---|
| `--orientation portrait` | 9:16 for reels and shorts (default is landscape) |
| `--quality 480` | faster drafts on the 14B models |
| `--seed 42` | repeatable output, change it to get a new take |
| `--frames 49` | shorter clip, must be 4n+1 |
| `--out file.mp4` | where to save (default `./wan-output/`) |
| `--dry-run` | print the exact `generate.py` command and stop |

The script reads the GPU count and VRAM, adds the memory-saving flags on cards
under 80 GB, switches to multi-GPU mode when there are several, and refuses to
start with a clear message when the code, weights, or GPU are missing. Anything
after `--` goes straight to `generate.py`.

Draft at low cost first (`ti2v`, or `--quality 480`), show the user, then
render the keeper at full quality with the same seed and prompt.

`animate` needs a preprocessing pass that turns the driving video and the
character image into a folder of pose, face, and mask files. The command is in
the Wan2.2 README under "Run Wan-Animate"; pass its output as `--src-root`.

### Running on an Apple Silicon Mac

A Mac has no NVIDIA card, so `generate.py` from the Wan2.2 repository does not
run there. The working route is ComfyUI with the TI2V-5B model:

```bash
bash skills/wan-video/scripts/setup-mac.sh        # installs to ~/wan-mac, about 18 GB
~/wan-mac/start-comfy.sh                          # then open http://127.0.0.1:8188
```

The script checks the chip, memory and free disk first and stops with a plain
reason if the Mac cannot run the model. With 24 GB of memory or more it
installs the full 5B model. With 16 to 23 GB it installs the compressed GGUF
build (Q5_K_M) and the ComfyUI-GGUF loader instead, because the full model does
not fit. Only the 5B model is installed: the 14B
models (T2V, I2V, S2V, Animate) need more memory than a laptop has. Expect
several minutes for a short 480p clip. The script has not been run on every
Mac, so confirm one finished clip before relying on it.

### 5. Deliver

Check the file exists and plays (`ffprobe`), look at a frame or two, then hand
over the path with the model, seed, and prompt used so the take can be
reproduced or varied.

### Talking presenter with lip sync (CPU, no GPU allowance)

When a person in the clip speaks, drive the mouth from the voice track:

```bash
mkdir -p ~/.cache/wan-video/lipsync && cd ~/.cache/wan-video/lipsync
curl -L -o wav2lip_gan.onnx https://huggingface.co/bluefoxcreation/Wav2lip-Onnx/resolve/main/wav2lip_gan.onnx
curl -L -o wav2lip.onnx https://huggingface.co/bluefoxcreation/Wav2lip-Onnx/resolve/main/wav2lip.onnx
curl -L -o gfpgan_1.4.onnx https://huggingface.co/facefusion/models-3.0.0/resolve/main/gfpgan_1.4.onnx
curl -L -o yunet.onnx https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx

python3 scripts/lipsync.py clip.mp4 voice.wav out.mp4 --hd   # 25 fps, 1080x1920, sharpened face
python3 scripts/lipsync-measure.py out.mp4 voice.wav          # lag must be within 40 ms
```

Needs `onnxruntime`, `opencv-python`, `numpy`, `scipy` and `ffmpeg`. The clip is looped back and
forth to cover the voice, so a 5 second Wan clip is enough for any sentence. Use clips where the
face looks at the camera; profile shots sync poorly.

**The base clip must show a calm face with closed lips.** Never prompt Wan for a person who is
talking or smiling when the clip will be lip synced: the clip's own mouth and smile fight the
driven mouth and the result looks doubled. Prompt for "lips gently closed, silent, calm
expression, blinks naturally, very small head nods". Always run the measure step before shipping.

## Product Catalogue

Product videos pull names, features, prices, and photos from a catalogue JSON
kept outside the repo (`$WAN_CATALOG`, default
`~/.claude/wan-video/tech-catalogue.json`).

```bash
node skills/wan-video/scripts/catalog.js extract catalogue.html   # saved catalogue page to JSON
node skills/wan-video/scripts/catalog.js find airdopes 141 --brand boAt
node skills/wan-video/scripts/catalog.js stats
```

If the JSON is missing, read the user's "The Tech Catalogue" artifact, save its
HTML to a file, and run `extract`. Each product has `brand`, `category`,
`name`, `mrp`, `image`, and `features`. Use the catalogue as the only source
for product facts: do not invent features, and put the MRP on screen in the
edit, taken from the JSON, not from memory.

## Examples

A product reel from the catalogue:

```bash
node skills/wan-video/scripts/catalog.js find "stone 350" --limit 1     # note the image URL
curl -sL "<image url>" -o stone-350.jpg
node skills/wan-video/scripts/wan-generate.js --task ti2v --image stone-350.jpg \
  --orientation portrait --seed 7 --out out/stone-350.mp4 \
  --prompt "A compact black wireless speaker sits on a wet concrete ledge at dusk. The camera pushes in slowly and arcs a little to the right. Fine rain beads on the fabric grille and catches a warm orange rim light from behind. Soft city lights blur in the background. The speaker stays perfectly still and sharp. Cinematic product commercial, shallow depth of field."
```

A text-only scene at draft quality:

```bash
node skills/wan-video/scripts/wan-generate.js --task t2v --quality 480 \
  --prompt "A runner crosses a suspension bridge at sunrise, seen from a drone that tracks alongside. Mist lifts off the river below. Warm backlight, long shadows, steady motion."
```

A presenter reading a script:

```bash
node skills/wan-video/scripts/wan-generate.js --task s2v --image host.jpg --audio voiceover.wav \
  --prompt "A friendly presenter talks to the camera in a bright studio, natural hand gestures, steady medium shot."
```

## Related Skills

- `video-editing` for cutting, captions, price overlays, and joining clips
- `fal-ai-media` for hosted models when no GPU route is available
- `remotion-video-creation` for text-heavy and data-driven video

## Provenance

Wraps <https://github.com/Wan-Video/Wan2.2> (Apache-2.0), pinned in
`scripts/setup.sh`. Model facts in this file come from that repo's README and
`wan/configs` at the pinned commit.
