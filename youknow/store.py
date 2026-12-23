"""The content calendar: one CSV, readable in Excel or Google Sheets."""
import csv
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import ROOT, config
from .episode import all_ids, load

FILE = ROOT / "data" / "calendar.csv"
COLS = ["id", "title", "category", "status", "publish_at", "approved_hash", "approved_by", "video_id", "note"]
# idea of the flow: drafted -> built -> approved -> scheduled -> (Facebook publishes it)
STATUSES = ["drafted", "built", "rejected", "approved", "uploading", "scheduled", "needs_check", "posted_by_hand"]


def read():
    if not FILE.exists():
        return []
    with FILE.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(rows):
    tmp = FILE.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows([{c: r.get(c, "") or "" for c in COLS} for r in rows])
    os.replace(tmp, FILE)


def sync():
    """Add a row for any episode file that is not on the calendar yet."""
    rows = read()
    have = {r["id"] for r in rows}
    for i in all_ids():
        if i not in have:
            ep = load(i)
            rows.append({"id": i, "title": ep["title"], "category": ep["category"], "status": "drafted"})
    write(rows)
    return rows


def get(eid):
    for r in read():
        if r["id"] == eid:
            return r
    raise SystemExit(f"{eid} is not on the calendar")


def update(eid, **kw):
    rows = read()
    for r in rows:
        if r["id"] == eid:
            r.update(kw)
    write(rows)


def plan(start=None, now=None):
    """Give every video without a time the next free slot, following the ramp."""
    c = config()["schedule"]
    tz = ZoneInfo(c["timezone"])
    now = now or datetime.now(timezone.utc)
    day = start or (now.astimezone(tz) + timedelta(days=1)).date()
    first = day
    rows = read()
    taken = {r["publish_at"] for r in rows if r["publish_at"]}
    used_days = sorted({t[:10] for t in taken})
    if used_days:
        first = datetime.fromisoformat(used_days[0]).date()
    todo = [r for r in rows if not r["publish_at"] and r["status"] not in ("rejected", "posted_by_hand")]
    while todo:
        n = max(0, (day - first).days)
        per_day = min(c["ramp"][min(n, len(c["ramp"]) - 1)], len(c["slots"]))
        slots = sorted(c["slots"][:per_day])     # slots are listed best first
        for s in slots:
            h, m = map(int, s.split(":"))
            at = datetime(day.year, day.month, day.day, h, m, tzinfo=tz)
            key = at.isoformat()
            if todo and key not in taken and at > now + timedelta(minutes=30):
                todo.pop(0)["publish_at"] = key
        day += timedelta(days=1)
    write(rows)
    return rows
