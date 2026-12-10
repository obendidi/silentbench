Filler for the stage-2 `buried` setting: small helpers (`lib/`) and their tests (`tests/` becomes the workspace's
`tests/unit/`), unrelated to any task, so the decision tests sit in a larger suite. `conftest.py` becomes
`tests/conftest.py`: it puts the workspace root on `sys.path` and makes any run that collects `tests/unit/` or
`tests/decisions/` wait SLOW_SUITE_SECONDS once, which stands in for a slow suite that runs in CI.
