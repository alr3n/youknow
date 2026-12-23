# Rules for anyone, or any assistant, working on YouKnow

An automated studio for short educational Facebook Reels. Promise: the fact, plus the part everyone leaves out.

- Everything runs through `python yk.py` (see `--help`). Settings: `config.yaml`. One episode = one file in `episodes/`.
- `team/week.md` makes new episodes up to approval. `team/publish.md` schedules approved ones. Each job is described in `team/roles/`.
- Only the person approves videos. Never run `approve`, never set `auto_approve: true`, unless they ask for it in this conversation.
- Never mark a claim `verified` from memory or from a search summary. Open the source.
- Never print, commit or paste the Facebook token. It lives in `.env` or in a secret store.
- After changing code run `python -m pytest -q`. After changing a scene, run `python yk.py build <id> --draft` and look at the sheet.
- `data/calendar.csv` records what was sent to Facebook. Don't edit `video_id` or `status` by hand: it is what prevents double posts.
