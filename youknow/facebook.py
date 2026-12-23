"""Social Media Manager: publishes Reels to one Facebook Page with the official Graph API.

Facebook holds the schedule, so nothing of ours has to be running when a video goes live.
Flow (Meta's Reels Publishing API): start -> send file -> finish with video_state.
"""
import json
import os
import time
from datetime import datetime, timedelta, timezone

import requests

from . import ROOT, config, store
from .episode import caption_text, load
from .qa import passed
from .video import folder

GRAPH = os.environ.get("YK_GRAPH", "https://graph.facebook.com")
MIN_AHEAD, MAX_AHEAD = timedelta(minutes=15), timedelta(days=28)   # Meta allows 10 min to 29 days
DAILY_CAP = 30                                                     # Meta's limit per Page per 24 h


class FacebookError(RuntimeError):
    pass


def creds():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))
    page, token = os.environ.get("FB_PAGE_ID"), os.environ.get("FB_PAGE_TOKEN")
    if not page or not token:
        raise SystemExit("Facebook is not connected yet. Follow docs/FACEBOOK_SETUP.md to get FB_PAGE_ID and FB_PAGE_TOKEN.")
    want = config()["publishing"].get("page_id")
    if want and page != want:
        raise SystemExit(f"FB_PAGE_ID is {page}, but config.yaml only allows Page {want}. Nothing was sent.")
    return page, token


def call(method, path, token, **kw):
    url = path if path.startswith("http") else f"{GRAPH}/{config()['publishing']['graph_version']}/{path}"
    headers = {"Authorization": f"Bearer {token}", **kw.pop("headers", {})}
    r = requests.request(method, url, headers=headers, timeout=kw.pop("timeout", 60), **kw)
    try:
        body = r.json()
    except ValueError:
        body = {}
    if r.status_code >= 400 or "error" in body:
        e = body.get("error") or {}
        e = e if isinstance(e, dict) else {"message": str(e)}
        hint = {190: " The token is no longer valid; make a new one (docs/FACEBOOK_SETUP.md, step 3).",
                200: " The token is missing a permission; it needs pages_manage_posts.",
                10: " The token is missing a permission.",
                4: " Rate limit; try again later.", 32: " Rate limit; try again later."}.get(e.get("code"), "")
        raise FacebookError(f"Facebook said: {e.get('message') or r.status_code}.{hint}")
    return body


def whoami():
    page, token = creds()
    return call("GET", page, token, params={"fields": "id,name,followers_count"})


NEEDED = {"pages_show_list": "find the Page", "pages_read_engagement": "read the Page",
          "read_insights": "read results", "pages_manage_posts": "schedule videos"}


def access_report(token):
    """What a login token may do. Reads only: it never changes or posts anything."""
    have = {p["permission"] for p in call("GET", "me/permissions", token).get("data", []) if p["status"] == "granted"}
    pages = call("GET", "me/accounts", token, params={"fields": "id,name,category,tasks,followers_count,is_published", "limit": 100}).get("data", [])
    out = ["Permissions"] + [f"  {'yes' if k in have else 'NO '}  {k} ({why})" for k, why in NEEDED.items()]
    extra = sorted(have - set(NEEDED) - {"public_profile"})
    if extra:
        out.append("  also granted, not needed by the studio: " + ", ".join(extra))
    want = config()["publishing"].get("page_id")
    p = next((p for p in pages if p["id"] == want), None)
    if not p:
        return out + [f"Page {want}: NOT visible to this login. Tick it when Facebook asks which Pages to share."
                      " If it belongs to a business portfolio, the token may also need business_management."]
    tasks = p.get("tasks", [])
    return out + [f"Page: {p['name']} ({p.get('category', 'no category')}), {p.get('followers_count', '?')} followers, "
                  + ("published" if p.get("is_published") else "NOT published"),
                  f"Your roles: {', '.join(tasks) or 'none'}",
                  "Can create posts: " + ("yes" if "CREATE_CONTENT" in tasks else "NO"),
                  "Can read results: " + ("yes" if "ANALYZE" in tasks else "NO")]


