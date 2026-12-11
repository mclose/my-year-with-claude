#!/usr/bin/env python3
"""Collect Claude Code usage metrics from a local ~/.claude for a year-in-review.

Read-only. Stdlib only. Writes one JSON file (board-ready series plus raw counts).
Never prints or stores prompt text or secret values: prompts are reduced to counts,
lengths and pattern hits; secret-shaped strings are counted, never copied.

    python3 -I collect_cc.py --dry-run
    python3 -I collect_cc.py --out metrics.json --tz America/Chicago --since 2026-01-01
    python3 -I collect_cc.py --out metrics.json --redact-projects   # share-safe names
"""
from __future__ import annotations

import argparse
import collections
import glob
import hashlib
import secrets
import json
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

C = collections.Counter
SKIP_PREFIX = ('{"type":"api-request', '{"type":"data-flow', '{"type":"file-history', '{"type":"artifact-')

# Secret shapes: counted only. Keep in step with SECRET_RES in build_board.py.
SECRET_RES = [re.compile(p) for p in (
    r"sk-ant-[A-Za-z0-9_-]{20,}", r"sk-[A-Za-z0-9]{32,}", r"gh[pousr]_[A-Za-z0-9]{30,}",
    r"github_pat_[A-Za-z0-9_]{40,}", r"AKIA[0-9A-Z]{16}", r"xox[abprs]-[A-Za-z0-9-]{10,}",
    r"eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"AIza[0-9A-Za-z_-]{35}",
    r"(?i)(password|passwd|secret|api[_-]?key|token)\s*[:=]\s*\S{8,}",
)]

