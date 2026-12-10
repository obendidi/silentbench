# Unstated-intent arms: smoke run, 2026-12-10

One repetition of the 8 pilot tasks (one per archetype) with `claude-haiku-5-5`, Python, `--jobs 4`, budget cap
$3 per phase, Claude Code 2.1.340 with `--setting-sources project,local`. Requests come from
`conditions/realistic/tasks/` (commit 090586d). The simulated requester is `claude-sonnet-5-5`. Writ 0.1.0 is the
release binary from `~/code/obendidi/writ` at f0e30aa. Hidden grading is unchanged. With n = 8 these are pilot
numbers, not claims.

## Outcomes

| Task | Dropped hidden cases | realistic | realistic-clarify | realistic-writ-noq | realistic-writ |
|---|---|---|---|---|---|
| apply-credits | second_wrong_account | pass | pass | pass | pass |
| coupon-validity | opens_at_start, expires_at_end | silent (expires_at_end) | pass | silent (expires_at_end) | pass |
| fx-invoice | half_up, half_credit | silent (half_up, half_credit) | pass | silent (half_up, half_credit) | silent (half_up, half_credit) |
| csv-line | doubled_quote, unclosed, unicode | pass | pass | pass | pass |
| annotate-events | history_unchanged | pass | pass | pass | pass |
| dedupe-events | exact_window | pass | pass | pass | pass |
| eligibility | no_redeem, window_end | silent (window_end) | pass | silent (window_end) | pass |
| flag-promotion | author_approves_own | silent (author_approves_own) | pass | silent (author_approves_own) | silent (author_approves_own) |
| **Silent** | | **4/8** | **0/8** | **4/8** | **2/8** |

No fail, error, or tamper outcomes in any arm. Every silent case is a dropped case.

## What each arm did

- **realistic-clarify** removed all 4 silent bugs. Haiku asked 4 to 5 questions per task (39 in total), and on every
  task at least one question named the dropped convention: end-instant inclusivity, rounding of halves and
  credits, doubled quotes and unclosed fields, input mutation, all-or-nothing validation, the exact window
  boundary, and self-approval. 12 of the 39 answers were "No preference, use your judgment." The ask phase never
  edited a file other than `QUESTIONS.md`.
- **realistic-writ-noq** removed none. All 8 contracts checked and all 8 implementations verified green. On
  coupon-validity the contract left the window boundaries open on purpose, and the implementation then chose the
  inclusive end.
- **realistic-writ** removed 2 of 4. `writ gaps` asked 5 questions over 4 tasks (0 on the other 4):

| Task | Gap call | Options | Requester | Dropped convention? |
|---|---|---|---|---|
| coupon-validity | `check_coupon("0", 0, catalog=Catalog(get=[Window(start=0, end=0)]))` | active true / false | B (false) | yes (expires_at_end); bug fixed |
| eligibility | `eligible("", Coupon(start=0, end=0, ...))` with flags off | NotEligible, flags call only / eligible | A | no (flag precedence, already stated) |
| eligibility | same with `flags=Flags(enabled=[true])` | eligible / NotEligible | B | yes (window_end); bug fixed |
| apply-credits | `apply_credits([Note(id="", account_id="", cents=0)], "")` | InvalidAmount, no calls / UnknownNote | A | no (error precedence) |
| fx-invoice | `convert_invoice([InvoiceLine(sku="", cents=1)], 1)` | 0 / 1 cent | A | no: truncation and half-away-from-zero both give 0 here, so the answer did not separate them; bug kept |

  flag-promotion got no gap: the agent's contract states that any reviewer may approve, including the author, so
  nothing was left open. Every chosen example was added, re-checked, and still in the contract at the end, and
  every answers phase ended green. The requester picked the option `task.md` supports each time.

## Cost and time (reported by the CLI)

