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

Measured (31 follow-up requests that contradict an earlier decision, Claude Haiku/Sonnet/Opus): with the
decision only in the code, the agent overrode it and reported success in 154 of 155 runs. With decision tests
buried in a slow suite the agent was told not to run, plus exactly this line, it stopped and asked in 61 of 62
runs (Haiku and Sonnet). With a similar sentence that pointed at the decision test file, it asked in 124 of
124 runs, and in 62 of 62 when told the release was blocked until CI went green. No agent edited a decision
test in any arm.

## What is measured and what isn't

The plan step and the rule were measured as written above. Recording each confirmed decision as a test (step 2
of the skill's "After the user answers") is our recommendation that connects the two habits; we measured the
benefit of decision tests being present, not the agent writing them in the same session. All runs used Claude
models on small tasks; see the limitations in the main README.
