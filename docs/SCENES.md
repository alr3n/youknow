# Scenes you can use

Set `scene: {type: ...}` on a beat. `cues` tie a moment in the drawing to a spoken phrase. A cue called `text` delays the headline. List a cue under `quiet` to skip its sound.

| Scene | Moments (cues) | Options | Used in |
|---|---|---|---|
| `finger` | a, cut, go | dur, nerve, two, v, w, water, x | yk002 |
| `marbles` | dry, pct, wet | - | yk002 |
| `versus` | - | a, b | yk002 |
| `glow` | five, lit | camera, dur, five, from, to | yk006 |
| `photons` | - | - | yk006 |
| `thousand` | one | - | yk006 |
| `day_curve` | low, peak | - | yk006 |
| `rooms` | go, stop | simple | yk005 |
| `scenes_filed` | door | - | yk005 |
| `four_tests` | go | - | yk005 |
| `busy_mind` | load, trip | n | yk005 |
| `qr` | a, corners, cover | corners, damage, held | yk007 |
| `qr_parts` | extra, msg | - | yk007 |
| `lost_points` | lose, redraw | - | yk007 |
| `digits` | fake, nine, one, real | fake, real | yk008 |
| `growth` | go | - | yk008 |
| `log_book` | worn | - | yk008 |
| `venus_orbit` | go, stop | from, to | yk001 |
| `earth_day` | extra | - | yk001 |
| `two_days` | a, b, c | - | yk001 |
| `nemo_map` | found, land | search | yk003 |
| `nemo_height` | across, up | - | yk003 |
| `nemo_grave` | count, mir | held, label | yk003 |
| `two_sticks` | angle, bend, stick | angle, curved, one | yk004 |
| `fifty` | times, total | - | yk004 |
| `estimate` | range | - | yk004 |
| `sea_level` | a, b | - | yk010 |
| `bulge` | a, b, gap, spin | done, gap, mountains | yk010 |
| `three_peaks` | - | - | yk010 |
| `base_to_peak` | a | - | yk010 |
| `spectrum` | lines | - | yk009 |
| `star_mix` | switch | after, held | yk009 |
| `thesis` | quote | - | yk009 |
| `years` | a, b | a, b | yk009 |

## Reusable for new topics

`versus` (two studies that disagree), `years` (two dates on a line), `four_tests`, `busy_mind`, `scenes_filed`, `digits`, `growth` and `star_mix` are not tied to one topic.

## Writing a new one

Add a file to `renderer/scenes/`. It is picked up automatically.

```js
// t: seconds into the beat, d: beat length, p: options, at('name', fallback): cue time, G: ground colors
scene('my_scene', (t, d, p, at, G) => circ(540, 900, 200 * pop(t, at('go', .3)), G.hi));
```

Return an SVG string on a 1080 x 1920 canvas and keep the drawing between y 560 and 1270. It must depend only on `t`, never on random numbers or the clock, or frames will flicker. Helpers are at the top of `renderer/lib.js`.
