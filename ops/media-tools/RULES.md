# Standing rules from the owner

## MuAPI (api.muapi.ai): FREE MODELS ONLY (owner, 29 Dec 2026, repeated firmly the same day)
- Use only models whose price is zero. Act as if the account had no credits at all. Never spend credits on video, photo,
  audio, lip sync, posting or anything else.
- Before any MuAPI call, read the model's `cost` in `GET https://api.muapi.ai/api/v1/models` (public) and, for models with
  dynamic pricing, `POST /api/v1/models/<model>/estimate-cost`. Call the model only if both are 0.
- If no free model can do the job, do not use a paid one. Use the other free routes (Wan demo allowance, local tools,
  Composio posting) and tell the owner what could not be done.
- History: on 29 Dec the owner first said free only, then wrote that pennies were fine, and 0.58 USD was spent (lip sync
  0.55, LinkedIn post 0.02, YouTube check 0.01). The owner then said clearly: free only. That is the rule.
- Auth: header `Authorization: Bearer <key>` on host `api.muapi.ai` (the session proxy adds the key; send a placeholder).
