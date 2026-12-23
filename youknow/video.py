"""Video Editor: turns an approved script into a finished vertical video."""
import json
import os
import shutil
import subprocess
import tempfile
import zlib
from pathlib import Path

import numpy as np

from . import OUT, ROOT, audio, config, voice
from .episode import find_cue, load, validate, words

SIGN_OFF = "Now {YouKnow.|you know.}"
MAX_CAPTION = 40      # characters per caption group (two lines on screen)


def groups(ws):
    """Split words into short caption groups: at punctuation, then into even halves."""
    clauses, cur = [], []
    for w in ws:
        cur.append(w)
        if w["w"][-1] in ".?!" or (w["w"][-1] in ",:;" and len(" ".join(x["w"] for x in cur)) > 12):
            clauses.append(cur)
            cur = []
    if cur:
        clauses.append(cur)
    out = []
    for c in clauses:
        total = len(" ".join(x["w"] for x in c))
        n = -(-total // MAX_CAPTION)
        part, used, cut = [], 0, 1
        for w in c:
            if part and cut < n and used + len(w["w"]) / 2 > total * cut / n:
                out.append(part)
                part, cut = [], cut + 1
            part.append(w)
            used += len(w["w"]) + 1
        out.append(part)
    return [{"s": g[0]["s"], "words": g} for g in out if g]


def qr_matrix(text):
    import segno
    return [[int(v) for v in row] for row in segno.make(text, error="h", micro=False, boost_error=False, version=2).matrix]


def qr_backup_numbers(text):
    """The real Reed-Solomon bytes for a version 2, level H code (16 data + 28 check)."""
    raw = text.encode("ascii")
    assert len(raw) <= 14, "message too long for this demo code"
    bits = "0100" + f"{len(raw):08b}" + "".join(f"{b:08b}" for b in raw) + "0000"
    data = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    # segno adds a zero byte before the usual EC/11 padding when the message ends on
    # a byte boundary. Copy it, so these are the numbers in the code on screen.
    data = (data + [0x00] + [0xEC, 0x11] * 8)[:16]
    exp, log, x = [0] * 512, [0] * 256, 1
    for i in range(255):
        exp[i], log[x] = x, i
        x = (x << 1) ^ (0x11D if x & 128 else 0)
    exp[255:510] = exp[:255]

    def mul(p, q):
        return exp[log[p] + log[q]] if p and q else 0
    gen = [1]
    for i in range(28):                       # gen *= (x + 2^i)
        gen = [p ^ mul(q, exp[i]) for p, q in zip(gen + [0], [0] + gen)]
    rem = data + [0] * 28
    for i in range(16):
        lead = rem[i]
        for j, c in enumerate(gen):
            rem[i + j] ^= mul(lead, c)
    return rem[16:]


def build_timeline(ep):
    """Speak the script, then time every picture to the words."""
    cfg = config()
    T, chunks, beats, fx = 0.12, [np.zeros(int(.12 * voice.SR), np.float32)], [], []
    for i, b in enumerate(ep["beats"]):
        a, ws = voice.speak(b["say"])
        gap = np.zeros(int((b.get("pause", cfg["voice"]["gap"])) * voice.SR), np.float32)
        start = 0.0 if i == 0 else T
        for w in ws:
            w["s"] += T
            w["e"] += T
        toks = words(b["say"])
        cues = {n: ws[find_cue(toks, ph)]["s"] - start for n, ph in (b.get("cues") or {}).items()}
        fx += [(start + c - .02, "pop") for n, c in cues.items() if n not in (b.get("quiet") or [])]
        if i and b.get("ground", "night") != ep["beats"][i - 1].get("ground", "night"):
            fx.append((start - .05, "swish"))
        sc = dict(b["scene"])
        if "qr_text" in sc:
            sc.update(m=qr_matrix(sc["qr_text"]), msg=sc["qr_text"], ecc=qr_backup_numbers(sc["qr_text"]))
        T += (len(a) + len(gap)) / voice.SR
        chunks += [a, gap]
        beats.append({"start": start, "end": T, "ground": b.get("ground", "night"), "text": b.get("text"),
                      "cite": b.get("cite"), "scene": sc, "cues": cues, "groups": groups(ws), "first": i == 0})
    a, ws = voice.speak(SIGN_OFF)
    lead = .25
    chunks += [np.zeros(int(lead * voice.SR), np.float32), a, np.zeros(int(1.0 * voice.SR), np.float32)]
    beats.append({"start": T, "end": T + lead + len(a) / voice.SR + 1.0, "ground": ep.get("end_ground", "night"),
                  "scene": {"type": "endcard"}, "cues": {}, "groups": []})
    fx.append((T + .5, "close"))
    dur = beats[-1]["end"]
    return {"fps": cfg["video"]["fps"], "duration": dur, "closeAt": T, "beats": beats}, np.concatenate(chunks), fx


def node(job):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(job, f)
    try:
        subprocess.run(["node", str(ROOT / "renderer" / "render.js"), f.name], check=True, cwd=ROOT / "renderer")
    finally:
        os.unlink(f.name)


def folder(ep):
    d = OUT / f"{ep['id']}-{ep['slug']}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def srt(tl):
    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    out, n = [], 1
    for b in tl["beats"]:
        for g in b["groups"]:
            out.append(f"{n}\n{ts(g['words'][0]['s'])} --> {ts(g['words'][-1]['e'])}\n{' '.join(w['w'] for w in g['words'])}\n")
            n += 1
    return "\n".join(out)


def stills(ep, tl, d):
    """Cover image plus a review sheet with three moments from every beat."""
    tmp = Path(tempfile.mkdtemp())
    c, shots = ep["cover"], []
    b = tl["beats"][c["beat"] - 1]
    shots.append({"t": b["start"] + (b["end"] - b["start"]) * c.get("at", .8), "file": str(d / "cover.png"), "opts": {"title": c["title"]}})
    k = 0
    for b in tl["beats"][:-1]:
        for f in (.18, .55, .95):
            shots.append({"t": b["start"] + (b["end"] - b["start"]) * f, "file": str(tmp / f"{k:03}.png")})
            k += 1
    b = tl["beats"][-1]
    shots.append({"t": b["end"] - .3, "file": str(tmp / f"{k:03}.png")})
    node({"timeline": tl, "stills": shots})
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp / "%03d.png"), "-vf",
                    "scale=270:-1,tile=6x4:padding=8:color=white", "-frames:v", "1", str(d / "sheet.jpg")], check=True)
    shutil.rmtree(tmp)


def produce(eid, draft=False):
    ep = load(eid)
    bad = validate(ep)
    if bad:
        raise SystemExit(f"{ep['id']} blocked by the script and fact-check gate:\n  - " + "\n  - ".join(bad))
    cfg, d = config(), folder(ep)
    tl, speech, fx = build_timeline(ep)
    (d / "timeline.json").write_text(json.dumps(tl))
    stills(ep, tl, d)
    if draft:
        return d, tl
    audio.mix(speech, fx, tl["duration"], ep.get("mood", "curious"), zlib.crc32(ep["id"].encode()),
              cfg["audio"]["music_db"], cfg["audio"]["loudness"], d / "audio.wav")
    node({"timeline": tl, "workers": cfg["video"]["workers"], "out": str(d / "silent.mp4")})
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(d / "silent.mp4"), "-i", str(d / "audio.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{tl['duration']:.3f}",
                    "-movflags", "+faststart", str(d / "video.mp4")], check=True)
    (d / "silent.mp4").unlink()
    (d / "audio.wav").unlink()
    (d / "subtitles.srt").write_text(srt(tl), encoding="utf-8")
    (d / "built_from.txt").write_text(ep["_hash"])
    return d, tl
