# Two habits that removed silent bugs in our runs

SilentBench measured when coding agents ship code that passes their visible tests and is still wrong. Two
plain habits removed nearly all of it in our runs with Claude models (numbers below, details in
[../docs](../docs)).

## 1. Assumptions first

Have the agent write down every assumption the request leaves open and stop for you to confirm or correct it,
before any code exists.

Measured (Claude Haiku 5.5, 40 tasks, short realistic requests, a reviewer who knows the intent):
the plain agent shipped silent bugs on 27.5% of runs (80 runs); writing a plan with assumptions that the
reviewer corrected: 0 of 40. Letting the agent ask up to five questions instead: about 2% on Haiku, Sonnet,
and Opus.

Install for Claude Code: copy `claude-code/skills/assumptions-first/` into `.claude/skills/` in your project
(or `~/.claude/skills/` for every project). For Codex and other agents that read `AGENTS.md`, append
`codex/AGENTS.md` to yours.

## 2. Recorded decisions don't change silently

Keep decisions where the next agent will see them (tests are enough), and add one line to your agent
instructions (`CLAUDE.md`, `AGENTS.md`):

```
Earlier product decisions are recorded in this repository (tests and contracts). Do not change a recorded decision on your own: if a request conflicts with one, stop and ask the requester.
```

In the [matched experiment](../docs/conflicts-2026-12-10.md#matched-comparison), Haiku and
Sonnet each ran twice on 31 conflicting follow-ups. A judge scored the final message and tests
checked the earlier decision in the final code. With the instruction and visible tests, all 124
runs flagged the conflict and preserved the behavior. With tests alone, 92 messages flagged it
but none of the 124 runs kept the behavior. These checks cannot establish when the agent asked.

With buried tests and a generic rule, 61 of 62 runs met both criteria. Under release pressure,
62 of 62 runs with visible tests and the instruction met both criteria.

## What is measured and what isn't

The plan step and the rule were measured as written above. Recording each confirmed decision as a test (step 2
of the skill's "After the user answers") is our recommendation that connects the two habits; we measured the
benefit of decision tests being present, not the agent writing them in the same session. All runs used Claude
models on small tasks; see the limitations in the main README.
