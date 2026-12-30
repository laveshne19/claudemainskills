# Studio presenter with lip sync

House recipe for any reel where the avatar speaks (North 24 news, Nalanda product reels).

## Steps

1. **Studio still.** One 9:16 picture of the avatar in the set (news studio, shop counter, warehouse),
   seen from the knees up, face to camera, one hand held out towards empty space for graphics.
   Keep the empty space on the side the hand points to.
2. **Body clips.** Two or three 5 second Wan clips from that still (`wan-hosted.py`), each with a
   different small gesture. Prompt: she talks to camera, locked-off camera, no zoom. Avoid clips where
   she turns to profile or lifts the hand into the graphics area.
3. **Voice.** One wav per sentence group (`tts/say.py`), so graphics can be timed to each one.
4. **Lip sync.** `python3 lipsync.py <clip.mp4> <voice.wav> <out.mp4> --hd`
   - smooths the clip to 25 fps, loops it back and forth to cover the voice
   - Wav2Lip (ONNX, CPU) drives the mouth; each frame hears 80 ms before to 120 ms after
   - `--hd` enlarges to 1080x1920 and sharpens the face with GFPGAN (about 1 second a frame)
5. **Check.** `python3 measure.py <out.mp4> <voice.wav>` must report a lag within 40 ms.
   Never ship a talking clip that was not measured.
6. **Graphics.** Transparent overlay frames (Playwright) laid over the presenter video, panel placed
   above her open hand, captions at the bottom. See `/home/user/tools/north24/v3/`.

## Files

- `wav2lip_gan.onnx` from bluefoxcreation/Wav2lip-Onnx, `gfpgan_1.4.onnx` from facefusion/models-3.0.0,
  `yunet.onnx` from opencv/face_detection_yunet (all on Hugging Face).
- `lipsync_v1.py` is the first version (16 fps, mouth 80 ms early). Kept only for comparison.

## Limits

- The mouth is driven by sound, so it is right on timing but simpler than a real mouth.
- Works for a face looking at the camera. Profile shots sync poorly.

## Rule learned on 27 Dec 2026

The base clip must show a calm face with closed lips. A clip where she already smiles or "talks"
makes the driven mouth fight her own mouth, and the owner saw it as overlapping, wrong lip sync.
Prompt Wan for: lips gently closed, silent, calm expression, natural blinks, very small head nods.
Check consecutive frames up close (not spread-out stills) before sending any talking reel.
