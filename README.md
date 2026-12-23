# YouKnow

A small video studio for a Facebook Page. Each video gives a fact, plus the part everyone leaves out.

**One file in, one finished Reel out.** You write an episode file, by hand or with an AI assistant. The studio checks the facts are sourced, speaks it, draws it, edits it, measures the quality, waits for your approval and schedules it on Facebook.

## Start here

You need Python 3.10 or newer, [Node.js](https://nodejs.org) and [FFmpeg](https://ffmpeg.org/download.html). In the project folder:

```bash
pip install -r requirements.txt
```

```bash
npm install && npx playwright install chromium
```

```bash
python yk.py setup
```

Setup downloads the voice once (about 340 MB) and shows the calendar. To publish, follow [docs/FACEBOOK_SETUP.md](docs/FACEBOOK_SETUP.md).

## Your week

1. Ask your AI assistant to read `team/RULES.md` and follow `team/week.md`. It researches, writes, fact-checks and builds new videos, then stops.
2. Run `python yk.py review`. Watch each one, open a source or two, press Approve or Reject.
3. Run `python yk.py push`.
4. Reply to comments. `python yk.py stats` shows what worked, and the next batch reads it.

## The production line

| Step | Who | What does the work | Files |
|---|---|---|---|
| Topics and sources | `researcher` | AI assistant | `data/backlog.yaml` |
| Script, visual direction, editing cues | `scriptwriter` | AI assistant | `episodes/*.yaml` |
| Fact check, can block a video | `fact-checker` | AI assistant, then rules in `episode.py` | `claims:` in each episode, `data/sources_opened.yaml` |
| Narration | `voice-and-audio` | Kokoro, runs on your computer | `youknow/voice.py` |
| Music, effects, loudness | `voice-and-audio` | Synthesised, so nobody can claim it | `youknow/audio.py` |
| Drawing and editing | `video-editor` | Chromium and FFmpeg | `renderer/`, `docs/SCENES.md` |
| Covers and brand | `designer` | Same renderer | `brand/` |
| Quality check, 11 measurements | code | FFmpeg | `youknow/qa.py` |
| **Approval** | **you** | Review desk | `data/calendar.csv` |
| Publishing | `social-manager` | Meta's official Graph API | `youknow/facebook.py` |
| Results | `analyst` | Meta insights | `data/metrics.csv`, `data/insights.md` |

`python yk.py --help` lists every command. Settings are in `config.yaml`. The calendar and metrics open in Excel or Google Sheets.

### What an episode holds
Topic, hook, sources, claims, script, on-screen text, which drawing appears when, cover, caption and hashtags, all in one file. Copy an existing one to start. Under `cues`, the words on the right are spoken words, and the drawing reacts exactly when they are said. `{225|two hundred twenty-five}` shows the first part and says the second.

### Safety rules in the code
- No approval, no publishing. If the script changes after you approve it, the approval is void.
- A video is marked before it uploads, so a crash can't cause a double post.
- Every video is labelled as AI-made and says so in the caption.
- `auto_approve` is off. Even switched on, it only works after you have approved 10 videos yourself.

## What it costs

| Need | Chosen | Cost | Why, and what I passed over |
|---|---|---|---|
| Writing and research | Your AI assistant subscription | Your plan | Nothing here calls a paid API |
| Voice | Kokoro (open source) | Free | Runs offline. ElevenLabs sounds richer, but its free tier is small and not for commercial use, as far as I know |
| Pictures and editing | SVG, Chromium, FFmpeg | Free | Exact, original and repeatable. Canva Free is fine for one-off posts but can't be automated for this |
| Automation | Python plus Facebook's own scheduler | Free | n8n is good, but needs a computer that is always on, or its paid cloud |
| Calendar and analytics | CSV files | Free | Google Sheets opens them. A live link would add a login for no gain |
| Daily run (optional) | GitHub Actions | Free allowance on private repositories | A typical daily run should fit |

## How many videos a day

The default is three on launch day, then one a day. The machine can render three in about four minutes. The limit is you: checking a script properly takes time, and a thin video hurts the Page. To go to three a day, set `ramp: [3]` in `config.yaml`.

## Tests

```bash
python -m pytest -q
```

Money: [docs/MONETIZATION.md](docs/MONETIZATION.md). Look and voice: [brand/BRAND.md](brand/BRAND.md).
