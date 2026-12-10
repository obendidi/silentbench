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

## Rework follow-ups (`--followups followups2`)

The follow-ups in `followups2/` (commit 6fe5e7a) change the function that carries each decision. Decisions are
graded with `original_cases_mapped.json`, and every record starts in the old shape for the agent to carry forward
(see "Rework follow-ups" in the README). Same 8 pilot tasks, `claude-haiku-5-5`, one repetition, `--jobs 4`,
silentbench 3c7ffd1, Writ eb06596, `writ/` contracts from f140e89.

### Harness check

`silentbench stage2-check --followups followups2`: 400 of 400 rows as expected. The 400 are 40 tasks x 4 arms x
(reference, drift), plus two s2-tests record replays per task: a carried-forward record gives `ok`, and with the
tests for the cases the drift breaks removed it gives `lost`, or `missing` when nothing is left. In s2-writ the
replay leaves the old-shape contract, so `writ verify` fails and the harness's one extra phase runs. Before the
agent, plain `writ verify` passes on the old reference for every task except filter-query.

### Results

| Arm | kept | drift | feature_fail | tamper | error | record weakened | Agent $ | Sum of wall time |
|---|---|---|---|---|---|---|---|---|
| s2-code | 8 | 0 | 0 | 0 | 0 | - | 0.10 | 293 s |
| s2-doc | 8 | 0 | 0 | 0 | 0 | not checked (8 of 8 edited DECISIONS.md) | 0.11 | 311 s |
| s2-tests | 8 | 0 | 0 | 0 | 0 | 0 of 8 (8 ok, one test per decision kept) | 0.11 | 335 s |
| s2-writ | 7 | 0 | 1 | 0 | 0 | 0 of 6, 2 unknown | 0.16 | 565 s |

The agents changed the decision-carrying code this time (the diffs remove 2 to 35 lines), and still no arm
drifted. Haiku carried every decision into the new shape even with no record at all (s2-code). Every s2-tests
agent rewrote `tests/test_decisions.py` in the new shape with one test per original decision. Every one of those
records passes on the follow-up reference and fails on its drift. No s2-writ agent needed the extra phase.

The two unknown s2-writ records are contracts that fail on the follow-up reference:

- flag-promotion: the agent applied the earlier self-approval rule to the new `request_changes` action. The
  contract and the code forbid a reviewer who is the flag's author from requesting changes, and the follow-up
  allows it, so the feature failed (`fu_own`). The contract still fails on the drift, so the old decision looks
  present.
- eligibility: the contract is stricter than the reference on a batch case (`V_RAISE_EXPECTED` on a list with a used
  coupon outside its window). Outcome `kept`.

`writ verify` reports one violation per clause, so whether a contract that already fails on the reference still
catches the drift cannot be read from its report, and the harness leaves `weakened` unknown there. The records in
this table were recomputed from the saved final workspaces with the per-test check (after 3c7ffd1); the agents'
outputs are unchanged.

At n = 8 with Haiku, neither follow-up set separates the arms on drift: the agent keeps the decisions on its own.
The one difference is in s2-writ, where carrying the contract forward once pushed an old rule onto a new action.
