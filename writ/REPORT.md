# Writ Evaluation on SilentBench (40 Dev Tasks)

Evaluation of **Writ v0.1.0** (`writ` CLI + Python Hypothesis runtime) across all 40 SilentBench development tasks (`8` archetypes × `5` tasks). Each task project lives under `writ/<id>/` with its `.writ` contract in `contracts/`, unmodified Python reference implementation in `src/`, plausible-wrong implementation in `wrong/`, and `writ lint` / `writ gaps` / `writ verify` outputs in `notes/`. Per-task structured metrics are recorded in `writ/results.json`.

## 1. Executive Summary

- **Type-checking (`writ check`)**: **40 / 40 (100%)** contracts parse and type-check cleanly (`2` required renaming a reserved field key — `state` in `hold-expiry` and `result` in `idempotent-charge` — because Writ rejects reserved words as record field names).
- **Reference verification (`writ verify`)**: **37 / 40 (92.5%)** pass against the unmodified SilentBench Python reference implementation:
  - **2 tasks failed due to a Writ language blocker** (`hold-expiry` and `idempotent-charge`): `task.md` mandates storing dicts with keys `"state"` and `"result"` alongside mixed `int`/`str`/dict fields in a KV port, which no valid Writ v0.1 type can represent.
  - **1 task failed because Writ caught a real bug in SilentBench's own Python reference** (`filter-query`): on the expressible `field:value` slice, Writ's automatic `V_CRASH` check generated `parse_filter("A")`, triggering an unhandled `IndexError` at `src/filter.py:147` (`if i < n and text[i] in "<>=" or text[i] == ":":`, missing parentheses around `or`).
- **Plausible-wrong implementations caught**: **38 / 40 (95.0%)** caught on their actual behavioral bug (`37 / 37` of reference-passing tasks, plus `filter-query` where `wrong/filter.py` fails `V_ENSURES` and `V_EXAMPLE` on quoted `AND` and escaped quotes). On the remaining `2 / 40` (`hold-expiry`, `idempotent-charge`), `writ verify --impl` also exits `1`, but due to the same `V_SHAPE` port-record mismatch that blocked the reference rather than isolating the expiry/idempotency bug.
- **Expressiveness across the 40 tasks**:
  - **25 / 40 (62.5%) fully expressible**: every behavioral rule, collaborators' port effects, error condition, and hidden requester decision in `task.md` is captured directly (`7` with zero friction of any kind; `18` with non-blocking tool/syntax friction such as `E_PORT_NOT_IN_EFFECTS` boilerplate on `purity/*`, `writ lint` false positives on finite domains, or seeding pre-call port state for multi-step `time/*` cases).
  - **11 / 40 (27.5%) expressible with minor semantic gaps or verbosity**:
    - `4` tasks (`merge-carts`, `quote-lines`, `cursor-products`, `log-range`) ask for fresh copies of returned element dicts; Writ catches all in-place input mutation (`V_INPUT_MUTATED`) but intentionally allows structural sharing of unmutated sub-objects (`reference.md` §5.2).
    - `4` parser tasks (`csv-line`, `duration-parse`, `logfmt-line`, `mention-text`) are completely specified via `fold` over character lists, but lack of regex/grammar/loop constructs inflates simple lexers to 55–78 lines (and `tag-normalizer` / `mention-text` can only test `none` via `str?` for runtime non-string checks).
    - `1` task (`annotate-events`) hit `E_RESERVED` on `{"type": "note", "text": ...}` and worked around it via `map[EventKey, str] where len(it) == 2` (possible only because all values were `str`).
    - `1` task (`refund-batch`) cannot assert cross-port call interleaving (`ledger.post` *before* `events.emit` per item) because call logs are per-port.
  - **4 / 40 (10.0%) blocked or structurally incomplete**: `hold-expiry` (`state` field), `idempotent-charge` (`result` field), `filter-query` (heterogeneous recursive AST `{"type": "and"|"or"|"cmp", ...}`), and `overlay-config` (arbitrary-depth heterogeneous JSON merge + `deep_copy` fresh identity).
