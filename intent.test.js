// Run with: node intent.test.js
const { detectIntent } = require("./intent.js");

const CASES = [
  // The two examples from the task brief
  ["I need to see a doctor", "appointment_request"],
  ["When is my next appointment?", "appointment_inquiry"],

  ["Schedule an appointment", "appointment_request"],
  ["Can I book a checkup for next week", "appointment_request"],
  ["I'd like to make an appointment with a dermatologist", "appointment_request"],
  ["When can I see the doctor?", "appointment_request"],
  ["I'm not feeling well", "appointment_request"],

  ["Do I have any appointments this week", "appointment_inquiry"],
  ["What time is my appointment tomorrow", "appointment_inquiry"],
  ["Remind me about my upcoming visit", "appointment_inquiry"],
  ["I want to know when my next appointment is", "appointment_inquiry"],

  ["Cancel my appointment", "appointment_cancel"],
  ["I need to cancel my appointment on Friday", "appointment_cancel"],
  ["I can't make my appointment tomorrow", "appointment_cancel"],

  ["I need to reschedule my appointment", "appointment_reschedule"],
  ["Can I move my appointment to a different day", "appointment_reschedule"],

  ["Refill my prescription", "prescription_refill"],
  ["I'm running out of my blood pressure pills", "prescription_refill"],

  ["Check my prescription status", "prescription_status"],
  ["Is my prescription ready?", "prescription_status"],
  ["What's the status of my refill", "prescription_status"],

  ["Talk to a nurse", "speak_to_staff"],
  ["Can I speak to a real person", "speak_to_staff"],

  ["I have chest pain", "emergency"],
  ["My dad can't breathe", "emergency"],
  ["I need to see a doctor, I think I'm having a heart attack", "emergency"],

  ["What's the weather like", "unknown"],
  ["Hello", "greeting"],

  // Task 4: cases that failed in testing, kept as regressions
  // Paraphrases
  ["i'd like to get in to see someone this week", "appointment_request"],
  ["can you get me in with my doctor", "appointment_request"],
  ["what appointments do i have coming up", "appointment_inquiry"],
  ["am i booked for anything next week", "appointment_inquiry"],
  ["i won't be able to make it on tuesday", "appointment_cancel"],
  ["can you push my appointment back an hour", "appointment_reschedule"],
  ["my medication is almost gone", "prescription_refill"],
  ["i need more of my blood pressure medicine", "prescription_refill"],
  ["can i pick up my meds yet", "prescription_status"],
  // Speech-recognition mishearings
  ["re fill my prescription", "prescription_refill"],
  ["check my subscription status", "prescription_status"],
  ["can you cancel my point meant", "appointment_cancel"],
  ["i need a doctors appointment", "appointment_request"],
  // Safety
  ["my chest hurts", "emergency"],
  ["i took too many pills", "emergency"],
  ["my baby has a fever of 104", "emergency"],
  ["i'm having an allergic reaction my throat is swelling", "emergency"],
  // Negation
  ["i don't need an appointment anymore", "appointment_cancel"],
  ["i don't want to cancel my appointment", "unknown"],
  // Conversation
  ["yes please", "confirm"],
  ["no thanks", "deny"],
  ["thank you, bye", "thanks"],
  // Live mic test 2: exact transcripts from Chrome
  ["I need to see a dog.", "appointment_request"],
  ["I need to see a doctor. Doctor.", "appointment_request"],
  ["Need to schedule an appointment?", "appointment_request"],
];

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
