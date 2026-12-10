# Challenge passes (my-year-with-claude)

Run these three passes yourself, one after another, in this session. Don't use subagents or
workflows. The only inputs are `out/metrics.json`, `out/prompts-digest.md`,
`out/ai_metrics.json` (if present) and your draft `out/assessment.json`. Don't open any other
file, don't run other commands, and don't use the web. If a claim can't be checked against
those files, weaken it or remove it.

## 1. Evidence

For every score, verdict and stat in the draft:
- Find the exact number or digest line it rests on. If there isn't one, mark it "inferred"
  or drop it.
- Check that windows are labelled honestly. Transcript-only numbers cover only the dates in
  the collector's `coverage` line.
- Never describe something as missing, broken or "gone" when the data only shows it's
  unmeasured.
- Any score with no supporting number or digest line becomes `null` ("not measured"), not a
  default 5.

## 2. Anti-flattery

- Treat 5 as typical. Any score of 7 or more needs a concrete, measured reason that most
  users wouldn't share.
- Remove praise words, superlatives and vague compliments.
- Make sure the weakest areas are stated as plainly as the strongest.

## 3. Realism

- Peer bands are inference. There's no published per-user baseline, so say so wherever a
  band appears.
- Check that the drills and the plan fit this person's actual work as seen in the digest.
  Don't push tooling they have no use for.
- Check that nothing in the page names a client, company or third party, or quotes anything
  that looks like a credential.

After the three passes, fix the draft and write the final `out/assessment.json`.
