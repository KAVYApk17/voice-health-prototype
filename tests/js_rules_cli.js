// Used by tests/test_parity.py to check the browser brain (web/) matches the Python one (assistant/).
// Input on stdin:  ["I need to see a doctor", "refill my prescription", ...]
// Output on stdout: [{"id": "appointment_request", "confidence": 1, "reply": "..."}, ...]
const { detectIntent } = require("../web/intent.js");
const { buildResponse } = require("../web/responses.js");

let input = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => (input += chunk));
process.stdin.on("end", () => {
  const texts = JSON.parse(input);
  const results = texts.map((t) => {
    const r = detectIntent(t);
    return { id: r.id, confidence: r.confidence, reply: buildResponse(r, t, 0).text };
  });
  process.stdout.write(JSON.stringify(results));
});