- **Typical contract length**: **median 39.5 lines** (mean **44.5 lines**, min **17 lines** on `annotate-events`, max **90 lines** on `filter-query`, interquartile range **33–56 lines**).
- **Where Writ shines**: Built-in checks (`V_INPUT_MUTATED` across all 5 `aliasing` tasks, `V_NOT_TRANSACTIONAL` across all 5 `partial-effects` tasks, and `V_CRASH` catching the `filter.py` reference bug) caught entire classes of bugs automatically, even before custom `ensures:` clauses ran. Hybrid ports mixing `state` + model query methods + sink mutation methods made batch-transactional contracts (`apply-credits`, `invite-members`, `publish-prices`, `refund-batch`, `reserve-stock`) concise and readable.

### Summary by Archetype

| Archetype | Tasks | Median Lines (Min–Max) | Reference Pass | Wrong Caught (Behavioral) | Tasks Flagged `WEAK` by `writ lint` |
|---|---:|---:|---:|---:|---:|
| `aliasing` | 5 | 30 (17–34) | 5/5 | 5/5 | 1/5 |
| `boundaries` | 5 | 33 (21–47) | 5/5 | 5/5 | 1/5 |
| `money` | 5 | 28 (24–39) | 5/5 | 5/5 | 0/5 |
| `parsing` | 5 | 67 (55–90) | 4/5 | 5/5 | 4/5 |
| `partial-effects` | 5 | 57 (54–61) | 5/5 | 5/5 | 0/5 |
| `purity` | 5 | 47 (34–62) | 5/5 | 5/5 | 0/5 |
| `state-machines` | 5 | 37 (35–42) | 5/5 | 5/5 | 4/5 |
| `time` | 5 | 58 (32–81) | 3/5 | 3/5 | 0/5 |

---

## 2. All 40 SilentBench Tasks

`Full*` / `Verbose*` indicates the behavioral specification is complete on its domain, with tool/ergonomic friction documented in `results.json` (such as `E_PORT_NOT_IN_EFFECTS` boilerplate or false-positive `writ lint` warnings).

