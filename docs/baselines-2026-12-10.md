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
