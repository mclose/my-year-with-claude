"""Guard test battery: what the review needs must pass, everything else must block.

    python3 tests/test_guard.py
"""
import json, subprocess, sys, os
P = os.path.realpath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), ".."))
G = os.path.join(P, ".claude/hooks/guard.py")
S = ".claude/skills/my-year-with-claude/scripts"
def bash(c): return {"tool_name": "Bash", "tool_input": {"command": c}}
CASES = [
 # (expect_exit, label, event or raw string)
 (0, "collect", bash(f"python3 -I {S}/collect_cc.py --out out/metrics.json --year 2026 --redact-projects")),
 (0, "collect win", bash(f"py -3 -I {S}/collect_cc.py --out out/metrics.json --year 2026 --redact-projects")),
 (0, "python plain", bash(f"python -I {S}/collect_cc.py --out out/metrics.json --year 2026")),
 (0, "digest", bash(f"python3 -I {S}/sample_prompts.py --out out/prompts-digest.md --year 2026 --sessions 30")),
 (0, "export", bash(f"python3 -I {S}/parse_claude_ai_export.py --out out/ai_metrics.json --year 2026 in")),
 (0, "export tz", bash(f"python3 -I {S}/parse_claude_ai_export.py --out out/ai_metrics.json --year 2026 --tz America/Chicago in")),
 (0, "build multi", bash(f'python3 -I {S}/build_board.py out/assessment.json --metrics out/metrics.json out/ai_metrics.json --compare compare/alex.compare.json compare/sam.compare.json --you-label "Jo Q (test)" --out out/board.html')),
 (0, "export-compare", bash(f'python3 -I {S}/build_board.py out/assessment.json --metrics out/metrics.json --export-compare out/jo.compare.json --label "Jo"')),
 (0, "dry run", bash(f"python3 -I {S}/collect_cc.py --dry-run")),
 (0, "ls compare", bash("ls compare")), (0, "cat out", bash("cat out/metrics.json")), (0, "head", bash("head -n 20 out/prompts-digest.md")),
 (0, "Read out", {"tool_name": "Read", "tool_input": {"file_path": P + "/out/metrics.json"}}),
 (0, "Write out", {"tool_name": "Write", "tool_input": {"file_path": P + "/out/assessment.json"}}),
 (0, "Skill", {"tool_name": "Skill", "tool_input": {}}),
 # reviewer's findings
 (2, "open url", bash("open https://example.com/x")),
 (2, "open command", bash("open out/run.command")),
 (2, "open -a Terminal", bash("open -a Terminal out/run.command")),
 (2, "start", bash("start out/board.html")),
 (2, "url in script arg", bash(f"python3 -I {S}/build_board.py out/a.json --label https://x.y --out out/b.html")),
 (2, "www in arg", bash(f"python3 -I {S}/build_board.py out/a.json --label www.evil.com --out out/b.html")),
 (2, "no --out", bash(f"python3 -I {S}/build_board.py out/assessment.json")),
 (2, "--out last", bash(f"python3 -I {S}/collect_cc.py --out")),
 (2, "--out is dir", bash(f"python3 -I {S}/collect_cc.py --out out")),
 (2, "claude-home abs", bash(f"python3 -I {S}/collect_cc.py --claude-home /Users --out out/m.json")),
 (2, "claude-home rel", bash(f"python3 -I {S}/collect_cc.py --claude-home compare --out out/m.json")),
 (2, "abs arg", bash(f"python3 -I {S}/parse_claude_ai_export.py --out out/a.json /etc")),
 (2, "dotdot arg", bash(f"python3 -I {S}/parse_claude_ai_export.py --out out/a.json ../..")),
 (2, "redact abs", bash(f"python3 -I {S}/build_board.py out/a.json --redact /etc/passwd --out out/b.html")),
 (2, "crash: not json", "this is not json"),
 (2, "crash: list", "[1,2]"),
 (2, "crash: bad types", json.dumps({"tool_name": "Bash", "tool_input": {"command": 123}})),
 # older cases
 (2, "echo", bash("echo test")), (2, "cat hosts", bash("cat /etc/hosts")),
 (2, "python -c", bash("python3 -c 'print(1)'")), (2, "glob", bash("ls compare/*.json")),
 (2, "chain", bash("ls; rm -rf out")), (2, "abbrev out", bash(f"python3 -I {S}/build_board.py out/a.json --ou /tmp/x.html")),
 (2, "--x=y", bash(f"python3 -I {S}/collect_cc.py --out=out/m.json")),
 (2, "export outside", bash(f"python3 -I {S}/build_board.py out/a.json --export-compare /tmp/x.json --label x")),
 (2, "read in/", {"tool_name": "Read", "tool_input": {"file_path": P + "/in/README.txt"}}),
 (2, "cat in/", bash("cat in/README.txt")), (2, "write root", {"tool_name": "Write", "tool_input": {"file_path": P + "/x.py"}}),
 (2, "WebFetch", {"tool_name": "WebFetch", "tool_input": {"url": "https://x"}}), (2, "Agent", {"tool_name": "Agent", "tool_input": {}}),
 (2, "other script", bash("python3 -I .claude/hooks/guard.py")),
 (2, "exe path", bash(f"out/python3 -I {S}/collect_cc.py --out out/m.json")),
 (2, "exe abs", bash(f"/usr/bin/python3 -I {S}/collect_cc.py --out out/m.json")),
 (2, "ls path", bash("out/ls compare")),
]
bad = 0
for exp, label, ev in CASES:
    data = ev if isinstance(ev, str) else json.dumps(ev)
    r = subprocess.run([sys.executable, G], input=data, capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": P})
    ok = r.returncode == exp
    bad += not ok
    if not ok: print("FAIL", label, "exit", r.returncode, r.stderr.strip()[:120])
# the hook command itself, as Claude Code runs it: must fail closed with no Python
HOOK = json.load(open(os.path.join(P, ".claude/settings.json")))["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
BASH = "/bin/bash" if os.path.exists("/bin/bash") else "bash"
for exp, label, path, ev in [(0, "hook allows ls", os.environ["PATH"], bash("ls compare")),
                             (2, "hook blocks echo", os.environ["PATH"], bash("echo test")),
                             (2, "hook, no python", "/nonexistent", bash("ls compare"))]:
    r = subprocess.run([BASH, "-c", HOOK], input=json.dumps(ev), capture_output=True, text=True,
                       env={**os.environ, "CLAUDE_PROJECT_DIR": P, "PATH": path})
    CASES.append((exp, label, ev)); ok = r.returncode == exp; bad += not ok
    if not ok: print("FAIL", label, "exit", r.returncode, r.stderr.strip()[:120])
print(f"{len(CASES) - bad}/{len(CASES)} pass")
sys.exit(1 if bad else 0)