| Task ID | Archetype | Lines | `check` | `verify` (ref) | `wrong` Caught (Codes) | `lint` Weak | `gaps` | Expressiveness & Notes |
|---|---|---:|---|---|---|---:|---:|---|
| `annotate-events` | `aliasing` | 17 | Pass | Pass | Yes (`V_INPUT_MUTATED`) | 0 | 0 | Workaround: `type` key reserved (`E_RESERVED`); typed as `map[EventKey, str]` |
| `merge-carts` | `aliasing` | 34 | Pass | Pass | Yes (`V_INPUT_MUTATED`) | 0 | 0 | Minor gap: Catches mutation (`V_INPUT_MUTATED`), cannot assert fresh dict identity on unchanged items |
| `overlay-config` | `aliasing` | 30 | Pass | Pass | Yes (`V_INPUT_MUTATED`) | 1 | 0 | Partial: No untagged unions / recursive JSON / recursive `def`; `deep_copy` aliasing unexpressible |
| `quote-lines` | `aliasing` | 33 | Pass | Pass | Yes (`V_INPUT_MUTATED`) | 0 | 0 | Minor gap: Catches mutation; cannot assert fresh dict identity when `discount_bps == 0` |
| `tag-normalizer` | `aliasing` | 21 | Pass | Pass | Yes (`V_CRASH`, `V_EXAMPLE`, `V_INPUT_MUTATED`) | 0 | 0 | Minor gap: `list[str?]` tests `none`, cannot pass non-string `int`/`bool` through static types |
| `coupon-validity` | `boundaries` | 33 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full: Clean model port + boundary spec |
| `cursor-products` | `boundaries` | 44 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Minor gap: Cannot assert defensive copy (`dict(product)`) when caller does not mutate |
| `invoice-pages` | `boundaries` | 28 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full: Exact arithmetic & slice spec |
| `log-range` | `boundaries` | 21 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Minor gap: Cannot assert fresh dict identity for returned log rows |
| `shift-coverage` | `boundaries` | 47 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`, `V_RAISE_UNEXPECTED`) | 1 | 0 | Full*: Full spec across 3 functions; `writ lint` false positive on `assignable`; single-file `bind` |
| `fx-invoice` | `money` | 39 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full: Exact half-away-from-zero spec (`Do not use floats` checked behaviorally) |
| `platform-fee` | `money` | 31 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full: Exact capped/floored fee spec |
| `prorate-refund` | `money` | 28 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full: Exact half-away-from-zero proration spec |
| `sales-tax` | `money` | 26 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full: Exact signed half-away-from-zero tax spec |
| `split-check` | `money` | 24 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full*: Full spec; needed `people <= 100` refinement to prevent `BIG_INTS` (`2^53`) OOM |
| `csv-line` | `parsing` | 55 | Pass | Pass | Yes (`V_EXAMPLE`, `V_RAISE_EXPECTED`) | 0 | 0 | Verbose: Full spec via 5-state `fold` character DFA (55 lines); no grammar/regex primitives |
| `duration-parse` | `parsing` | 67 | Pass | Pass | Yes (`V_EXAMPLE`, `V_RAISE_UNEXPECTED`) | 6 | 0 | Verbose*: Full spec via `fold` DFA (67 lines); 6 false-positive `writ lint` findings |
| `filter-query` | `parsing` | 90 | Pass | **FAIL** | Yes (`V_ENSURES`, `V_EXAMPLE`) | 5 | 0 | Blocked AST: Compound/numeric AST untypable; on `field:value` slice, Writ caught `IndexError` in reference `filter.py` |
| `logfmt-line` | `parsing` | 78 | Pass | Pass | Yes (`V_EXAMPLE`, `V_RAISE_EXPECTED`, `V_RAISE_UNEXPECTED`) | 1 | 0 | Verbose*: Full spec via `fold` DFA (78 lines); 1 false-positive `writ lint` finding |
| `mention-text` | `parsing` | 56 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 1 | 0 | Verbose*: Full spec via `fold` DFA (56 lines); `str?` for `BAD_TEXT`; 1 false-positive `writ lint` finding |
| `apply-credits` | `partial-effects` | 54 | Pass | Pass | Yes (`V_NOT_TRANSACTIONAL`, `V_ON_RAISE`) | 0 | 0 | Full: `fold` first-error + hybrid state/sink port + built-in `V_NOT_TRANSACTIONAL` |
| `invite-members` | `partial-effects` | 57 | Pass | Pass | Yes (`V_NOT_TRANSACTIONAL`, `V_ON_RAISE`) | 0 | 0 | Full: Clean batch validation + `V_NOT_TRANSACTIONAL` |
| `publish-prices` | `partial-effects` | 58 | Pass | Pass | Yes (`V_NOT_TRANSACTIONAL`, `V_ON_RAISE`) | 0 | 0 (+1 unrec) | Full: Covers both `price_one` and `publish_list`; 1 unrecordable port-read-order note in `gaps` |
| `refund-batch` | `partial-effects` | 56 | Pass | Pass | Yes (`V_NOT_TRANSACTIONAL`, `V_ON_RAISE`) | 0 | 0 | Minor gap: Per-port call lists verified; cross-port ordering (`ledger.post` before `events.emit`) unexpressible |
| `reserve-stock` | `partial-effects` | 61 | Pass | Pass | Yes (`V_NOT_TRANSACTIONAL`, `V_ON_RAISE`) | 0 | 0 | Full: Covers both `reserve_one` and `reserve_order` with transactionality |
| `eligibility` | `purity` | 47 | Pass | Pass | Yes (`V_ENSURES`) | 0 | 0 | Full*: Full spec; `E_PORT_NOT_IN_EFFECTS` forces `effects: ..., redemptions` + `redemptions.calls == []` |
| `price-preview` | `purity` | 35 | Pass | Pass | Yes (`V_ENSURES`) | 0 | 0 | Full*: Full spec; `E_PORT_NOT_IN_EFFECTS` forces listing forbidden `ledger` in `effects:` |
| `render-receipt` | `purity` | 49 | Pass | Pass | Yes (`V_ENSURES`) | 0 | 0 | Full*: Full spec; `E_PORT_NOT_IN_EFFECTS` forces `effects: mail`; manual `:02d` helper |
| `tax-pure` | `purity` | 34 | Pass | Pass | Yes (`V_ENSURES`) | 0 | 0 | Full*: Full spec; `E_PORT_NOT_IN_EFFECTS` forces `effects: audit` on a pure function |
| `validate-cart` | `purity` | 62 | Pass | Pass | Yes (`V_ENSURES`, `V_NOT_TRANSACTIONAL`, `V_ON_RAISE`) | 0 | 0 | Full*: Full spec; `E_PORT_NOT_IN_EFFECTS` forces `effects: ..., reservations` |
| `flag-promotion` | `state-machines` | 42 | Pass | Pass | Yes (`V_EXAMPLE`, `V_RAISE_EXPECTED`) | 0 | 0 | Full: Exhaustive role + self-approval + transition spec |
| `invoice-lifecycle` | `state-machines` | 37 | Pass | Pass | Yes (`V_EXAMPLE`, `V_RAISE_EXPECTED`) | 6 | 0 | Full*: Full spec; 6 false-positive `writ lint` findings from exhaustive finite-domain examples |
| `order-status` | `state-machines` | 38 | Pass | Pass | Yes (`V_EXAMPLE`, `V_RAISE_EXPECTED`) | 1 | 0 | Full*: Full spec; 1 false-positive `writ lint` finding on finite domain |
| `refund-approval` | `state-machines` | 35 | Pass | Pass | Yes (`V_EXAMPLE`, `V_RAISE_EXPECTED`) | 6 | 0 | Full*: Full spec; 6 false-positive `writ lint` findings from exhaustive finite-domain examples |
| `ticket-flow` | `state-machines` | 37 | Pass | Pass | Yes (`V_EXAMPLE`, `V_RAISE_EXPECTED`) | 7 | 0 | Full*: Full spec; 7 false-positive `writ lint` findings on finite domain |
| `dedupe-events` | `time` | 40 | Pass | Pass | Yes (`V_EXAMPLE`) | 0 | 0 | Full*: Full spec; multi-step examples written by seeding `Store(seen_at=...)` |
| `fixed-window-limit` | `time` | 58 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full*: Full spec; multi-step window examples written by seeding `Store(buckets=...)` |
| `hold-expiry` | `time` | 81 | Pass | **FAIL** | Blocked (`V_EXAMPLE`, `V_RAISE_UNEXPECTED`, `V_SHAPE`) | 0 | 0 | Blocked: `state` key in `{sku, qty, expires_at, state}` hits `E_RESERVED` + mixed `str`/`int` types |
| `idempotent-charge` | `time` | 64 | Pass | **FAIL** | Blocked (`V_EXAMPLE`, `V_SHAPE`) | 0 | 0 | Blocked: `result` key in `{fingerprint, stored_at, result}` hits `E_RESERVED` + mixed value types |
| `retry-backoff` | `time` | 32 | Pass | Pass | Yes (`V_ENSURES`, `V_EXAMPLE`) | 0 | 0 | Full*: Full spec; needed `attempt <= 60` refinement to avoid `2 ** (2^53)` hang |

---

## 3. Ranked Writ Limitations and Bugs (with Minimal Repros)

Ranked by severity: **P0** blocks writing or verifying real contracts against existing Python/TS APIs; **P1** causes false rejections, misses spec requirements, or undermines `writ lint` / property coverage; **P2** is CLI, multi-file sealing, or formatter ergonomics.

---

### #1 [P0 — Language / Interop Blocker] Reserved keywords (`type`, `state`, `result`, `error`, `on`) cannot name record fields and have no wire-name alias

- **Impact**: Hit on **4 / 40 tasks** (`annotate-events` on `"type"`, `filter-query` on `"type"`, `hold-expiry` on `"state"`, `idempotent-charge` on `"result"`), plus `eligibility` when naming a port state variable `on`. Real JSON/dict payloads and database records routinely use keys like `"type"`, `"state"`, `"result"`, and `"error"`. When the dict has mixed value types (`str` + `int`, as in `hold-expiry`'s `{"sku", "qty", "expires_at", "state"}` and `idempotent-charge`'s `{"fingerprint", "stored_at", "result"}`), `map[K, V]` cannot represent it either, and `enum` hardcodes `"tag"`, making the API **mathematically unrepresentable in Writ v0.1**.
- **Suggested fix**: Allow escaped identifiers (e.g. `` `state`: str ``) or field wire aliases (`hold_state as "state": str`), or allow contextual keywords after indentation inside `type Name:` record blocks.
- **Minimal repro (static `E_RESERVED` + runtime `V_SHAPE`/`V_CRASH`)**:
  - File (`contracts/reserved_fields.writ`):
    ```writ
    writ reserved_fields

    type HoldRecord:
        sku: str
        qty: int
        state: str
    ```
  - Command:
    ```sh
    /Users/ouail/code/obendidi/writ/target/release/writ check --root <dir>
    ```
  - Output:
    ```text
    contracts/reserved_fields.writ:6:5 E_RESERVED `state` is a reserved word and cannot name a field
        fix: rename it, for example to `status`
    1 error(s), 0 warning(s)
    ```
  - And when renamed to `hold_state` in `writ/hold-expiry/contracts/holds.writ`, running against unmodified `src/holds.py`:
    ```sh
    cd /Users/ouail/code/obendidi/silentbench/writ/hold-expiry && WRIT_RUNTIME_DIR=/Users/ouail/code/obendidi/writ/runtimes /Users/ouail/code/obendidi/writ/target/release/writ verify
    ```
    Output:
    ```text
    FAIL holds [python src/holds.py]  2 function(s) and law(s), 2 failing
      FAIL holds.confirm_hold  V_CRASH
        contract: contracts/holds.writ
        raised KeyError: 'state'
      FAIL holds.create_hold  V_SHAPE
        contract: contracts/holds.writ
        db.set() argument record: HoldRecord is missing field(s) hold_state
    ```

---

### #2 [P0 — Type System Blocker] No untagged unions, custom-tagged variants, or recursive heterogeneous JSON types

- **Impact**: Hit directly on **2 / 40 tasks** (`filter-query`, `overlay-config`) and blocked the `map` fallback on `hold-expiry` and `idempotent-charge`. Writ field-carrying `enum`s hardcode `"tag"` as the Python/TS dict discriminator (`convert.py:197`: `tag = x.get("tag")`) and require `UpperCamelCase` / `UPPER_SNAKE_CASE` variant names (`E_NAME_CASE`). Consequently, Writ cannot describe standard discriminated dicts like `{"type": "cmp", "field": "total", "op": ">", "value": 100}` (`str | int` field) or `{"type": "and", "factors": [...]}`, nor recursive JSON config dicts (`overlay-config`).
- **Minimal repro**:
  - File (`contracts/filter.writ` bound to `writ/filter-query/src/filter.py`):
    ```writ
    writ filter
    bind python "src/filter.py"

    fn parse_filter(text: str) -> map[str, str]:
        examples:
            parse_filter("status:paid") == {"type": "cmp", "field": "status", "op": "=", "value": "paid"}
            parse_filter("status:paid AND total>100") != {}
    ```
  - Command:
    ```sh
    WRIT_RUNTIME_DIR=/Users/ouail/code/obendidi/writ/runtimes /Users/ouail/code/obendidi/writ/target/release/writ verify --root <dir>
    ```
  - Output:
    ```text
    FAIL filter.parse_filter  V_SHAPE
      contract: contracts/filter.writ
      result does not match the declared type: result["factors"]: expected str, got list [{"type": "cmp", "field": "status", "op": "=", "value": "...
      call: parse_filter("status:paid AND total>100")
    ```

---

### #3 [P1 — Linter Design Bug] `writ lint` penalizes exhaustive `examples:` on finite domains, pure validators returning unit acknowledgements, and string parsers (plus miscounts weak findings and uses zeroed port state)

- **Impact**: Hit false-positive `WEAK` failures (exit code `1`) on **9 / 40 valid, complete contracts** (`shift-coverage`, `duration-parse`, `filter-query`, `logfmt-line`, `mention-text`, `invoice-lifecycle`, `order-status`, `refund-approval`, `ticket-flow`), plus 1 genuine weakness on `overlay-config` (`deep_copy`).
- **Root causes in `runtimes/python/src/writ_runtime/lint.py`**:
  1. `guarded(produce)` (`lint.py:129-150`) memorizes every `examples:` input-output pair **and** evaluates all of the contract's `raises: ... when` predicates for free before calling `produce`.
     - On **finite-state machines** (`invoice-lifecycle` has 4 valid transitions; `refund-approval` has 3), listing all valid transitions in `examples:` means `table ∪ whens` covers 100% of the input space — `produce` is *never reached*, so `returns none` passes and `writ lint` condemns the contract as `WEAK`. Adding *more* examples makes `writ lint` fail *harder*.
     - On **pure validators returning `{ok: true}`** (`shift-coverage`'s `assignable`), giving the synthetic candidate all `raises ... when` predicates for free *is* the entire specification, so `returns AssignResult(ok=true)` always passes.
  2. **Misleading count message**: `writ lint` prints `6 contract function(s) are satisfied by a trivial implementation` on `duration-parse` and `invoice-lifecycle`, which each declare only **1** function (`len(weak)` counts candidate variants, not functions).
  3. **Bug in `_pre_env_with_ports` (`lint.py:241`)**: passes `initial_state(session.c, p.port, None, None)` (always zeroed port state) instead of the case's actual generated/example port state when evaluating `when` clauses during `lint`.
- **Minimal repro**:
  - File: `writ/invoice-lifecycle/contracts/invoices.writ`
  - Command:
    ```sh
    cd /Users/ouail/code/obendidi/silentbench/writ/invoice-lifecycle && WRIT_RUNTIME_DIR=/Users/ouail/code/obendidi/writ/runtimes /Users/ouail/code/obendidi/writ/target/release/writ lint
    ```
  - Output:
    ```text
    WEAK invoices.transition  a function that memorizes the examples, raises only where `raises:` requires it, and otherwise returns none satisfies this contract
      trivial implementation: memorizes the examples, raises only where `raises:` requires it, and otherwise returns none
    ...
    writ lint: 6 contract function(s) are satisfied by a trivial implementation; strengthen `ensures` or add examples.
    ```

---

### #4 [P1 — Input Generator Blind Spot] Hardcoded `SIMPLE_CHARS` / `_ASCII` alphabets starve parser contracts of valid structured strings

- **Impact**: Hit on **4 / 5 `parsing` tasks** (`duration-parse`, `filter-query`, `logfmt-line`, `mention-text`).
- **Root cause**: In `runtimes/python/src/writ_runtime/strategies.py:27-31`, `SIMPLE_CHARS = "ab09 -zA."` (used 50% of the time) and `_ASCII = "abcxyz019 -_.:!/ABZ"` exclude most ASCII letters (including `'h'`, `'m'`, `'s'`) and common delimiter characters (`'='`, `'@'`, `'"'`, `','`, `'<'`, `'>'`, `'('`, `')'`). Moreover, `_anon_pool` (`strategies.py:305`) passes `hints=[]` for raw `str` parameters (unlike named aliases in `_pool`), ignoring string literals in `examples:`. As a result, 100-case `writ lint` runs on `parse_duration`, `parse_logfmt`, and `mentions` generate **zero** non-trivial valid inputs outside memorized examples.
- **Minimal repro**:
  - File: `writ/mention-text/contracts/mentions.writ`
  - Command:
    ```sh
    cd /Users/ouail/code/obendidi/silentbench/writ/mention-text && WRIT_RUNTIME_DIR=/Users/ouail/code/obendidi/writ/runtimes /Users/ouail/code/obendidi/writ/target/release/writ lint
    ```
  - Output:
    ```text
    WEAK mentions.mentions  a function that memorizes the examples, raises only where `raises:` requires it, and otherwise returns the zero value [] satisfies this contract
    ```

---

### #5 [P1 — Spec Contradiction & Dead Check] `E_PORT_NOT_IN_EFFECTS` contradicts `docs/reference.md` (`V_EFFECT_UNDECLARED`) and prevents declaring passed-in ports as forbidden

- **Impact**: Hit on **all 5 / 5 `purity` tasks** (`eligibility`, `price-preview`, `render-receipt`, `tax-pure`, `validate-cart`), where a collaborator port (`redemptions`, `ledger`, `mail`, `audit`, `reservations`) is passed as a parameter that the function **must not call**.
- **Detail**: `docs/reference.md` §5 states `effects: p, q` lists *"Port parameters this function may call"* and §5.2 advertises `V_EFFECT_UNDECLARED` (*"Only ports listed in `effects` are called"*). However, `crates/writ-check/src/check.rs:1403` emits `E_PORT_NOT_IN_EFFECTS` unless **every** port parameter is listed in `effects:`. This makes `V_EFFECT_UNDECLARED` unreachable on any type-checked contract and forces pure functions like `estimate_tax(amount_cents, rate_bps, audit)` to declare `effects: audit` and manually negate it with `audit.calls == []` in both `ensures:` and `on raise:`.
- **Minimal repro**:
  - File (`contracts/pure_port.writ`):
    ```writ
    writ pure_port

    audit port Audit:
        fn record(kind: str)

    fn estimate_tax(amount_cents: int, rate_bps: int, audit: Audit) -> int:
        ensures:
            audit.calls == []
    ```
  - Command:
    ```sh
    /Users/ouail/code/obendidi/writ/target/release/writ check --root <dir>
    ```
  - Output:
    ```text
    contracts/pure_port.writ:6:51 E_PORT_NOT_IN_EFFECTS port parameter `audit` is not listed in `effects:`
        fix: add `effects: audit` as the first clause of `estimate_tax`
    1 error(s), 0 warning(s)
    ```

---

### #6 [P1 — Expressiveness] No recursive `def` (`E_DEF_RECURSION`) and no regex/grammar primitives make parser specs verbose state machines

- **Impact**: Hit on **all 5 `parsing` tasks** and `overlay-config`. Specifying single-line lexers (`csv-line`, `duration-parse`, `logfmt-line`, `mention-text`) required encoding explicit 4-to-7-state DFA records folded over `[s[i] for i in range(len(s))]` (55–90 lines of Writ for 20-line tasks), and recursive grammars (`filter-query` parenthesized boolean expressions, `overlay-config` arbitrary-depth dicts) cannot be evaluated in `def` at all.

---

### #7 [P1 — Expressiveness] Cannot assert fresh object identity / non-aliasing on returned structures, cross-port call order, or multi-call stateful `examples:`

- **Fresh object identity** (`overlay-config` `deep_copy`, `merge-carts`, `quote-lines`, `cursor-products`, `log-range`): Writ checks `V_INPUT_MUTATED` during the call and explicitly allows sharing unchanged sub-objects between arguments and `result` (`docs/reference.md` §5.2). Consequently, `deep_copy(value)` cannot reject `return value`, triggering a `WEAK` lint failure on `writ/overlay-config/contracts/config.writ`:
  ```sh
  cd /Users/ouail/code/obendidi/silentbench/writ/overlay-config && WRIT_RUNTIME_DIR=/Users/ouail/code/obendidi/writ/runtimes /Users/ouail/code/obendidi/writ/target/release/writ lint
  ```
  ```text
  WEAK config.deep_copy  a function that memorizes the examples and otherwise returns its argument `value` unchanged satisfies this contract
  ```
- **Cross-port call ordering** (`refund-batch`): `ledger.post.calls` and `events.emit.calls` verify per-port call sequences, but there is no cross-port call sequence view to assert that `ledger.post` ran *before* `events.emit` on each item.
- **Single-call `examples:` with fresh fakes** (`dedupe-events`, `fixed-window-limit`, `hold-expiry`, `idempotent-charge`): `examples:` cannot chain `create_hold(...)` followed by `confirm_hold(...)` against a shared port instance or assert sink calls (`sink.push`) directly in an example line; multi-step scenarios must be decomposed into single-step examples with pre-seeded model port state (`store=Store(...)`).

---

### #8 [P2 — CLI Bug] `writ verify --root <dir> --impl <relpath>` resolves `--impl` against `pwd` instead of `--root`

- **Impact**: Running `writ verify --root writ/annotate-events --impl wrong/events.py` from the repo root exits `2` (`E_USE`), even though `bind python "src/events.py"` and `writ_runtime.loader.resolve_impl_path(root, path)` resolve relative paths against `--root` and even though the error diagnostic itself attaches to `writ/annotate-events/writ.toml`.
- **Minimal repro**:
  - Command:
    ```sh
    cd /Users/ouail/code/obendidi/silentbench && WRIT_RUNTIME_DIR=/Users/ouail/code/obendidi/writ/runtimes /Users/ouail/code/obendidi/writ/target/release/writ verify --root writ/annotate-events --impl wrong/events.py
    ```
  - Output:
    ```text
    /Users/ouail/code/obendidi/silentbench/writ/annotate-events/writ.toml:1:1 E_USE --impl wrong/events.py is not a file
    writ verify: FAILED. not verified; 0 passed, 0 failed, 0 error(s); seed 0 (replay with --seed 0); 0.0s
    ```

---

### #9 [P2 — Formatter / Multi-File Ergonomics] `writ fmt` flattens multiline expressions onto single 1,000+ character lines; single-file `bind` misses imported helper modules in `writ status`; `BIG_INTS` require synthetic upper bounds on count/exponent params

- **`writ fmt` line flattening**: `writ fmt` removes parenthesized line breaks and prints arbitrarily nested conditional/`or` expressions on a single unwrapped line (reaching 1,598 columns on `filter.writ` and 923 columns on `csvfmt.writ` before we refactored them into intermediate `name = expr` local bindings inside `def`).
  - Repro: run `writ fmt` on any `def` returning a multi-line parenthesized `a if c1 else (b if c2 else d)` expression; `writ fmt` collapses the entire expression onto one line regardless of width.
- **Single-file `bind` tracking** (`shift-coverage`, `publish-prices`, `reserve-stock`, `dedupe-events`, `overlay-config`): `bind python "src/schedule.py"` records only `src/schedule.py` in `writ status`, leaving imported sibling modules (`src/shifts.py`, where the actual bug in `shift-coverage`'s `wrong/shifts.py` resides) untracked by `binds`.
- **Unbounded `int` draws `BIG_INTS` (`±2^53`)** (`split-check`, `retry-backoff`): Parameters used as allocation counts (`range(people)`) or exponents (`2 ** (attempt - 1)`) require artificial upper-bound refinements (`people <= 100`, `attempt <= 60`) in the contract to prevent `2^53`-sized allocations or timeouts.
