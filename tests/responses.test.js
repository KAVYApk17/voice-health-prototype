// Run with: node tests/responses.test.js
// Prints the reply for each sample request and checks some basics.
const { detectIntent, INTENTS } = require("../web/intent.js");
const { buildResponse, RESPONSES } = require("../web/responses.js");

const CASES = [
  ["I need to see a doctor", "answer"],
  ["Can I book a dermatologist on Friday", "answer"],
  ["I'd like an appointment tomorrow morning", "answer"],
  ["When is my next appointment?", "answer"],
  ["Cancel my appointment", "answer"],
  ["I need to cancel my appointment on Friday", "answer"],
  ["I need to reschedule my appointment", "answer"],
  ["Can I move my appointment to next week", "answer"],
  ["Refill my prescription", "answer"],
  ["I'm running out of my blood pressure pills", "answer"],
  ["Is my prescription ready?", "answer"],
  ["Talk to a nurse", "answer"],
  ["I have chest pain", "urgent"],
  ["I'm not feeling well", "clarify"],
  ["I can't make my appointment tomorrow", "answer"],
  ["is there anything available on monday", "clarify"],
  ["What's the weather like", "fallback"],
];

let failed = 0;
const check = (cond, msg) => { if (!cond) { failed++; console.log("   FAIL: " + msg); } };

// Every intent needs a response (yes/no are answered from context instead)
for (const i of INTENTS) {
  if (i.id === "confirm" || i.id === "deny") continue;
  check(typeof RESPONSES[i.id] === "function", `no response for ${i.id}`);
}

for (const [text, kind] of CASES) {
  const intent = detectIntent(text);
  const r = buildResponse(intent, text, 0);
  console.log(`\n"${text}"  [${intent.id}, ${r.kind}]\n   -> ${r.text}`);
  check(r.kind === kind, `expected kind ${kind}, got ${r.kind}`);
  check(!/undefined|null|NaN|\$\{|\s{2}/.test(r.text), "template leak or double space");
  check(/[?.]$/.test(r.text), "should end with a full stop or question");
  check(r.text.split(/(?<!Dr)[.?!]\s/).length <= 4, "too many sentences to speak comfortably");
}
// Multi-turn: "yes"/"no" answer the previous reply's question
const CONVERSATIONS = [
  [["Refill my prescription", "yes"], /sent the refill request/],
  [["Refill my prescription", "no"], /won't send it/],
  [["Cancel my appointment", "yes"], /is cancelled. Would you like to book/],
  [["Cancel my appointment", "yes", "yes"], /What day works best/],
  [["Cancel my appointment", "no thanks"], /keep your appointment/],
  [["When is my next appointment", "sure"], /send you a reminder/],
  [["I can't make my appointment tomorrow", "yes"], /is cancelled/],
  [["is there anything available on monday", "yes"], /appointments on Monday/],
  [["yes"], /not sure what you're saying yes to/],
  [["Refill my prescription", "When is my next appointment", "no"], /anything else/], // topic changed: "no" applies to the latest question
  // Not understood twice in a row: offer a person instead of repeating the menu
  [["what's the weather", "how about tomorrow"], /connect you with a member of staff/],
  [["what's the weather", "how about tomorrow", "yes"], /connecting you with a nurse/],
  [["what's the weather", "refill my prescription", "hmm"], /I can help you book/], // a success resets the count
];
for (const [turns, expected] of CONVERSATIONS) {
  let pending = null, misses = 0, r;
  for (const t of turns) {
    const intent = detectIntent(t);
    r = buildResponse(intent, t, 0, { pending, misses });
    pending = r.pending || null;
    misses = intent.id === "unknown" ? misses + 1 : 0;
  }
  console.log(`
${turns.map((t) => `"${t}"`).join(" -> ")}
   -> ${r.text}`);
  check(expected.test(r.text), `expected ${expected}`);
}

check(/911/.test(buildResponse(detectIntent("I have chest pain"), "I have chest pain", 0).text), "emergency must say 911");

// Named doctors are repeated back (from a live mic test: "to see doctor Manu")
const say = (t) => buildResponse(detectIntent(t), t, 0).text;
check(/with Dr\. Manu\b/.test(say("to see doctor Manu")), "should repeat back Dr. Manu");
check(/with Dr\. Smith on Friday/.test(say("can I see Dr. Smith on Friday")), "should repeat back Dr. Smith");
for (const t of ["I need to see a doctor now", "I need to see the doctor about my knee", "book a doctor's appointment",
  "I need to see a doctor. Doctor."]) { // live mic test 2 produced "Dr. Doctor"
  check(!/Dr\. (Now|About|Appointment|Doctor)/.test(say(t)), `"${t}" should not invent a doctor's name`);
}

console.log(failed ? `\n${failed} check(s) failed` : "\nAll checks passed");
process.exit(failed ? 1 : 0);
