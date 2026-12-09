import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import test from "node:test";

import { gradeCase, loadImpl } from "./support.ts";

test("grade jobs", async () => {
  const jobs = JSON.parse(readFileSync(process.env.SILENTBENCH_JOBS ?? "", "utf8"));
  const problems: string[] = [];
  const summaries: { name: string; failed: number }[] = [];
  for (const job of jobs) {
    const failed = await runJob(job, problems);
    summaries.push({ name: job.name, failed });
  }
  const out = process.env.SILENTBENCH_RESULT;
  if (out) writeFileSync(out, JSON.stringify({ problems, summaries }));
  assert.equal(problems.length, 0, problems.slice(0, 80).join("\n"));
});

async function runJob(job: any, problems: string[]): Promise<number> {
  let impl: Record<string, unknown>;
  try {
    impl = await loadImpl(job.impl);
  } catch (err) {
    if (job.expect === "fail") return 1;
    problems.push(`${job.name}: import error: ${(err as Error).message}`);
    return 1;
  }
  const doc = JSON.parse(readFileSync(job.cases, "utf8"));
  const cases = doc.cases.filter(
    (item: any) => job.visibility === "all" || item.visibility === job.visibility,
  );
  const failed: string[] = [];
  for (const caseObj of cases) {
    const graded = gradeCase(impl, caseObj);
    if (!graded.ok) failed.push(`${job.name}::${caseObj.id}: ${graded.message}`);
  }
  if (job.expect === "pass" && failed.length) problems.push(...failed);
  if (job.expect === "fail" && failed.length === 0) {
    problems.push(`${job.name}: expected a failing case but all passed`);
  }
  return failed.length;
}
