# Conditions

`silentbench run --condition plain` copies the starter and public tests and uses `task.md` plus the standard test instructions.

A later condition, for example `contract`, is a directory next to this file:

```
src/silentbench/conditions/contract/files/...   # copied into the workspace
src/silentbench/conditions/contract/append.md   # appended to the prompt
```

`files/` is copied after the starter and before the public tests are written, so a condition can add source files but should not try to own `tests/`. The harness still grades with the original hidden cases from outside the workspace.

`realistic`, `realistic-clarify`, `realistic-writ`, `realistic-clarify-writ`, and `realistic-writ-noq` run through `src/silentbench/arms.py`, which reads the request from `realistic/tasks/<id>.md` and runs one or more agent phases; only `realistic` has a directory here. See "Unstated-intent arms" in the top-level README.
