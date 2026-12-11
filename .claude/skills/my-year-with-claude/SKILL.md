---
name: my-year-with-claude
description: >-
  Honest year-in-review of how this person uses Claude Code (and claude.ai if they
  have an export), scored on a fixed 12-part rubric so it can be compared side by side
  with another person's review. Read-only: measures with bundled scripts, reads only a
  redacted digest of typed prompts, writes only inside this folder. Use when the user
  types /my-year-with-claude or asks for their Claude year in review.
compatibility: Claude Code on Windows, macOS or Linux; Python 3.9+ (stdlib only). Runs offline.
metadata:
  version: "1.2.1"
---

# My Year with Claude

You're reviewing how this person has used Claude this year, as an honest, useful page they
can learn from. Other people's reviews (`compare/*.compare.json`), if any, sit beside it on the same
rubric, so the scores line up.

## Ground rules (a guard hook in this folder also enforces them)

- **Read-only, offline, inside this folder.** Write only under `out/`. Never change their
  settings, memory, projects, other folders or git repos.
- **Say plainly what left the computer.** The scripts are offline, but everything you read in this
  session, including the prompt sample, went to Anthropic as part of it. Never write that nothing
  left the computer, on the board or in chat. Say it was measured from local logs, with a redacted
  prompt sample read by Claude.
- **Never open raw history or transcripts.** Use only `out/metrics.json` (counts) and
  `out/prompts-digest.md` (redacted samples of their typed prompts). The guard blocks
  everything else, and that block is intentional. Don't try to work around it.
- **Never write a secret, or any text around one.** If the digest shows a redaction mark
  like `[name=value]` or `[token]`, you may say "a credential-looking value appeared in a
  prompt on <date>". Never guess at what it was.
- **No client, company or third-party names** in the page. Describe the kind of work instead.
- **Tone:** candid and kind. A 5 is typical, and say so. Every score gets one line of evidence.

## Steps

1. **Ask once, in a single message:**
   - their first name, for the page
   - the year (default: this year)
   - whether they have a claude.ai export zip to include (optional; Settings → Privacy →
     Export data). The export now arrives as several zip files. If they want it included, they put
     all of them (zipped or already extracted) in this folder's `in/` folder first.

   Times are shown in the computer's own timezone; don't ask about it.
2. **Measure.** Run each command exactly as shown. Claude Code will ask them to approve each one. Tell them what each does before it runs.
   `PY` below means `py -3` on Windows and `python3` on macOS or Linux. If they told you their
   Python command is something else (`python`, say), use that instead; the guard allows `python` too. Use forward slashes
   and relative paths only: the guard refuses anything else, including `\`, `~`, `;`, `|`,
   `>` and `--name=value`. If it blocks a command, don't look for another way. Tell the
   person what was blocked.
   ```
   PY -I .claude/skills/my-year-with-claude/scripts/collect_cc.py --out out/metrics.json --year <Y> --redact-projects
   PY -I .claude/skills/my-year-with-claude/scripts/sample_prompts.py --out out/prompts-digest.md --year <Y> --sessions 30
   PY -I .claude/skills/my-year-with-claude/scripts/parse_claude_ai_export.py --out out/ai_metrics.json --year <Y> in   # only if they added the export
   ```
   Read the `coverage:` line the collector prints. If transcripts start later than history,
   older sessions were cleared from disk. Label transcript-only numbers with their real
   window, and never say history is "gone".
3. **Read** `out/metrics.json` and `out/prompts-digest.md`. Look for:
   - how they frame requests
   - how often they correct Claude, and how
   - what they ask Claude to verify
   - one long session vs many focused ones
   - which features show up: plan mode, subagents, skills, MCP, hooks
4. **Score** the 12 dimensions in `references/rubric.md`. Use the same dimension `id`s so
   the comparison lines up. Some dimensions may not matter for their work (for example,
   building MCP servers). Still score them honestly, but say so in the verdict, and aim the
   plan and drills at what matters for them. If there's no evidence for a dimension at all
   (claude.ai breadth with no export, for example), set its score to `null` with the band
   "not measured". Never put in a default number. Answer the nine questions in the rubric. Write
   `out/assessment.json` in the shape given in `references/assessment-schema.md`, including:
   - `"title": "<Name>'s year with Claude"` and a `wrap` block
   - six wrap stats, labelled exactly as the comparison file labels them where you have the
     number: "Claude Code prompts", "claude.ai conversations", "Claude Code tool calls",
     "active days", "auto-approved", "median PR open to merge" (use "—" if not measured)
   - 6-8 drills: practical things to try in their next sessions
   - a 7/30/90-day plan
   - no Docker or lab exercises
5. **Challenge it.** Make three passes with `references/critics.md`: evidence, then
   anti-flattery, then realism. Do them yourself, one after another; no subagents. Fix what
   they find, then write the final
   `out/assessment.json`.
6. **Build:**
   ```
   PY -I .claude/skills/my-year-with-claude/scripts/build_board.py out/assessment.json --metrics out/metrics.json [out/ai_metrics.json] --compare compare/<a>.compare.json [compare/<b>.compare.json ...] --you-label "<Name>" --out out/board.html
   PY -I .claude/skills/my-year-with-claude/scripts/build_board.py out/assessment.json --metrics out/metrics.json --export-compare out/<name>.compare.json --label "<Name>"
   ```
   Run `ls compare` first and pass each `.compare.json` file by name, up to six; wildcards are
   blocked. If there are none, leave `--compare` out. The second command writes the file they send to friends: their 12 scores, the six
   stats and the just-for-fun counts, with no text. If they later drop a friend's file into
   `compare/` and ask for it, rerun only the first command.
7. **Finish.** Tell them, in a short message:
   - open `out/board.html` (double-click it in File Explorer or Finder)
   - their headline
   - the three moves to try first
   - that nothing outside this folder was changed, and that deleting the folder removes
     everything this review created (Claude Code's own record of this session stays in its
     usual history)
