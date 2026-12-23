"""Your approval desk: a page on your own computer with every video, its sources and two buttons."""
import html
import http.server
import re
import secrets
import urllib.parse
from datetime import datetime

import yaml

from . import OUT, ROOT, qa, store
from .episode import caption_text, load
from .video import folder

CSS = """
@font-face{font-family:Bri;src:url(/font);font-weight:200 800}
body{margin:0;background:#fff;color:#221A5E;font:17px/1.5 system-ui,sans-serif}
header{background:#FFC22E;padding:28px max(20px,calc(50vw - 560px))}h1,h2{font-family:Bri;letter-spacing:-.02em;line-height:1.05;margin:0}
h1{font-size:40px}header p{margin:8px 0 0}main{max-width:1120px;margin:auto;padding:0 20px 80px}
article{display:grid;grid-template-columns:300px 1fr;gap:36px;padding:40px 0;border-bottom:2px solid #221A5E}
video{width:300px;aspect-ratio:9/16;background:#221A5E;border-radius:14px}h2{font-size:30px;margin-bottom:6px}
.catch{background:#EFEBFF;padding:12px 16px;border-radius:10px}ul{padding-left:20px}a{color:#4632C8}
details{margin:12px 0}summary{cursor:pointer;font-weight:600}pre{white-space:pre-wrap;font:inherit;background:#F6F5FB;padding:14px;border-radius:10px}
button{font:600 17px Bri;padding:12px 22px;border-radius:10px;border:2px solid #221A5E;background:#fff;color:#221A5E;cursor:pointer}
button.go{background:#221A5E;color:#fff}button:focus-visible{outline:4px solid #FF5A4F;outline-offset:2px}.bad{color:#B3261E}
@media(max-width:760px){article{grid-template-columns:1fr}video{width:100%;max-width:340px}}
"""


def when(r):
    return datetime.fromisoformat(r["publish_at"]).strftime("%A %d %B, %H:%M") if r["publish_at"] else "no time yet"


def opened(ep):
    """Which sources the fact checker read in full. The rest deserve your own click."""
    f = ROOT / "data" / "sources_opened.yaml"
    return set((yaml.safe_load(f.read_text()) or {}).get(ep["id"], [])) if f.exists() else set()


def card(r, live, token=""):
    ep, e = load(r["id"]), html.escape
    d, seen = folder(ep), opened(ep)
    checks = qa.check(r["id"])
    ok = all(v[0] for v in checks.values())
    src = f"/v/{d.name}/video.mp4" if live else f"{d.name}/video.mp4"
    claims = "".join(f"<li>{e(c['text'])} <small>({', '.join(e(s) for s in c['sources'])})</small></li>" for c in ep["claims"])
    sources = "".join(f"<li><b>{e(s['id'])}</b>: <a href=\"{e(s['url'])}\" target=_blank rel=noreferrer>{e(s['title'])}</a>, {e(s['publisher'])}{'' if s['id'] in seen else ' <b class=bad>Not opened yet: please check this one</b>'}</li>" for s in ep["sources"])
    q = "".join(f"<li class={'ok' if a else 'bad'}>{e(k)}: {e(str(b))}</li>" for k, (a, b) in checks.items())
    btn = ""
    if live and r["status"] in ("built", "drafted", "approved", "rejected"):
        btn = (f"<form method=post><input type=hidden name=id value={r['id']}><input type=hidden name=t value={token}>"
               + (f"<button class=go name=do value=approve>Approve</button> " if ok and r["status"] != "approved" else "")
               + "<button name=do value=reject>Reject</button></form>")
    return (f"<article><video controls preload=metadata src=\"{src}\" poster=\"{src.replace('video.mp4', 'cover.png')}\"></video><div>"
            f"<h2>{e(ep['title'])}</h2><p>{e(ep['category'])}. Status: <b>{e(r['status'])}</b>. Planned: {when(r)}.</p>"
            f"<p class=catch><b>The part people leave out:</b> {e(ep['fact_check']['catch'])}</p>"
            f"<details open><summary>Facts it states</summary><ul>{claims}</ul></details><details open><summary>Sources to spot-check</summary><ul>{sources}</ul></details>"
            f"<details><summary>Caption</summary><pre>{e(caption_text(ep))}</pre></details>"
            f"<details {'' if ok else 'open'}><summary>Quality checks: {'all passed' if ok else 'needs attention'}</summary><ul>{q}</ul></details>{btn}</div></article>")


def page(live=False, token=""):
    rows = [r for r in store.read() if (folder(load(r["id"])) / "video.mp4").exists()]
    rows.sort(key=lambda r: r["publish_at"] or "9")
    wait = sum(r["status"] in ("built", "drafted") for r in rows)
    css = CSS if live else CSS.replace("/font", "../renderer/fonts/bricolage.woff2")
    return (f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>YouKnow review desk</title><style>{css}</style>"
            f"<header><h1>Review desk</h1><p>{wait} videos are waiting for you. Watch, open a source or two, then decide.</p></header>"
            f"<main>{''.join(card(r, live, token) for r in rows) or '<p>No videos are built yet. Run: python yk.py build</p>'}</main></html>")


def approve(eid, by="you"):
    if not qa.passed(eid):
        raise SystemExit(f"{eid} has not passed its quality checks. Run: python yk.py qa {eid}")
    if store.get(eid)["video_id"]:
        raise SystemExit(f"{eid} was already sent to Facebook")
    if store.get(eid)["status"] == "posted_by_hand":
        raise SystemExit(f"{eid} was already posted by hand")
    store.update(eid, status="approved", approved_hash=load(eid)["_hash"], approved_by=by, note="")


def reject(eid, note=""):
    if store.get(eid)["video_id"]:
        raise SystemExit(f"{eid} was already sent to Facebook. Remove it in Meta Business Suite.")
    store.update(eid, status="rejected", approved_hash="", approved_by="", note=note)


def serve(port=8787):
    token = secrets.token_hex(16)      # stops other websites from pressing the buttons

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, body, kind="text/html; charset=utf-8", code=200, extra=()):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            p = urllib.parse.urlparse(self.path).path
            if p == "/":
                return self._send(page(True, token).encode())
            if p == "/font":
                return self._send((OUT.parent / "renderer/fonts/bricolage.woff2").read_bytes(), "font/woff2")
            m = re.fullmatch(r"/v/([a-z0-9-]+)/(video\.mp4|cover\.png)", p)
            f = OUT / m[1] / m[2] if m else None
            if not f or not f.exists():
                return self._send(b"Not found", "text/plain", 404)
            data, kind = f.read_bytes(), "video/mp4" if m[2].endswith("mp4") else "image/png"
            rng = re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
            if rng:
                a = int(rng[1])
                b = min(int(rng[2] or len(data) - 1), len(data) - 1)
                return self._send(data[a:b + 1], kind, 206, [("Content-Range", f"bytes {a}-{b}/{len(data)}"), ("Accept-Ranges", "bytes")])
            self._send(data, kind, extra=[("Accept-Ranges", "bytes")])

        def do_POST(self):
            q = urllib.parse.parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())
            if q.get("t", [""])[0] != token:
                return self._send(b"Reload the page and try again", "text/plain", 403)
            try:
                {"approve": approve, "reject": reject}[q["do"][0]](q["id"][0])
            except SystemExit as err:
                return self._send(str(err).encode(), "text/plain", 409)
            self._send(b"", code=303, extra=[("Location", "/")])
    print(f"Review desk: http://127.0.0.1:{port}  (Ctrl+C to stop)")
    http.server.ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
