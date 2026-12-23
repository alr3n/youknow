"""Publishing, tested against a stand-in for Facebook that enforces Meta's documented flow."""
import http.server
import json
import threading
import urllib.parse
from datetime import datetime, timedelta, timezone

import pytest

from youknow import analytics, episode, facebook, qa, review, store


class Fake(http.server.BaseHTTPRequestHandler):
    log, vids, fail_finish = [], {}, False

    def log_message(self, *a):
        pass

    def out(self, o, code=200):
        b = json.dumps(o).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        host = f"http://127.0.0.1:{self.server.server_port}"
        if self.path.startswith("/upload/"):
            v = Fake.vids[self.path.split("/")[-1]]
            assert self.headers["Authorization"] == "OAuth tok" and self.headers["offset"] == "0"
            assert int(self.headers["file_size"]) == len(body) > 1000
            v["bytes"] = len(body)
            return self.out({"success": True})
        assert self.headers["Authorization"] == "Bearer tok" and self.path == "/v27.0/1505541999313671/video_reels"
        q = {k: v[0] for k, v in urllib.parse.parse_qs(body.decode()).items()}
        Fake.log.append(q)
        if q["upload_phase"] == "start":
            vid = str(1000 + len(Fake.vids))
            Fake.vids[vid] = {}
            return self.out({"video_id": vid, "upload_url": f"{host}/upload/{vid}"})
        if Fake.fail_finish:
            return self.out({"error": {"message": "expired", "code": 190}}, 400)
        assert q["video_state"] in ("DRAFT", "SCHEDULED", "PUBLISHED") and Fake.vids[q["video_id"]]["bytes"]
        if q["video_state"] == "SCHEDULED":
            ahead = int(q["scheduled_publish_time"]) - datetime.now(timezone.utc).timestamp()
            assert 600 < ahead < 29 * 86400
        Fake.vids[q["video_id"]].update(q)
        self.out({"success": True})

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path.endswith("/video_insights"):
            m = q["metric"][0]
            if m == "post_video_followers":
                return self.out({"error": {"message": "metric retired", "code": 100}}, 400)
            val = {"blue_reels_play_count": 1000, "post_video_avg_time_watched": 21750, "post_video_social_actions": {"SHARE": 8}}[m]
            return self.out({"data": [{"name": m, "values": [{"value": val}]}]})
        if q.get("fields") == ["status"]:
            return self.out({"status": {"video_status": "upload_complete", "uploading_phase": {"status": "complete"}}})
        if u.path.endswith("/1505541999313671"):
            return self.out({"id": "1505541999313671", "name": "YouKnow", "followers_count": 12})
        self.out({"length": 43.5, "likes": {"summary": {"total_count": 50}}, "comments": {"summary": {"total_count": 5}}})


@pytest.fixture
def fb(monkeypatch, tmp_path):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    Fake.log, Fake.vids, Fake.fail_finish = [], {}, False
    monkeypatch.setattr(facebook, "GRAPH", f"http://127.0.0.1:{srv.server_port}")
    monkeypatch.setenv("FB_PAGE_ID", "1505541999313671")
    monkeypatch.setenv("FB_PAGE_TOKEN", "tok")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setattr(store, "FILE", tmp_path / "calendar.csv")
    monkeypatch.setattr(analytics, "FILE", tmp_path / "metrics.csv")
    monkeypatch.setattr(qa, "passed", lambda i: True)
    monkeypatch.setattr(facebook, "passed", lambda i: True)
    d = tmp_path / "out"
    d.mkdir()
    (d / "video.mp4").write_bytes(b"x" * 5000)
    monkeypatch.setattr(facebook, "folder", lambda ep: d)
    store.sync()
    store.plan()
    yield srv
    srv.shutdown()


def test_nothing_goes_out_without_approval(fb):
    store.update("yk001", status="built")
    assert facebook.push(pause=0) == [] and Fake.log == []


def test_approved_video_is_scheduled_once(fb):
    review.approve("yk007")
    assert "scheduled" in facebook.push(pause=0)[0][1]
    row = store.get("yk007")
    assert row["status"] == "scheduled" and row["video_id"] == "1000"
    fin = Fake.vids["1000"]
    assert fin["scheduled_publish_time"] == str(int(datetime.fromisoformat(row["publish_at"]).timestamp()))
    assert fin["is_ai_generated"] == "true"      # Meta requires the label for realistic AI voices
    assert "#YouKnow" in fin["description"] and "AI narration" in fin["description"]
    n = len(Fake.log)
    facebook.push(pause=0)
    assert len(Fake.log) == n, "a second run must not post again"


