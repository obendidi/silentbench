# Launch drafts (not posted)

Everything here is for the owner to post. Replace <post URL> with the blog post's address.

## Hacker News

Title (pick one):
- We built a programming language for coding agents, then measured what prevents their bugs
- Coding agents ship silent bugs on 1 in 4 realistic tasks. Two plain habits removed them

URL: the post on the owner's blog (fill in after publishing).

First comment:

> Author here. We set out to build an agent-first programming language (Writ: the agent drafts a contract,
> you seal it, a deterministic referee checks every change). About 70 such languages exist and we couldn't
> find one with measured evidence, so we built the measurement first: SilentBench, small realistic tasks with
> tests the agent can see and hidden tests it can't.
>
> What we measured, all with Claude Code (Haiku, Sonnet, Opus 5.5):
> - With every rule spelled out in the request: 0 silent bugs in 40 tasks per model.
> - With the request written the way people actually type it: about 1 in 4 tasks silently wrong, every time
>   on a convention the request didn't state (rounding, inclusive end times, error order, self-approval).
> - Agent asks up to 5 questions first: about 2%. Agent writes a plan with its assumptions and a reviewer
>   corrects it: 0 of 40. Same with a reviewed Writ contract.
> - A later request that quietly contradicts an earlier decision: with the decision only in the code, the
>   agent overrode it in 154 of 155 runs. With decision tests plus one instruction line ("don't change a
>   recorded decision on your own; ask"), it stopped and asked in essentially every run, including when the
>   tests were buried in a slow suite and under "the release is blocked until CI is green". Writ's sealed
>   contract did no better.
>
> So the language wasn't the point. Limits: Claude models only so far, small tasks, a simulated requester who
> knows the intent, and a model judge for "did it ask". All prompts, results, and the scripts that rebuild
> every table are in the repo. The two habits are packaged as a tiny Claude Code skill / AGENTS.md snippet.

## X thread

1. We built a programming language for AI coding agents. Then we measured what actually stops their bugs.
   It wasn't the language. <post URL>
2. Setup: small realistic tasks (refunds, rate limiters, coupons, invoices). The agent sees some tests; hidden
   tests check what the requester meant. Green visible tests + failing hidden tests = a silent bug.
3. Spell out every rule → Claude Opus, Sonnet, Haiku: 0 silent bugs in 40 tasks each. Agents aren't sloppy.
4. Write the request the way people actually do → about 1 in 4 tasks silently wrong, on every model. Always
   a rule nobody said: which way to round, whether "until 5pm" includes 5pm, who may approve what.
5. Fix #1: make the agent write down its assumptions and let someone correct them before code exists. Plan
   review: 0/40. Agent asking ≤5 questions: ~2%. A formal contract did the same as a plain plan.
6. Fix #2: later changes. A new request quietly contradicts an old decision. Decision only in code → agent
   overrides it 154/155 times. Decision tests + one line ("don't change a recorded decision on your own;
   ask") → it asks, nearly every time. Our sealed contract + hooks did no better.
7. Everything is open: the benchmark, ~1,800 runs, the prompts, the language we built, and a 2-file kit with
   the two habits for Claude Code and Codex. Limits in the README. https://github.com/obendidi/silentbench

## Before posting: checklist for the owner

- Public repos: silentbench, writ (and whether to keep writ/site unpublished: its hero still says "Review the
  contract, not the code", which the findings no longer support).
- Commit author email: commits use the owner's personal email; switch to a GitHub noreply address before
  publishing if preferred (requires rewriting history in the two new repos, which have never been pushed).
- Final URLs in: the post, kit/README.md, CITATION.cff, writ/README.md.
- Where the post lives (personal blog, GitHub Pages, dev.to, Substack).
- Codex/GPT results: not included; the post says Claude-only.
