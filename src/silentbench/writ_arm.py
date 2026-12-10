"""Writ setup, gap questions, and example edits for the realistic-writ arms."""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

GAPS_PER_TASK = 5
TIMEOUT_S = 600
_EXAMPLES = re.compile(r"^\s+examples:\s*(#.*)?$")


@dataclass(frozen=True)
class WritTool:
    binary: Path
    runtime_dir: Path | None

    def version(self) -> str | None:
        try:
            proc = subprocess.run([str(self.binary), "--version"], capture_output=True, text=True, timeout=30, check=False)
        except OSError:
            return None
        return proc.stdout.strip() or None


def resolve(binary: str | None, runtime_dir: str | None) -> WritTool:
    found = binary or os.environ.get("SILENTBENCH_WRIT_BIN") or shutil.which("writ")
    if not found or not Path(found).is_file():
        raise SystemExit("the writ arms need the writ binary: pass --writ-bin or set SILENTBENCH_WRIT_BIN")
    runtimes = runtime_dir or os.environ.get("WRIT_RUNTIME_DIR")
    if runtimes and not Path(runtimes).is_dir():
        raise SystemExit(f"--writ-runtime-dir {runtimes} is not a directory")
    tool = WritTool(Path(found).resolve(), Path(runtimes).resolve() if runtimes else None)
    problem = _upper_snake_problem(tool)
    if problem:
        raise SystemExit(
            f"{tool.binary} rejects UPPER_SNAKE error variants, which the task error codes need "
            f"(writ 8eb5b56 or later accepts them):\n{problem}"
        )
    return tool


