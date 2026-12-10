#!/usr/bin/env python3
"""Build a redacted digest of your own typed prompts for the qualitative read.

The review reads this digest instead of raw transcripts, so tool output, pasted blocks,
files Claude opened and anything secret-shaped never enter the review session.

  - Source: ~/.claude/history.jsonl, which holds only what you typed. Pasted blocks are
    never read; they show as the "[Pasted text ...]" placeholder Claude Code already writes.
  - Redacted by shape, not by a list of known names: secret patterns, NAME=value
    assignments, any letter+digit token of 12+ characters, whatever follows words like password/pin/token, emails, IPs, URLs (kept: scheme and host),
    and home-directory paths.
  - Sampled across the window: N sessions spread evenly by time, at most K prompts each,
    each prompt cut to 300 characters.

    python3 -I sample_prompts.py --dry-run
    python3 -I sample_prompts.py --out data/prompts-digest.md --year 2026 --sessions 30
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

REDACTIONS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(-----END [A-Z ]*PRIVATE KEY-----|$)", re.S), "[private key]"),
    (re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\s*[:=]\s*['\"]?[^\s'\"]{6,}"), "[name=value]"),
    (re.compile(r"(?i)\b(password|passwd|passphrase|passcode|pin|pw|secret|token|api ?key|key)\b(\W{0,4})\S+"), r"\1\2[redacted]"),
    (re.compile(r"(?=[A-Za-z0-9+/_.:=-]*\d)(?=[A-Za-z0-9+/_.:=-]*[A-Za-z])[A-Za-z0-9+/_.:=-]{12,}"), "[token]"),
    (re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "[email]"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "[ip]"),
    (re.compile(r"(https?://[^/\s]+)[^\s]*"), r"\1/…"),
    (re.compile(r"(?:/home|/Users)/[^/\s]+"), "~"),
]


def redact(t: str) -> str:
    for r, rep in REDACTIONS:
        t = r.sub(rep, t)
    return re.sub(r"\s+", " ", t).strip()


def main() -> None:
    ap = argparse.ArgumentParser(allow_abbrev=False, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--claude-home", default=str(Path.home() / ".claude"))
    ap.add_argument("--out", default="prompts-digest.md")
    ap.add_argument("--year", type=int)
    ap.add_argument("--sessions", type=int, default=30, help="sessions to sample (5-80)")
    ap.add_argument("--per-session", type=int, default=6, help="prompts per session (1-15)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not 5 <= a.sessions <= 80 or not 1 <= a.per_session <= 15:
        sys.exit("sample_prompts: --sessions 5-80, --per-session 1-15")
    if a.year and not 2020 <= a.year <= 2100:
        sys.exit("sample_prompts: --year out of range")
    hist = Path(a.claude_home).expanduser() / "history.jsonl"
    if not hist.is_file():
        sys.exit(f"sample_prompts: {hist} not found")
    out = Path(a.out).expanduser()
    if a.dry_run:
        print(f"would read typed prompts only (no pasted blocks) from {hist}")
        print(f"would write a redacted digest of {a.sessions} sessions x {a.per_session} prompts to {out.resolve()}")
        return
    sess: dict[str, list] = collections.defaultdict(list)
    proj_label: dict[str, str] = {}
    with hist.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
                ts = datetime.fromtimestamp(int(d["timestamp"]) / 1000, tz=timezone.utc)
            except (ValueError, KeyError, TypeError):
                continue
            if a.year and ts.year != a.year:
                continue
            t = str(d.get("display", "")).strip()
            if not t or t.startswith("/"):
                continue
            sid = str(d.get("sessionId") or f"{d.get('project', '?')}@{ts.date()}")
            proj = Path(str(d.get("project", "") or "?")).name or "?"
            proj_label.setdefault(proj, f"project {len(proj_label) + 1}")
            sess[sid].append((ts, proj_label[proj], t))
    if not sess:
        sys.exit("sample_prompts: no prompts in the window")
    order = sorted(sess, key=lambda s: sess[s][0][0])
    n = min(a.sessions, len(order))
    picks = [order[round(i * (len(order) - 1) / max(n - 1, 1))] for i in range(n)]
    lines = [f"# Prompt digest (redacted)\n",
             f"{len(order)} sessions in window; {n} sampled evenly by time; up to {a.per_session} typed prompts each, "
             "300-char cap. Pasted blocks never read. Redacted by shape: values, tokens, emails, IPs, URL paths, home paths. "
             "Project names replaced by labels.\n"]
    for sid in dict.fromkeys(picks):
        rows = sess[sid]
        lines.append(f"\n## {rows[0][0].date()} · {rows[0][1]} · {len(rows)} prompts in session\n")
        step = max(1, len(rows) // a.per_session)
        for ts, _, t in rows[::step][:a.per_session]:
            r = redact(t)
            lines.append(f"- {r[:300]}{'…' if len(r) > 300 else ''}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out} ({n} sessions)")


if __name__ == "__main__":
    main()
