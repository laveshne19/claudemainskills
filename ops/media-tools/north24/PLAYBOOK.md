# North 24 content playbook

Standing rules for every North 24 video, meme and poster. Read this before making anything for the channel.

## What works (measured, 27 Dec 2026)

- decode_indianpolitics, Chandigarh result meme: 12 seconds, 483,691 plays in a day.
  One idea, a results board, one bold line on top, trending music. No presenter.
- snnubbo skit reel: 31 seconds, 645,982 plays, 18,705 comments. Dialogue-led, no caption needed.
- Lesson: the short meme with big numbers beats the long explainer for reach. The presenter
  explainer is for trust and for the website, not for reach.

## Formats, in order of reach

1. **Number meme reel, 10 to 15 seconds.** One comparison (14 to 2, then the full board).
   Template: `meme/meme.html`. White caption bar on top, giant number, board, end line, logo.
2. **Result or news poster, 1080x1350.** Headline with the number in it, bars, three fact pills,
   time stamp and source. Template: `meme/poster.html`.
3. **Presenter explainer, 45 to 60 seconds.** Studio presenter with lip sync and pop-up results.
   Template: `v3/`. Follow `/home/user/tools/lipsync/README.md` exactly.

Post order for a hot story: poster first (minutes), meme reel next, presenter explainer last.

## Rules that do not bend

- Only real, sourced figures. Show the time and the source on every piece.
- A claim not on the North 24 page needs two outlets, and gets "as per media reports".
- No invented quotes in anyone's mouth, no fake screenshots, no look-alikes of real people.
  Jokes come from the numbers and the situation, never from a made-up statement.
- Neutral towards parties: the same tone whoever wins or loses.
- Music: only tracks made here. Instagram's trending audio can only be added by hand in the app
  when posting, so tell the owner which reels would benefit from it.
- Never post North 24 content on the Nalanda account.

## Lip sync rule

Base clip must be a calm face with closed lips. Measure the sync on the finished file and look at
consecutive frames up close before sending. See `/home/user/tools/lipsync/README.md`.

## Reading other accounts

A public reel can be read through Composio's GetAnyAPI (`GETANYAPI_GET_INSTAGRAM_POST`), about
$0.0003 each: plays, comments, length, caption, music. Use it on links the owner shares, and say
what it cost. Do not run it in bulk without asking.

## Accounts (checked 28 Dec 2026)

- Facebook: Composio account `facebook_percur-jayesh` manages three Pages. North 24 is **North24.in**, page id
  `1573911309140725`. The same sign-in also manages Nalanda Enterprises (`104877041658614`) and gogadget.co.in
  (`566023523256932`): always pass the page id explicitly and never post North 24 content to the others.
- Instagram: no North 24 account is connected. Every Composio Instagram connection, including the one aliased
  "north24", resolves to `nalanda_enterprises`. Check `user_info.username` before any North 24 Instagram post.
- Website: `POST https://north24.in/desk/api/media` with the `X-Desk-Key` network secret (not saved as of 28 Dec).
- First Facebook post: alliance at 18 poster, post id `1573911309140725_122093812893612484`.

## Election figures (28 Dec 2026)

Agreed by all outlets: BJP 17, Akali Dal 1, alliance 18, majority mark 18, turnout 75%.
Disputed: Congress 12 or 13, AAP 2 or 3, independents. Do not publish the disputed numbers, and hold the
"14 to 2" meme and the explainer reels, until North 24's page or the official result settles them.

## Regular posting recipe (set up 28 Dec 2026)

Tools in `/home/user/tools/north24/card/`:
- `python3 feed.py 30` lists the latest English stories from https://north24.in/en/rss.xml.
- `node card.js spec.json OUT` makes OUT.jpg (1080x1350) and OUT_story.jpg (1080x1920).
  spec: {"tag", "headline", "sub", "dateline"}.
- `node reel.js spec.json OUT.mp4` makes a 12 to 13 second animated headline reel with an original bed.
  spec: {"tag", "headline" (short), "sub", "dateline", and optional "big" + "big_label" for one key number}.
- Log every post in `/home/user/reels/north24/posted/log.jsonl` and never repeat a slug.

Accounts: Instagram `instagram_thrive-begrim` (must resolve to `north24_official`), Facebook
`facebook_percur-jayesh` with page_id `1573911309140725`. YouTube `youtube_amble-boa` is the channel "North24 news" (id UCiY06B5MM7murnqE-t8jn-Q, confirmed 28 Dec from the connection record). Uploads failed on 28 Dec because the shared daily upload quota of the connector was used up; try once per reel run. Old note: channel not yet
verified (API quota was exhausted on 28 Dec); verify the channel name before the first upload.
LinkedIn `linkedin_ental-rach` is the owner's personal profile and has no company page access: do not
post news there.

