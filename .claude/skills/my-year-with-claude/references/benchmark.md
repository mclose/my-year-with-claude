# Outside baseline (compiled December 2026; recheck the links before quoting)

What is known about typical and expert use, with sources. Use it for peer-band claims and to
decide what counts as "commonly done". Where nothing is published, say so. Do not invent
statistics.

## Studies with population numbers

- **Anthropic, "Agentic coding and persistent returns to expertise" (2026-06):** about
  400k interactive Claude Code sessions from about 235k people. Verified success was 15% for
  novices against 28-33% for intermediate users and above. Abandonment was 19% against 5-7%.
  Most of the gain comes between novice and intermediate. The three signals that mark expertise
  are how precisely the user directs, what the user asks Claude to verify, and who corrects
  whom. https://www.anthropic.com/research/claude-code-expertise
- **Anthropic, "Measuring AI agent autonomy in practice" (2026-02):** full auto-approve
  rises from about 20% of sessions for new users to over 40% by about 750 sessions. The
  interrupt rate also rises, from about 5% of steps to about 9%: experienced users let Claude
  run and step in. These figures come from secondary coverage.
  https://www.anthropic.com/research/measuring-agent-autonomy
- **Anthropic, "AI Fluency Index" (2026-02, claude.ai):** 85.7% of conversations iterate.
  About 30% tell Claude how to interact. Users scrutinize less while an artifact is being
  built. The 4D framework is Delegation, Description, Discernment and Diligence.
  https://anthropic.com/research/AI-fluency-index · https://www.anthropic.com/ai-fluency
- **Public-repo survey of 2,500 repos (third party, methodology not audited):** 84.9% have
  a CLAUDE.md, 24.6% custom subagents, 17.0% a project `.mcp.json` and 13.3% hooks. It measures
  repository config, not people.
  https://dev.to/speedy_devv/i-analyzed-2500-public-claude-code-repos-85-have-a-claudemd-only-25-use-subagents-229i
- **Not published anywhere:** a per-user percentile for prompts, sessions, skills authored,
  MCP servers built or hooks configured. Any "top N%" claim is an inference.

## Best practice, from Anthropic's own docs

The core idea of https://code.claude.com/docs/en/best-practices is: *tell Claude what it
can't see, give it a check to run, and enforce the rules that can't have exceptions.*

- **Deterministic beats hopeful.** CLAUDE.md, prompts and skills are suggestions. Hooks, deny
  rules, the sandbox, managed settings, Stop hooks and CI are enforcement. "If something has
  to happen every time, make it a hook, a deny rule, or a managed setting." Example: "Never read
  .env" belongs in a deny rule, not in prose.
- **Keep CLAUDE.md short.** Every line costs attention on every task. Keep in it the verify
  commands, the misleading spots, and anything you've had to correct twice.
- **Give Claude a check.** The escalation goes: prompt, then `/goal`, then a Stop hook, then
  `/code-review` in a fresh subagent. Ask for evidence: for a session you weren't watching,
  it is the only evidence you have.
- **Steer early.** Watch the first minute, press Esc on drift, and after two failed
  corrections use `/clear` and write a better prompt.
- **Unattended runs** need five answers: done-condition, self-check, what it may touch, what
  stops it (`--max-turns`, `--max-budget-usd`), and who signs off.
- **Parallel work** uses worktrees (`claude -w`), `/batch`, and a second session as an
  independent reviewer.
- **What you can stop doing:** ALL-CAPS emphasis, "think hard" (use the effort setting
  instead), "keep going" (use `/goal` or a Stop hook), and putting architecture in CLAUDE.md.

Team tips: https://support.claude.com/en/articles/14554000-advanced-claude-code-usage-tips
- Run 3-5 sessions in parallel in worktrees.
- Have a second Claude review the plan.
- Use the prompts "prove to me this works" and "grill me on these changes".
- The Learning and Explanatory output styles exist for learning.

Further reading:
- context engineering: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- tools for agents: https://www.anthropic.com/engineering/writing-tools-for-agents
- agents: https://www.anthropic.com/engineering/building-effective-agents
- skills: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices

## Prior art: "Wrapped" tools

These give stats, not coaching: tokens, streaks, models.
- cc-wrapped: https://github.com/levifig/cc-wrapped
- claude-code-wrapped: https://pypi.org/project/claude-code-wrapped/
- claude-wrapped: https://pypi.org/project/claude-wrapped/
- code-wrapped: https://github.com/htin1/code-wrapped (org-level, uses the admin API)
- Year in Code: https://www.producthunt.com/products/year-in-code

This skill differs in three ways: it scores against a rubric, adversarial critics challenge
the scores, and it ends in a plan and drills.
