#!/usr/bin/env python3
"""Render assessment.json (+ optional metrics files) into the single-file board.

Two modes:
  private (default)  everything, for you
  --share            a copy safe to hand to a mentor or post: evidence, examples,
                     project/connector names and non-public sources dropped; emails,
                     IPs, home paths, internal hostnames, secret shapes and every term
                     in --redact (one per line) replaced; the result is re-scanned and
                     the build FAILS if any redact term or secret shape survives.

    python3 -I build_board.py --dry-run assessment.json --metrics metrics.json ai_metrics.json
    python3 -I build_board.py assessment.json --metrics metrics.json --out board.html
    python3 -I build_board.py assessment.json --metrics metrics.json --share --redact redact.txt --out wrap.html

Comparing two people (same rubric, scored separately):
    python3 -I build_board.py mine.json --export-compare me.compare.json --label "Matthew"   # scores + wrap stats only
    python3 -I build_board.py theirs.json --compare me.compare.json --you-label "Sam" --out board.html
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "assets" / "board-template.html"
PLACEHOLDER = "/*__DATA__*/null"
SECRET_RES = [re.compile(p) for p in (
    r"sk-ant-[A-Za-z0-9_-]{20,}", r"sk-[A-Za-z0-9]{32,}", r"gh[pousr]_[A-Za-z0-9]{30,}",
    r"github_pat_[A-Za-z0-9_]{40,}", r"AKIA[0-9A-Z]{16}", r"xox[abprs]-[A-Za-z0-9-]{10,}",
    r"eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"AIza[0-9A-Za-z_-]{35}",
)]
GENERIC_RES = [
    (re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "[email]"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}(?:/\d{1,2})?\b"), "[ip]"),
    (re.compile(r"\b[0-9a-f]{1,4}(?::[0-9a-f]{0,4}){3,7}(?:/\d{1,3})?\b", re.I), "[ip]"),
    (re.compile(r"(?:/home|/Users)/[\w.-]+"), "~"),
    (re.compile(r"\b(?:[a-z0-9-]+\.){2,}(?:net|com|org|io|dev|lab|local|internal|lan)\b", re.I), "[host]"),
]
SHARE_DROP_METRICS = {"top_projects_by_prompts", "mcp_by_server", "claude_ai_connectors"}


def die(msg: str) -> None:
    print(f"build_board: {msg}", file=sys.stderr)
    sys.exit(2)


def load_json(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        die(f"cannot read {p}: {type(e).__name__}")
    if not isinstance(d, dict):
        die(f"{p} is not a JSON object")
    return d


FUN_NUM = ("prompts", "pushback", "swears", "please", "thanks", "laughs", "late_night_prompts",
           "longest_prompt_words", "em_dashes", "assistant_text_blocks")


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 1e9


def clean_fun(f) -> dict:
    """Counts only: the just-for-fun numbers that may travel in a compare file."""
    if not isinstance(f, dict):
        return {}
    out = {k: int(f[k]) for k in FUN_NUM if _num(f.get(k))}
    bd = f.get("busiest_day")
    if isinstance(bd, dict) and _num(bd.get("prompts")):
        out["busiest_day"] = {"prompts": int(bd["prompts"]), "date": str(bd.get("date", ""))[:10]}
    cl = f.get("claudisms")
    if isinstance(cl, list):
        out["claudisms"] = [[str(x[0])[:40], int(x[1])] for x in cl[:30]
                            if isinstance(x, list) and len(x) == 2 and _num(x[1])]
    return out


def merge_metrics(assess: dict, files: list[Path]) -> int:
    """Copy chart series from collector outputs into assessment.metrics (assessor's own entries win)."""
    m = assess.setdefault("metrics", {})
    added = 0
    for f in files:
        for k, v in (load_json(f).get("series") or {}).items():
            if k not in m and isinstance(v, dict) and isinstance(v.get("values"), list) and any(v["values"]):
                m[k] = v
                added += 1
    return added


def walk(o, fn):
    if isinstance(o, dict):
        return {k: walk(v, fn) for k, v in o.items()}
    if isinstance(o, list):
        return [walk(v, fn) for v in o]
    return fn(o) if isinstance(o, str) else o


def share_copy(a: dict, terms: list[str]) -> dict:
    s = copy.deepcopy(a)
    for d in s.get("dimensions", []):
        d.pop("evidence", None)
    for k in ("solid_proven", "unique_to_you"):
        (s.get("answers", {}).get(k) or {}).pop("evidence", None)
    for t in s.get("timeline", []):
        t.pop("evidence", None)
    for ap in s.get("anti_patterns", []):
        ap.pop("example", None)
    s["metrics"] = {k: v for k, v in (s.get("metrics") or {}).items() if k not in SHARE_DROP_METRICS}
    for v in s["metrics"].values():
        if isinstance(v, dict):
            v["source"] = "local usage logs"
    s["sources"] = [x for x in s.get("sources", []) if re.match(r"^https://", str(x.get("ref", "")))]
    term_res = [re.compile(re.escape(t), re.I) for t in terms]

    def red(x: str) -> str:
        for r in SECRET_RES:
            x = r.sub("[secret]", x)
        for r in term_res:
            x = r.sub("[redacted]", x)
        for r, rep in GENERIC_RES:
            x = r.sub(rep, x)
        return x
    srcs = s.pop("sources")
    s = walk(s, red)
    def public_ref(ref: str) -> bool:
        return not any(r.search(ref) for r in term_res)
    s["sources"] = [{"label": red(str(x.get("label", ""))), "ref": x["ref"]} for x in srcs if public_ref(str(x["ref"]))]
    s["store_key"] = "share"
    return s


def render(data: dict) -> str:
    tpl = TEMPLATE.read_text(encoding="utf-8")
    if tpl.count(PLACEHOLDER) != 1:
        die("template placeholder missing or duplicated")
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("</", "<\\/").replace("<!--", "<\\!--").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return tpl.replace(PLACEHOLDER, blob)


def main() -> None:
    ap = argparse.ArgumentParser(allow_abbrev=False, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("assessment")
    ap.add_argument("--metrics", nargs="*", default=[], help="collector outputs to merge as charts")
    ap.add_argument("--out", default="board.html")
    ap.add_argument("--share", action="store_true")
    ap.add_argument("--redact", help="file of terms to redact in --share mode (names, clients, hosts), one per line")
    ap.add_argument("--compare", nargs="*", default=[], help="one or more .compare.json files made by --export-compare (up to 6): one marker per person on every gauge")
    ap.add_argument("--you-label", help="name for this person in the comparison (default: You)")
    ap.add_argument("--export-compare", metavar="OUT", help="write a scores-and-stats-only file for someone else to compare against, then exit")
    ap.add_argument("--label", help="name to put in the --export-compare file")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    assess = load_json(Path(a.assessment).expanduser())
    for req in ("headline", "dimensions", "answers"):
        if req not in assess:
            die(f"assessment.json missing '{req}' (see references/assessment-schema.md)")
    for d in assess["dimensions"]:
        sc = d.get("score")
        if sc is not None and not (isinstance(sc, (int, float)) and not isinstance(sc, bool) and 0 <= sc <= 10):
            die(f"dimension {d.get('id')!r}: score must be 0-10, or null when not measured")
    mfiles = [Path(x).expanduser() for x in a.metrics]
    added = merge_metrics(assess, mfiles)
    for f in mfiles:  # just-for-fun counts; the assessor's own entries win
        fu = load_json(f).get("fun")
        if isinstance(fu, dict):
            tgt = assess.setdefault("fun", {})
            for k, v in fu.items():
                tgt.setdefault(k, v)
    if a.export_compare:
        if not a.label:
            die("--export-compare needs --label")
        cmp = {"schema": "my-year-compare/1", "label": a.label[:40],
               "scores": {str(d.get("id")): d.get("score") for d in assess["dimensions"]
                          if d.get("id") and _num(d.get("score"))},
               "stats": [{"label": str(x.get("label", ""))[:60], "value": str(x.get("value", ""))[:30]}
                         for x in (assess.get("wrap") or {}).get("stats", [])],
               "fun": clean_fun(assess.get("fun")),
               "note": f"{a.label[:40]}, scored on the same rubric in a separate review."}
        body = json.dumps(cmp, ensure_ascii=False)
        if any(r.search(body) for r in SECRET_RES):
            die("secret-shaped string in compare export; not writing")
        if a.dry_run:
            print(f"would write {Path(a.export_compare).resolve()} ({len(cmp['scores'])} scores, {len(cmp['stats'])} stats, {len(cmp['fun'])} fun counts)")
            return
        Path(a.export_compare).expanduser().write_text(json.dumps(cmp, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"wrote {a.export_compare} ({len(cmp['scores'])} scores, {len(cmp['stats'])} stats, {len(cmp['fun'])} fun counts; no evidence, no text)")
        return
    if len(a.compare) > 6:
        print(f"note: comparing the first 6 of {len(a.compare)} files", file=sys.stderr)
    people = []
    for cf in a.compare[:6]:
        c = load_json(Path(cf).expanduser())
        if c.get("schema") != "my-year-compare/1" or not isinstance(c.get("scores"), dict):
            die(f"{cf}: not a my-year-compare/1 export")
        people.append({
            "label": str(c.get("label", "Comparison"))[:40],
            "scores": {str(k)[:40]: v for k, v in c["scores"].items() if _num(v) and v <= 10},
            "stats": [{"label": str(x.get("label", ""))[:60], "value": str(x.get("value", ""))[:30]}
                      for x in c.get("stats", []) if isinstance(x, dict)][:8],
            "fun": clean_fun(c.get("fun")) or None,
            "note": str(c.get("note", ""))[:200]})
    if people:
        assess["people"] = people
    if a.you_label:
        assess["you_label"] = a.you_label[:40]
    terms = []
    if a.redact:
        terms = [t.strip() for t in Path(a.redact).expanduser().read_text(encoding="utf-8").splitlines() if t.strip() and not t.startswith("#")]
        if any(len(t) < 3 for t in terms):
            die("redact terms must be at least 3 characters")
    data = share_copy(assess, terms) if a.share else assess
    out = Path(a.out).expanduser()
    if a.dry_run:
        print(f"would merge {added} chart series from {len(mfiles)} metrics file(s)")
        print(f"mode: {'share (redacted, evidence dropped)' if a.share else 'private'}; redact terms: {len(terms)}")
        print(f"would write: {out.resolve()}")
        return
    html = render(data)
    if a.share:
        body = json.dumps(data, ensure_ascii=False)
        leaks = [f"term {t!r}" for t in terms if re.search(re.escape(t), body, re.I)]
        leaks += ["a secret-shaped string" for r in SECRET_RES if r.search(body)]
        if leaks:
            die("share build refused, still present: " + ", ".join(sorted(set(leaks))) + "; not writing")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({'share' if a.share else 'private'}; {len(data.get('metrics', {}))} charts; {len(html.splitlines())} lines)")


if __name__ == "__main__":
    main()
