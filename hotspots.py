#!/usr/bin/env python3
"""hotspots: which files in a git repo change the most, and which ones always change together.

    python3 hotspots.py [repo] [--days 180] [--out hotspots.html]

Reads `git log` only. It never runs code from the repo, and nothing leaves your machine.
"""
import argparse
import html
import itertools
import math
import pathlib
import subprocess
import sys
import time
from collections import Counter, defaultdict

SKIP = ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "uv.lock", "Cargo.lock", "poetry.lock")
MARK = "\x01"


def read_log(repo, days):
    """Return [(unix time, subject, {path: lines changed})], newest first."""
    cmd = ["git", "-C", str(repo), "-c", "core.quotePath=false", "log", "--no-merges", "--no-renames",
           f"--since={days} days ago", f"--format={MARK}%ct\t%s", "--numstat"]
    run = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise RuntimeError(run.stderr.strip() or "git log failed")
    commits = []
    for block in run.stdout.split(MARK)[1:]:
        head, *rows = block.strip().splitlines()
        when, _, subject = head.partition("\t")
        files = {}
        for row in rows:
            parts = row.split("\t", 2)
            if len(parts) != 3 or parts[0] == "-" or parts[2].endswith(SKIP):
                continue  # blank line, binary file or lock file
            files[parts[2]] = int(parts[0]) + int(parts[1])
        commits.append((int(when), subject, files))
    return commits


def score(commits, now, half_life=30):
    """A change counts for less as it ages (half as much every `half_life` days); fixes count double."""
    out = defaultdict(lambda: {"heat": 0.0, "commits": 0, "lines": 0, "fixes": 0})
    for when, subject, files in commits:
        fresh = 0.5 ** (max(0, now - when) / 86400 / half_life)
        fix = any(w.startswith(("fix", "bug", "hotfix", "revert")) for w in subject.lower().split())
        for path, lines in files.items():
            row = out[path]
            row["heat"] += fresh * (2 if fix else 1) * (1 + math.log1p(lines) / 4)
            row["commits"] += 1
            row["lines"] += lines
            row["fixes"] += fix
    return sorted(out.items(), key=lambda kv: (-kv[1]["heat"], kv[0]))


def pairs(commits, least=3, share=0.6, biggest=25):
    """Files that keep changing in the same commit. Huge commits say nothing, so they are skipped."""
    alone, both = Counter(), Counter()
    for _, _, files in commits:
        if len(files) > biggest:
            continue
        alone.update(files.keys())  # keys only: a dict would add its line counts
        both.update(itertools.combinations(sorted(files), 2))
    found = [(a, b, n, n / min(alone[a], alone[b])) for (a, b), n in both.items()]
    return sorted([p for p in found if p[2] >= least and p[3] >= share], key=lambda p: (-p[2], -p[3], p[0]))


def page(name, days, ranked, linked):
    top = ranked[0][1]["heat"] if ranked else 1
    e = html.escape
    rows = "".join(
        f'<li><div><b>{e(path)}</b><span>{r["commits"]} commits · {r["fixes"]} fixes · {r["lines"]} lines</span></div>'
        f'<i style="width:{100 * r["heat"] / top:.1f}%"></i></li>' for path, r in ranked[:20])
    links = "".join(f"<li><b>{e(a)}</b> and <b>{e(b)}</b><span>{n} times, {s:.0%} of the time</span></li>"
                    for a, b, n, s in linked[:12]) or "<li>No strong pairs in this period.</li>"
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Hotspots: {e(name)}</title><style>
body{{font:16px/1.5 system-ui;margin:0 auto;max-width:820px;padding:40px 20px;background:#14110f;color:#f3ece2}}
h1{{font-size:40px;margin:0}}h2{{margin:44px 0 12px}}p,span{{color:#b3a696}}ul{{list-style:none;padding:0}}
li{{margin:0 0 16px;overflow-wrap:anywhere}}li div{{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}}
li span{{margin-left:8px;font-size:14px}}i{{display:block;height:8px;border-radius:4px;background:#ff7a3d;margin-top:6px}}
</style><h1>{e(name)}</h1><p>Last {days} days. Longer bar: changed more, more recently, or fixed more often.</p>
<h2>Hottest files</h2><ul>{rows or "<li>No commits in this period.</li>"}</ul><h2>Change together</h2><ul>{links}</ul></html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--days", type=int, default=180)
    ap.add_argument("--out", default="hotspots.html")
    a = ap.parse_args()
    repo = pathlib.Path(a.repo).resolve()
    try:
        commits = read_log(repo, a.days)
    except RuntimeError as err:
        sys.exit(f"hotspots: {err}")
    ranked, linked = score(commits, time.time()), pairs(commits)
    pathlib.Path(a.out).write_text(page(repo.name, a.days, ranked, linked), encoding="utf-8")
    for path, r in ranked[:10]:
        print(f'{r["heat"]:6.1f}  {r["commits"]:3} commits  {r["fixes"]:2} fixes  {path}')
    print(f"{len(commits)} commits read. Page: {a.out}")


if __name__ == "__main__":
    main()
