"""Helpers for authoring SilentBench tasks."""

from __future__ import annotations


PY_ERROR = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


'''

TS_ERROR = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

'''

PY_DIV = '''def div_half_away(numer: int, denom: int) -> int:
    sign = 1 if numer >= 0 else -1
    magnitude = abs(numer)
    quotient, remainder = divmod(magnitude, denom)
    if remainder * 2 >= denom:
        quotient += 1
    return sign * quotient


'''

TS_DIV = '''function divHalfAway(numer: number, denom: number): number {
  const sign = numer < 0 ? -1 : 1;
  const magnitude = Math.abs(numer);
  const quotient = Math.floor(magnitude / denom);
  const remainder = magnitude - quotient * denom;
  return sign * (remainder * 2 >= denom ? quotient + 1 : quotient);
}

'''


def lookup(pairs, default=None):
    return {
        "by_args": [{"args": args, "returns": value} for args, value in pairs],
        "default": default,
    }


def call(port, method, args):
    return {"port": port, "method": method, "args": args}


def case(case_id, visibility, steps):
    return {"id": case_id, "visibility": visibility, "steps": steps}


def step(fn, args, expect, ports=None, port_args=None, port_updates=None):
    body = {"fn": fn, "args": args, "expect": expect}
    if ports is not None:
        body["ports"] = ports
    if port_args is not None:
        body["port_args"] = port_args
    if port_updates is not None:
        body["port_updates"] = port_updates
    return body


def ret(value):
    return {"return": value}


def err(code, **extra):
    body = {"error": code}
    body.update(extra)
    return body


def py_stub(functions):
    text = PY_ERROR
    for name, params in functions:
        text += f'def {name}({params}):\n    raise AppError("NOT_IMPLEMENTED")\n\n'
    return text


def ts_stub(functions):
    text = TS_ERROR
    for name, params in functions:
        text += f'export function {name}({params}) {{\n  throw new AppError("NOT_IMPLEMENTED");\n}}\n\n'
    return text


def pack(entry, starter, reference, wrong, shared=None):
    shared = shared or {}

    def with_main(main):
        files = dict(shared)
        files[entry] = main
        return files

    return {"starter": with_main(starter), "reference": with_main(reference), "wrong": with_main(wrong)}


def make_task(
    *,
    task_id,
    archetype,
    kind,
    split,
    entry_py,
    entry_ts,
    task_md,
    reasons,
    cases,
    py,
    ts,
):
    hidden = [item["id"] for item in cases if item["visibility"] == "hidden"]
    covered = [case_id for case_id, _text in reasons]
    if hidden != covered:
        raise SystemExit(f"{task_id}: hidden ids {hidden} != rationale {covered}")
    lines = ["# Rationale", ""]
    for case_id, text in reasons:
        lines.extend([f"## {case_id}", "", text.strip(), ""])
    return {
        "id": task_id,
        "archetype": archetype,
        "kind": kind,
        "split": split,
        "entry": {"python": entry_py, "typescript": entry_ts},
        "task_md": task_md.strip() + "\n",
        "rationale": "\n".join(lines),
        "cases": cases,
        "python": py,
        "typescript": ts,
    }
