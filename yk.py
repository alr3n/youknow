#!/usr/bin/env python3
"""YouKnow control panel. Run `python yk.py` to see where things stand."""
import argparse
import hashlib
import subprocess
import sys
from datetime import date, datetime

from youknow import OUT, ROOT, config, episode, store

MODELS = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
SHA = {l.split()[1]: l.split()[0] for l in (ROOT / "data" / "models.sha256").read_text().splitlines() if l.strip()}


def setup(a):
    import shutil

    import requests
    for tool, how in (("ffmpeg", "https://ffmpeg.org/download.html"), ("node", "https://nodejs.org")):
        print(f"{tool}: " + ("found" if shutil.which(tool) else f"MISSING, install it from {how}"))
    (ROOT / "models").mkdir(exist_ok=True)
    for name, url in MODELS.items():
        f = ROOT / "models" / name
        if not f.exists():
            print(f"Downloading {name} (one time)...")
            with requests.get(url, stream=True, timeout=60) as r:
                r.raise_for_status()
                part = f.with_suffix(".part")
                with part.open("wb") as o:
                    for c in r.iter_content(1 << 20):
                        o.write(c)
                part.replace(f)
        h = hashlib.sha256()
        with f.open("rb") as fh:
            for c in iter(lambda: fh.read(1 << 20), b""):
                h.update(c)
        if h.hexdigest() != SHA[name]:
            f.unlink()
            sys.exit(f"{name} did not download correctly. Run setup again.")
        print(f"{name}: ok")
    store.sync()
    status(a)


def ids(a):
    return a.ids or episode.all_ids()


def status(a):
    rows = store.sync()
    for r in sorted(rows, key=lambda r: r["publish_at"] or "9"):
        t = datetime.fromisoformat(r["publish_at"]).strftime("%a %d %b %H:%M") if r["publish_at"] else "-"
        print(f"{r['id']}  {r['status']:<11} {t:<17} {r['title']}" + (f"   [{r['note']}]" if r["note"] else ""))
    left = sum(r["status"] in ("built", "approved", "drafted") for r in rows)
    print(f"\n{left} videos in the pipeline.")


def check(a):
    n = 0
    for i in ids(a):
        bad = episode.validate(episode.load(i))
        n += bool(bad)
        print(f"{i}: " + ("ok" if not bad else "\n   - ".join(["BLOCKED"] + bad)))
    sys.exit(bool(n))


def build(a):
    from youknow import qa, video
    store.sync()
    fails = []
    for i in ids(a):
        row = store.get(i)
        if row["status"] in ("uploading", "scheduled", "needs_check"):
            continue
        ep = episode.load(i)
        stamp = video.folder(ep) / "built_from.txt"
        fresh = stamp.exists() and stamp.read_text() == ep["_hash"] and (video.folder(ep) / "video.mp4").exists()
        if fresh and not a.force and not a.draft:
            print(f"{i}: already built")
        else:
            d, tl = video.produce(i, draft=a.draft)
            print(f"{i}: {tl['duration']:.0f}s -> {(d / ('sheet.jpg' if a.draft else 'video.mp4')).relative_to(ROOT)}")
        if a.draft:
            continue
        bad = [f"{k}: {m}" for k, (ok, m) in qa.check(i).items() if not ok]
        if bad:
            fails.append(i)
            print("   needs attention: " + "; ".join(bad))
        elif row["status"] == "drafted" or (row["status"] == "approved" and row["approved_hash"] != ep["_hash"]):
            store.update(i, status="built", approved_hash="", approved_by="")
    sys.exit(bool(fails))


def qa_cmd(a):
    from youknow import qa
    good = True
    for i in ids(a):
        for k, (ok, m) in qa.check(i).items():
            good &= ok
            print(f"{i}  {'ok  ' if ok else 'FAIL'}  {k}: {m}")
    sys.exit(not good)


def review(a):
    from youknow import review as r
    if a.file:
        (OUT / "review.html").write_text(r.page(), encoding="utf-8")
        print("Wrote output/review.html")
    else:
        r.serve(a.port)


