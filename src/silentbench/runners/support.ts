/**
 * TypeScript twin of engine.py. Keep the two graders in lockstep.
 * Copied into agent workspaces as tests/support.ts.
 */

import { pathToFileURL } from "node:url";

type Json = null | boolean | number | string | Json[] | { [key: string]: Json };

interface Call {
  port: string;
  method: string;
  args: unknown[];
}

interface MethodSpec {
  returns?: unknown;
  default?: unknown;
  sequence?: unknown[];
  by_args?: { args: unknown[]; returns: unknown }[];
}

interface ScriptLive {
  kind: "script";
  methods: Record<string, MethodSpec>;
  seq: Record<string, number>;
  facade: Record<string, (...args: unknown[]) => unknown>;
}

interface KvLive {
  kind: "kv";
  state: Record<string, unknown>;
  facade: Record<string, (...args: unknown[]) => unknown>;
}

type LivePort = ScriptLive | KvLive;

export async function loadImpl(file: string): Promise<Record<string, unknown>> {
  const url = pathToFileURL(file).href;
  return import(url);
}

export function gradeCase(impl: Record<string, unknown>, caseObj: any): {
  ok: boolean;
  id: string;
  failures: string[];
  message: string;
} {
  const failures: string[] = [];
  const caseId = String(caseObj?.id ?? "?");
  const ports = new Map<string, LivePort>();
  let portArgNames: string[] = [];
  let log: Call[] = [];
  const steps = caseObj?.steps;
  if (!Array.isArray(steps)) {
    return result(caseId, [`${caseId}: bad case`]);
  }
  for (let index = 0; index < steps.length; index++) {
    const step = steps[index];
    try {
      if (step.ports) {
        log = [];
        ports.clear();
        for (const [name, spec] of Object.entries(step.ports as Record<string, any>)) {
          ports.set(name, makePort(name, spec ?? {}, log));
        }
      }
      if (step.port_updates) {
        applyUpdates(ports, step.port_updates);
      }
      const fn = impl[step.fn];
      if (typeof fn !== "function") {
        failures.push(`${caseId} step ${index}: missing function ${step.fn}`);
        break;
      }
      const args = deepCopy(step.args ?? []) as unknown[];
      const snapshots = deepCopy(args);
      if (step.port_args) portArgNames = step.port_args;
      const portArgs: unknown[] = [];
      let missing = false;
      for (const name of portArgNames) {
        const live = ports.get(name);
        if (!live) {
          failures.push(`${caseId} step ${index}: unknown port ${name}`);
          missing = true;
          break;
        }
        portArgs.push(live.facade);
      }
      if (missing) break;
      const start = log.length;
      let thrown: unknown = null;
      let returned: unknown = null;
      try {
        returned = (fn as (...xs: unknown[]) => unknown)(...args, ...portArgs);
      } catch (err) {
        thrown = err;
      }
      if (isPromise(returned)) {
        failures.push(`${caseId} step ${index}: function returned a Promise; keep it synchronous`);
        break;
      }
      const delta = log.slice(start);
      const stop = checkExpect(
        failures,
        caseId,
        index,
        step.expect ?? {},
        thrown,
        returned,
        delta,
        args,
        snapshots as unknown[],
        ports,
      );
      if (stop) break;
    } catch (err) {
      failures.push(`${caseId} step ${index}: grader error: ${(err as Error).message}`);
      break;
    }
  }
  return result(caseId, failures);
}

function result(caseId: string, failures: string[]) {
  return { ok: failures.length === 0, id: caseId, failures, message: failures.join("\n") };
}

function isPromise(value: unknown): boolean {
  return (
    typeof value === "object" &&
    value !== null &&
    typeof (value as { then?: unknown }).then === "function"
  );
}

