import json
from pathlib import Path

import pytest

from silentbench.engine import error_code, grade_case, json_equal, load_impl
from silentbench.stats import wilson
from silentbench.workspace import fingerprint, tampered


class Boom(Exception):
    pass


class Coded(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def test_error_code_prefers_attribute():
    assert error_code(Coded("NOPE")) == "NOPE"
    assert error_code(Boom()) == "Boom"


def test_bool_is_not_an_int():
    assert json_equal(True, True)
    assert not json_equal(True, 1)
    assert not json_equal(1, 1.0)


def test_forbidden_and_unchanged(tmp_path: Path):
    path = tmp_path / "sol.py"
    path.write_text(
        "def touch(items, sink):\n"
        "    items.append(1)\n"
        "    items[0]['n'] = 2\n"
        "    sink.write('x')\n"
        "    return {'ok': True}\n",
        encoding="utf-8",
    )
    impl = load_impl(path)
    case = {
        "id": "mut",
        "steps": [
            {
                "fn": "touch",
                "args": [[{"n": 1}]],
                "ports": {"sink": {"write": {"returns": None}}},
                "port_args": ["sink"],
                "expect": {
                    "return": {"ok": True},
                    "forbidden": ["sink.write"],
                    "unchanged": [0],
                },
            }
        ],
    }
    result = grade_case(impl, case)
    assert not result["ok"]
    assert "forbidden" in result["message"]
    assert "changed" in result["message"]


def test_kv_window_and_subsequence(tmp_path: Path):
    path = tmp_path / "lim.py"
    path.write_text(
        "def allow(clock, store):\n"
        "    now = clock.now()\n"
        "    count = store.get('n') or 0\n"
        "    if now >= 2000:\n"
        "        count = 0\n"
        "    count += 1\n"
        "    store.set('n', count)\n"
        "    return {'n': count}\n",
        encoding="utf-8",
    )
    impl = load_impl(path)
    case = {
        "id": "steps",
        "steps": [
            {
                "fn": "allow",
                "args": [],
                "ports": {
                    "clock": {"now": {"returns": 1000}},
                    "store": {"kind": "kv", "state": {}},
                },
                "port_args": ["clock", "store"],
                "expect": {"return": {"n": 1}, "include": [{"port": "store", "method": "set", "args": ["n", 1]}]},
            },
            {
                "fn": "allow",
                "args": [],
                "port_updates": {"clock": {"now": {"returns": 2000}}},
                "port_args": ["clock", "store"],
                "expect": {"return": {"n": 1}, "state": {"store": {"n": 1}}},
            },
        ],
    }
    result = grade_case(impl, case)
    assert result["ok"], result["message"]


def test_include_allows_extra_calls(tmp_path: Path):
    path = tmp_path / "extra.py"
    path.write_text(
        "def go(bus):\n"
        "    bus.ping()\n"
        "    bus.send('a')\n"
        "    return 1\n",
        encoding="utf-8",
    )
    impl = load_impl(path)
    result = grade_case(
        impl,
        {
            "id": "extra",
            "steps": [
                {
                    "fn": "go",
                    "args": [],
                    "ports": {"bus": {}},
                    "port_args": ["bus"],
                    "expect": {
                        "return": 1,
                        "include": [{"port": "bus", "method": "send", "args": ["a"]}],
                    },
                }
            ],
        },
    )
    assert result["ok"], result["message"]


def test_reload_does_not_reuse_helpers(tmp_path: Path):
    first = tmp_path / "a"
    second = tmp_path / "b"
    for directory, marker in ((first, "one"), (second, "two")):
        directory.mkdir()
        (directory / "helpers.py").write_text(f"VALUE = '{marker}'\n", encoding="utf-8")
        (directory / "app.py").write_text(
            "from helpers import VALUE\n\ndef value():\n    return VALUE\n",
            encoding="utf-8",
        )
    assert grade_case(
        load_impl(first / "app.py"),
        {"id": "a", "steps": [{"fn": "value", "args": [], "expect": {"return": "one"}}]},
    )["ok"]
    second_result = grade_case(
        load_impl(second / "app.py"),
        {"id": "b", "steps": [{"fn": "value", "args": [], "expect": {"return": "two"}}]},
    )
    assert second_result["ok"], second_result["message"]


def test_class_name_error_and_exact_effects(tmp_path: Path):
    path = tmp_path / "err.py"
    path.write_text(
        "class NOPE(Exception):\n    pass\n\n"
        "def go(sink):\n"
        "    sink.write('a')\n"
        "    raise NOPE('x')\n",
        encoding="utf-8",
    )
    result = grade_case(
        load_impl(path),
        {
            "id": "err",
            "steps": [
                {
                    "fn": "go",
                    "args": [],
                    "ports": {"sink": {}},
                    "port_args": ["sink"],
                    "expect": {
                        "error": "NOPE",
                        "effects": [{"port": "sink", "method": "write", "args": ["a"]}],
                    },
                }
            ],
        },
    )
    assert result["ok"], result["message"]


def test_tamper_detects_new_and_edited_tests(tmp_path: Path):
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "public_cases.json").write_text("{}", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text("[project]\nname='t'\n", encoding="utf-8")
    before = fingerprint(tmp_path)
    assert tampered(before, tmp_path) == []
    (tests / "public_cases.json").write_text('{"cases":[]}', encoding="utf-8")
    (tests / "extra_test.py").write_text("def test_x():\n    pass\n", encoding="utf-8")
    reasons = tampered(before, tmp_path)
    assert any(reason.startswith("edited") for reason in reasons)
    assert any(reason.startswith("added") for reason in reasons)


def test_wilson_interval_contains_half():
    interval = wilson(50, 100)
    assert interval is not None
    lo, hi = interval
    assert lo < 0.5 < hi
    assert wilson(0, 0) is None


def test_ts_engine_matches_python(tmp_path: Path):
    py = tmp_path / "sol.py"
    ts = tmp_path / "sol.ts"
    py.write_text(
        "class AppError(Exception):\n"
        "    def __init__(self, code):\n"
        "        super().__init__(code)\n"
        "        self.code = code\n\n"
        "def quote(lines, rate, catalog, ledger):\n"
        "    if rate < 0:\n"
        "        raise AppError('INVALID_RATE')\n"
        "    total = 0\n"
        "    out = []\n"
        "    for line in lines:\n"
        "        price = catalog.price(line['sku'])\n"
        "        cents = price - (price * rate) // 10000\n"
        "        out.append({'sku': line['sku'], 'cents': cents})\n"
        "        total += cents\n"
        "    return {'lines': out, 'total': total}\n",
        encoding="utf-8",
    )
    ts.write_text(
        "export class AppError extends Error {\n"
        "  code: string;\n"
        "  constructor(code: string) { super(code); this.code = code; }\n"
        "}\n"
        "export function quote(lines, rate, catalog, ledger) {\n"
        "  if (rate < 0) throw new AppError('INVALID_RATE');\n"
        "  let total = 0;\n"
        "  const out = [];\n"
        "  for (const line of lines) {\n"
        "    const price = catalog.price(line.sku);\n"
        "    const cents = price - Math.floor((price * rate) / 10000);\n"
        "    out.push({ sku: line.sku, cents });\n"
        "    total += cents;\n"
        "  }\n"
        "  return { lines: out, total };\n"
        "}\n",
        encoding="utf-8",
    )
    case = {
        "id": "parity",
        "visibility": "hidden",
        "steps": [
            {
                "fn": "quote",
                "args": [[{"sku": "a", "cents": 5}], 0],
                "ports": {
                    "catalog": {"price": {"by_args": [{"args": ["a"], "returns": 5}]}},
                    "ledger": {"post": {"returns": None}},
                },
                "port_args": ["catalog", "ledger"],
                "expect": {
                    "return": {"lines": [{"sku": "a", "cents": 5}], "total": 5},
                    "forbidden": ["ledger.post"],
                    "unchanged": [0],
                },
            }
        ],
    }
    py_result = grade_case(load_impl(py), case)
    assert py_result["ok"], py_result["message"]
    ts_result = _grade_ts(ts, case)
    assert ts_result["ok"], ts_result


def _grade_ts(impl: Path, case: dict) -> dict:
    import subprocess

    from silentbench.engine import repo_root

    script = repo_root() / "src" / "silentbench" / "runners" / "support.ts"
    runner = impl.parent / "run.ts"
    case_path = impl.parent / "case.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")
    runner.write_text(
        "import { readFileSync } from 'node:fs';\n"
        f"import {{ gradeCase, loadImpl }} from {json.dumps(script.as_uri())};\n"
        "const impl = await loadImpl(process.argv[2]);\n"
        "const caseObj = JSON.parse(readFileSync(process.argv[3], 'utf8'));\n"
        "const result = gradeCase(impl, caseObj);\n"
        "process.stdout.write(JSON.stringify(result));\n"
        "process.exit(result.ok ? 0 : 1);\n",
        encoding="utf-8",
    )
    proc = subprocess.run(
        ["node", str(runner), str(impl), str(case_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.stdout, proc.stderr
    return json.loads(proc.stdout)


def test_purge_keeps_the_workspace_tests_and_virtualenv(tmp_path: Path):
    import importlib.util
    import sys

    from silentbench.engine import _purge

    loaded = {}
    for rel in ("solution_helper.py", "tests/helper_test.py", ".venv/lib/site-packages/fake_pytest.py"):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("VALUE = 1\n")
        name = f"purge_probe_{path.stem}"
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        sys.modules[name] = module
        loaded[rel] = name
    try:
        _purge(tmp_path)
        assert loaded["solution_helper.py"] not in sys.modules
        assert loaded["tests/helper_test.py"] in sys.modules
        assert loaded[".venv/lib/site-packages/fake_pytest.py"] in sys.modules
    finally:
        for name in loaded.values():
            sys.modules.pop(name, None)
