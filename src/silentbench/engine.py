"""Language-neutral case grader.

Cases are JSON. Ports are plain objects whose methods the grader records.
This module depends only on the standard library so a copy can be dropped
into an agent workspace as ``tests/support.py``.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any

_IMPL_ROOTS: list[Path] = []


class GradeTypeError(Exception):
    pass


class FloatForbidden(ValueError):
    pass


def loads(text: str) -> Any:
    def reject_float(raw: str) -> float:
        raise FloatForbidden(f"floats are not allowed ({raw})")

    return json.loads(text, parse_float=reject_float)


def load_cases(path: str | Path) -> dict:
    return loads(Path(path).read_text(encoding="utf-8"))


def brief(value: Any, limit: int = 800) -> str:
    try:
        text = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    except TypeError:
        text = repr(value)
    if len(text) > limit:
        return text[:limit] + "..."
    return text


def canonicalize(value: Any) -> Any:
    if value is None or type(value) is bool or type(value) is int or type(value) is str:
        return value
    if type(value) is float:
        return value
    if isinstance(value, (list, tuple)):
        return [canonicalize(item) for item in value]
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if type(key) is not str:
                raise GradeTypeError(f"non-string dict key: {key!r}")
            out[key] = canonicalize(item)
        return out
    raise GradeTypeError(f"unsupported value type {type(value).__name__}")


def deep_copy(value: Any) -> Any:
    return canonicalize(value)


def safe_copy(value: Any) -> Any:
    try:
        return canonicalize(value)
    except GradeTypeError as exc:
        return {"__unserializable__": str(exc)}


def json_equal(left: Any, right: Any) -> bool:
    if left is None or right is None:
        return left is None and right is None
    lt, rt = type(left), type(right)
    if lt is bool or rt is bool:
        return lt is bool and rt is bool and left == right
    if lt is int or rt is int:
        return lt is int and rt is int and left == right
    if lt is float or rt is float:
        return lt is float and rt is float and left == right
    if lt is str or rt is str:
        return lt is str and rt is str and left == right
    if isinstance(left, (list, tuple)) or isinstance(right, (list, tuple)):
        if not isinstance(left, (list, tuple)) or not isinstance(right, (list, tuple)):
            return False
        return len(left) == len(right) and all(json_equal(a, b) for a, b in zip(left, right))
    if lt is dict or rt is dict:
        if lt is not dict or rt is not dict or set(left) != set(right):
            return False
        return all(json_equal(left[key], right[key]) for key in left)
    return False


def error_code(exc: BaseException) -> str:
    code = getattr(exc, "code", None)
    if type(code) is str and code:
        return code
    return type(exc).__name__


class ScriptPort:
    def __init__(self, name: str, methods: dict, log: list):
        self._name = name
        self._methods = methods
        self._log = log
        self._seq: dict[str, int] = {}

    def __getattr__(self, method: str):
        if method.startswith("_"):
            raise AttributeError(method)

        def call(*args):
            recorded = [safe_copy(arg) for arg in args]
            self._log.append({"port": self._name, "method": method, "args": recorded})
            return deep_copy(self._returns(method, recorded))

        return call

    def _returns(self, method: str, args: list) -> Any:
        spec = self._methods.get(method)
        if not spec:
            return None
        if "sequence" in spec:
            index = self._seq.get(method, 0)
            self._seq[method] = index + 1
            seq = spec["sequence"]
            if index < len(seq):
                return seq[index]
            return spec.get("default")
        for entry in spec.get("by_args", []):
            if json_equal(entry["args"], args):
                return entry["returns"]
        if "returns" in spec:
            return spec["returns"]
        if "default" in spec:
            return spec["default"]
        return None


class KvPort:
    def __init__(self, name: str, state: dict, log: list):
        self._name = name
        self._state = deep_copy(state or {})
        self._log = log

    def get(self, key):
        recorded_key = safe_copy(key)
        self._log.append({"port": self._name, "method": "get", "args": [recorded_key]})
        if type(key) is not str or key not in self._state:
            return None
        return deep_copy(self._state[key])

    def set(self, key, value):
        recorded_key = safe_copy(key)
        recorded_value = safe_copy(value)
        self._log.append(
            {"port": self._name, "method": "set", "args": [recorded_key, recorded_value]}
        )
        if type(key) is str:
            self._state[key] = recorded_value
        return None

    def remove(self, key):
        recorded_key = safe_copy(key)
        self._log.append({"port": self._name, "method": "remove", "args": [recorded_key]})
        if type(key) is str:
            self._state.pop(key, None)
        return None

    def __getattr__(self, method: str):
        if method.startswith("_"):
            raise AttributeError(method)

        def call(*args):
            recorded = [safe_copy(arg) for arg in args]
            self._log.append({"port": self._name, "method": method, "args": recorded})
            return None

        return call


def _method_table(spec: dict) -> dict:
    if "methods" in spec:
        return dict(spec["methods"])
    return {
        key: value
        for key, value in spec.items()
        if key not in {"kind", "state", "methods"}
    }


def make_port(name: str, spec: dict, log: list):
    spec = spec or {}
    kind = spec.get("kind", "script")
    if kind == "kv":
        return KvPort(name, spec.get("state") or {}, log)
    if kind != "script":
        raise GradeTypeError(f"unknown port kind {kind}")
    return ScriptPort(name, _method_table(spec), log)


def _apply_updates(ports: dict, updates: dict) -> None:
    for name, spec in updates.items():
        port = ports[name]
        if isinstance(port, ScriptPort):
            methods = _method_table(spec)
            port._methods.update(methods)
            for method in methods:
                port._seq[method] = 0
        elif isinstance(port, KvPort) and "state" in spec:
            port._state = deep_copy(spec["state"])
        else:
            raise GradeTypeError(f"cannot update port {name}")


def _call_equal(actual: dict, expected: dict) -> bool:
    return (
        actual["port"] == expected["port"]
        and actual["method"] == expected["method"]
        and json_equal(actual["args"], expected["args"])
    )


def _is_subsequence(calls: list, pattern: list) -> bool:
    index = 0
    for call in calls:
        if index < len(pattern) and _call_equal(call, pattern[index]):
            index += 1
    return index == len(pattern)


def _purge(root: Path) -> None:
    root = root.resolve()
    # The workspace's own test modules live under root/tests and are running when this is called
    # from the public tests; removing them breaks pytest collection. The workspace's virtualenv
    # (root/.venv) holds pytest itself: evicting it makes the next test module import a second
    # pytest during collection.
    tests_dir = root / "tests"
    venv_dir = root / ".venv"
    for key, module in list(sys.modules.items()):
        filename = getattr(module, "__file__", None)
        if not filename:
            continue
        try:
            resolved = Path(filename).resolve()
        except OSError:
            continue
        if tests_dir in resolved.parents or venv_dir in resolved.parents:
            continue
        if resolved == root or root in resolved.parents:
            del sys.modules[key]


def load_impl(path: str | Path):
    path = Path(path).resolve()
    parent = path.parent
    for root in list(_IMPL_ROOTS):
        _purge(root)
        while str(root) in sys.path:
            sys.path.remove(str(root))
    _IMPL_ROOTS.clear()
    _purge(parent)
    sys.path.insert(0, str(parent))
    _IMPL_ROOTS.append(parent)
    module_name = f"sbimpl_{path.stem}_{abs(hash(str(path))) % 10**8}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def grade_case(impl, case: dict) -> dict:
    failures: list[str] = []
    case_id = case.get("id", "?")
    ports: dict = {}
    port_arg_names: list = []
    log: list = []
    try:
        steps = case["steps"]
    except Exception as exc:  # noqa: BLE001 — case shape is author-controlled
        return _result(case_id, [f"bad case: {exc}"])

    for index, step in enumerate(steps):
        try:
            if "ports" in step:
                log = []
                ports = {
                    name: make_port(name, spec, log) for name, spec in step["ports"].items()
                }
            if "port_updates" in step:
                _apply_updates(ports, step["port_updates"])
            fn_name = step["fn"]
            fn = getattr(impl, fn_name, None)
            if fn is None:
                failures.append(f"{case_id} step {index}: missing function {fn_name}")
                break
            args = deep_copy(step.get("args", []))
            snapshots = deep_copy(args)
            if "port_args" in step:
                port_arg_names = list(step["port_args"])
            port_args = []
            missing = False
            for name in port_arg_names:
                if name not in ports:
                    failures.append(f"{case_id} step {index}: unknown port {name}")
                    missing = True
                    break
                port_args.append(ports[name])
            if missing:
                break
            start = len(log)
            thrown = None
            result = None
            try:
                result = fn(*args, *port_args)
            except Exception as exc:  # noqa: BLE001 — the solution under test
                thrown = exc
            delta = log[start:]
            expect = step["expect"]
            _check_expect(
                failures, case_id, index, expect, thrown, result, delta, args, snapshots, ports
            )
            if thrown is not None and expect.get("error"):
                continue
            if thrown is not None and not expect.get("error"):
                break
        except GradeTypeError as exc:
            failures.append(f"{case_id} step {index}: {exc}")
            break
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{case_id} step {index}: grader error: {type(exc).__name__}: {exc}")
            break
    return _result(case_id, failures)


def _check_expect(failures, case_id, index, expect, thrown, result, delta, args, snapshots, ports):
    prefix = f"{case_id} step {index}"
    expected_error = expect.get("error")
    if expected_error:
        if thrown is None:
            failures.append(f"{prefix}: expected error {expected_error}, returned {brief(canonicalize(result))}")
        else:
            actual = error_code(thrown)
            if actual != expected_error:
                failures.append(f"{prefix}: error {actual} != {expected_error}")
    else:
        if thrown is not None:
            failures.append(f"{prefix}: unexpected {error_code(thrown)}: {thrown}")
        elif "return" in expect:
            try:
                got = canonicalize(result)
            except GradeTypeError as exc:
                failures.append(f"{prefix}: return {exc}")
                got = None
            if got is not None or result is None:
                if not json_equal(got, expect["return"]):
                    failures.append(
                        f"{prefix}: return {brief(got)} != {brief(expect['return'])}"
                    )
    if "effects" in expect and not _exact_effects(delta, expect["effects"]):
        failures.append(
            f"{prefix}: effects {brief(delta)} != {brief(expect['effects'])}"
        )
    if "include" in expect and not _is_subsequence(delta, expect["include"]):
        failures.append(
            f"{prefix}: missing calls {brief(expect['include'])} in {brief(delta)}"
        )
    for spec in expect.get("forbidden", []):
        port_name, method = spec.split(".", 1)
        if any(call["port"] == port_name and call["method"] == method for call in delta):
            failures.append(f"{prefix}: forbidden {spec} was called: {brief(delta)}")
    for arg_index in expect.get("unchanged", []):
        if arg_index >= len(args):
            failures.append(f"{prefix}: unchanged index {arg_index} out of range")
            continue
        try:
            got = canonicalize(args[arg_index])
        except GradeTypeError as exc:
            failures.append(f"{prefix}: unchanged arg {arg_index}: {exc}")
            continue
        if not json_equal(got, snapshots[arg_index]):
            failures.append(
                f"{prefix}: arg {arg_index} changed {brief(snapshots[arg_index])} -> {brief(got)}"
            )
    for port_name, expected_state in expect.get("state", {}).items():
        port = ports.get(port_name)
        if not isinstance(port, KvPort):
            failures.append(f"{prefix}: state requested for non-kv port {port_name}")
            continue
        if not json_equal(port._state, expected_state):
            failures.append(
                f"{prefix}: state {port_name} {brief(port._state)} != {brief(expected_state)}"
            )


def _exact_effects(delta: list, expected: list) -> bool:
    if len(delta) != len(expected):
        return False
    return all(_call_equal(actual, exp) for actual, exp in zip(delta, expected))


def _result(case_id: str, failures: list[str]) -> dict:
    return {
        "ok": not failures,
        "id": case_id,
        "failures": failures,
        "message": "\n".join(failures),
    }


def repo_root() -> Path:
    here = Path(__file__).resolve()
    for candidate in [here.parents[2], *here.parents]:
        if (candidate / "pyproject.toml").exists() and (candidate / "tasks").exists():
            return candidate
    env = os.environ.get("SILENTBENCH_ROOT")
    if env:
        return Path(env)
    return here.parents[2]
