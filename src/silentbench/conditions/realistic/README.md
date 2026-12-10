# Realistic Condition (`--condition realistic`)

Replaces each task's full specification (`task.md`) with a single short paragraph (`tasks/<task-id>.md`) across all 40 development tasks and 16 holdout tasks, written the way an engineer asks a coding agent in chat or an issue tracker. Public and hidden test cases remain unchanged.

## Authoring Rules

- **Format**: One plain-prose paragraph (2–4 sentences), with no bullet lists of rules and no worked numeric examples.
- **Kept contract**: Function names and parameters, input and output shapes, collaborator/port methods the code must call, and exact error code strings required by the grader. For edit tasks, prompts state the requested feature or user-visible symptom rather than the exact code fix.
- **Dropped fine print**: Conventions a busy engineer typically leaves unstated (rounding modes, inclusive vs. exclusive interval bounds, error precedence, all-or-nothing batch pre-validation, input immutability, read-only purity on preview/check calls, and quoting/escaping or tie-breaking edge cases), unless commonly stated unprompted (for example, avoiding floating point for money).
- **Fidelity**: No new requirements beyond `task.md`, and no contradictions with `task.md`.

## Attribution (`dropped.json`)

`dropped.json` maps every `<task-id>` to the list of hidden case IDs (from that task's `cases.json`) whose governing rule in `rationale.md` / `task.md` is no longer explicitly stated in `tasks/<task-id>.md`. Evaluation scripts can join silent-bug failures against `dropped.json` to distinguish unstated-convention misses from violations of stated requirements. Single-bug edit tasks where the user-reported symptom directly names the hidden failure map to `[]`.
