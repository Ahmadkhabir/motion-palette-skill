"""Motion Palette V6. Build one private editorial brief per account and comparable cohort."""
import argparse
import csv
import json
import math
import re
import statistics
from pathlib import Path

PLATFORMS = "youtube instagram facebook tiktok linkedin x threads".split()
FIELDS = ("platform", "account", "cohort")
SKILLS = "script package edit comment plan viral retention shorts seo chapters audit".split()


def number(value):
    n = float(value)
    if not math.isfinite(n) or n < 0:
        raise ValueError("Expected a finite nonnegative metric")
    return n


def rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def history(path, job):
    if not path:
        return {}
    seen = {}
    for row in rows(path):
        if any(row[k] != job[k] for k in FIELDS):
            continue
        key = row["id"].strip()
        if not key or key in seen:
            raise ValueError("Supply one snapshot per unique post ID")
        if key == job["id"]:
            raise ValueError("Exclude the current post from history")
        value = row["watched_pct"].strip()
        seen[key] = (row["style"].strip(), number(value) if value else None)
    return seen


def largest_drop(path, job, seen):
    curves = {}
    for r in rows(path):
        if any(r[k] != job[k] for k in FIELDS) or r["id"] not in seen:
            continue
        t, pct = number(r["second"]), number(r["retained_pct"])
        curve = curves.setdefault(r["id"], {})
        if t in curve:
            raise ValueError("Duplicate retention time")
        curve[t] = pct
    drops = []
    for key, curve in curves.items():
        times = sorted(curve)
        for a, b in zip(times, times[1:]):
            loss = curve[a] - curve[b]
            if loss > 0:
                drops.append((loss / (b - a), key, a, b, loss))
    if drops:
        _, key, a, b, loss = max(drops)
        return dict(id=key, start_s=a, end_s=b, lost_points=round(loss, 3))


def plan(job, metrics=None, retention=None):
    if job["platform"] not in PLATFORMS or not all(
        isinstance(job[k], str) and job[k].strip() for k in (*FIELDS, "id", "title", "cover")
    ):
        raise ValueError("Invalid platform or empty brief field")
    hooks = job["hooks"]
    if len(hooks) != 5 or len({h["text"].strip() for h in hooks}) != 5:
        raise ValueError("Supply five distinct openings")
    seen = history(metrics, job)
    if retention and not metrics:
        raise ValueError("Retention requires a matching history")
    samples = {}
    for style, pct in seen.values():
        if style and pct is not None:
            samples.setdefault(style, []).append(pct)
    stats = {k: dict(n=len(v), median=statistics.median(v)) for k, v in samples.items()}
    eligible = {k: v["median"] for k, v in stats.items()
                if v["n"] >= 3 and any(h["style"] == k for h in hooks)}
    winner = None
    if len(eligible) >= 2:
        top = max(eligible.values())
        if list(eligible.values()).count(top) == 1:
            winner = max(eligible, key=eligible.get)

    def rank(h):
        s = h["text"].strip()
        if not s or not h["style"].strip():
            raise ValueError("Empty hook or style")
        # Small bilingual readability checklist. A prior can only break a tie.
        points = sum([3 <= len(s.split()) <= 14, bool(re.search(r"[؟?\d]", s)),
                      not re.match(r"^(أهلا|أهلاً|السلام عليكم|welcome|hello)", s, re.I)])
        return points, bool(winner and winner == h["style"])

    ranked = [dict(**h, checklist=rank(h)[0]) for h in sorted(hooks, key=rank, reverse=True)]
    drop = largest_drop(retention, job, seen) if retention else None
    action = "highlight"
    if drop:
        action = "compare" if drop["start_s"] < 3 else "reveal"
    return dict(platform=job["platform"], id=job["id"], history_count=len(seen),
                evidence=stats, tested_style_candidate=winner, ranked=ranked,
                opening=ranked[0]["text"], review_interval=drop, motion=action,
                duplicate_title_cover=job["title"].strip().casefold() == job["cover"].strip().casefold(),
                guides=["youtube/skills/yt-" + k + "/SKILL.md" for k in SKILLS
                        if k != "chapters" or job["platform"] == "youtube"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("brief", type=Path)
    p.add_argument("--metrics")
    p.add_argument("--retention")
    args = p.parse_args()
    print(json.dumps(plan(json.loads(args.brief.read_text(encoding="utf8")),
                          args.metrics, args.retention), ensure_ascii=False, indent=2))
