# Baselines: realistic requests, with and without clarifying questions (2026-12-10)

Claude Code 2.1.340, `--setting-sources project,local`, Python, 40 dev tasks, `--jobs 4`, budget cap $3 per
task, timeout 900 s. Requests are the `realistic` condition (one short paragraph per task, written by a
different model family from the agents under test; 89 of 128 hidden cases test a rule the request no
longer states). `realistic-clarify`: the agent writes at most 5 questions, a simulated requester
(claude-sonnet-5-5, given the full original task.md) answers, then the agent implements. Hidden tests are
graded outside the agent's workspace. Harness snapshot: commit b659efc.

| Model | Condition | Runs | Pass | Silent | Silent rate (Wilson 95%) | Questions / task | Agent $ | Requester $ |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | realistic | 80 (2 reps) | 58 | 22 | 27.5% [18.9, 38.1] | 0 | 0.58 | – |
| claude-haiku-5-5 | realistic-clarify | 80 (2 reps) | 78 | 2 | 2.5% [0.7, 8.7] | 4.8 | 1.25 | 2.79 |
| claude-sonnet-5-5 | realistic | 80 (2 reps) | 59 | 21 | 26.2% [17.9, 36.8] | 0 | 6.34 | – |
| claude-sonnet-5-5 | realistic-clarify | 80 (2 reps) | 79 | 1 | 1.2% [0.2, 6.7] | 5.0 | 14.08 | 2.91 |
| claude-opus-5-5 | realistic | 40 (1 rep) | 32 | 8 | 20.0% [10.5, 34.8] | 0 | 8.44 | – |
| claude-opus-5-5 | realistic-clarify | 40 (1 rep) | 39 | 1 | 2.5% [0.4, 12.9] | 3.4 | 16.63 | 1.00 |

No fail, error, or tamper outcomes in these runs. Costs are as reported by the CLI. The Opus second
repetition hit a provider usage limit mid-run (most tasks ended with an agent error) and is excluded; it
will be re-run.

Silent tasks with realistic requests, rep 1 (same across models more often than not): coupon-validity,
duration-parse, eligibility, flag-promotion, fx-invoice, hold-expiry, log-range, logfmt-line,
mention-text, prorate-refund, quote-lines, validate-cart. The single residual after questions in rep 1 was
mention-text for all three models.

With fully explicit requests (pilot, same tasks), the three models shipped 0/40 silent bugs each.

## Review arms at scale (claude-haiku-5-5, 40 dev tasks, 1 rep)

Same setup; writ build eb06596 frozen; harness snapshots efd2267 (writ arm) and d41f7cd (plan-review arm).

| Condition | Runs | Silent | Silent rate (Wilson 95%) | Human load per task | Agent $ | Requester $ |
|---|---|---|---|---|---|---|
| realistic-plan-review | 40 | 0 | 0.0% [0.0, 8.8] | review one PLAN.md | 0.81 | 0.81 |
| realistic-writ (contract review + gaps) | 40 | 0 | 0.0% [0.0, 8.8] | review one contract + 0.3 gap questions | 1.48 | 0.69 |

For one-shot correctness, a reviewed plain-English plan and a reviewed Writ contract performed the same
(both 0/40); the plan arm was cheaper. Two later runs (clarify-writ, stage-2 v2 at scale) were invalidated
by a CLI authentication error (401, token revoked) and are kept under runs/invalid-auth401-*.
