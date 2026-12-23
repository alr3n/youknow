"""Load and validate an episode file. This is where the fact-check gate lives."""
import hashlib
import re
from datetime import date, datetime

import yaml

from . import ROOT

CATEGORIES = {"Space", "Human body", "Psychology", "History", "Geography", "Technology",
              "Everyday science", "Academic concepts", "Discoveries", "Interesting facts"}
TOKEN = re.compile(r"\{([^|{}]+)\|([^{}]+)\}(\S*)|(\S+)")


def path_for(eid):
    hits = sorted((ROOT / "episodes").glob(f"{eid}*.yaml"))
    if len(hits) != 1:
        raise SystemExit(f"Expected one episode file starting with '{eid}', found {len(hits)}.")
    return hits[0]


def load(eid):
    p = path_for(eid)
    ep = yaml.safe_load(p.read_text(encoding="utf-8"))
    ep["_path"] = p
    ep["_hash"] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
    return ep


def all_ids():
    return [yaml.safe_load(p.read_text(encoding="utf-8"))["id"]
            for p in sorted((ROOT / "episodes").glob("*.yaml"))]


def words(say):
    """'{225|two hundred twenty-five} days' -> [(shown, spoken), ...]"""
    out = []
    for m in TOKEN.finditer(say):
        if m.group(1):
            out.append((m.group(1) + m.group(3), m.group(2) + m.group(3)))
        else:
            out.append((m.group(4), m.group(4)))
    return out


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower().replace("-", " ")).strip()


def find_cue(tokens, phrase):
    """Index of the word where `phrase` starts (matched on shown or spoken text)."""
    want = norm(phrase)
    for side in (0, 1):
        for i in range(len(tokens)):
            if norm(" ".join(t[side] for t in tokens[i:])).startswith(want):
                return i
    return None


def validate(ep):
    """Return a list of problems. An empty list means it may go to production."""
    bad = []
    for k in ("id", "slug", "title", "category", "hook", "sources", "claims", "beats",
              "cover", "caption", "hashtags", "fact_check"):
        if not ep.get(k):
            bad.append(f"missing '{k}'")
    if bad:
        return bad
    if ep["category"] not in CATEGORIES:
        bad.append(f"unknown category '{ep['category']}'")

    # --- Fact-check gate
    srcs = {s["id"]: s for s in ep["sources"]}
    if len(srcs) < 2:
        bad.append("needs at least 2 sources")
    if not any(s.get("tier") == "primary" for s in srcs.values()):
        bad.append("needs at least 1 primary source (paper, agency, standard, official record)")
    for s in srcs.values():
        if not str(s.get("url", "")).startswith("https://"):
            bad.append(f"source {s['id']}: needs an https link")
    for i, c in enumerate(ep["claims"], 1):
        if c.get("status") != "verified":
            bad.append(f"claim {i} is '{c.get('status')}', not verified: {c['text'][:60]}")
        for ref in c.get("sources") or [None]:
            if ref not in srcs:
                bad.append(f"claim {i} cites unknown source '{ref}'")
        for b in c.get("beats") or [0]:
            if not 1 <= b <= len(ep["beats"]):
                bad.append(f"claim {i} must point at the beat(s) that say it")
    fc = ep["fact_check"]
    if fc.get("verdict") != "pass":
        bad.append("fact_check.verdict is not 'pass'")
    if not fc.get("catch"):
        bad.append("fact_check.catch is empty: every episode states the part people leave out")
    d = fc.get("date")
    if not isinstance(d, (date, datetime)):
        bad.append("fact_check.date missing")

    # Any beat containing a number must be covered by a claim.
    covered = {b for c in ep["claims"] for b in c.get("beats", [])}
    for i, b in enumerate(ep["beats"], 1):
        if re.search(r"\d", b["say"]) and i not in covered:
            bad.append(f"beat {i} states a number but no claim covers it")

    # --- Script
    n = 0
    for i, b in enumerate(ep["beats"], 1):
        toks = words(b["say"])
        n += sum(len(t[1].replace("-", " ").split()) for t in toks)
        for shown, spoken in toks:
            if re.search(r"\d", spoken):
                bad.append(f"beat {i}: write '{spoken}' as {{shown|spoken}} so it is read correctly")
        for name, phrase in (b.get("cues") or {}).items():
            if find_cue(toks, phrase) is None:
                bad.append(f"beat {i}: cue '{name}' phrase not in the narration: {phrase!r}")
        if not b.get("scene"):
            bad.append(f"beat {i} has no scene")
    if not 75 <= n <= 235:
        bad.append(f"script is {n} spoken words; keep it between 75 and 235")
    hook = words(ep["beats"][0]["say"])
    first = 0
    for shown, spoken in hook:
        first += len(spoken.split())
        if re.search(r"[.!?]$", shown):
            break
    if first > 14:
        bad.append(f"first sentence is {first} words; the hook must land in about 3 seconds")

    # --- Post
    if len(ep["caption"]) > 900:
        bad.append("caption over 900 characters")
    if "AI" not in ep["caption"]:
        bad.append("caption must say the narration is AI-made")
    if not 3 <= len(ep["hashtags"]) <= 6:
        bad.append("use 3 to 6 hashtags")
    return bad


def caption_text(ep):
    return ep["caption"].strip() + "\n\n" + " ".join("#" + h for h in ep["hashtags"])
