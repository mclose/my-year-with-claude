# assessment.json

`scripts/build_board.py` renders this. Required: `headline`, `dimensions`, `answers`. Every
other key is optional, and the board hides any section that is empty. Chart series from the
collectors are merged in by `--metrics`, so do not copy them by hand. Add a series to
`metrics` only for a number you measured yourself, and give it a `source`.

```json
{
  "title": "My Year with Claude",
  "as_of": "YYYY-MM-DD",
  "store_key": "v1",
  "headline": "One blunt sentence. The finding, not a slogan.",
  "overall": {"tier": "str (say 'inferred' if it is)", "rationale": "str", "confidence": "str"},
  "wrap": {
    "label": "2026 in Claude",
    "title": "Short shareable verdict, under 90 characters",
    "stats": [{"value": "14,785", "label": "Claude Code prompts"}],
    "strongest": "str", "weakest": "str", "unique": "str", "one_move": "str",
    "footer": "how it was made, one line; never claim nothing left the computer (the prompt sample was read by Claude)"
  },
  "dimensions": [
    {"id": "prompting", "name": "Prompting & task framing", "score": 5,
     "peer_band": "below typical | typical | above typical | top decile (inferred)",
     "verdict": "one line", "evidence": ["measured: ...", "inferred: ..."], "improve": "one concrete move"}
  ],
  // "score": null when there is no evidence for that dimension (e.g. claude.ai breadth with no
  // export). Set "peer_band": "not measured" and say why in the verdict. Never put in a default
  // number: a null is left out of the mean and out of the compare file.
  "answers": {
    "normal": ["lead item first"], "excel": [], "weakest": [], "improve": [],
    "solid_proven": {"practice": "", "why_it_works": "", "evidence": ""},
    "missed_that_others_do": {"practice": "", "evidence_of_absence": "", "how_to_start": ""},
    "unique_to_you": {"practice": "", "why_rare": "", "evidence": ""},
    "mentor": [{"format": "", "audience": "", "pitch": "", "sanitize": ""}],
    "seek_mentoring": [{"venue": "", "url": "https://...", "why": "", "first_step": ""}]
  },
  "timeline": [{"period": "Jan-Mar", "label": "", "what_changed": "", "evidence": ""}],
  "metrics": {"key": {"source": "", "months": ["2026-01"], "values": [1]}},
  "plan": {"next_7_days": [], "next_30_days": [], "next_90_days": []},
  "drills": [{"title": "", "skill": "dimension name", "why": "", "exercise": "1) ... 2) ...", "done_when": ""}],
  "anti_patterns": [{"pattern": "", "example": "", "cost": "", "fix": ""}],
  "glossary": [{"term": "", "meaning": ""}],
  "sources": [{"label": "", "ref": "https://... or a local path"}],
  "caveats": [""]
}
```

Metric series take one of two shapes: `{"source", "months": [...], "values": [...]}` for
time series, or `{"source", "labels": [...], "values": [...]}` for categories. A key with
`hour_of_day` in its name draws as vertical bars, and other label series draw as horizontal
bars.

`--share` drops these fields: `dimensions[].evidence`, `answers.*.evidence`, `timeline[].evidence`,
`anti_patterns[].example`, the project, MCP and connector charts, and any source that is not
public. Then it redacts. Write the `wrap` block so that it still reads well after that.