def _upper_snake_problem(tool: WritTool) -> str | None:
    """None when `writ check` accepts a variant named like the graders' codes (UNKNOWN_THING)."""
    with tempfile.TemporaryDirectory(prefix="silentbench-writ-probe-") as tmp:
        root = Path(tmp)
        (root / "contracts").mkdir()
        (root / "writ.toml").write_text('[writ]\ncontracts = "contracts"\n', encoding="utf-8")
        (root / "contracts" / "probe.writ").write_text(
            "writ probe\n\nenum ProbeError:\n    UNKNOWN_THING\n\nfn probe(x: int) -> int:\n    raises:\n        UNKNOWN_THING when x < 0\n",
            encoding="utf-8",
        )
        try:
            proc = subprocess.run(
                [str(tool.binary), "check"], cwd=root, capture_output=True, text=True, timeout=60, check=False
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return str(exc)
    return None if proc.returncode == 0 else (proc.stdout + proc.stderr).strip()


def install_wrapper(tool: WritTool, bin_dir: Path, stop_hook: bool = False) -> dict[str, str]:
    """Put a `writ` on PATH that always uses the pinned runtimes. Returns the environment for the agent.

    `stop_hook=False` turns off the Claude Code Stop hook, which runs `writ verify --ci` and so fails on any
    unsealed contract; leave it on only for a project the harness has sealed.
    """
    bin_dir.mkdir(parents=True, exist_ok=True)
    lines = ["#!/bin/sh"]
    if tool.runtime_dir is not None:
        lines.append(f"WRIT_RUNTIME_DIR={_sh_quote(str(tool.runtime_dir))}")
        lines.append("export WRIT_RUNTIME_DIR")
    lines.append(f'exec {_sh_quote(str(tool.binary))} "$@"')
    wrapper = bin_dir / "writ"
    wrapper.write_text("\n".join(lines) + "\n", encoding="utf-8")
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    env = os.environ.copy()
    env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
    if stop_hook:
        env.pop("WRIT_STOP_VERIFY", None)
    else:
        env["WRIT_STOP_VERIFY"] = "0"
    return env


SIGNER = "silentbench@harness"


def seal_with_throwaway_key(workspace: Path, env: dict[str, str]) -> dict:
    """Seal every contract as a human would, with a key that exists only for this call.

    `writ seal` needs a terminal, so it runs on a pseudo-terminal and answers yes to creating
    .writ/allowed_signers and to the seal itself. The key lives outside the workspace and is deleted after.
    """
    with tempfile.TemporaryDirectory(prefix="silentbench-sealkey-") as tmp:
        key = Path(tmp) / "key"
        keygen = subprocess.run(
            ["ssh-keygen", "-t", "ed25519", "-N", "", "-C", SIGNER, "-q", "-f", str(key)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if keygen.returncode != 0:
            return {"ok": False, "exit_code": keygen.returncode, "output": keygen.stderr[-1000:]}
        code, output = _on_terminal(
            ["writ", "seal", "--key", str(key), "--signer", SIGNER, "--no-lint"], workspace, env, b"y\ny\n"
        )
    return {"ok": code == 0 and (workspace / "writ.lock").is_file(), "exit_code": code, "output": output[-2000:]}


def verify_ci(workspace: Path, env: dict[str, str]) -> dict:
    """`writ verify --ci --json`: the sealed-project check, reduced to what the run record needs."""
    run = _writ(["verify", "--ci", "--json"], workspace, env)
    doc = _json(run["stdout"])
    if doc is None:
        return {"ok": None, "exit_code": run["exit_code"], "error": (run["stderr"] or run["stdout"])[-1000:]}
    failures = []
    for contract in doc.get("contracts") or []:
        for run_doc in contract.get("runs") or []:
            for err in run_doc.get("errors") or []:
                failures.append(f"{err.get('code')} {err.get('message')}")
            for fn in (run_doc.get("functions") or []) + (run_doc.get("laws") or []):
                for violation in fn.get("violations") or []:
                    failures.append(f"{violation.get('code')} {fn.get('name')} {violation.get('call')}")
    seal = doc.get("seal") or {}
    return {
        "ok": bool(doc.get("ok")),
        "exit_code": run["exit_code"],
        "failures": failures[:10],
        "seal_clean": seal.get("clean"),
        "seal_signature": seal.get("signature"),
        "seal_diagnostics": [f"{d.get('code')} {d.get('file')}" for d in seal.get("diagnostics") or []],
        "diagnostics": [f"{d.get('code')} {d.get('message')}" for d in doc.get("diagnostics") or [] if d.get("severity") == "error"],
    }


def _on_terminal(argv: list[str], cwd: Path, env: dict[str, str], answers: bytes) -> tuple[int | None, str]:
    import pty
    import select
    import time

    master, slave = pty.openpty()
    try:
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=slave, stdout=slave, stderr=slave, close_fds=True)
    except OSError as exc:
        os.close(master)
        os.close(slave)
        return None, str(exc)
    os.close(slave)
    os.write(master, answers)
    output = b""
    deadline = time.monotonic() + TIMEOUT_S
    while True:
        ready, _, _ = select.select([master], [], [], 0.5)
        if ready:
            try:
                chunk = os.read(master, 4096)
            except OSError:
                chunk = b""
            if not chunk:
                break
            output += chunk
        elif proc.poll() is not None:
            break
        if time.monotonic() > deadline:
            proc.kill()
            break
    os.close(master)
    return proc.wait(), output.decode("utf-8", "replace")


def init_project(workspace: Path, agent: str, env: dict[str, str]) -> dict:
    """`writ init --agent claude|codex`: writ.toml, contracts/, and the agent's skill, hooks, or AGENTS.md."""
    return _writ(["init", "--agent", agent, "--root", str(workspace)], workspace, env)


def verify_summary(workspace: Path, env: dict[str, str]) -> dict:
    """What `writ verify --json` says about the workspace, reduced to what the run record needs."""
    run = _writ(["verify", "--json"], workspace, env)
    doc = _json(run["stdout"])
    contracts = sorted(p.relative_to(workspace).as_posix() for p in (workspace / "contracts").glob("*.writ")) if (workspace / "contracts").is_dir() else []
    summary: dict = {"exit_code": run["exit_code"], "contracts": contracts, "ok": None}
    if doc is None:
        summary["error"] = (run["stderr"] or run["stdout"])[-1000:]
        return summary
    summary["ok"] = bool(doc.get("ok"))
    summary["summary"] = doc.get("summary")
    summary["diagnostics"] = [
        f"{d.get('code')} {d.get('file')}:{d.get('line')} {d.get('message')}"
        for d in doc.get("diagnostics") or []
        if d.get("severity") == "error"
    ]
    failures = []
    binds = []
    for contract in doc.get("contracts") or []:
        for run_doc in contract.get("runs") or []:
            binds.append(f"{run_doc.get('lang')} {run_doc.get('impl')}")
            if run_doc.get("failure"):
                failures.append(f"{run_doc['failure'].get('code')} {run_doc['failure'].get('message')}")
            for err in run_doc.get("errors") or []:
                failures.append(f"{err.get('code')} {err.get('message')}")
            for fn in (run_doc.get("functions") or []) + (run_doc.get("laws") or []):
                for violation in fn.get("violations") or []:
                    failures.append(f"{violation.get('code')} {violation.get('call')}")
    summary["binds"] = binds
    summary["failures"] = failures[:10]
    return summary


def find_gaps(workspace: Path, env: dict[str, str], limit: int = GAPS_PER_TASK) -> dict:
    run = _writ(["gaps", "--json", "--max-per-fn", str(limit)], workspace, env)
    doc = _json(run["stdout"])
    if doc is None:
        return {"ok": False, "exit_code": run["exit_code"], "gaps": [], "found": 0, "error": (run["stderr"] or run["stdout"])[-2000:]}
    gaps = doc.get("gaps") or []
    return {
        "ok": bool(doc.get("ok")),
        "exit_code": run["exit_code"],
        "found": len(gaps),
        "gaps": gaps[:limit],
        "failures": doc.get("failures") or [],
        "skipped": doc.get("skipped") or [],
        "unrecordable": doc.get("unrecordable"),
    }


def render_contracts(workspace: Path, env: dict[str, str]) -> dict:
    """`writ render <module>` for every contract, joined, as the requester reads them."""
    directory = workspace / "contracts"
    modules = sorted(path.stem for path in directory.glob("*.writ")) if directory.is_dir() else []
    parts = []
    errors = []
    for module in modules:
        run = _writ(["render", module], workspace, env)
        if run["exit_code"] == 0:
            parts.append(run["stdout"].strip())
        else:
            errors.append(f"{module}: {(run['stderr'] or run['stdout'])[-500:]}")
    return {"modules": modules, "text": "\n\n".join(parts) + "\n", "errors": errors}


def check_contract(workspace: Path, env: dict[str, str]) -> dict:
    run = _writ(["check", "--json"], workspace, env)
    return {"exit_code": run["exit_code"], "ok": run["exit_code"] == 0, "output": (run["stdout"] + run["stderr"])[-2000:]}


def append_example(source: str, function: str, example: str) -> str | None:
    """Add `example` to the `examples:` block of `fn <function>`, as `writ gaps --answer` does.

    Returns the new source, or None when the example is already there. Raises ValueError when the
    contract has no such function.
    """
    lines = source.split("\n")
    header = re.compile(rf"^fn\s+{re.escape(function)}\s*\(")
    start = next((i for i, line in enumerate(lines) if header.match(line)), None)
    if start is None:
        raise ValueError(f"no `fn {function}` in the contract")
    end = start + 1
    while end < len(lines):
        line = lines[end]
        if line.strip() and not line.startswith((" ", "\t")):
            break
        end += 1
    body = lines[start + 1 : end]
    if any(line.strip() == example.strip() for line in body):
        return None
    last = start
    for offset, line in enumerate(body, start=start + 1):
        if line.strip():
            last = offset
    examples_at = next((i for i in range(start + 1, end) if _EXAMPLES.match(lines[i])), None)
    if examples_at is not None:
        indent = "        "
        for i in range(examples_at + 1, last + 1):
            if lines[i].strip() and not lines[i].strip().startswith("#"):
                indent = lines[i][: len(lines[i]) - len(lines[i].lstrip())]
                break
        new = lines[: last + 1] + [f"{indent}{example}"] + lines[last + 1 :]
    else:
        head = lines[: last + 1]
        if last == start:
            head[start] = _add_colon(head[start])
        new = head + ["    examples:", f"        {example}"] + lines[last + 1 :]
    text = "\n".join(new)
    return text if text.endswith("\n") else text + "\n"


def _add_colon(line: str) -> str:
    """Give a clause-free one-line `fn` header the `:` a block needs, before any trailing comment."""
    in_str = False
    for i, char in enumerate(line):
        if char == '"':
            in_str = not in_str
        elif char == "#" and not in_str:
            code = line[:i].rstrip()
            return code if code.endswith(":") else f"{code}:{line[len(code):]}"
    code = line.rstrip()
    return code if code.endswith(":") else code + ":"


def _writ(args: list[str], workspace: Path, env: dict[str, str]) -> dict:
    try:
        proc = subprocess.run(
            ["writ", *args],
            cwd=workspace,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        return {"exit_code": None, "stdout": _text(exc.stdout), "stderr": f"timed out after {TIMEOUT_S}s"}
    except OSError as exc:
        return {"exit_code": None, "stdout": "", "stderr": str(exc)}
    return {"exit_code": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}


def _json(text: str):
    try:
        doc = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None
    return doc if isinstance(doc, dict) else None


def _text(value) -> str:
    if value is None:
        return ""
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else value


def _sh_quote(text: str) -> str:
    return "'" + text.replace("'", "'\\''") + "'"
