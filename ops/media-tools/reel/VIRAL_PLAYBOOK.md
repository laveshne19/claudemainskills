# Reel playbook (from boAt's own Instagram data, 25 Dec)

What the numbers showed on boat.nirvana and its tagged creator reels (last 3 months):
- Polished product reels with feature lists: 16k to 56k views each, even on a brand with millions of followers.
- Person-led reels with one relatable idea: 473k (creator, power bank, "deadlines don't wait"), 1.3M (creator, "your time is precious" value framing), 3.8M (creator, power bank as a "toxic relationship" joke).
- Participation reels: 3.9M (giveaway, spot the boat), 6.4M ("sign the petition and we make this").
- All top reels use original audio: a person talking. None is a slideshow with background music.

Rules for our reels from now on:
1. One idea per reel. No feature list in the body. Features go on one end card only.
2. A person on screen in the first second, with a hook line said out loud AND as plain white text with black outline.
3. Hook comes from a real-life situation the product fixes (phone dies on a train, earbuds fall in the gym, meeting notes lost), not from a spec.
4. 12 to 25 seconds. Hard cuts. Captions 3 to 5 words per line, inside the safe band (220px top, 500px bottom, 180px sides).
5. End: product, price, MRP, real discount, "DM for dealer rates", WhatsApp <WHATSAPP_NUMBER>.
6. Formats to rotate: (a) reaction then demo hard cut, (b) problem then fix, (c) "3 things" list, (d) dealer/wholesale angle from the counter or warehouse.
7. Honesty: the presenter is an actor in a usage scene, never a customer giving a review. No invented reviews, numbers, offers or urgency.
8. Product must stay true to the official photo. Search official photos with /home/user/tools/img/find_images.py (brand store first), Apify Google Images as backup.

## Making the presenter look real (from the realistic-ugc-video skill, advice only)
- Scene image prompt: phone-camera look, ordinary room light from a window plus a lamp, visible skin texture, a few small imperfections, background in focus and a little untidy. No studio lighting, no beauty filter.
- Hands are the biggest giveaway. Frame head and shoulders, or keep hands still and holding the product. Do not ask Wan for finger gestures.
- Movement prompt: small natural moves only: a blink, a slight head tilt, a small nod, a smile, a glance at the product then back to the lens.
- That skill's own pipeline uses paid services (Kling through Segmind, Gemini image key). We do not have those. Use Canva for the scene image and Wan 2.2 for the motion, and follow only its prompting advice.

## Speaking presenter without new Wan clips (added 28 Dec)
- /home/user/tools/reel/presenter/calm_studio.mp4 is avatar C in a studio with a calm, closed-mouth face.
- Make her say the hook: python3 /home/user/tools/lipsync/lipsync.py calm_studio.mp4 hook.wav out.mp4 --hd,
  then crop=620:1075:0:330 and tpad start 0.2 s, and use it as a "clip" scene with speed 1.0
  (the builder starts the voice 0.2 s into each scene). Measure with lipsync/measure.py.
- Dark products on white need a darkness key for the cut-out (alpha from min channel), not the border flood fill.