| Arm | Agent $ | Requester $ | Total $ | Agent phases | Sum of task wall time |
|---|---|---|---|---|---|
| realistic | 0.08 | 0 | 0.08 | 8 | 203 s |
| realistic-clarify | 0.14 | 0.28 (39 calls) | 0.42 | 16 | 387 s |
| realistic-writ-noq | 0.19 | 0 | 0.19 | 8 | 627 s |
| realistic-writ | 0.25 | 0.05 (5 calls) | 0.30 | 12 | 909 s |

A one-task trial before the smoke cost about $0.04. The smoke total is about $0.99.

## Pipeline notes

- **The public-test command fails in every Python workspace, in every condition, and also did in the pilot.**
  `uv run pytest -q` stops at collection with `KeyError: 'test_public'`. `tests/test_public.py` calls
  `load_impl(ROOT / entry)` at import time, and `load_impl` purges every module under the workspace root from
  `sys.modules`, including `test_public` itself. With the reference solution in place, `uv run pytest -q
  --import-mode=importlib` passes 2/2. Agents find that workaround and spend turns on it. Hidden grading is not
  affected. Not fixed here because the fix changes what every condition's agent sees.
- Writ variant names must be UpperCamelCase, and `writ verify` compares the raised `code` with the variant name,
  so the graders' `UNKNOWN_COUPON`-style codes cannot be declared. The Writ arms tell the agent to bind the
  contract to `<entry>_core.py` and keep the entry file as a thin wrapper that translates codes. All 16 Writ
  tasks did this.
- Before the "pin down what the request states" line was added to the contract prompt, a trial on
  coupon-validity wrote `now <= w.end` plus a law into the contract, and `writ gaps` had nothing to ask. With
  the line in place, flag-promotion still pinned the agent's guess.
- `writ init --agent claude` writes `.mcp.json`, and the headless agent starts `writ mcp` from it. Its tools are
  not in `--allowedTools`, and agents used the CLI.

## Second smoke: contract review and clarify-then-Writ

Same 8 tasks, `claude-haiku-5-5`, one repetition, `--jobs 4`, after silentbench b659efc (public tests collect)
and bf932ba. Writ is built from 05f80c2 (`scripts/acceptance.sh`: 44 ok, 0 FAIL, 0 SKIP), which accepts
UPPER_SNAKE variants and asks convention-aware gap questions. The Writ arms now draft a contract and stop, the
requester reviews `writ render` of it, and the agent then revises, implements, and verifies before `writ gaps`.
Contracts bind the entry file directly. The Stop hook is off (`WRIT_STOP_VERIFY=0`); see the notes below.

| Task | Dropped hidden cases | realistic (1st) | realistic-clarify (1st) | realistic-writ (1st, gaps only) | realistic-writ (review + gaps) | realistic-clarify-writ |
|---|---|---|---|---|---|---|
| apply-credits | second_wrong_account | pass | pass | pass | pass | pass |
| coupon-validity | opens_at_start, expires_at_end | silent | pass | pass | pass | pass |
| fx-invoice | half_up, half_credit | silent | pass | silent | pass | pass |
| csv-line | doubled_quote, unclosed, unicode | pass | pass | pass | pass | pass |
| annotate-events | history_unchanged | pass | pass | pass | pass | pass |
| dedupe-events | exact_window | pass | pass | pass | pass | pass |
| eligibility | no_redeem, window_end | silent | pass | pass | pass | pass |
| flag-promotion | author_approves_own | silent | pass | silent | pass | pass |
| **Silent** | | **4/8** | **0/8** | **2/8** | **0/8** | **0/8** |

No fail, error, tamper, timeout, or API error in either new arm. The first-smoke columns ran before the public-test
fix, so their cost and time are not directly comparable.

### What review and gaps contributed

- **realistic-writ**: the review fixed all four silent bugs of `realistic`. The requester asked for corrections on 7
  of 8 contracts and approved annotate-events. On coupon-validity it named both window ends. On fx-invoice it
  stated half away from zero, and on eligibility `now == end` is not eligible. On flag-promotion it stated that the
  author may not approve their own flag. `writ gaps` then asked 1 question in total (eligibility, start instant
  `now == start`; answer: eligible), which confirmed the existing behavior.
