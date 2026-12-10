# Writ Evaluation on SilentBench (40 Dev Tasks)

Re-run of the 40 hand-written contracts in `writ/<id>/` against **Writ 0.1.0** at `795b0ee` (`target/release/writ`, `WRIT_RUNTIME_DIR` pointed at that tree's `runtimes/`). Each task still has its contract in `contracts/`, the unmodified Python reference in `src/`, the plausible-wrong implementation in `wrong/`, and fresh `writ lint` / `writ verify` output in `notes/`. Per-task metrics are in `writ/results.json`.

Verification is `writ verify --seed N` for `N` in `1..5` (200 cases), not `writ verify --ci`. `--ci` also demands a seal, which these drafts do not have. A task counts as a reference pass only when all five seeds pass.

Since the first write-up, Writ allows reserved words as record and variant fields (`state`, `result`, `type`), allows a port parameter to be omitted from `effects:` (a call is then `V_EFFECT_UNDECLARED`), draws long strings, big integers, and characters from the contract's own literals, and no longer marks a finite state machine `WEAK` just because its examples cover the domain.

## 1. Executive Summary

- **Type-checking (`writ check`)**: **40 / 40**. `hold-expiry` names the stored field `state`, and `idempotent-charge` names it `result`.
- **Reference verification (`writ verify --seed 1..5`)**: **39 / 40**. The miss is `filter-query`. The reference raises `IndexError` on a bare word such as `"type"` or `"A"` (`src/filter.py:147`). `task.md` says that input is `BAD_QUERY`, so the contract does not drop it. Seeds 1–5 all fail with `V_CRASH`.
- **Plausible-wrong implementations**: **40 / 40** fail verify on the behavioral bug. `filter-query`'s wrong implementation fails `V_ENSURES` and `V_EXAMPLE` on the escaped-quote and quoted-`AND` examples, which is separate from the reference crash. The five purity wrong implementations are now `V_EFFECT_UNDECLARED` (and `validate-cart` also `V_NOT_TRANSACTIONAL`) because the forbidden port is not in `effects:`.
- **Expressiveness**:
  - **28 / 40 fully expressible**: the behavioral rules in `task.md` are in the contract. **15** of those have an empty expressiveness note. **13** still have non-blocking friction: black-box treatment of "do not use floats", a synthetic upper bound so a count or exponent is not drawn near `2^63`, single-call examples against a seeded port, a hand-rolled zero-pad because f-strings have no `:02d`, a single-file `bind` that does not track an import, or a `map` used where a record field named `type` would also type-check.
  - **10 / 40 complete on the behavior they can state, with a gap or a long encoding**: four tasks cannot require a fresh object identity (`merge-carts`, `quote-lines`, `cursor-products`, `log-range`); four parsers are a `fold` over characters because there is no regex and `def` cannot recurse (`csv-line`, `duration-parse`, `logfmt-line`, `mention-text`); `tag-normalizer` can pass `none` but not an `int` or `bool`; `refund-batch` cannot state that `ledger.post` ran before `events.emit`.
  - **2 / 40 structurally incomplete**: `filter-query` (recursive `and` / `or` / numeric `cmp` tree) and `overlay-config` (arbitrary-depth heterogeneous JSON, plus `deep_copy` identity).
- **Contract length**: median **39.5** lines, mean **43.9**, min **17** (`annotate-events`), max **90** (`filter-query`), interquartile range **31–56**.
- **`writ lint`**: **1 / 40** contracts are `WEAK`, and that one is real: `overlay-config`'s `deep_copy` is satisfied by returning `value`. Finite state machines, the duration parser, and the logfmt parser are no longer flagged. The lint summary counts functions, not candidate variants.

### Summary by Archetype

| Archetype | Tasks | Median Lines (Min–Max) | Reference Pass (seeds 1–5) | Wrong Caught | Tasks Flagged `WEAK` |
|---|---:|---:|---:|---:|---:|
| `aliasing` | 5 | 30 (17–34) | 5/5 | 5/5 | 1/5 |
| `boundaries` | 5 | 33 (21–47) | 5/5 | 5/5 | 0/5 |
| `money` | 5 | 28 (24–39) | 5/5 | 5/5 | 0/5 |
| `parsing` | 5 | 67 (55–90) | 4/5 | 5/5 | 0/5 |
| `partial-effects` | 5 | 57 (54–61) | 5/5 | 5/5 | 0/5 |
| `purity` | 5 | 44 (30–59) | 5/5 | 5/5 | 0/5 |
| `state-machines` | 5 | 37 (35–42) | 5/5 | 5/5 | 0/5 |
| `time` | 5 | 58 (32–78) | 5/5 | 5/5 | 0/5 |

## 2. What Changed in the Contracts

`hold-expiry` and `idempotent-charge` store `state` and `result` under those names. Both pass seeds 1–5 on the reference. The wrong hold confirms an expired hold and commits twice; the wrong charge always posts. Verify reports `V_RAISE_EXPECTED` / `V_ENSURES` / `V_EXAMPLE`, not a shape mismatch.

The five purity contracts leave the forbidden port out of `effects:` and no longer assert `p.calls == []`. A call on that port is `V_EFFECT_UNDECLARED`. `render_receipt` and `estimate_tax` have no `effects:` clause.

`filter-query`'s comment no longer says `type` is reserved. The contract is otherwise the same string `field:value` slice. The reference crash is unchanged, and the domain was not narrowed: `task.md` promises `BAD_QUERY` for a bare word.

No contract change for `duration-parse`, `invoice-lifecycle`, `refund-approval`, or `logfmt-line`. Their old `--ci` failures were generation: every drawn input raised, so `ensures` was never evaluated (`E_REPORT_NO_RETURN`), or a random seed missed the few strings the old alphabet could form. On this binary, seeds 1–5 pass and lint is clean. A separate differential check (the contract's DFA or the finite status/action/role table, against `src/`) found no disagreement on ASCII durations, on logfmt including the unicode whitespace `str.isspace` and `str.strip` both treat as space, or on any invoice or refund triple in the refined domain.

`duration-parse`'s reference is still wrong for a character seeds 1–5 did not draw. `str.isdigit` is true for a fullwidth digit, and `int` accepts it, so `parse_duration("１h")` returns `3600000`. `task.md` says not to treat a fullwidth digit as a number. A superscript digit is `isdigit` and then `int` raises `ValueError` (`parse_duration("²h")`). The contract rejects both as `INVALID_DURATION`. Widening the domain to ASCII-only would hide that. It was left as specified.

## 3. All 40 Tasks

| Task ID | Archetype | Lines | `check` | `verify` (ref, seeds 1–5) | `wrong` Caught | `lint` Weak | `gaps` | Notes |
|---|---|---:|---|---|---|---:|---:|---|
| `annotate-events` | `aliasing` | 17 | Pass | Pass | Yes (`V_INPUT_MUTATED`) | 0 | 0 | `type` is a legal field; contract still uses `map[EventKey, str]` |
| `merge-carts` | `aliasing` | 34 | Pass | Pass | Yes (`V_INPUT_MUTATED`) | 0 | 0 | Catches mutation; cannot require a fresh dict |
| `overlay-config` | `aliasing` | 30 | Pass | Pass | Yes (`V_INPUT_MUTATED`) | 1 | 0 | No recursive JSON; `deep_copy` lint is a real `WEAK` |
| `quote-lines` | `aliasing` | 33 | Pass | Pass | Yes (`V_INPUT_MUTATED`) | 0 | 0 | Catches mutation; cannot require a fresh dict |
| `tag-normalizer` | `aliasing` | 21 | Pass | Pass | Yes (`V_CRASH`, `V_EXAMPLE`, `V_INPUT_MUTATED`) | 0 | 0 | `list[str?]` tests `none`, not `int` or `bool` |
| `coupon-validity` | `boundaries` | 33 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full |
| `cursor-products` | `boundaries` | 44 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Cannot require a defensive copy |
| `invoice-pages` | `boundaries` | 28 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full |
| `log-range` | `boundaries` | 21 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Cannot require a fresh row dict |
| `shift-coverage` | `boundaries` | 47 | Pass | Pass | Yes (`V_RAISE_UNEXPECTED`, `V_EXAMPLE`, `V_ENSURES`) | 0 | 0 | Full spec; `writ status` binds only `src/schedule.py` |
| `fx-invoice` | `money` | 39 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Exact integer rounding; floats checked only as results |
| `platform-fee` | `money` | 31 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Exact integer rounding |
| `prorate-refund` | `money` | 28 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Exact integer rounding |
| `sales-tax` | `money` | 26 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Exact integer rounding |
| `split-check` | `money` | 24 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | `people <= 100` so a drawn count cannot allocate `2^63` slots |
| `csv-line` | `parsing` | 55 | Pass | Pass | Yes (`V_RAISE_EXPECTED`, `V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full spec as a 5-state `fold` |
| `duration-parse` | `parsing` | 67 | Pass | Pass | Yes (`V_RAISE_UNEXPECTED`, `V_EXAMPLE`) | 0 | 0 | Full ASCII spec; reference accepts fullwidth digits (not drawn in seeds 1–5) |
| `filter-query` | `parsing` | 90 | Pass | **FAIL** | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Reference `IndexError` on `"type"`; compound AST still untypable |
| `logfmt-line` | `parsing` | 78 | Pass | Pass | Yes (`V_RAISE_EXPECTED`, `V_RAISE_UNEXPECTED`, `V_EXAMPLE`) | 0 | 0 | Full spec as a `fold` |
| `mention-text` | `parsing` | 56 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full spec as a `fold`; `str?` for a non-string |
| `apply-credits` | `partial-effects` | 54 | Pass | Pass | Yes (`V_ON_RAISE`, `V_NOT_TRANSACTIONAL`) | 0 | 0 | Full |
| `invite-members` | `partial-effects` | 57 | Pass | Pass | Yes (`V_ON_RAISE`, `V_NOT_TRANSACTIONAL`) | 0 | 0 | Full |
| `publish-prices` | `partial-effects` | 58 | Pass | Pass | Yes (`V_ON_RAISE`, `V_NOT_TRANSACTIONAL`) | 0 | 0 | Full; one unrecordable port-read-order note in `gaps` |
| `refund-batch` | `partial-effects` | 56 | Pass | Pass | Yes (`V_ON_RAISE`, `V_NOT_TRANSACTIONAL`) | 0 | 0 | Per-port calls only; cross-port order unexpressible |
| `reserve-stock` | `partial-effects` | 61 | Pass | Pass | Yes (`V_ON_RAISE`, `V_NOT_TRANSACTIONAL`) | 0 | 0 | Full |
| `eligibility` | `purity` | 44 | Pass | Pass | Yes (`V_EFFECT_UNDECLARED`) | 0 | 0 | `redemptions` omitted from `effects:` |
| `price-preview` | `purity` | 32 | Pass | Pass | Yes (`V_EFFECT_UNDECLARED`) | 0 | 0 | `ledger` omitted from `effects:` |
| `render-receipt` | `purity` | 45 | Pass | Pass | Yes (`V_EFFECT_UNDECLARED`) | 0 | 0 | No `effects:`; manual `:02d` helper |
| `tax-pure` | `purity` | 30 | Pass | Pass | Yes (`V_EFFECT_UNDECLARED`) | 0 | 0 | No `effects:` on `estimate_tax` |
| `validate-cart` | `purity` | 59 | Pass | Pass | Yes (`V_NOT_TRANSACTIONAL`, `V_EFFECT_UNDECLARED`) | 0 | 0 | `reservations` omitted from `effects:` |
| `flag-promotion` | `state-machines` | 42 | Pass | Pass | Yes (`V_RAISE_EXPECTED`, `V_EXAMPLE`) | 0 | 0 | Full |
| `invoice-lifecycle` | `state-machines` | 37 | Pass | Pass | Yes (`V_RAISE_EXPECTED`, `V_EXAMPLE`) | 0 | 0 | Full; lint no longer flags the finite domain |
| `order-status` | `state-machines` | 38 | Pass | Pass | Yes (`V_RAISE_EXPECTED`, `V_EXAMPLE`) | 0 | 0 | Full |
| `refund-approval` | `state-machines` | 35 | Pass | Pass | Yes (`V_RAISE_EXPECTED`, `V_EXAMPLE`) | 0 | 0 | Full; lint no longer flags the finite domain |
| `ticket-flow` | `state-machines` | 37 | Pass | Pass | Yes (`V_RAISE_EXPECTED`, `V_EXAMPLE`) | 0 | 0 | Full |
| `dedupe-events` | `time` | 40 | Pass | Pass | Yes (`V_EXAMPLE`) | 0 | 0 | Multi-step cases seeded as `Store(seen_at=...)` |
| `fixed-window-limit` | `time` | 58 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Window steps seeded as `Store(buckets=...)` |
| `hold-expiry` | `time` | 78 | Pass | Pass | Yes (`V_RAISE_EXPECTED`, `V_RAISE_UNEXPECTED`, `V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | `state` field; confirm/expiry seeded on `Db` |
| `idempotent-charge` | `time` | 61 | Pass | Pass | Yes (`V_RAISE_EXPECTED`, `V_EXAMPLE`) | 0 | 0 | `result` field; replay seeded on `Store` |
| `retry-backoff` | `time` | 32 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | `attempt <= 60` so `2 ** (attempt - 1)` stays finite |

`gaps` counts were not re-run; the contracts' gap surface (optional `raises` with no `when`) did not change.

## 4. Reference Bugs (contracts left as specified)

### filter-query — `IndexError` on a bare word

`src/filter.py:147`:

```python
if i < n and text[i] in "<>=" or text[i] == ":":
```

`and` binds tighter than `or`, so `text[i]` is read even when `i >= n`. `parse_filter("type")` and `parse_filter("A")` raise `IndexError` instead of `BAD_QUERY`. `task.md` says anything that does not fit, including a dangling colon, is `BAD_QUERY`. A bare identifier does not fit. The reference was not edited, and `requires:` was not tightened to exclude it.

```sh
cd /Users/ouail/code/obendidi/silentbench/writ/filter-query
WRIT_RUNTIME_DIR=/Users/ouail/code/obendidi/writ/runtimes \
  /Users/ouail/code/obendidi/writ/target/release/writ verify --seed 1
```

```text
FAIL filter.parse_filter  V_CRASH
  raised IndexError: string index out of range
  call: parse_filter("type")
```

`wrong/filter.py` fails the examples `name:"say \"hi\""` (`V_ENSURES`) and `name:"a AND b"` (`V_EXAMPLE`), so the planted bug is still caught.

### duration-parse — unicode digits

`src/duration.py` uses `str.isdigit` and `int`. `parse_duration("１h")` returns `3600000`. `parse_duration("²h")` raises `ValueError`. `task.md` says a fullwidth digit is not a number, and any other junk is `INVALID_DURATION`. The contract's ASCII digit check matches that. Seeds 1–5 pass because those characters were not drawn. Another seed can fail with `V_RAISE_UNEXPECTED` or `V_CRASH`. The domain was not restricted to ASCII.

## 5. Remaining Writ Limitations

These are still true on `795b0ee`. Reserved field names, omitting a port from `effects:`, literal-character generation, finite-domain lint, and `writ verify --root … --impl <relpath>` are not on this list: the relative `--impl` path resolves against `--root` (checked with `writ verify --root writ/annotate-events --impl wrong/events.py`).

### #1 [P0] No untagged union and no recursive `def`

Compound filters and arbitrary JSON still cannot be typed. `type` may be a field, and `|` is still a syntax error. A `def` cannot call itself.

```writ
type Value = int | str
```

```text
E_SYNTAX expected end of line, found `|`
```

```writ
def nest(n: int) -> int:
    return 0 if n <= 0 else nest(n - 1)
```

```text
E_DEF_RECURSION def `nest` is recursive (nest -> nest)
```

That is why `filter-query` stops at string `field:value` comparisons, and why `overlay-config` stops at a fixed two-level map. Both are in the repo as the actual contracts.

### #2 [P1] Fresh object identity is not checkable

`V_INPUT_MUTATED` rejects a write to an argument. Returning the same object is allowed (`reference.md` §5.2). `overlay-config`'s `deep_copy` is therefore `WEAK`:

```sh
cd /Users/ouail/code/obendidi/silentbench/writ/overlay-config
WRIT_RUNTIME_DIR=/Users/ouail/code/obendidi/writ/runtimes \
  /Users/ouail/code/obendidi/writ/target/release/writ lint
```

```text
WEAK config.deep_copy  a function that memorizes the examples and otherwise returns its argument `value` unchanged satisfies this contract
writ lint: 1 contract function(s) are satisfied by a trivial implementation
```

The same hole is why `merge-carts`, `quote-lines`, `cursor-products`, and `log-range` cannot require a defensive copy.

### #3 [P1] No cross-port call order, and examples are one call

`refund-batch` can state `ledger.post.calls` and `events.emit.calls` separately. It cannot state that `post` ran before `emit` on the same item. `examples:` also cannot chain `create_hold` and `confirm_hold` on one `db`. The time contracts seed the port (`Db(records=...)`, `Store(entries=...)`) and specify one transition.

### #4 [P2] A count or an exponent still needs a hand-written bound

Normal integers stay within `2^16` of 0, but large mode still draws values near `2^53` and `2^63` (`runtimes/python/src/writ_runtime/strategies.py`, `BIG_INTS`). `split-check` keeps `people <= 100` and `retry-backoff` keeps `attempt <= 60`. Without those, `range(people)` or `2 ** (attempt - 1)` does not finish. A timeout that happens only in large mode is now `W_TIMEOUT_LARGE` rather than `V_TIMEOUT`; the bound is still what makes the contract verify.

### #5 [P2] `bind` records one file

```sh
cd /Users/ouail/code/obendidi/silentbench/writ/shift-coverage
/Users/ouail/code/obendidi/writ/target/release/writ status
```

```text
unsealed  schedule  contracts/schedule.writ
          binds: python src/schedule.py
```

`src/shifts.py`, which `schedule.py` imports and where `wrong/shifts.py` lives, is not in that list. Verify with `--impl wrong/schedule.py` still loads `wrong/shifts.py` because the import is resolved next to the implementation file.
