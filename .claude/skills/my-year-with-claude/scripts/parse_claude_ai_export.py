#!/usr/bin/env python3
"""Reduce a claude.ai data export to usage metrics for a year-in-review.

Read-only. Stdlib only. Accepts any mix of: export .zip files (old single-zip
"data-...-batch-0000.zip" or new split "claude-export-...-conversations-000.zip",
"-projects-000.zip", ...), a directory holding them, or a bare conversations.json.
Writes one JSON file of counts. No message text, titles or file names are copied
out; secret-shaped strings are counted, never stored.

Get the export: claude.ai > Settings > Privacy > Export data (emailed link).

    python3 -I parse_claude_ai_export.py --dry-run ~/Downloads/claude-export-*.zip
    python3 -I parse_claude_ai_export.py --out ai_metrics.json --year 2026 ~/Downloads/claude-export-*.zip
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
import zipfile
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

C = collections.Counter
MAX_MEMBER_BYTES = 2 * 1024**3  # refuse absurd members (zip bombs)
SECRET_RES = [re.compile(p) for p in (
    r"sk-ant-[A-Za-z0-9_-]{20,}", r"sk-[A-Za-z0-9]{32,}", r"gh[pousr]_[A-Za-z0-9]{30,}",
    r"github_pat_[A-Za-z0-9_]{40,}", r"AKIA[0-9A-Z]{16}", r"xox[abprs]-[A-Za-z0-9-]{10,}",
    r"eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"AIza[0-9A-Za-z_-]{35}",
    r"(?i)(password|passwd|secret|api[_-]?key|token)\s*[:=]\s*\S{8,}",
)]
# Tool names in exports -> the claude.ai feature they show. Unknown names are bucketed by shape.
FEATURE_OF = {
    "web_search": "web search", "web_fetch": "web fetch", "WebSearch": "web search", "WebFetch": "web fetch",
    "artifacts": "artifacts", "create_file": "files / code execution", "str_replace": "files / code execution",
    "view": "files / code execution", "bash_tool": "files / code execution", "present_files": "files / code execution",
    "repl": "analysis tool", "conversation_search": "past-chat search (memory)", "recent_chats": "past-chat search (memory)",
    "memory_user_edits": "memory", "tool_search": "tool search", "launch_extended_search_task": "research",
    "google_drive_search": "Drive", "google_drive_fetch": "Drive",
}



def resolve_tz(name):
    """IANA zone if this Python has the database; else the computer's local zone (Windows often lacks tzdata)."""
    if name in ("", "local"):
        return datetime.now().astimezone().tzinfo
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        print(f"note: timezone {name!r} not available here; using this computer's local time", file=sys.stderr)
        return datetime.now().astimezone().tzinfo

def die(msg: str) -> None:
    print(f"parse_claude_ai_export: {msg}", file=sys.stderr)
    sys.exit(2)


def feature(name: str) -> str:
    if name in FEATURE_OF:
        return FEATURE_OF[name]
    if ":" in name or name.startswith("mcp__"):
        return "connectors / MCP"
    if name[:1].isupper():
        return "Claude Code (cloud/desktop)"
    return "other tools"


def connector_of(name: str) -> str | None:
    if ":" in name:
        return name.split(":", 1)[0][:40]
    if name.startswith("mcp__"):
        parts = name.split("__")
        return parts[1][:40] if len(parts) > 2 else None
    return None


