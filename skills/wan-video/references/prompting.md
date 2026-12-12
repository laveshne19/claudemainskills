# Writing Prompts for Wan2.2

Wan follows long, concrete descriptions much better than short tags. A good
prompt is a paragraph that a camera operator could shoot from.

## The five parts

1. **Subject.** What it is, what it is made of, colour, finish, size in frame.
2. **Setting.** Where it is, time of day, what is around and behind it.
3. **Motion.** What moves and how fast. If nothing is said, Wan adds motion of its own.
4. **Camera.** One move only: push in, pull back, orbit, tilt, tracking, or locked off.
5. **Light and look.** Key light direction, rim light, colour mood, lens feel.

Write 80 to 120 words in plain sentences. Describe one continuous shot of about
five seconds. Cuts, time jumps, and "then" chains do not work inside one clip;
make them separate clips.

## What Wan does badly

- Readable text, logos, UI, and prices. Keep them out of the prompt and add them in the edit.
- Exact product geometry from text. Start from the product photo.
- Several things happening in sequence. One action per clip.
- Fast camera moves around a detailed object. Slow moves keep the object stable.

The models already carry a built-in negative prompt for common defects, so there
is no need to add "no blur, no extra fingers" style lists.

## Image-to-video

The image is the first frame, so the prompt should describe what changes, not
what is already visible. Name the subject briefly, then spend the words on
motion, camera, and light. Add "the product stays perfectly still and sharp"
(or the equivalent) when the object must not deform. The output keeps the
aspect ratio of the image, so crop the image to the shape you want first.

Catalogue photos are usually on plain white. Two ways to use them:

- Keep the studio look: slow turntable or push in, soft reflections, clean background.
- Composite first: place the product on a generated scene with an image model,
  then animate that image. This gives lifestyle shots without the product changing shape.

## Shot recipes for consumer electronics

| Product type | Shot that works | Motion to ask for |
|---|---|---|
| Earbuds and case | Macro on a dark reflective surface | Case lid opens, slow push in, light sweep across the gloss |
| Smartwatch | Three-quarter view on a wrist or a stand | Slow orbit, screen glow, shallow depth of field |
| Headphones | Floating or on a stand against a gradient | Gentle rotation, rim light tracing the headband |
| Speaker | On a ledge, table, or poolside | Camera arc, water beads or dust in the light, subtle cone pulse |
| Soundbar | Under a TV in a dim living room | Lateral slide along the bar, light from the screen flickers |
| Power bank, charger, cable | Top-down flat lay | Hand places a phone, slow pull back, clean daylight |
| Bags and sleeves | On a desk or over a shoulder | Hand unzips, laptop slides out, soft window light |

## Speech-to-video

Give a front-facing, well-lit portrait with the mouth closed and visible. Use
clean speech audio with no music bed. The prompt sets the scene and the manner
(calm, energetic, gesturing), not the words.

## Iterating

Change one thing per take. Keep the seed to compare prompt changes, or keep the
prompt and change the seed for a new take of the same idea. Record the seed and
prompt with every clip that gets delivered.
