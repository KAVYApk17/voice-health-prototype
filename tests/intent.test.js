// Run with: node tests/intent.test.js
const { detectIntent } = require("../web/intent.js");

// The test requests live in test-cases.json (shared with the Python LLM comparison)
const CASES = require("../evaluation/test-cases.json").dev.map((c) => [c.text, c.expected]);

let failed = 0;
for (const [text, expected] of CASES) {
  const r = detectIntent(text);
  const ok = r.id === expected;
  if (!ok) failed++;
  console.log(`${ok ? "PASS" : "FAIL"}  ${text.padEnd(58)} -> ${r.id} (${r.confidence})` +
    (ok ? "" : `   expected ${expected}`));
}
console.log(`\n${CASES.length - failed}/${CASES.length} passed`);
process.exit(failed ? 1 : 0);
