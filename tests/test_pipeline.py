import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from youknow import episode, video  # noqa: E402


def test_all_episodes_pass_the_gate():
    for i in episode.all_ids():
        assert episode.validate(episode.load(i)) == [], i


@pytest.mark.parametrize("damage,expect", [
    (lambda e: e["claims"][0].update(status="unverified"), "not verified"),
    (lambda e: e["claims"][0].update(sources=["nope"]), "unknown source"),
    (lambda e: e.update(claims=[c for c in e["claims"] if 2 not in c["beats"]]), "states a number but no claim"),
    (lambda e: e["sources"].__setitem__(slice(None), [dict(s, tier="secondary") for s in e["sources"]]), "primary"),
    (lambda e: e["fact_check"].update(verdict="fail"), "verdict"),
    (lambda e: e["fact_check"].update(catch=""), "catch"),
    (lambda e: e.update(caption="no disclosure"), "AI-made"),
    (lambda e: e["beats"][1].update(say="It takes 225 days."), "shown|spoken"),
])
def test_gate_rejects(damage, expect):
    ep = episode.load("yk001")
    damage(ep)
    assert any(expect in p for p in episode.validate(ep))


def test_venus_arithmetic():
    assert round(1 / (1 / 224.7 + 1 / 243.02), 1) == 116.8


def test_caption_groups_keep_every_word_and_stay_short():
    ws = [{"w": w, "s": i, "e": i + 1} for i, w in enumerate(
        "The nearest land is about 2,700 kilometers away. Three tiny islands, all the same distance.".split())]
    g = video.groups(ws)
    assert [w for x in g for w in x["words"]] == ws
    assert all(len(" ".join(w["w"] for w in x["words"])) <= 48 for x in g)


def test_qr_backup_numbers_are_the_real_ones():
    """Read the check bytes back out of the finished code and compare."""
    from segno import encoder
    text = "Now YouKnow."
    m = video.qr_matrix(text)
    n = len(m)
    import segno
    mask = segno.make(text, error="h", micro=False, boost_error=False, version=2).mask
    f = [lambda i, j: (i + j) % 2, lambda i, j: i % 2, lambda i, j: j % 3, lambda i, j: (i + j) % 3,
         lambda i, j: (i // 2 + j // 3) % 2, lambda i, j: i * j % 2 + i * j % 3,
         lambda i, j: (i * j % 2 + i * j % 3) % 2, lambda i, j: ((i + j) % 2 + i * j % 3) % 2][mask]

    def reserved(i, j):
        return (i < 9 and (j < 9 or j >= n - 8)) or (i >= n - 8 and j < 9) or i == 6 or j == 6 or (16 <= i <= 20 and 16 <= j <= 20)
    bits, up, col = [], True, n - 1
    while col > 0:
        if col == 6:
            col -= 1
        for i in (range(n - 1, -1, -1) if up else range(n)):
            for j in (col, col - 1):
                if not reserved(i, j):
                    bits.append(m[i][j] ^ (f(i, j) == 0))
        up, col = not up, col - 2
    words = [int("".join(str(int(b)) for b in bits[k:k + 8]), 2) for k in range(0, 44 * 8, 8)]
    assert words[16:] == video.qr_backup_numbers(text)


def test_damaged_qr_on_screen_still_scans(tmp_path):
    import cv2
    p = video.OUT / "yk007-broken-qr" / "timeline.json"
    if not p.exists():
        pytest.skip("yk007 not built yet")
    tl = json.loads(p.read_text())
    b = tl["beats"][1]
    video.node({"timeline": tl, "stills": [{"t": b["start"] + 1.5, "file": str(tmp_path / "q.png")}]})
    text, *_ = cv2.QRCodeDetector().detectAndDecode(cv2.imread(str(tmp_path / "q.png")))
    assert text == "Now YouKnow."