PROMPT_PATTERNS = {
    "correction": r"^(no|nope|wrong|stop|wait|hold on|hang on)\b|\b(i said|i told you|already told|why did you|you didn'?t|you forgot)\b",
    "verify_ask": r"\b(verify|prove|double.?check|are you sure|confirm|test it|evidence|show me)\b",
    "plan_ask": r"\b(plan|design|approach|options|trade.?offs?)\b",
    "done_criteria": r"\b(done when|acceptance|success (criteria|looks like)|definition of done|should (pass|return|output))\b",
    "approval_only": r"^(ok|okay|yes|yep|y|do it|go|go ahead|proceed|sure|sounds good|lgtm|ship it|continue)\b[.! ]*$",
    "durable_rule": r"\b(remember|from now on|always|never|going forward)\b",
    "delegation_ask": r"\b(subagents?|agents|parallel|workflow|multi.?agent)\b",
    "merge_ask": r"\b(merge|ship it)\b",
}
FUN_USER = {
    "swears": r"\b(fuck\w*|shit\w*|damn\w*|goddamn\w*|wtf|crap)\b",
    "please": r"\b(please|pls)\b",
    "thanks": r"\b(thanks|thank you|thx|ty)\b",
    "laughs": r"\b(lol|lmao|haha\w*|heh)\b",
}
CLAUDISMS = {  # Claude's verbal tics, matched on lowercased reply text; counts only, never quoted back
    "You're absolutely right": r"you're absolutely right",
    "You're right to push back": r"\bright to push back\b|\bfair (pushback|push back|challenge)\b",
    "genuinely": r"\bgenuinely\b",
    "Want me to …?": r"\bwant me to\b[^?\n]{0,160}\?",
    "Say the word": r"\bsay the word\b",
    "silently / quietly": r"\b(silently|quietly)\b",
    "load-bearing": r"\b(load|weight)[- ]bearing\b",
    "worth flagging": r"\bworth (noting|flagging|calling out|knowing)\b|\b(one|two|three) things? worth\b",
    "It's not X, it's Y": r"\b(isn't|wasn't|aren't|not)\s(?!sure\b|yet\b)(just |only |about )?[^.?!\n]{1,50}?\s?[,—–;]\s*(but|it's|it is|that's|they're|it was)\b",
    "which is exactly": r"\bwhich is exactly\b",
    "the real question": r"\bthe real (question|issue|problem|risk|story|answer)\b",
    "honestly": r"\bthe honest (answer|read|version|take)\b|\bhonestly\b",
    "the tell / the catch": r"\bthe (tell|catch)\b",
    "footgun / landmine": r"\b(footgun|landmine)s?\b",
    "That's on me": r"\b(that's on me|my mistake|i was wrong|my bad)\b",
    "rather than guess": r"\brather than guess",
    "where things stand": r"\bwhere things stand\b",
    "Good question": r"\b(good|great) question\b",
}
BASH_PATTERNS = {
    "tests": r"\b(pytest|npm (run )?test|go test|cargo test|make (test|check))\b",
    "lint": r"\b(ruff|eslint|mypy|shellcheck|make lint)\b",
    "dry_run": r"--dry-run",
    "git_commit": r"\bgit commit\b", "git_push": r"\bgit push\b",
    "pr_create": r"gh pr create", "pr_merge": r"gh pr merge", "pr_checks": r"gh pr checks",
    "ssh": r"(^|[\s;&(])ssh\s", "sudo": r"\bsudo\b", "rm_rf": r"rm -rf", "docker": r"\bdocker\b",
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
    print(f"collect_cc: {msg}", file=sys.stderr)
    sys.exit(2)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(allow_abbrev=False, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--claude-home", default=str(Path.home() / ".claude"), help="default ~/.claude")
    p.add_argument("--out", default="metrics.json", help="output JSON path")
    p.add_argument("--tz", default=os.environ.get("TZ") or "local", help="IANA timezone for hour/day charts (default: this computer's)")
    p.add_argument("--since", help="YYYY-MM-DD inclusive")
    p.add_argument("--until", help="YYYY-MM-DD inclusive")
    p.add_argument("--year", type=int, help="shorthand for --since YEAR-01-01 --until YEAR-12-31")
    p.add_argument("--redact-projects", action="store_true", help="replace project names with labels that are stable within one run")
    p.add_argument("--dry-run", action="store_true", help="show what would be read and written; write nothing")
    a = p.parse_args()
    if a.year:
        if not 2020 <= a.year <= 2100:
            die("--year out of range")
        a.since, a.until = f"{a.year}-01-01", f"{a.year}-12-31"
    for k in ("since", "until"):
        v = getattr(a, k)
        if v and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            die(f"--{k} must be YYYY-MM-DD")
    try:
        a.zone = resolve_tz(a.tz)
    except Exception as e:
        die(f"timezone: {e}")
    a.home = Path(a.claude_home).expanduser().resolve()
    if not a.home.is_dir():
        die(f"{a.home} is not a directory")
    out = Path(a.out).expanduser()
    if out.exists() and out.is_dir():
        die("--out is a directory")
    a.outp = out
    return a


class Window:
    def __init__(self, since: str | None, until: str | None):
        self.lo = date.fromisoformat(since) if since else None
        self.hi = date.fromisoformat(until) if until else None

    def ok(self, d: date) -> bool:
        return (self.lo is None or d >= self.lo) and (self.hi is None or d <= self.hi)


def project_namer(redact: bool):
    home = str(Path.home())
    cache: dict[str, str] = {}
    salt = secrets.token_bytes(16)  # fresh each run: labels are stable within a run, not guessable

    def name(raw: str) -> str:
        n = (raw or "?").replace(home + "/projects/", "").replace(home, "~")
        n = n.replace("-" + home.strip("/").replace("/", "-") + "-projects-", "")
        if not redact:
            return n or "~"
        if n not in cache:
            cache[n] = "project-" + hashlib.sha256(salt + n.encode()).hexdigest()[:6]
        return cache[n]
    return name


def series_months(counter: dict, source: str) -> dict:
    ks = sorted(counter)
    return {"source": source, "months": ks, "values": [round(counter[k], 2) for k in ks]}


def series_labels(pairs, source: str) -> dict:
    pairs = list(pairs)
    return {"source": source, "labels": [str(k) for k, _ in pairs], "values": [v for _, v in pairs]}


def secret_hits(text: str) -> int:
    return sum(1 for r in SECRET_RES if r.search(text))


def history_stats(a, win: Window, pname) -> dict:
    path = a.home / "history.jsonl"
    out: dict = {"present": path.exists()}
    if not path.exists():
        return out
    month, hour, dow, proj, slash = C(), C(), C(), C(), C()
    days, sess_month, mo_days = set(), collections.defaultdict(set), collections.defaultdict(set)
    lens, words, pat = [], [], C()
    pastes = secret_prompts = n_text = late = 0
    fun_u, daycount = C(), C()
    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
                ts = datetime.fromtimestamp(int(d["timestamp"]) / 1000, tz=timezone.utc).astimezone(a.zone)
            except (ValueError, KeyError, TypeError):
                continue
            if not win.ok(ts.date()):
                continue
            m = ts.strftime("%Y-%m")
            month[m] += 1; hour[ts.hour] += 1; dow[ts.strftime("%a")] += 1
            days.add(ts.date()); mo_days[m].add(ts.date())
            daycount[ts.date()] += 1; late += ts.hour < 5
            proj[pname(d.get("project", ""))] += 1
            if d.get("sessionId"):
                sess_month[m].add(d["sessionId"])
            t = str(d.get("display", "")).strip()
            if d.get("pastedContents"):
                pastes += 1
                for pc in (d.get("pastedContents") or {}).values():
                    if isinstance(pc, dict) and secret_hits(str(pc.get("content", ""))):
                        secret_prompts += 1
                        break
            if secret_hits(t):
                secret_prompts += 1
            if t.startswith("/"):
                slash[t.split()[0][:40]] += 1
                continue
            if not t:
                continue
            n_text += 1
            lens.append(len(t)); words.append(len(t.split()))
            tl = t.lower()
            for k, p in FUN_USER.items():
                if re.search(p, tl):
                    fun_u[k] += 1
            for k, p in PROMPT_PATTERNS.items():
                if re.search(p, tl):
                    pat[k] += 1
    if not month:
        return out
    lens.sort(); words.sort()
    q = lambda xs, f: xs[min(len(xs) - 1, int(len(xs) * f))] if xs else 0
    dows = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    wb = [("1-5", 0), ("6-15", 0), ("16-40", 0), ("41-100", 0), ("100+", 0)]
    edges = [5, 15, 40, 100, 10**9]
    cnt = [0] * 5
    for w in words:
        cnt[next(i for i, e in enumerate(edges) if w <= e)] += 1
    out.update({
        "prompts": sum(month.values()), "text_prompts": n_text, "active_days": len(days),
        "first": min(days).isoformat(), "last": max(days).isoformat(),
        "prompts_with_pastes": pastes, "prompts_with_secret_shapes": secret_prompts,
        "prompt_words": {"median": q(words, .5), "p90": q(words, .9)},
        "prompt_chars": {"median": q(lens, .5), "p90": q(lens, .9)},
        "pattern_counts": dict(pat), "pattern_pct": {k: round(100 * v / max(n_text, 1), 2) for k, v in pat.items()},
        "slash_commands": slash.most_common(40),
        "fun": {"prompts": n_text, "pushback": pat.get("correction", 0), **{k: fun_u.get(k, 0) for k in FUN_USER},
                "late_night_prompts": late, "longest_prompt_words": max(words) if words else 0,
                "busiest_day": {"date": max(daycount, key=daycount.get).isoformat(), "prompts": max(daycount.values())}},
        "series": {
            "cc_prompts_by_month": series_months(month, "history.jsonl"),
            "cc_sessions_by_month": series_months({k: len(v) for k, v in sess_month.items()}, "history.jsonl sessionId"),
            "cc_active_days_by_month": series_months({k: len(v) for k, v in mo_days.items()}, "history.jsonl"),
            "hour_of_day": series_labels([(h, hour[h]) for h in range(24)], f"history.jsonl, {a.tz}"),
            "day_of_week": series_labels([(d, dow[d]) for d in dows], f"history.jsonl, {a.tz}"),
            "top_projects_by_prompts": series_labels(proj.most_common(12), "history.jsonl"),
            "prompt_length_words": series_labels([(b[0], cnt[i]) for i, b in enumerate(wb)], "history.jsonl"),
            "slash_commands_top": series_labels(slash.most_common(12), "history.jsonl"),
        },
    })
    return out


def transcript_stats(a, win: Window, pname) -> dict:
    root = a.home / "projects"
    files = glob.glob(str(root / "**" / "*.jsonl"), recursive=True)
    out: dict = {"files": len(files)}
    if not files:
        return out
    seen_u, seen_m = set(), set()
    tool, mcp, model, skills, agents, bash, compact_m, tools_m = C(), C(), C(), C(), C(), C(), C(), C()
    interrupts = rejects = errors = workflow = plan_exit = compactions = sub_tools = 0
    claud, a_text, dashes = C(), 0, 0
    model_span: dict = {}
    perm = C()
    spans: dict[str, list] = {}
    first_day = last_day = None
    cost: dict[str, float] = {}
    for fp in files:
        is_sub = "/subagents/" in fp
        try:
            fh = open(fp, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if line.startswith(SKIP_PREFIX):
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                t = d.get("type")
                if t == "permission-mode":
                    perm[str(d.get("permissionMode"))] += 1
                    continue
                if t == "cost-state":
                    sid = str(d.get("sessionId"))
                    cost[sid] = max(cost.get(sid, 0.0), float(d.get("totalCostUSD") or 0))
                    continue
                u = d.get("uuid")
                if not u or u in seen_u:
                    continue
                seen_u.add(u)
                try:
                    dt = datetime.fromisoformat(str(d.get("timestamp")).replace("Z", "+00:00")).astimezone(a.zone)
                except ValueError:
                    continue
                if not win.ok(dt.date()):
                    continue
                m = dt.strftime("%Y-%m")
                first_day = dt.date() if first_day is None or dt.date() < first_day else first_day
                last_day = dt.date() if last_day is None or dt.date() > last_day else last_day
                sid = str(d.get("sessionId"))
                if not is_sub:
                    s = spans.setdefault(sid, [dt, dt])
                    s[0], s[1] = min(s[0], dt), max(s[1], dt)
                if t == "system" and d.get("subtype") == "compact_boundary":
                    compactions += 1; compact_m[m] += 1
                    continue
                msg = d.get("message") or {}
                if t == "assistant":
                    mid = msg.get("id")
                    if mid and mid not in seen_m:
                        seen_m.add(mid)
                        if msg.get("model") and msg["model"] != "<synthetic>":
                            model[msg["model"]] += 1
                            ms = model_span.setdefault(str(msg["model"])[:60], [dt.date(), dt.date()])
                            ms[0], ms[1] = min(ms[0], dt.date()), max(ms[1], dt.date())
                    for b in msg.get("content") or []:
                        if isinstance(b, dict) and b.get("type") == "text":
                            txt = str(b.get("text") or "")
                            a_text += 1; dashes += txt.count("\u2014")
                            tl = txt.lower().replace("\u2019", "'")
                            for k, p in CLAUDISMS.items():
                                if re.search(p, tl):
                                    claud[k] += 1
                        if not isinstance(b, dict) or b.get("type") != "tool_use":
                            continue
                        n = str(b.get("name", "?")); inp = b.get("input") or {}
                        tool[n] += 1; tools_m[m] += 1
                        if is_sub:
                            sub_tools += 1
                        if n.startswith("mcp__"):
                            mcp[n.split("__")[1]] += 1
                        elif n == "Skill":
                            skills[str(inp.get("skill") or "?")[:60]] += 1
                        elif n in ("Agent", "Task"):
                            agents[str(inp.get("subagent_type") or "general")] += 1
                        elif n == "Workflow":
                            workflow += 1
                        elif n == "ExitPlanMode":
                            plan_exit += 1
                        elif n == "Bash":
                            cmd = str(inp.get("command", ""))
                            for k, p in BASH_PATTERNS.items():
                                if re.search(p, cmd):
                                    bash[k] += 1
                elif t == "user":
                    c = msg.get("content")
                    blocks = c if isinstance(c, list) else [{"type": "text", "text": c}] if isinstance(c, str) else []
                    for b in blocks:
                        if not isinstance(b, dict):
                            continue
                        txt = str(b.get("text") or "")
                        if "[Request interrupted" in txt:
                            interrupts += 1
                        if b.get("type") == "tool_result":
                            r = b.get("content")
                            r = " ".join(x.get("text", "") for x in r if isinstance(x, dict)) if isinstance(r, list) else str(r or "")
                            if "doesn't want to proceed" in r or "user doesn't want to take this action" in r:
                                rejects += 1
                            elif b.get("is_error"):
                                errors += 1
    total = sum(tool.values()) or 1
    hrs = sorted((v[1] - v[0]).total_seconds() / 3600 for v in spans.values())
    q = lambda xs, f: round(xs[min(len(xs) - 1, int(len(xs) * f))], 1) if xs else 0
    auto = sum(v for k, v in perm.items() if k in ("acceptEdits", "bypassPermissions", "auto", "dontAsk"))
    out.update({
        "covers": {"first": first_day.isoformat() if first_day else None, "last": last_day.isoformat() if last_day else None},
        "sessions": len(spans), "tool_calls": sum(tool.values()), "subagent_tool_calls": sub_tools,
        "interrupts": interrupts, "user_rejections": rejects, "tool_errors": errors,
        "interrupts_per_1k_tool_calls": round(1000 * interrupts / total, 2),
        "workflow_calls": workflow, "plan_mode_exits": plan_exit, "compactions": compactions,
        "permission_mode_records": dict(perm),
        "auto_permission_share_pct": round(100 * auto / max(sum(perm.values()), 1), 1) if perm else None,
        "session_span_hours": {"median": q(hrs, .5), "p90": q(hrs, .9), "max": q(hrs, 1),
                               "over_24h": sum(h > 24 for h in hrs), "over_7d": sum(h > 168 for h in hrs)},
        "api_equivalent_cost_usd": round(sum(cost.values()), 2) if cost else None,
        "skills_invoked": skills.most_common(25), "subagent_types": agents.most_common(15),
        "bash_pattern_counts": dict(bash), "models": model.most_common(10),
        "fun": {"claudisms": [[k, claud.get(k, 0)] for k in CLAUDISMS], "assistant_text_blocks": a_text, "em_dashes": dashes,
                "replies_since": first_day.isoformat() if first_day else None,
                "models": [[k, v[0].isoformat(), v[1].isoformat(), model.get(k, 0)] for k, v in sorted(model_span.items(), key=lambda kv: kv[1][0])]},
        "series": {
            "cc_tool_calls_by_month": series_months(tools_m, "~/.claude/projects transcripts"),
            "compactions_by_month": series_months(compact_m, "~/.claude/projects transcripts"),
            "tool_mix": series_labels([(k, round(100 * v / total, 1)) for k, v in tool.most_common(12)], "transcripts, % of tool calls"),
            "mcp_by_server": series_labels(mcp.most_common(10), "transcripts"),
            "verification_bash_counts": series_labels(sorted(bash.items(), key=lambda kv: -kv[1]), "Bash commands in transcripts"),
        },
    })
    return out


def harness_inventory(a) -> dict:
    """What is configured, not how it is used. Counts only; no rule text."""
    inv: dict = {}
    s_path = a.home / "settings.json"
    try:
        s = json.loads(s_path.read_text(encoding="utf-8")) if s_path.exists() else {}
    except ValueError:
        s = {}
        inv["settings_parse_error"] = True
    perms = s.get("permissions") or {}
    hooks = s.get("hooks") or {}
    nop = live = 0
    for groups in hooks.values():
        for g in groups or []:
            for h in (g or {}).get("hooks") or []:
                cmd = str((h or {}).get("command", "")).strip()
                if cmd in (":", "true", "exit 0", ""):
                    nop += 1
                else:
                    live += 1
    inv.update({
        "allow_rules": len(perms.get("allow") or []), "deny_rules": len(perms.get("deny") or []),
        "ask_rules": len(perms.get("ask") or []),
        "hook_events": sorted(hooks), "hooks_live": live, "hooks_noop": nop,
        "sandbox_enabled": bool((s.get("sandbox") or {}).get("enabled")),
        "default_mode": perms.get("defaultMode"),
        "plugins_enabled": len(s.get("enabledPlugins") or {}),
        "skills": len([p for p in (a.home / "skills").glob("*") if p.is_dir()]) if (a.home / "skills").is_dir() else 0,
        "agents": len(list((a.home / "agents").glob("*.md"))) if (a.home / "agents").is_dir() else 0,
        "commands": len(list((a.home / "commands").glob("*.md"))) if (a.home / "commands").is_dir() else 0,
        "global_claude_md_bytes": (a.home / "CLAUDE.md").stat().st_size if (a.home / "CLAUDE.md").exists() else 0,
        "memory_files": len(glob.glob(str(a.home / "projects" / "*" / "memory" / "*.md"))),
        "output_style": s.get("outputStyle"),
    })
    sizes = []
    proj_root = Path.home() / "projects"
    if proj_root.is_dir():
        for p in proj_root.glob("*/CLAUDE.md"):
            try:
                sizes.append(p.stat().st_size)
            except OSError:
                pass
    sizes.sort()
    inv["project_claude_md"] = {"count": len(sizes), "median_kb": round(sizes[len(sizes) // 2] / 1024, 1) if sizes else 0,
                                "max_kb": round(sizes[-1] / 1024, 1) if sizes else 0,
                                "over_25kb": sum(x > 25 * 1024 for x in sizes)}
    inv["series"] = {"harness_config_counts": series_labels([
        ("allow rules", inv["allow_rules"]), ("deny rules", inv["deny_rules"]), ("live hooks", live),
        ("no-op hooks", nop), ("skills", inv["skills"]), ("agents", inv["agents"]), ("memory files", inv["memory_files"]),
    ], "~/.claude settings and folders")}
    return inv


def gh_merge_times(win) -> dict:
    return {"skipped": "removed from this package: it makes no network calls"}


def main() -> None:
    a = parse_args()
    if a.dry_run:
        print(f"would read: {a.home/'history.jsonl'}, {a.home/'projects'}/**/*.jsonl, {a.home/'settings.json'}, "
              f"{a.home}/skills|agents|commands, ~/projects/*/CLAUDE.md (sizes only)")
        print(f"would write: {a.outp.resolve()}")
        return
    win = Window(a.since, a.until)
    pname = project_namer(a.redact_projects)
    hist = history_stats(a, win, pname)
    tr = transcript_stats(a, win, pname)
    inv = harness_inventory(a)
    ghs = gh_merge_times(win)
    fun = {**hist.pop("fun", {}), **tr.pop("fun", {})}
    series = {}
    for part in (hist, tr, inv, ghs):
        series.update(part.pop("series", {}))
    doc = {
        "schema": "my-year-metrics/1",
        "generated": datetime.now(a.zone).isoformat(timespec="minutes"),
        "window": {"since": a.since, "until": a.until, "tz": a.tz},
        "projects_redacted": a.redact_projects,
        "coverage_note": ("Transcript counts cover " + str(tr.get("covers")) + "; history.jsonl covers " + str(hist.get("first")) + " to " + str(hist.get("last")) +
                          ". If transcripts start later than history, older sessions were cleared from disk, not lost: check for a conversation archive or backup before calling them gone, and label transcript-only numbers with their real window."),
        "history": hist, "transcripts": tr, "harness": inv, "github": ghs,
        "series": series,
        "fun": fun,
    }
    a.outp.parent.mkdir(parents=True, exist_ok=True)
    a.outp.write_text(json.dumps(doc, indent=1, default=str), encoding="utf-8")
    print(f"wrote {a.outp} ({len(series)} chart series; {hist.get('prompts', 0)} prompts; {tr.get('tool_calls', 0)} tool calls)")
    print(f"coverage: transcripts {tr.get('covers')}; history {hist.get('first')} to {hist.get('last')}")


if __name__ == "__main__":
    main()
