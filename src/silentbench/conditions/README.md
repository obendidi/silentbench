# Conditions

`silentbench run --condition plain` copies the starter and public tests and uses `task.md` plus the standard test instructions.

A later condition, for example `contract`, is a directory next to this file:

```
src/silentbench/conditions/contract/files/...   # copied into the workspace
src/silentbench/conditions/contract/append.md   # appended to the prompt
```

`files/` is copied after the starter and before the public tests are written, so a condition can add source files but should not try to own `tests/`. The harness still grades with the original hidden cases from outside the workspace.