Story choice: prefer Chandigarh, Punjab, Haryana, Himachal, J&K, Delhi, then big national stories.
Skip deaths of private individuals, suicides, crime against named private people, and anything where the
headline is an unproven allegation against a named person. Every word on the card comes from the
North 24 article's own headline and summary; add nothing.

## Presenter news reel (added 28 Dec 2026): the main video format

`python3 /home/user/tools/north24/presenter/build.py spec.json OUT.mp4` makes a 25 to 35 second reel of the
presenter speaking the report with lip sync, pop-up panels, captions and a lower third. About 15 minutes.
spec: {"tag","strap","dateline","lines":[{"say","title","body","big"?,"cap"}, ..., {"say","end":true,"cap"}]}.
Five lines: a question hook, the fact, the rule or number, the reason, then "follow North twenty four".
Spell numbers and dates in words in "say". Every line comes from the article. Then run
`python3 /home/user/tools/lipsync/measure.py OUT.mp4 OUT.mp4.voice.wav` (lag within 40 ms) and look at a frame sheet.
Needs the voice tool in the scratchpad tts folder and /home/user/tools/lipsync models; if either is missing,
fall back to card/reel.js and say so.

## Standing rule: MuAPI free models only
Read /home/user/tools/RULES.md before any MuAPI call. Only zero-cost models, never spend credits (owner, 29 Dec 2026).

## Light studio presenter reel (added 29 Dec 2026)
`python3 /home/user/tools/north24/presenter2/build.py spec.json OUT.mp4` (about 8 minutes).
- Bright studio, the presenter changes pose and camera framing on every line (`move`: "point" or "screen"), and the wall
  screen behind her shows that line's panel. Light lower third with a running "More news" ticker of real North 24 headlines.
- spec: {"tag","strap","dateline","ticker":[3 or 4 other safe headlines],"lines":[{"say","kick","title","body","big"?,"cap","move"}, ..., {"say","end":true,"cap"}]}.
- Lip sync runs on MuAPI `sync-lipsync` (about 0.40 USD for a 27 second reel, capped at 0.60 by MU_CAP). If that fails it
  falls back to the free local tool. `LIPSYNC=local` forces the free one.
- New movement clips: animate presenter2/start.png with the Wan demo, static camera, lips closed, add to MOVES in build.py.
  Clips where she talks or turns her head away do not work.

## Posting through MuAPI (added 29 Dec 2026)
The owner connected accounts inside MuAPI. `GET https://api.muapi.ai/social/accounts` lists them.
- YouTube "North24 news": account_id 2369, `POST /api/v1/youtube-publish` {account_id, media_url, title, description, tags, privacy "public", category_id "25"} (0.01 USD).
- LinkedIn page "North 24 news": account_id 2372, `POST /api/v1/linkedin-publish` {account_id, media_url, caption} (0.02 USD).
  Never use 2371: that is the owner's personal profile.
- Instagram north24_official: account_id 2370 (0.02 USD). Composio already posts there for free, so use Composio first.
- media_url is the staged public file address. Poll `GET /api/v1/predictions/<request_id>/result` until status is completed;
  the post link is in outputs. Log each paid call in /home/user/tools/muapi/spend.log.

## Photo news card, big-channel style (added 29 Dec 2026)
`node /home/user/tools/north24/card2/card.js spec.json OUT` -> OUT.jpg (1080x1350) and OUT_story.jpg.
spec: {"photo": local file, "tag", "kicker" (yellow line), "headline" (white line), "credit"}. Hindi works (Mukta font).
- Photo: only the article's own picture (the og:image on its north24.in page), downloaded from north24.in/media/.
  Copy the credit from the page's figcaption (name and licence) into "credit". Never use another outlet's photo.
- If the article's picture is a generic library image that has nothing to do with the story, use the text card (card/card.js).
- Hindi headline and description: the same slug under https://north24.in/hi/<slug>/.

## Two chats post to the same accounts (added 30 Dec 2026)
The North 24 website chat also posts reels to North 24 Instagram, Facebook and YouTube, and its posts are not in
posted/log.jsonl. Before picking a story, read the recent Instagram media list (INSTAGRAM_GET_IG_USER_MEDIA, account
instagram_thrive-begrim, limit 15, fields id,caption,timestamp) and skip any story or same-day event already there.
On 30 Dec it covered the Himachal snowfall and the Delhi cold wave: skip other stories on those two events that day.
