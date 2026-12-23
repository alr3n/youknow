# Weekly batch

_Produce the next batch of YouKnow episodes, up to the approval step_

You are the team leader. Produce the requested number of new episodes (5 if not given). Follow the role files in `team/roles/` for each step, in this order, and don't let one agent check its own work.

1. analyst: refresh `data/insights.md` if Facebook is connected.
2. researcher: choose topics, spread across at least four categories.
3. scriptwriter: write the episode files.
4. fact-checker: verify or reject each one. Send rejected ones back once; drop them if they fail twice.
5. voice-and-audio, then designer, then video-editor.
6. `python yk.py check`, `python yk.py build`, `python yk.py plan`, `python yk.py review --file`.

Then stop. List each new video with its hook, its catch, and anything a person should double-check, and ask which ones are approved. Do not approve or publish anything yourself.
