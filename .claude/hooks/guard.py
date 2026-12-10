#!/usr/bin/env python3
"""Review guard (PreToolUse). Active only inside this folder. Allowlist, not blocklist.

Bash may run only:
  - one of the review's own scripts:
      py -3 [-I] | python3 [-I] | python [-I]  .claude/skills/my-year-with-claude/scripts/<name>.py ...
    with --out (or --export-compare) required and inside out/, every other argument a plain
    value or a path inside this folder, and no --claude-home
  - ls, cat, head, tail, wc, pwd, date: on paths inside this folder, outside in/
Nothing that opens or launches anything (no open, start, browsers), and no web address
anywhere in a command. Shell syntax is refused, so nothing can be chained, expanded or
redirected: $ ` \\ and newlines anywhere, and ; & | < > ( ) { } * ? [ ] ~ # ! outside quotes.
Read, Grep and Glob stay in this folder, outside in/. Write and Edit stay in out/. Skill,
TodoWrite, AskUserQuestion and ToolSearch are allowed; every other tool (web, subagents,
MCP) is refused.
Exit 2 blocks the call and tells Claude why. Anything unexpected, including a crash in this
file, also exits 2: the guard fails closed.
"""
import json
import os
import re
import shlex
import sys

OWN = {"collect_cc.py", "sample_prompts.py", "parse_claude_ai_export.py", "build_board.py"}
VIEW = {"ls", "cat", "head", "tail", "wc", "pwd", "date"}


class Blocked(Exception):
    pass


def block(why):
    raise Blocked(why)


def norm(p):
    return os.path.normcase(os.path.realpath(p))


def plain(cmd):
    """True if cmd has no shell syntax. $ ` \\ and newlines are refused anywhere; the other
    special characters are fine inside quotes, where the shell treats them as text."""
    if re.search(r"[$`\\\n\r]", cmd):
        return False
    q = None
    for c in cmd:
        if q:
            if c == q:
                q = None
        elif c in "'\"":
            q = c
        elif c in ";&|<>(){}*?[]~#!":
            return False
    return q is None


def check(ev):
    tool = ev.get("tool_name", "")
    inp = ev.get("tool_input") or {}
    proj = norm(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    out_dir = os.path.join(proj, "out")
    in_dir = os.path.join(proj, "in")  # raw export files: only the scripts may read them
    scripts = os.path.join(proj, ".claude", "skills", "my-year-with-claude", "scripts")

    def real(path):
        p = os.path.expanduser(str(path))
        return norm(p if os.path.isabs(p) else os.path.join(proj, p))

    def inside(path, base=proj):
        p = real(path)
        return p == base or p.startswith(base + os.sep)

    def viewable(path):
        return bool(str(path)) and inside(path) and not inside(path, in_dir)

    if tool == "Bash":
        cmd = str(inp.get("command", "")).strip()
        if not plain(cmd):
            block("shell syntax isn't allowed here; run one plain command with forward slashes.")
        if "://" in cmd or re.search(r"\b(www\.|mailto:)", cmd, re.I):
            block("no web addresses in commands; this review is offline.")
        try:
            argv = shlex.split(cmd)
        except ValueError:
            block("couldn't parse that command.")
        if not argv:
            block("empty command.")
        if "/" in argv[0]:
            block("run commands by their plain name (python3, py, python, ls), not a path.")
        exe = argv[0].lower()
        if exe.endswith(".exe"):
            exe = exe[:-4]
        if re.fullmatch(r"python(3(\.\d+)?)?|py", exe):
            rest = argv[1:]
            if exe == "py" and rest[:1] and re.fullmatch(r"-3(\.\d+)?", rest[0]):
                rest = rest[1:]
            if rest[:1] == ["-I"]:
                rest = rest[1:]
            if not rest or rest[0].startswith("-"):
                block("Python may only run the review's own scripts.")
            script = real(rest[0])
            if os.path.dirname(script) != scripts or os.path.basename(script) not in OWN:
                block("Python may only run the review's own scripts.")
            args = rest[1:]
            if any(a.startswith("--") and "=" in a for a in args):
                block("write options as '--name VALUE' with a space.")
            if "--claude-home" in args:
                block("the scripts read your own Claude folder only; leave out --claude-home.")
            for a in args:  # every value is a plain word or a path inside this folder
                if not a.startswith("-") and not inside(a):
                    block("arguments must be plain values or paths inside this folder: " + a[:60])
            dests = [args[i + 1] for i, a in enumerate(args) if a in ("--out", "--export-compare") and i + 1 < len(args)]
            if any(a in ("--out", "--export-compare") for a in args[-1:]):
                block("--out needs a path inside out/.")
            dry = any(a in ("--dry-run", "-h", "--help") for a in args)
            if not dests and not dry:
                block("give --out with a path inside out/ (or --export-compare for build_board.py).")
            if any(not inside(d, out_dir) or real(d) == out_dir for d in dests):
                block("--out and --export-compare must name a file inside out/.")
        elif exe in VIEW:
            for a in argv[1:]:
                if not a.startswith("-") and not viewable(a):
                    block("only files inside this folder, outside in/, can be listed or viewed.")
        else:
            block("only the review's scripts and simple viewing commands (ls, cat, head, tail, wc) run here.")
    elif tool in ("Read", "NotebookRead"):
        if not viewable(inp.get("file_path") or inp.get("notebook_path") or ""):
            block("reads stay inside this folder, outside in/; use out/metrics.json and out/prompts-digest.md.")
    elif tool in ("Grep", "Glob"):
        if not viewable(inp.get("path") or proj) or (tool == "Grep" and not inp.get("path")):
            block("search a specific folder here, such as out or .claude, not the whole folder or in/.")
        pat = str(inp.get("pattern", ""))
        if tool == "Glob" and (os.path.isabs(pat) or pat.startswith("~") or ".." in pat or "in/" in pat or pat.startswith("**")):
            block("searches stay inside this folder.")
    elif tool in ("Skill", "TodoWrite", "AskUserQuestion", "ToolSearch"):
        pass
    elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        if not inside(inp.get("file_path") or inp.get("notebook_path") or "", out_dir):
            block("writes stay inside out/.")
    else:
        block(str(tool) + " isn't used by this review.")


def main():
    try:
        ev = json.load(sys.stdin)
        if not isinstance(ev, dict):
            block("unexpected input.")
        check(ev)
    except Blocked as e:
        print("Blocked by the my-year-with-claude guard: " + str(e), file=sys.stderr)
        sys.exit(2)
    except Exception as e:  # fail closed: a guard that crashes must not wave the call through
        print("Blocked by the my-year-with-claude guard: it hit an error (" + type(e).__name__ + "), so it refused to be safe.", file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