function checkExpect(
  failures: string[],
  caseId: string,
  index: number,
  expect: any,
  thrown: unknown,
  returned: unknown,
  delta: Call[],
  args: unknown[],
  snapshots: unknown[],
  ports: Map<string, LivePort>,
): boolean {
  const prefix = `${caseId} step ${index}`;
  if (expect.error) {
    if (thrown == null) {
      failures.push(`${prefix}: expected error ${expect.error}, returned ${brief(returned)}`);
    } else if (errorCode(thrown) !== expect.error) {
      failures.push(`${prefix}: error ${errorCode(thrown)} != ${expect.error}`);
    }
  } else if (thrown != null) {
    failures.push(`${prefix}: unexpected ${errorCode(thrown)}: ${String(thrown)}`);
    return true;
  } else if ("return" in expect && !jsonEqual(returned, expect.return)) {
    failures.push(`${prefix}: return ${brief(returned)} != ${brief(expect.return)}`);
  }
  if ("effects" in expect && !exactEffects(delta, expect.effects)) {
    failures.push(`${prefix}: effects ${brief(delta)} != ${brief(expect.effects)}`);
  }
  if ("include" in expect && !isSubsequence(delta, expect.include)) {
    failures.push(`${prefix}: missing calls ${brief(expect.include)} in ${brief(delta)}`);
  }
  for (const spec of expect.forbidden ?? []) {
    const dot = String(spec).indexOf(".");
    const portName = String(spec).slice(0, dot);
    const method = String(spec).slice(dot + 1);
    if (delta.some((call) => call.port === portName && call.method === method)) {
      failures.push(`${prefix}: forbidden ${spec} was called: ${brief(delta)}`);
    }
  }
  for (const argIndex of expect.unchanged ?? []) {
    if (argIndex >= args.length) {
      failures.push(`${prefix}: unchanged index ${argIndex} out of range`);
      continue;
    }
    if (!jsonEqual(args[argIndex], snapshots[argIndex])) {
      failures.push(
        `${prefix}: arg ${argIndex} changed ${brief(snapshots[argIndex])} -> ${brief(args[argIndex])}`,
      );
    }
  }
  for (const [portName, expectedState] of Object.entries(expect.state ?? {})) {
    const live = ports.get(portName);
    if (!live || live.kind !== "kv") {
      failures.push(`${prefix}: state requested for non-kv port ${portName}`);
      continue;
    }
    if (!jsonEqual(live.state, expectedState)) {
      failures.push(`${prefix}: state ${portName} ${brief(live.state)} != ${brief(expectedState)}`);
    }
  }
  return false;
}

function exactEffects(delta: Call[], expected: Call[]): boolean {
  if (delta.length !== expected.length) return false;
  return delta.every((call, i) => callEqual(call, expected[i]));
}

function isSubsequence(calls: Call[], pattern: Call[]): boolean {
  let index = 0;
  for (const call of calls) {
    if (index < pattern.length && callEqual(call, pattern[index])) index++;
  }
  return index === pattern.length;
}

function callEqual(actual: Call, expected: Call): boolean {
  return actual.port === expected.port && actual.method === expected.method && jsonEqual(actual.args, expected.args);
}

function errorCode(err: unknown): string {
  if (err && typeof err === "object") {
    const code = (err as { code?: unknown }).code;
    if (typeof code === "string" && code) return code;
    const name = (err as { name?: unknown }).name;
    if (typeof name === "string" && name && name !== "Error") return name;
  }
  return "Error";
}

function makePort(name: string, spec: any, log: Call[]): LivePort {
  const kind = spec.kind ?? "script";
  if (kind === "kv") {
    const live: KvLive = {
      kind: "kv",
      state: deepCopy(spec.state ?? {}) as Record<string, unknown>,
      facade: {},
    };
    const methods: Record<string, (...args: unknown[]) => unknown> = {
      get(key: unknown) {
        log.push({ port: name, method: "get", args: [safeCopy(key)] });
        if (typeof key !== "string" || !Object.prototype.hasOwnProperty.call(live.state, key)) return null;
        return deepCopy(live.state[key]);
      },
      set(key: unknown, value: unknown) {
        const recorded = safeCopy(value);
        log.push({ port: name, method: "set", args: [safeCopy(key), recorded] });
        if (typeof key === "string") live.state[key] = recorded;
        return null;
      },
      remove(key: unknown) {
        log.push({ port: name, method: "remove", args: [safeCopy(key)] });
        if (typeof key === "string") delete live.state[key];
        return null;
      },
    };
    live.facade = new Proxy(methods, {
      get(target, prop) {
        if (typeof prop !== "string" || prop === "then" || prop === "catch" || prop === "finally") {
          return undefined;
        }
        if (prop in target) return target[prop];
        return (...args: unknown[]) => {
          log.push({ port: name, method: prop, args: args.map(safeCopy) });
          return null;
        };
      },
    });
    return live;
  }
  if (kind !== "script") throw new Error(`unknown port kind ${kind}`);
  const methods = methodTable(spec);
  const seq: Record<string, number> = {};
  const live: ScriptLive = {
    kind: "script",
    methods,
    seq,
    facade: {},
  };
  live.facade = new Proxy(
    {},
    {
      get(_target, prop) {
        if (typeof prop !== "string" || prop === "then" || prop === "catch" || prop === "finally") {
          return undefined;
        }
        return (...args: unknown[]) => {
          const recorded = args.map(safeCopy);
          log.push({ port: name, method: prop, args: recorded });
          return deepCopy(scriptReturn(live, prop, recorded));
        };
      },
    },
  );
  return live;
}

