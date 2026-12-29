# Standing rules from the owner

## MuAPI (api.muapi.ai): free models only (owner, 29 Dec 2026)
- Use only models whose price is zero. Never spend credits on video, photo, audio or any other generation.
- Before every MuAPI call, read the model's `cost` in `GET https://api.muapi.ai/api/v1/models` (public, no key).
  Call it only if `cost` is 0. If a model has `dynamic_pricing` or an `estimate_endpoint`, check the estimate is 0 too.
- If no free model can do the job, do not use a paid one. Use the other free routes (Wan demo, local tools) and tell the owner.
- On 29 Dec 2026 the public list had 984 models and only five at zero cost: add-image-watermark, add-video-watermark,
  gemini-omni-character, gemini-omni-audio, suno-voice-clone. None of them generates video or photos.
- The key must be saved as a network secret for host `api.muapi.ai`, header `x-api-key`, value the bare key.
