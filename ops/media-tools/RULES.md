# Standing rules from the owner

## MuAPI (api.muapi.ai): free or very cheap models only (owner, 29 Dec 2026)
- First message that day: free models only. Later the same day the owner widened it: models that are free or cost
  "just pennies" may be used, and every video and picture must come out right.
- So: always ask the price first (`POST /api/v1/models/<model>/estimate-cost` with the real inputs), pick the cheapest model
  that does the job properly, and keep one finished reel under about 0.60 USD in total. Never run the expensive models
  (anything quoted above 1 USD a run) without asking the owner first.
- Log every paid run in /home/user/tools/muapi/spend.log and tell the owner what was spent.
- Auth: header `Authorization: Bearer <key>` on host `api.muapi.ai` (the session proxy adds the key; send a placeholder).
  Results come from `cdn.muapi.ai`. Balance: `GET /api/v1/account/balance`.
- Lip sync: `sync-lipsync` (about 0.013 USD a second of video) through /home/user/tools/muapi/lipsync_muapi.py.