def iter_sources(paths: list[Path]):
    """Yield (kind, loader) for conversations / projects / memories found in the inputs."""
    for p in paths:
        if p.is_dir():
            yield from iter_sources(sorted(x for x in p.iterdir() if x.is_dir() or x.suffix in (".zip", ".json")))
            continue
        if p.suffix == ".json":
            if p.name == "conversations.json":
                yield "conversations", (lambda p=p: json.loads(p.read_text(encoding="utf-8")))
            elif p.name == "projects.json":
                yield "projects", (lambda p=p: json.loads(p.read_text(encoding="utf-8")))
            elif p.parent.name == "projects":
                yield "project", (lambda p=p: json.loads(p.read_text(encoding="utf-8")))
            elif p.parent.name == "memories" or p.name == "memories.json":
                yield "memories", (lambda p=p: json.loads(p.read_text(encoding="utf-8")))
            continue
        if p.suffix != ".zip":
            continue
        try:
            z = zipfile.ZipFile(p)
        except zipfile.BadZipFile:
            print(f"skip (not a zip): {p.name}", file=sys.stderr)
            continue
        for info in z.infolist():
            n = info.filename
            if info.file_size > MAX_MEMBER_BYTES or ".." in n or n.startswith("/"):
                continue
            base = n.rsplit("/", 1)[-1]
            if base == "conversations.json":
                kind = "conversations"
            elif base == "projects.json":
                kind = "projects"
            elif n.startswith("projects/") and base.endswith(".json"):
                kind = "project"
            elif n.startswith("memories/") and base.endswith(".json") or base == "memories.json":
                kind = "memories"
            else:
                continue
            yield kind, (lambda z=z, n=n: json.loads(z.read(n)))


def parse_ts(s, zone) -> datetime | None:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(zone)
    except ValueError:
        return None


