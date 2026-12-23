"""Analytics Manager: pulls numbers, says what works, and feeds it back into topic choice."""
import csv
import json
import statistics as st
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from . import ROOT, store
from .episode import load
from .facebook import FacebookError, call, creds, whoami

FILE = ROOT / "data" / "metrics.csv"
COLS = ["date", "id", "plays", "avg_watch_s", "length_s", "watched_pct", "reactions", "comments", "shares", "new_follows", "followers"]
WANT = ["blue_reels_play_count", "post_video_avg_time_watched", "post_video_followers", "post_video_social_actions"]


def _num(d, *names):
    for n in names:
        if isinstance(d.get(n), (int, float)):
            return d[n]
    return 0


def pull(now=None):
    page, token = creds()
    now = now or datetime.now(timezone.utc)
    followers = whoami().get("followers_count", "")
    rows, out = [r for r in store.read() if r["video_id"] and r["status"] == "scheduled"], []
    for r in rows:
        if datetime.fromisoformat(r["publish_at"]) > now:
            continue
        got = {}
        for m in WANT:      # one at a time: a metric Meta retires must not lose the others
            try:
                for d in call("GET", f"{r['video_id']}/video_insights", token, params={"metric": m}).get("data", []):
                    got[d["name"]] = d["values"][0]["value"]
            except FacebookError as e:
                print(f"  {r['id']}: {m} not available ({e})")
        soc = got.get("post_video_social_actions") or {}
        try:
            length = json.loads((ROOT / "output" / f"{r['id']}-{load(r['id'])['slug']}" / "timeline.json").read_text())["duration"]
        except OSError:
            length = 0
        try:
            n = call("GET", r["video_id"], token, params={"fields": "length,likes.summary(true).limit(0),comments.summary(true).limit(0)"})
        except FacebookError:
            n = {}
        length = n.get("length") or length
        avg = _num(got, "post_video_avg_time_watched") / 1000
        out.append({"date": now.date().isoformat(), "id": r["id"], "plays": _num(got, "blue_reels_play_count"),
                    "avg_watch_s": round(avg, 1), "length_s": round(length, 1),
                    "watched_pct": round(100 * avg / length, 1) if length else 0,
                    "reactions": n.get("likes", {}).get("summary", {}).get("total_count", 0),
                    "comments": n.get("comments", {}).get("summary", {}).get("total_count", 0),
                    "shares": _num(soc, "SHARE", "share"), "new_follows": _num(got, "post_video_followers"), "followers": followers})
    old = []
    if FILE.exists():
        with FILE.open(newline="", encoding="utf-8") as f:
            old = [x for x in csv.DictReader(f) if x["date"] != now.date().isoformat()]
    with FILE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(old + out)
    return out


def score(m):
    """How well a video held people and travelled. Rates, so an older video gets no head start."""
    plays = max(1.0, float(m["plays"]))
    per_k = 1000 / plays
    return (float(m["watched_pct"]) + 4 * float(m["shares"]) * per_k + 2 * float(m["comments"]) * per_k
            + 6 * float(m["new_follows"]) * per_k)


def report(min_plays=200):
    """Write data/insights.md, which the Researcher reads before picking topics."""
    latest = {}
    if FILE.exists():
        with FILE.open(newline="", encoding="utf-8") as f:
            for m in csv.DictReader(f):
                latest[m["id"]] = m
    solid = {i: m for i, m in latest.items() if float(m["plays"]) >= min_plays}
    L = ["# What the numbers say", ""]
    if len(solid) < 5:
        L += [f"Only {len(solid)} videos have {min_plays}+ plays. That is too few to trust a pattern, so keep the topic mix even for now."]
    else:
        ranked = sorted(solid, key=lambda i: -score(solid[i]))
        mid = st.median(score(m) for m in solid.values())
        L += ["| Video | Category | Plays | Watched | Shares | Score |", "|---|---|---|---|---|---|"]
        cats = defaultdict(list)
        for i in ranked:
            m, ep = solid[i], load(i)
            cats[ep["category"]].append(score(m))
            L.append(f"| {ep['title']} | {ep['category']} | {float(m['plays']):.0f} | {m['watched_pct']}% | {m['shares']} | {score(m):.0f} |")
        L += ["", "## Make more of", ""] + [f"- {c} ({len(v)} videos, median score {st.median(v):.0f} against {mid:.0f} overall)"
                                          for c, v in cats.items() if len(v) >= 2 and st.median(v) > mid] + ["", "## Study these hooks", ""]
        L += [f"- {load(i)['hook']}" for i in ranked[:3]]
        L += ["", "## Weak openings to avoid", ""] + [f"- {load(i)['hook']} (people watched {solid[i]['watched_pct']}%)" for i in ranked[-2:]]
    text = "\n".join(L) + "\n"
    (ROOT / "data" / "insights.md").write_text(text, encoding="utf-8")
    return text
