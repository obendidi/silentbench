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
