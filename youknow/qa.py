"""Quality Review: measures the finished file, not the plan."""
import hashlib
import json
import re
import subprocess

from . import config
from .episode import load, validate
from .video import folder


def _run(*a):
    return subprocess.run(a, capture_output=True, text=True)


def _measure(d, v, *cmd):
    """The slow pass over every frame. Kept until the video file itself changes."""
    st, memo = v.stat(), d / "measured.json"
    key = f"{st.st_size}-{st.st_mtime_ns}-{hash_of(cmd)}"
    if memo.exists():
        m = json.loads(memo.read_text(encoding="utf-8"))
        if m["key"] == key:
            return m["log"]
    log = _run(*cmd).stderr
    if "LUFS" in log:           # never remember a failed measurement
        memo.write_text(json.dumps({"key": key, "log": log}), encoding="utf-8")
    return log


def hash_of(cmd):
    return hashlib.sha256(" ".join(cmd).encode()).hexdigest()[:12]


def check(eid):
    """-> {name: (ok, detail)}"""
    ep, cfg = load(eid), config()
    d = folder(ep)
    v = d / "video.mp4"
    r = {}
    bad = validate(ep)
    r["script and facts"] = (not bad, "; ".join(bad) or f"{len(ep['claims'])} claims verified, {len(ep['sources'])} sources")
    if not v.exists():
        r["video"] = (False, "not built")
        return r
    built = (d / "built_from.txt").read_text() if (d / "built_from.txt").exists() else ""
    r["up to date"] = (built == ep["_hash"], "matches script" if built == ep["_hash"] else "script changed since the video was built")
    p = json.loads(_run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(v)).stdout)
    vs = next(s for s in p["streams"] if s["codec_type"] == "video")
    au = next((s for s in p["streams"] if s["codec_type"] == "audio"), None)
    dur = float(p["format"]["duration"])
    mb = int(p["format"]["size"]) / 1e6
    r["length"] = (30 <= dur <= 90, f"{dur:.1f}s")
    r["format"] = (vs["width"] == 1080 and vs["height"] == 1920 and vs["codec_name"] == "h264" and vs["pix_fmt"] == "yuv420p",
                   f"{vs['width']}x{vs['height']} {vs['codec_name']} {vs['r_frame_rate']} fps, {mb:.1f} MB")
    r["audio track"] = (bool(au) and au["codec_name"] == "aac", au["codec_name"] if au else "none")
    drift = abs(float(vs["duration"]) - float(au["duration"])) if au else 99
    r["audio in sync"] = (drift < .12, f"{drift * 1000:.0f} ms length difference")
    log = _measure(d, v, "ffmpeg", "-hide_banner", "-i", str(v), "-af", "ebur128=peak=true,silencedetect=n=-45dB:d=1.6",
               "-vf", "scale=108:-1,blackdetect=d=0.3:pix_th=0.05,freezedetect=n=0.0001:d=6", "-f", "null", "-")
    tail = log[log.rfind("Summary:"):]
    lufs = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1))
    peak = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))
    want = cfg["audio"]["loudness"]
    r["loudness"] = (abs(lufs - want) <= 1.5 and peak <= -.5, f"{lufs} LUFS, peak {peak} dB")
    r["no dead air"] = ("silence_start" not in log, "none" if "silence_start" not in log else "silence over 1.6s")
    r["no black or frozen shots"] = ("black_start" not in log and "freeze_start" not in log,
                                     "none" if "black_start" not in log and "freeze_start" not in log else
                                     "; ".join(re.findall(r"(?:black|freeze)_start:\s*[\d.]+", log)))
    tl = json.loads((d / "timeline.json").read_text())
    gs = [g for b in tl["beats"] for g in b["groups"]]
    ends = [g["s"] for g in gs[1:]] + [tl["closeAt"]]     # a group stays up until the next one appears
    fast = max(len(" ".join(w["w"] for w in g["words"])) / max(.4, e - g["words"][0]["s"]) for g, e in zip(gs, ends))
    r["subtitles readable"] = (fast <= 26, f"fastest {fast:.0f} characters per second")
    r["cover"] = ((d / "cover.png").exists(), "cover.png")
    return r


def passed(eid):
    return all(ok for ok, _ in check(eid).values())
