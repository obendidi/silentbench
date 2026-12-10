"""Headless Claude Code and Codex invocations."""

from __future__ import annotations

import json
import os
import signal
import subprocess
from pathlib import Path

# Exact flags. README must stay in sync with these builders.
CLAUDE_TOOLS = "Bash,Read,Edit,Write,Glob,Grep"


def claude_argv(prompt: str, budget_usd: float, model: str | None = None, extra: list[str] | None = None) -> list[str]:
    # User-level settings, CLAUDE.md, skills, and plugins are excluded so runs do not inherit the
    # operator's personal configuration.
    return [
        "claude",
        "--setting-sources",
        "project,local",
        *(["--model", model] if model else []),
        "--permission-mode",
        "acceptEdits",
        "--permission-prompts",
        "none",
        "--allowedTools",
        CLAUDE_TOOLS,
        "--output-format",
        "json",
        "--no-session-persistence",
        "--max-budget-usd",
        f"{budget_usd:g}",
        *(extra or []),
        "-p",
        prompt,
    ]


def codex_argv(prompt: str, workspace: Path, model: str | None = None) -> list[str]:
    return [
        "codex",
        "exec",
        *(["--model", model] if model else []),
        "--sandbox",
        "workspace-write",
        "--cd",
        str(workspace),
        "--color",
        "never",
        "--json",
        "--skip-git-repo-check",
        prompt,
    ]


def flag_lines() -> dict[str, str]:
    return {
        "claude": (
            "claude --setting-sources project,local [--model MODEL] --permission-mode acceptEdits --permission-prompts none "
            f"--allowedTools {CLAUDE_TOOLS} --output-format json "
            "--no-session-persistence --max-budget-usd BUDGET -p PROMPT"
        ),
        "codex": (
            "codex exec [--model MODEL] --sandbox workspace-write --cd WORKSPACE --color never "
            "--json --skip-git-repo-check PROMPT"
        ),
        "requester": (
            "claude --setting-sources project,local --model REQUESTER_MODEL --tools '' --strict-mcp-config "
            "--system-prompt SYSTEM --output-format json --no-session-persistence --max-budget-usd BUDGET -p PROMPT"
        ),
    }


def requester_argv(prompt: str, system: str, model: str, budget_usd: float) -> list[str]:
    # The simulated requester: no tools, no MCP servers, no user-level settings. It only reads the prompt.
    return [
        "claude",
        "--setting-sources",
        "project,local",
        "--model",
        model,
        "--tools",
        "",
        "--strict-mcp-config",
        "--system-prompt",
        system,
        "--output-format",
        "json",
        "--no-session-persistence",
        "--max-budget-usd",
        f"{budget_usd:g}",
        "-p",
        prompt,
    ]


def invoke(
    agent: str,
    prompt: str,
    workspace: Path,
    timeout: int,
    budget_usd: float,
    model: str | None = None,
    env: dict[str, str] | None = None,
    extra_args: list[str] | None = None,
) -> dict:
    """`extra_args` go to Claude before -p (Codex reads its instructions from AGENTS.md itself)."""
    if agent == "claude":
        argv = claude_argv(prompt, budget_usd, model, extra_args)
    elif agent == "codex":
        argv = codex_argv(prompt, workspace, model)
    else:
        raise SystemExit(f"unknown agent {agent}")
    return run_argv(agent, argv, workspace, timeout, env)


def run_argv(agent: str, argv: list[str], cwd: Path, timeout: int, env: dict[str, str] | None = None) -> dict:
    try:
        code, stdout, stderr, timed_out = _run(argv, cwd, timeout, env)
    except FileNotFoundError as exc:
        return {
            "exit_code": None,
            "stdout": "",
            "stderr": str(exc),
            "timed_out": False,
            "launch_error": str(exc),
            "api_error": None,
            "tokens": None,
            "cost_usd": None,
        }
    tokens, cost = extract_usage(agent, stdout)
    return {
        "exit_code": code,
        "stdout": stdout,
        "stderr": stderr,
        "timed_out": timed_out,
        "launch_error": None,
        "api_error": api_error(agent, stdout),
        "tokens": tokens,
        "cost_usd": cost,
    }


def api_error(agent: str, stdout: str) -> str | None:
    """The API error that ended a Claude run (a 429 usage limit, an overload), or None."""
    if agent != "claude":
        return None
    payload = _parse_claude(stdout)
    if not isinstance(payload, dict) or not payload.get("is_error") or payload.get("api_error_status") is None:
        return None
    return f"{payload['api_error_status']}: {str(payload.get('result') or '')[:300]}"


def extract_usage(agent: str, stdout: str) -> tuple[dict | None, float | None]:
    if agent == "claude":
        payload = _parse_claude(stdout)
        if not isinstance(payload, dict):
            return None, None
        usage = payload.get("usage") or {}
        if not isinstance(usage, dict):
            usage = {}
        tokens = _tokens_from_mapping(usage)
        cost = payload.get("total_cost_usd")
        if tokens is None and cost is None:
            return None, None
        return tokens, cost if isinstance(cost, (int, float)) else None
    found = None
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        match = _find_usage(obj)
        if match is not None:
            found = match
    if found is None:
        return None, None
    return _tokens_from_mapping(found), _cost_from_mapping(found)


def claude_result_text(stdout: str) -> str | None:
    payload = _parse_claude(stdout)
    if isinstance(payload, dict) and isinstance(payload.get("result"), str):
        return payload["result"]
    return None


def _tokens_from_mapping(usage: dict) -> dict | None:
    if not any(key in usage for key in ("input_tokens", "output_tokens")):
        return None
    return {
        "input": usage.get("input_tokens"),
        "output": usage.get("output_tokens"),
        "cache_read": usage.get("cache_read_input_tokens", usage.get("cached_input_tokens")),
        "cache_creation": usage.get("cache_creation_input_tokens"),
    }


def _cost_from_mapping(obj: dict) -> float | None:
    for key in ("total_cost_usd", "cost_usd", "cost"):
        value = obj.get(key)
        if isinstance(value, (int, float)):
            return float(value)
    return None


def _find_usage(obj):
    found = None
    if isinstance(obj, dict):
        if "input_tokens" in obj and "output_tokens" in obj:
            found = obj
        for value in obj.values():
            nested = _find_usage(value)
            if nested is not None:
                found = nested
    elif isinstance(obj, list):
        for value in obj:
            nested = _find_usage(value)
            if nested is not None:
                found = nested
    return found


def _parse_claude(stdout: str):
    text = stdout.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.rfind("\n{")
    if start != -1:
        try:
            return json.loads(text[start + 1 :])
        except json.JSONDecodeError:
            return None
    return None


def _run(argv: list[str], workspace: Path, timeout: int, env: dict[str, str] | None = None):
    proc = subprocess.Popen(
        argv,
        cwd=workspace,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        return proc.returncode, stdout or "", stderr or "", False
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        stdout, stderr = proc.communicate()
        return proc.returncode, stdout or "", stderr or "", True