def main() -> None:
    ap = argparse.ArgumentParser(allow_abbrev=False, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="export zips, a directory of them, or conversations.json")
    ap.add_argument("--out", default="ai_metrics.json")
    ap.add_argument("--tz", default="local")
    ap.add_argument("--year", type=int)
    ap.add_argument("--dry-run", action="store_true", help="list what would be read and written; write nothing")
    a = ap.parse_args()
    try:
        zone = resolve_tz(a.tz)
    except Exception as e:
        die(f"timezone: {e}")
    if a.year and not 2020 <= a.year <= 2100:
        die("--year out of range")
    paths = [Path(x).expanduser() for x in a.inputs]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        die(f"not found: {', '.join(missing)}")
    srcs = list(iter_sources(paths))
    if a.dry_run:
        print(f"found: {dict(C(k for k, _ in srcs))}")
        print(f"would write: {Path(a.out).resolve()}")
        return
    if not any(k == "conversations" for k, _ in srcs):
        die("no conversations.json found in the inputs")

    seen = set()
    conv_m, human_m, days, hour, dow = C(), C(), set(), C(), C()
    feat, conn, tools_m = C(), C(), collections.defaultdict(C)
    blocks = C()
    turns, words = [], []
    secret_convs = attach = images = docs = thinking_convs = 0
    think_len: dict = {}
    think_empty: dict = {}
    n_projects = n_memories = 0
    for kind, load in srcs:
        try:
            data = load()
        except (ValueError, OSError, zipfile.BadZipFile) as e:
            print(f"skip unreadable {kind}: {type(e).__name__}", file=sys.stderr)
            continue
        if kind == "projects":
            n_projects += len(data) if isinstance(data, list) else 0
            continue
        if kind == "project":
            n_projects += 1
            continue
        if kind == "memories":
            n_memories += len(data) if isinstance(data, list) else 1
            continue
        for c in data if isinstance(data, list) else []:
            if not isinstance(c, dict) or c.get("uuid") in seen:
                continue
            seen.add(c.get("uuid"))
            ts = parse_ts(c.get("created_at"), zone)
            if ts is None or (a.year and ts.year != a.year):
                continue
            msgs = c.get("chat_messages") or []
            if not msgs:
                continue
            conv_m[ts.strftime("%Y-%m")] += 1
            h_turns = 0
            secret = think = False
            for m in msgs:
                if not isinstance(m, dict):
                    continue
                attach += len(m.get("attachments") or []) + len(m.get("files") or [])
                text = str(m.get("text") or "")
                if m.get("sender") == "human":
                    h_turns += 1
                    mt = parse_ts(m.get("created_at"), zone)
                    if mt:
                        human_m[mt.strftime("%Y-%m")] += 1; hour[mt.hour] += 1; dow[mt.strftime("%a")] += 1; days.add(mt.date())
                    words.append(len(text.split()))
                    if any(r.search(text) for r in SECRET_RES) or any(
                            any(r.search(str(x.get("extracted_content", ""))) for r in SECRET_RES)
                            for x in (m.get("attachments") or []) if isinstance(x, dict)):
                        secret = True
                for b in m.get("content") or []:
                    if not isinstance(b, dict):
                        continue
                    bt = str(b.get("type"))
                    blocks[bt] += 1
                    if bt == "thinking":
                        think = True
                        bts = parse_ts(b.get("start_timestamp"), zone) or ts
                        if not a.year or bts.year == a.year:
                            bm = bts.strftime("%Y-%m")
                            tl = len(str(b.get("thinking") or ""))
                            if tl:
                                think_len.setdefault(bm, []).append(tl)
                            else:
                                think_empty[bm] = think_empty.get(bm, 0) + 1
                    elif bt == "image":
                        images += 1
                    elif bt == "document":
                        docs += 1
                    elif bt == "tool_use":
                        n = str(b.get("name") or "?")
                        f = feature(n)
                        feat[f] += 1
                        tools_m[ts.strftime("%Y-%m")][f] += 1
                        cn = connector_of(n)
                        if cn:
                            conn[cn] += 1
            turns.append(h_turns)
            secret_convs += secret
            thinking_convs += think
    if not conv_m:
        die("no conversations in the chosen window")
    turns.sort(); words.sort()
    q = lambda xs, f: xs[min(len(xs) - 1, int(len(xs) * f))] if xs else 0
    ser_m = lambda ctr, src: {"source": src, "months": sorted(ctr), "values": [ctr[k] for k in sorted(ctr)]}
    ser_l = lambda pairs, src: {"source": src, "labels": [str(k) for k, _ in pairs], "values": [v for _, v in pairs]}
    n_conv = sum(conv_m.values())
    doc = {
        "schema": "my-year-ai-metrics/1",
        "window": {"year": a.year, "tz": a.tz},
        "conversations": n_conv, "human_turns": sum(human_m.values()), "active_days": len(days),
        "turns_per_conversation": {"median": q(turns, .5), "p90": q(turns, .9), "single_turn_pct": round(100 * sum(t <= 1 for t in turns) / n_conv, 1)},
        "prompt_words": {"median": q(words, .5), "p90": q(words, .9)},
        "conversations_with_secret_shapes": secret_convs,
        "conversations_with_thinking": thinking_convs,
        "attachments": attach, "images": images, "documents": docs,
        "projects": n_projects, "memory_files": n_memories,
        "feature_use": dict(feat.most_common()), "content_blocks": dict(blocks.most_common()),
        "connectors_by_calls": conn.most_common(15),
        "fun": {"thinking_by_month": [[m, len(think_len.get(m, [])), think_empty.get(m, 0),
                                       sorted(think_len[m])[len(think_len[m]) // 2] if think_len.get(m) else 0]
                                      for m in sorted(set(think_len) | set(think_empty))]},
        "series": {
            "claude_ai_conversations_by_month": ser_m(conv_m, "claude.ai export"),
            "claude_ai_prompts_by_month": ser_m(human_m, "claude.ai export"),
            "claude_ai_feature_use": ser_l(feat.most_common(10), "claude.ai export, tool calls by feature"),
            "claude_ai_connectors": ser_l(conn.most_common(10), "claude.ai export, tool calls by connector"),
            "claude_ai_hour_of_day": ser_l([(h, hour[h]) for h in range(24)], f"claude.ai export, {a.tz}"),
        },
    }
    out = Path(a.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"wrote {out} ({n_conv} conversations, {len(feat)} features seen)")


if __name__ == "__main__":
    main()