def approve(a):
    from youknow import review as r
    for i in a.ids:
        r.approve(i)
        print(f"{i}: approved")


def reject(a):
    from youknow import review as r
    r.reject(a.id, a.why)
    print(f"{a.id}: rejected")


def plan(a):
    store.sync()
    if a.redo:
        rows = store.read()
        for r in rows:
            if not r["video_id"]:
                r["publish_at"] = ""
        store.write(rows)
    store.plan(date.fromisoformat(a.start) if a.start else None)
    status(a)


def pack(a):
    """Everything needed to post by hand: numbered videos, covers and captions."""
    import shutil

    from youknow import qa, video
    d = OUT / "launch-pack"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    rows = [r for r in store.sync() if r["status"] in ("built", "approved") and qa.passed(r["id"])]
    for n, r in enumerate(sorted(rows, key=lambda r: r["publish_at"] or "9"), 1):
        ep = episode.load(r["id"])
        when = datetime.fromisoformat(r["publish_at"]).strftime("%a %d %b %Y, %H:%M") if r["publish_at"] else "not planned"
        name = f"{n:02d}-{ep['id']}-{ep['slug']}"
        shutil.copy(video.folder(ep) / "video.mp4", d / f"{name}.mp4")
        shutil.copy(video.folder(ep) / "cover.png", d / f"{name}-cover.png")
        (d / f"{name}-caption.txt").write_text(
            f"PLANNED: {when} ({config()['schedule']['timezone']})\nTITLE: {ep['title']}\nAI LABEL: switch it ON\n\n--- copy from here ---\n{episode.caption_text(ep)}\n", encoding="utf-8")
    print(f"{len(rows)} videos in output/launch-pack")


def posted(a):
    for i in a.ids:
        if store.get(i)["video_id"]:
            sys.exit(f"{i} was already sent to Facebook by the publisher")
        store.update(i, status="posted_by_hand", note="Posted by hand")
        print(f"{i}: marked, the publisher will leave it alone")


def push(a):
    from youknow import facebook
    for i, m in facebook.push(dry=a.dry_run) or [("-", "nothing is approved and due")]:
        print(f"{i}: {m}")


def connect(a):
    """Swap a short-lived login token for a Page token and keep it in .env on this machine."""
    from getpass import getpass

    from youknow import facebook
    import requests
    print("You need three things from developers.facebook.com. See docs/FACEBOOK_SETUP.md.\nNothing you type is shown on screen.\n")
    app, secret, short = getpass("App ID: ").strip(), getpass("App secret: ").strip(), getpass("User token from Graph API Explorer: ").strip()
    r = requests.get(f"{facebook.GRAPH}/{config()['publishing']['graph_version']}/oauth/access_token", timeout=60, params={
        "grant_type": "fb_exchange_token", "client_id": app, "client_secret": secret, "fb_exchange_token": short}).json()
    if "access_token" not in r:
        sys.exit("Facebook said: " + r.get("error", {}).get("message", "no token returned"))
    pages = facebook.call("GET", "me/accounts", r["access_token"], params={"fields": "id,name,access_token,tasks"}).get("data", [])
    if not pages:
        sys.exit("That login manages no Pages, or the Page was not ticked when you approved the app.")
    want = config()["publishing"].get("page_id")
    if want:
        pages = [p for p in pages if p["id"] == want]
        if not pages:
            sys.exit(f"That login does not include Page {want}. Tick it when Facebook asks which Pages to share.")
    for n, p in enumerate(pages, 1):
        print(f"{n}. {p['name']}")
    p = pages[int(input("Which Page? ")) - 1] if len(pages) > 1 else pages[0]
    if "CREATE_CONTENT" not in p.get("tasks", ["CREATE_CONTENT"]):
        sys.exit(f"Your account cannot create content on {p['name']}.")
    env = ROOT / ".env"
    env.touch(mode=0o600)
    env.write_text(f"FB_PAGE_ID={p['id']}\nFB_PAGE_TOKEN={p['access_token']}\n")
    print(f"Connected to {p['name']}. Saved in .env. Now run: python yk.py fb-test --draft yk007")


