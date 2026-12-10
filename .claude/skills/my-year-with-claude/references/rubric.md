# Rubric: 12 dimensions

Score each 1-10. The score is absolute quality, judged against what the published best
practice asks (references/benchmark.md), not against "people I've seen". Peer band is a
separate, relative claim and must say "inferred" wherever no population data exists. There
is no published per-user percentile for prompts, skills, hooks or MCP servers, so any
"top N%" is an inference.

Anchors: **2** absent or harmful · **5** typical: the default most users reach · **8** deliberate and
consistent, with evidence across months · **10** exemplary, and others could learn it from you.
A score of 9 or 10 needs evidence that would hold up for a stranger. If the evidence is thin,
cap the score at 6 and say so.
If there is no evidence at all (no export, nothing in the data that bears on it), the score is
`null` and the band is "not measured". Never fill in a default such as 5: it skews the mean and
any side-by-side comparison.

| id | Dimension | Measured signals (collector keys) | What earns an 8 |
|---|---|---|---|
| prompting | Prompting & task framing | `history.prompt_words`, `pattern_pct.done_criteria`, `approval_only`, `plan_ask`; sample prompts in transcripts | States a goal, a check and where to stop on most non-trivial tasks; corrections stay rare; few prompts are bare approvals |
| context-eng | Context engineering (CLAUDE.md, memory, rules) | `harness.global_claude_md_bytes`, `project_claude_md.*`, `memory_files` | CLAUDE.md is short and true: it holds verify commands, known traps and lessons that were corrected twice; it is trimmed often |
| harness-build | Harness building (skills, MCP, automation) | `harness.skills/agents/commands`, `skills_invoked`, `mcp_by_server` | Skills or servers with tests, versioning, and clear trigger descriptions that are actually invoked |
| enforcement | Enforcement: hooks, permissions, sandbox | `deny_rules`, `hooks_live` vs `hooks_noop`, `sandbox_enabled`, `auto_permission_share_pct` | Every rule that has no exceptions lives in a hook, a deny rule or the sandbox, and the amount of autonomy matches how strong those are |
| verification | Verification & testing discipline | `bash_pattern_counts.tests/lint/dry_run/pr_checks`, `pattern_pct.verify_ask` | Claude is always given a check it can run; evidence is asked for before "done"; there are rollback plans |
| delegation | Delegation & multi-agent | `subagent_types`, `workflow_calls`, `subagent_tool_calls` | Subagents or worktrees used for parallel work and fresh-eyes review, with briefs that are scoped |
| sec-hygiene | Security hygiene in your own Claude use | `prompts_with_secret_shapes`, `conversations_with_secret_shapes`, untrusted-input handling | Secrets never reach a prompt; pasted or fetched content is treated as data; connector scopes are as small as possible |
| cost | Cost & token economy | `api_equivalent_cost_usd`, `compactions`, model mix, `/clear` use | The model and effort level match the task, `/clear` is used between tasks, spending is watched |
| claudeai | claude.ai feature breadth | `feature_use`, `projects`, connectors, `turns_per_conversation` | Projects, artifacts, research, connectors and memory each used where they fit, not one mode for everything |
| session-hygiene | Session hygiene & focus | `session_span_hours`, `compactions_by_month`, parallel sessions | One goal per session, `/clear` and `/rename` used; sessions lasting days are rare and deliberate |
| knowledge | Knowledge capture & read-back | memory files, handoffs and recaps on disk, TODO age | What gets captured also gets read back and turned into rules; stale capture is pruned |
| teaching | Teaching & sharing | public repos, posts, talks, shared skills (ask the user) | Knowledge leaves your head: published, reviewed by others, used by someone else |

## The nine questions the review must answer

1. Where am I **normal**? This means typical, which is fine and not an insult. Say so plainly.
2. Where do I **excel**? This needs evidence a stranger would accept.
3. Where am I **weakest**? Rank by risk times frequency, not by score alone.
4. How do I **improve**? Give concrete moves tied to the weakest dimensions, and put automation before discipline.
5. One thing I do that is **solid and proven**: a practice with a published reason it works.
6. Something **most others do that I miss**. Verify it is absent by searching the logs, not by assuming.
7. Something **I do that others don't**, and why it is rare. Name its downside too.
8. How could I **mentor**? Give formats, audiences, and what to sanitize first.
9. How can I **seek mentoring**? Give real venues with URLs and a first step for each. This review is offline, so you can't check the links: prefer well-known, stable addresses (official docs and community pages, or ones listed in `references/benchmark.md`), and end the first venue's `why` with "(link not checked; this review is offline)".

## Honesty rules

- No flattery. If a dimension is merely typical, give it 5 and say so.
- A weakness reframed as a strength ("ships fast" for "nobody reviews") is a finding against the draft.
- Separate what you measured from what you inferred, in every evidence line.
- An absence claim ("never uses X") must name the search that came back empty.
- Name the coverage gaps (pruned transcripts, partial months, missing exports) in the caveats.
