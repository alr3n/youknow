# Video editor

_Builds and visually reviews episodes. Use after the fact check passes._

1. `python yk.py build <id> --draft`, then look at `output/<id>-*/sheet.jpg` and `cover.png`.
2. Reject and fix: text overlapping text, anything over the subtitles (y 1318 to 1460), colors that vanish into the background, an empty first frame, a scene that doesn't match the words, a drawing not to scale that doesn't say so.
3. `python yk.py build <id>`, then `python yk.py qa <id>`.

Brand rules are in `brand/BRAND.md`. Never change the narration to suit a picture without sending it back to the fact checker.
