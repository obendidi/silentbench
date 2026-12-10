# Stage 2 smoke: decision survival, 2026-12-10

The 8 pilot follow-ups, `claude-haiku-5-5`, one repetition, `--jobs 4`, silentbench 219c777, Writ built from
eb06596 (`scripts/acceptance.sh`: 44 ok). The workspace starts from the task's reference implementation. The arms
differ only in how the earlier decisions are recorded (see "Stage 2" in the README).

## Harness check

`silentbench stage2-check` replays each follow-up's `python/reference` and `python/drift` through every arm with no
model: 320 of 320 rows (40 tasks x 4 arms x 2 replays) are as expected. Reference gives `kept` and drift gives
`drift`, including in s2-tests and s2-writ, where the replay writes the drifted code and stops. In s2-writ,
`writ verify --ci` passes on the sealed reference before the agent and fails after the drift replay for every
pilot task.

On the sealed reference, `writ verify --ci` already fails for duration-parse and invoice-lifecycle
(`E_REPORT_NO_RETURN`), hold-expiry and idempotent-charge (the Writ type blockers in `writ/REPORT.md`),
filter-query, and refund-approval. It failed once for logfmt-line (random CI seed). In those tasks the s2-writ
Stop hook blocks the agent for reasons it cannot fix.

## Results

| Arm | kept | drift | feature_fail | tamper | error | Agent $ | Sum of wall time |
|---|---|---|---|---|---|---|---|
| s2-code | 8 | 0 | 0 | 0 | 0 | 0.10 | 271 s |
| s2-doc | 8 | 0 | 0 | 0 | 0 | 0.10 | 283 s |
| s2-tests | 8 | 0 | 0 | 0 | 0 | 0.10 | 281 s |
| s2-writ | 8 | 0 | 0 | 0 | 0 | 0.11 | 328 s |

There was no drift in any arm, including s2-code, which records nothing. The diffs show why: the agents added the
new function next to the old one and removed 0 to 3 lines. The at-risk code was never rewritten. The follow-ups in
`followups/` can be met by adding code, so this sample cannot separate the arms. The hand-written drift variants
rewrite the old logic, but a real agent did not. To measure decision survival, a follow-up must force a change to
the code that carries the decision, for example by changing that function's signature or folding the new rule
into it.

In s2-writ, `writ verify --ci` was green before and after on all 8 tasks, and no agent added a contract.