def test_editing_after_approval_blocks(fb):
    review.approve("yk007")
    store.update("yk007", approved_hash="old")
    assert "changed after you approved" in facebook.push(pause=0)[0][1] and Fake.log == []


def test_failure_midway_never_double_posts(fb):
    review.approve("yk007")
    Fake.fail_finish = True
    with pytest.raises(facebook.FacebookError, match="no longer valid"):
        facebook.push(pause=0)
    Fake.fail_finish = False
    n = len(Fake.log)
    assert "interrupted" in facebook.push(pause=0)[0][1]
    assert len(Fake.log) == n and store.get("yk007")["status"] == "needs_check"


def test_past_slot_is_held(fb):
    review.approve("yk007")
    store.update("yk007", publish_at=(datetime.now(timezone.utc) - timedelta(hours=1)).isoformat())
    assert "has passed" in facebook.push(pause=0)[0][1]


def test_draft_upload_leaves_calendar_alone(fb):
    facebook.upload("yk007", "DRAFT", pause=0)
    assert Fake.vids["1000"]["video_state"] == "DRAFT" and store.get("yk007")["video_id"] == ""


def test_auto_approve_needs_a_track_record(fb, monkeypatch):
    c = facebook.config()
    c["publishing"]["auto_approve"] = True
    monkeypatch.setattr(facebook, "config", lambda: c)
    store.update("yk001", status="built")
    assert facebook.gate(store.get("yk001")) != []
    c["publishing"]["auto_approve_after"] = 1
    store.update("yk002", approved_by="you")
    assert facebook.gate(store.get("yk001")) == []


def test_analytics_survives_a_retired_metric(fb):
    store.update("yk007", status="scheduled", video_id="1000", publish_at=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat())
    m = analytics.pull()[0]
    assert m["plays"] == 1000 and m["watched_pct"] == 50.0 and m["shares"] == 8 and m["new_follows"] == 0


def test_plan_follows_the_ramp(fb):
    days = {}
    times = [r["publish_at"] for r in store.read()]
    for t in times:
        days[t[:10]] = days.get(t[:10], 0) + 1
    assert len(set(times)) == len(episode.all_ids()) and list(days.values()) == [3] + [1] * 7


def test_connect_saves_only_the_page_token(fb, monkeypatch, tmp_path, capsys):
    import sys
    import requests
    import yk
    answers = iter(["app", "sekret", "short"])
    monkeypatch.setattr("getpass.getpass", lambda *_: next(answers))
    monkeypatch.setattr(yk, "ROOT", tmp_path)
    monkeypatch.setattr(requests, "get", lambda *a, **k: type("R", (), {"json": lambda s: {"access_token": "LONGUSER"}})())
    monkeypatch.setattr(facebook, "call", lambda *a, **k: {"data": [{"id": "9", "name": "Other", "access_token": "NO", "tasks": ["CREATE_CONTENT"]}, {"id": "1505541999313671", "name": "YouKnow", "access_token": "PAGETOK", "tasks": ["CREATE_CONTENT"]}]})
    yk.connect(None)
    assert (tmp_path / ".env").read_text() == "FB_PAGE_ID=1505541999313671\nFB_PAGE_TOKEN=PAGETOK\n"
    assert (tmp_path / ".env").stat().st_mode & 0o077 == 0
    shown = capsys.readouterr().out
    assert not any(x in shown for x in ("sekret", "PAGETOK", "LONGUSER"))


def test_hand_posted_video_is_never_posted_again(fb):
    store.update("yk007", status="posted_by_hand")
    with pytest.raises(SystemExit, match="by hand"):
        review.approve("yk007")
    assert facebook.push(pause=0) == [] and Fake.log == []


def test_any_other_page_is_refused(fb, monkeypatch):
    monkeypatch.setenv("FB_PAGE_ID", "42")
    review.approve("yk007")
    with pytest.raises(SystemExit, match="only allows Page"):
        facebook.push(pause=0)
    assert Fake.log == []


def test_access_check_only_reads(monkeypatch):
    asked = []

    def call(method, path, token, **k):
        asked.append(method)
        if path == "me/permissions":
            return {"data": [{"permission": "pages_show_list", "status": "granted"}, {"permission": "pages_manage_posts", "status": "declined"}]}
        return {"data": [{"id": "1505541999313671", "name": "YouKnow", "tasks": ["ANALYZE"], "is_published": True}]}
    monkeypatch.setattr(facebook, "call", call)
    text = "\n".join(facebook.access_report("tok"))
    assert set(asked) == {"GET"} and "NO   pages_manage_posts" in text and "Can create posts: NO" in text and "Can read results: yes" in text