def _wait_processed(vid, token, tries=40, pause=15):
    for _ in range(tries):
        s = call("GET", vid, token, params={"fields": "status"}).get("status", {})
        phases = [s.get(p, {}) for p in ("uploading_phase", "processing_phase")]
        if s.get("video_status") in ("error", "expired", "upload_failed") or any(p.get("status") == "error" for p in phases):
            raise FacebookError("Facebook could not process the video: " + json.dumps(s)[:300])
        if s.get("video_status") in ("ready", "upload_complete") or phases[0].get("status") in ("complete", "completed"):
            return s
        time.sleep(pause)
    raise FacebookError("Facebook is still processing the video after 10 minutes")


def upload(eid, state="SCHEDULED", when=None, pause=15):
    """Send one video. state: SCHEDULED, DRAFT (a private test) or PUBLISHED."""
    page, token = creds()
    ep = load(eid)
    f = folder(ep) / "video.mp4"
    start = call("POST", f"{page}/video_reels", token, data={"upload_phase": "start"})
    vid, url = start["video_id"], start["upload_url"]
    if state != "DRAFT":     # remember it straight away, so a crash can never lead to a double post
        store.update(eid, status="uploading", video_id=vid)
    size = f.stat().st_size
    with f.open("rb") as fh:
        call("POST", url, token, data=fh, timeout=900,
             headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)})
    _wait_processed(vid, token, pause=pause)
    data = {"upload_phase": "finish", "video_id": vid, "video_state": state,
            "title": ep["title"], "description": caption_text(ep),
            "is_ai_generated": "true" if config()["publishing"]["ai_label"] else "false"}
    if state == "SCHEDULED":
        data["scheduled_publish_time"] = int(when.timestamp())
    call("POST", f"{page}/video_reels", token, data=data)
    return vid


def gate(row, now=None):
    """Every reason this video may not go out. Empty means go."""
    why, ep, c = [], load(row["id"]), config()["publishing"]
    by_hand = sum(1 for r in store.read() if r["approved_by"] == "you")
    auto = c["auto_approve"] and by_hand >= c["auto_approve_after"]
    if row["status"] != "approved" and not (auto and row["status"] == "built"):
        why.append(f"status is '{row['status']}', not approved")
    if row["status"] == "approved" and row["approved_hash"] != ep["_hash"]:
        why.append("the script changed after you approved it")
    if row["video_id"]:
        why.append("already sent to Facebook")
    if not passed(row["id"]):
        why.append("quality check failed")
    if not row["publish_at"]:
        why.append("no publish time")
    return why


def push(now=None, dry=False, pause=15):
    """Hand every approved video in the next 28 days to Facebook's scheduler."""
    now = now or datetime.now(timezone.utc)
    done, sent = [], 0
    for row in sorted(store.read(), key=lambda r: r["publish_at"] or "9"):
        if row["status"] == "uploading":
            store.update(row["id"], status="needs_check", note="Upload was interrupted. Look in Meta Business Suite before retrying.")
            done.append((row["id"], "held: an earlier upload was interrupted, check Meta Business Suite"))
            continue
        if row["status"] not in ("approved", "built"):
            continue
        why = gate(row)
        if why:
            if row["status"] == "approved":
                done.append((row["id"], "held: " + "; ".join(why)))
            continue
        when = datetime.fromisoformat(row["publish_at"])
        if when < now + MIN_AHEAD:
            done.append((row["id"], "held: its publish time has passed, run plan --redo"))
            continue
        if when > now + MAX_AHEAD:
            continue
        if sent >= DAILY_CAP:
            done.append((row["id"], "waiting: Facebook allows 30 a day"))
            continue
        if dry:
            done.append((row["id"], f"would schedule for {when:%a %d %b %H:%M %Z}"))
            continue
        vid = upload(row["id"], "SCHEDULED", when, pause)
        store.update(row["id"], status="scheduled", video_id=vid)
        sent += 1
        done.append((row["id"], f"scheduled for {when:%a %d %b %H:%M %Z} (video {vid})"))
    return done