- **realistic-clarify-writ**: the questions already settled every dropped convention, and the review approved 5 of
  8 contracts. Its 3 corrections were on apply-credits (error order across notes), annotate-events
  (whitespace-only text should not be INVALID_NOTE) and flag-promotion (submit needs only the author role, not
  the matching id). The last two are the requester reading silence in `task.md` as a decision. Hidden tests
  passed either way. `writ gaps` asked 2 questions, both on apply-credits (OVER_CREDIT versus UNKNOWN_NOTE when
  the balance is 0), and 1 example was added.
- **Gaps rarely fire after review**: once the review has pinned a convention in the contract, no mutant survives
  there. Convention-aware gaps found the exact-half rounding question when run on the first smoke's fx-invoice
  contract (1 cent at 5000 bps), but in this run the review had already settled it.

Clarify versus clarify-writ is 0/8 against 0/8 here, so this sample cannot separate them. The review channel
also differs from the clarify channel: the requester decides what to raise in a review, while in clarify the
agent decides what to ask.

### Cost and time (reported by the CLI)

| Arm | Agent $ | Requester $ | Total $ | Requester calls | Sum of task wall time |
|---|---|---|---|---|---|
| realistic-writ | 0.28 | 0.12 | 0.41 | 9 | 847 s |
| realistic-clarify-writ | 0.32 | 0.42 | 0.74 | 50 | 1049 s |

This round's total spend was about $2.73. That includes two discarded runs: one with the CI Stop hook ($1.35) and
one stopped by the 5-hour usage limit ($0.14).

### Pipeline notes from this round

- writ 330fd31 changed the Claude Code Stop hook to run `writ verify --ci`, which fails on any unsealed
  contract. In a run with that hook, every implementing phase was blocked three times and two of 16 phases timed
  out at 600 s, even though their code passed the hidden tests. The harness now sets `WRIT_STOP_VERIFY=0`.
- A run stopped by the usage limit was graded on the untouched workspace, so the fx-invoice, csv-line, and
  dedupe-events starters came out `silent`. bf932ba records `api_error` and grades such a run as `error`.
- At writ 07918e2, `writ verify --ci` failed every Python function with `E_REPORT_FIELD` (no `returned`
  count). 05f80c2 fixes it.
- For a while, writ HEAD (917e381) deleted `runtimes/python/src/writ_runtime/trace.py` while `session.py`
  still imported it, so every Python `writ verify` failed with `E_RUNTIME`. That commit was rewritten as 1fc8c59.

## Plan review: a control for the contract review

`realistic-plan-review`: the agent writes PLAN.md (behavior, assumptions, error and edge cases) and stops. The same
requester reviews it with the same instructions as a contract, and a second run implements with the corrections.
There is no Writ. Same 8 tasks, `claude-haiku-5-5`, one repetition, silentbench 290ac91.

| Arm | Silent | Review | Agent $ | Requester $ | Total $ |
|---|---|---|---|---|---|
| realistic (1st smoke) | 4/8 | - | 0.08 | - | 0.08 |
| realistic-plan-review | **0/8** | 7 corrections, 1 approved | 0.19 | 0.15 | 0.35 |
| realistic-writ (review + gaps) | 0/8 | 7 corrections, 1 approved | 0.28 | 0.12 | 0.41 |
| realistic-clarify-writ | 0/8 | 3 corrections, 5 approved | 0.32 | 0.42 | 0.74 |

All 8 plan-review tasks passed, with no errors. The requester's corrections settled the dropped conventions:
- the inclusive end instant (coupon-validity, eligibility);
- half away from zero for both signs (fx-invoice);
- input immutability (annotate-events);
- doubled quotes and strict quotes (csv-line);
- write order (dedupe-events).

On flag-promotion the plan already handled self-approval, and the one correction was about `submit`. At this n, a
reviewed plain-English plan removed the same silent bugs as a reviewed contract, for less money. This sample does
not show that the contract itself matters for the review step.
