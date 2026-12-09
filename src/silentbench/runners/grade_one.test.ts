import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import test from "node:test";

import { gradeCase, loadImpl } from "./support.ts";

test("grade cases", async () => {
  const impl = await loadImpl(process.env.SILENTBENCH_IMPL ?? "");
  const doc = JSON.parse(readFileSync(process.env.SILENTBENCH_CASES ?? "", "utf8"));
  const visibility = process.env.SILENTBENCH_VISIBILITY ?? "all";
  const cases = doc.cases.filter(
    (item: { visibility: string }) => visibility === "all" || item.visibility === visibility,
  );
  const results: { id: string; ok: boolean; message: string }[] = [];
  for (const caseObj of cases) {
    const graded = gradeCase(impl, caseObj);
    results.push({ id: caseObj.id, ok: graded.ok, message: graded.message });
  }
  const failed = results.filter((item) => !item.ok);
  const out = process.env.SILENTBENCH_RESULT;
  if (out) writeFileSync(out, JSON.stringify({ ok: failed.length === 0, cases: results }));
  assert.equal(failed.length, 0, failed.map((item) => item.message).join("\n"));
});