def fbaccess(a):
    """Read-only: what may this login do with the Page?"""
    import os
    from getpass import getpass

    from youknow import facebook
    token = os.environ.get("FB_USER_TOKEN") or getpass("User token from Graph API Explorer (hidden): ").strip()
    print("\n".join(facebook.access_report(token)))


def fbtest(a):
    from youknow import facebook
    me = facebook.whoami()
    print(f"Connected to: {me.get('name')} (id {me.get('id')})")
    if a.draft:
        vid = facebook.upload(a.draft, "DRAFT")
        print(f"Uploaded {a.draft} as a private draft (video {vid}). Look for it in Meta Business Suite > Content > Drafts.")


def stats(a):
    from youknow import analytics
    if not a.report_only:
        print(f"Updated {len(analytics.pull())} videos.")
    print(analytics.report())


def say(a):
    import soundfile as sf
    from youknow import voice
    print(voice.phonemes(a.text))
    x, _ = voice.speak(a.text)
    OUT.mkdir(exist_ok=True)
    sf.write(OUT / "say.wav", x, voice.SR)
    print("Wrote output/say.wav")


def daily(a):
    """What the scheduler runs. Safe to repeat."""
    from youknow import facebook
    c = store.read()
    need = [r["id"] for r in c if r["status"] == "approved"]
    for i in need:    # a fresh machine has no video files, so rebuild from the approved script
        if not list(OUT.glob(f"{i}-*/video.mp4")):
            subprocess.run([sys.executable, __file__, "build", i], check=False)
    a.dry_run = False
    push(a)
    try:
        a.report_only = False
        stats(a)
    except facebook.FacebookError as e:
        print("Analytics skipped:", e)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="cmd")

    def add(name, fn, text):
        q = s.add_parser(name, help=text)
        q.set_defaults(fn=fn)
        return q
    add("setup", setup, "download the voice and check your tools")
    add("status", status, "show the calendar")
    add("check", check, "script and fact-check gate").add_argument("ids", nargs="*")
    q = add("build", build, "make videos")
    q.add_argument("ids", nargs="*")
    q.add_argument("--draft", action="store_true", help="only the cover and a sheet of stills (about 15 seconds)")
    q.add_argument("--force", action="store_true")
    add("qa", qa_cmd, "measure finished videos").add_argument("ids", nargs="*")
    q = add("review", review, "open the approval desk")
    q.add_argument("--port", type=int, default=8787)
    q.add_argument("--file", action="store_true", help="write output/review.html instead")
    add("approve", approve, "approve videos for publishing").add_argument("ids", nargs="+")
    q = add("reject", reject, "send a video back")
    q.add_argument("id")
    q.add_argument("why", nargs="?", default="")
    q = add("plan", plan, "give videos a publish time")
    q.add_argument("--start", help="first day, YYYY-MM-DD")
    q.add_argument("--redo", action="store_true", help="re-plan everything not yet sent")
    add("pack", pack, "collect videos, covers and captions for posting by hand")
    add("posted", posted, "mark videos you posted by hand, so they are never posted twice").add_argument("ids", nargs="+")
    q = add("push", push, "hand approved videos to Facebook's scheduler")
    q.add_argument("--dry-run", action="store_true")
    add("connect", connect, "connect your Facebook Page")
    add("fb-access", fbaccess, "read-only: check your permissions on the Page")
    add("fb-test", fbtest, "check the Facebook connection").add_argument("--draft", metavar="ID", help="also upload this video as a private draft")
    q = add("stats", stats, "pull results and write data/insights.md")
    q.add_argument("--report-only", action="store_true")
    add("say", say, "hear how the voice says something").add_argument("text")
    add("daily", daily, "push + stats, for the scheduler")
    a = p.parse_args()
    (a.fn if a.cmd else status)(a)


if __name__ == "__main__":
    main()