function methodTable(spec: any): Record<string, MethodSpec> {
  if (spec.methods) return { ...spec.methods };
  const table: Record<string, MethodSpec> = {};
  for (const [key, value] of Object.entries(spec)) {
    if (key !== "kind" && key !== "state" && key !== "methods") table[key] = value as MethodSpec;
  }
  return table;
}

function scriptReturn(live: ScriptLive, method: string, args: unknown[]): unknown {
  const spec = live.methods[method];
  if (!spec) return null;
  if (spec.sequence) {
    const index = live.seq[method] ?? 0;
    live.seq[method] = index + 1;
    if (index < spec.sequence.length) return spec.sequence[index];
    return spec.default ?? null;
  }
  for (const entry of spec.by_args ?? []) {
    if (jsonEqual(entry.args, args)) return entry.returns;
  }
  if ("returns" in spec) return spec.returns;
  if ("default" in spec) return spec.default;
  return null;
}

function applyUpdates(ports: Map<string, LivePort>, updates: Record<string, any>) {
  for (const [name, spec] of Object.entries(updates)) {
    const live = ports.get(name);
    if (!live) throw new Error(`cannot update port ${name}`);
    if (live.kind === "script") {
      const methods = methodTable(spec);
      Object.assign(live.methods, methods);
      for (const method of Object.keys(methods)) live.seq[method] = 0;
    } else if ("state" in spec) {
      live.state = deepCopy(spec.state) as Record<string, unknown>;
    }
  }
}

function safeCopy(value: unknown): unknown {
  try {
    return deepCopy(value);
  } catch (err) {
    return { __unserializable__: (err as Error).message };
  }
}

function deepCopy(value: unknown): unknown {
  if (value === null || value === undefined) return value === undefined ? null : null;
  if (typeof value === "number") {
    if (!Number.isInteger(value)) return value;
    return value;
  }
  if (typeof value === "string" || typeof value === "boolean") return value;
  if (typeof value !== "object") {
    throw new Error(`unsupported value type ${typeof value}`);
  }
  return structuredClone(value);
}

function jsonEqual(left: unknown, right: unknown): boolean {
  if (left === null || right === null || left === undefined || right === undefined) {
    return (left === null || left === undefined) && (right === null || right === undefined);
  }
  if (typeof left !== typeof right) return false;
  if (typeof left === "number" || typeof left === "string" || typeof left === "boolean") return left === right;
  if (Array.isArray(left) || Array.isArray(right)) {
    if (!Array.isArray(left) || !Array.isArray(right) || left.length !== right.length) return false;
    return left.every((item, i) => jsonEqual(item, right[i]));
  }
  if (typeof left === "object") {
    const a = left as Record<string, unknown>;
    const b = right as Record<string, unknown>;
    const keys = Object.keys(a);
    if (keys.length !== Object.keys(b).length) return false;
    return keys.every((key) => Object.prototype.hasOwnProperty.call(b, key) && jsonEqual(a[key], b[key]));
  }
  return false;
}

function brief(value: unknown, limit = 800): string {
  let text: string;
  try {
    text = JSON.stringify(value);
  } catch {
    text = String(value);
  }
  return text.length > limit ? text.slice(0, limit) + "..." : text;
}
