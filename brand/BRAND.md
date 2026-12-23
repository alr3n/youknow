# YouKnow brand

**Promise:** The fact, plus the part everyone leaves out.
**Sign-off, every video:** "Now YouKnow."

**The mark.** A ring with a gap. The gap is what you don't know yet. In each video it sits top left and closes as the video plays, then snaps shut on the sign-off. Never close the ring in the logo or profile picture.

**Color**

| Name | Hex | Use |
|---|---|---|
| Night | `#221A5E` | Main background, and all text on light grounds |
| Gold | `#FFC22E` | Second background, highlights on Night |
| Lilac | `#B9A8FF` | Third background: mind, math, "same thing, other side" |
| Coral | `#FF5A4F` | The one thing to look at. One use per scene |
| Sky | `#6FC3FF` | Water, air, Earth |
| White | `#FFFFFF` | Text on Night, paper |

**Type.** Bricolage Grotesque for headlines and subtitles, Atkinson Hyperlegible Next for sources and small notes. Both are open source and sit in `renderer/fonts/`.

**Layout.** Everything aligns to the left edge at x 84. Ring y 236, headline y 318, drawing y 560 to 1270, subtitles y 1318. Below 1460 stays empty because Facebook puts its caption and buttons there.

**Voice.** A smart friend who checked. Curious, plain, a little dry. We say "about", "one study", "nobody's sure" when that is the truth.

**We never** say "mind-blowing" or "scientists baffled", show a drawing that isn't to scale without saying so, or hide how small a study was.

**Files:** `profile.png` (1080 square), `cover.png` (1640 x 720), `logo-on-light.png`, `logo-on-dark.png`, `mark.svg`. Rebuild with `node tools/brand.js`.
