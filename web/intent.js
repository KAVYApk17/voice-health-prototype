/* ------------------------------------------------------------------
   Task 2: Rule-based intent recognition (refined in Task 4)

   Each intent has weighted regex rules. A rule that matches adds its
   weight to that intent's score; the highest score wins. Ties go to
   the intent listed first, so Emergency is checked first.
   Scores below MIN_SCORE count as "unknown".

   Rules run on normalized text: lowercase, no punctuation
   ("doctor's" -> "doctors", "can't" -> "cant"), common
   speech-recognition mishearings fixed, and negated verbs masked.
------------------------------------------------------------------ */
const MIN_SCORE = 2;

const APPT = "(appointment|appt|visit|checkup|check up|consultation)s?";
const PROVIDER = "(doctor|dr|physician|specialist|dentist|gp|pediatrician|dermatologist|cardiologist|therapist)s?";
const RX = "(prescription|medication|medicine|meds|pills|refill)s?";

const INTENTS = [
  {
    id: "emergency",
    label: "Emergency",
    rules: [
      [/\b(chest pains?|chest (hurts?|pressure|tightness|is tight)|heart attack|stroke|seizure|cant breathe|cannot breathe|not breathing|(trouble|difficulty) breathing|choking|unconscious|passed out|fainted|overdos\w*|too many (pills|tablets|meds)|bleeding (badly|heavily|a lot)|allergic reaction|throat is (swelling|closing)|suicid\w*|kill myself|end my life)\b/, 10],
      // A high fever in a baby needs urgent care
      [/\b(baby|infant|newborn)\b.*\bfever\b|\bfever\b.*\b(baby|infant|newborn)\b/, 10],
      [/\b(emergency|ambulance|911)\b/, 6],
    ],
  },
  {
    id: "appointment_cancel",
    label: "Appointment cancellation",
    rules: [
      [new RegExp(`\\bcancel\\w*\\b.*\\b${APPT}\\b`), 5],
      [/\bcancel\w*\b/, 2],
      [new RegExp(`\\b(cant|wont|cannot) (make|come to|attend)\\b.*\\b${APPT}\\b`), 4],
      [/\b(cant|wont|cannot|not)( be able to)? (make it|come in|attend)\b/, 4],
      // "I don't need an appointment anymore" (the negated verb is masked as NEG)
      [new RegExp(`\\b(dont|do not|no longer) NEG( an| my| the| that)? ${APPT}\\b`), 5],
    ],
  },
  {
    id: "appointment_reschedule",
    label: "Appointment reschedule",
    rules: [
      [/\b(reschedule|rebook|postpone)\w*\b/, 6],
      [new RegExp(`\\b(move|change|push back|switch)\\b.*\\b${APPT}\\b`), 4],
      [/\bpush\b.*\b(back|forward|later|earlier)\b/, 4],
      [/\bdifferent (time|day|date)\b/, 2],
    ],
  },
  {
    id: "appointment_inquiry",
    label: "Appointment inquiry",
    rules: [
      [new RegExp(`\\b(when|what time|what day|what date|where)\\b.*\\b${APPT}\\b`), 3],
      [new RegExp(`\\b(my )?(next|upcoming|scheduled|existing) ${APPT}\\b`), 3],
      [new RegExp(`\\bdo i have\\b.*\\b${APPT}\\b`), 4],
      [new RegExp(`\\b${APPT}\\b.*\\bdo i have\\b`), 4],
      [/\bam i (booked|scheduled|seeing)\b/, 4],
      [new RegExp(`\\b(check|confirm|look up|remind me)\\b.*\\b${APPT}\\b`), 3],
      [/\bcoming up\b/, 2],
    ],
  },
  {
    id: "appointment_request",
    label: "Appointment request",
    rules: [
      [new RegExp(`\\b(see|visit|talk to|speak (to|with)|consult)\\b( (a|an|the|my))? ${PROVIDER}\\b`), 4],
      // (lookbehind: "can't make my appointment" is a cancellation, not a booking)
      [new RegExp(`(?<!\\b(cant|wont|cannot|not) )\\b(book|schedule|make|set up|arrange|request)\\b.*\\b(${APPT}|${PROVIDER})\\b`), 4],
      [new RegExp(`\\b(need|want|get|like)\\b.*\\b${APPT}\\b`), 2],
      // Appointment as the direct object ("I'd like a doctors appointment"),
      // so "need to cancel my appointment" doesn't count
      [new RegExp(`\\b(need|want|get|like)( an| a| another| a new)?( \\w+)? ${APPT}\\b`), 2],
      [/\bget (me )?in\b|\bsee (someone|somebody)\b/, 3],
      [/\b(can|could|may) i\b.*\b(book|schedule|make|get|see)\b/, 2],
      [/\b(im sick|i feel (sick|unwell|ill)|im (feeling|not feeling) (sick|unwell|ill|well))\b/, 2],
      [/\b(availability|available|openings?|slots?)\b/, 2],
    ],
  },
  {
    id: "prescription_status",
    label: "Prescription status",
    rules: [
      [new RegExp(`\\b${RX}\\b.*\\b(status|ready|filled|sent|shipped|approved)\\b`), 4],
      [new RegExp(`\\b(status|check|track)\\b.*\\b${RX}\\b`), 4],
      [new RegExp(`\\bis my ${RX}\\b`), 3],
      [/\bpick( \w+)? up\b|\bpickup\b/, 3],
      [/\bstatus\b/, 2],
    ],
  },
  {
    id: "prescription_refill",
    label: "Prescription refill",
    rules: [
      [/\b(refill|renew|top up)\w*\b/, 5],
      [/\brun(ning)? (out|low) (of|on)\b/, 4],
      [new RegExp(`\\b${RX}\\b.*\\b(almost|nearly|all) (gone|out)\\b|\\bout of (my )?${RX}\\b`), 4],
      [new RegExp(`\\b(need|want|get)\\b.*\\b(more|new)\\b.*\\b${RX}\\b`), 3],
    ],
  },
  {
    id: "speak_to_staff",
    label: "Speak to a nurse / staff",
    rules: [
      [/\b(talk|speak|chat|connect me)\b.*\b(nurse|someone|somebody|person|human|representative|receptionist|staff|operator|agent)\b/, 5],
      [/\bnurse\b/, 3],
    ],
  },

  // Conversation helpers. "yes"/"no" only mean something in context of the
  // previous reply, which responses.js handles.
  {
    id: "confirm",
    label: "Yes / confirm",
    rules: [[/^(yes|yeah|yep|yup|sure|ok|okay|please do|go ahead|do it|correct|thats right|sounds good)\b/, 5]],
  },
  {
    id: "deny",
    label: "No / decline",
    rules: [[/^(no|nope|nah|not now|never ?mind|dont)( thanks| thank you| thats all| please)?$/, 5]],
  },
  {
    id: "thanks",
    label: "Thanks / goodbye",
    rules: [[/\b(thanks|thank you|thats all|bye|goodbye)\b/, 3]],
  },
  {
    id: "greeting",
    label: "Greeting",
    rules: [[/^(hi|hello|hey|good (morning|afternoon|evening))\b/, 2]],
  },
];

/* Speech recognition often splits or swaps healthcare words. */
const ASR_FIXES = [
  [/\ba point ?(meant|ment)\b/g, "an appointment"],
  [/\b(a ?)?point ?(meant|ment)(s?)\b/g, "appointment$3"],
  [/\bappoint ments?\b/g, "appointment"],
  [/\bre fill/g, "refill"],
  [/\b(sub|per|pre )scription/g, "prescription"],
  // Live test: "I need to see a doctor" was heard as "see a dog" (at 100% confidence).
  // In a clinic, seeing a "dog" or "doc" means a doctor.
  [/\bsee (a|the|my) (dog|doc|docker)\b/g, "see $1 doctor"],
];

/* Mask negated verbs so they don't trigger rules:
   "dont want to cancel my appointment" -> "NEGATED my appointment"
   "dont need an appointment"           -> "dont NEG an appointment" (a cancel rule looks for this) */
const NEGATION = /\b(dont|do not|didnt|did not|no longer|never)( (want|need|have) to)? (cancel|book|schedule|reschedule|refill|see|move|change|need|want)\b/g;

function normalizeText(s) {
  let t = s.toLowerCase().replace(/[^\w\s]/g, "").replace(/\s+/g, " ").trim();
  for (const [re, fix] of ASR_FIXES) t = t.replace(re, fix);
  return t;
}

/**
 * Classify a transcript.
 * @returns {{ id, label, confidence, matches: string[], scores: Object<string, number> }}
 *   confidence is 0–1: how far the winner leads the other intents,
 *   scaled down when the winning score is weak.
 */
function detectIntent(text) {
  const t = normalizeText(text).replace(NEGATION, (m, neg, wantTo, _w, verb) =>
    !wantTo && (verb === "need" || verb === "want") ? `${neg} NEG` : "NEGATED");
  const scores = {};
  let best = null;

  for (const intent of INTENTS) {
    let score = 0;
    const matches = [];
    for (const [re, weight] of intent.rules) {
      const m = t.match(re);
      if (m) { score += weight; matches.push(m[0]); }
    }
    scores[intent.id] = score;
    if (score > 0 && (!best || score > best.score)) best = { intent, score, matches };
  }

  if (!best || best.score < MIN_SCORE) {
    return { id: "unknown", label: "Unknown", confidence: 0, matches: [], scores };
  }

  const total = Object.values(scores).reduce((a, b) => a + b, 0);
  const confidence = (best.score / total) * Math.min(1, best.score / 4);
  return {
    id: best.intent.id,
    label: best.intent.label,
    confidence: Math.round(confidence * 100) / 100,
    matches: best.matches,
    scores,
  };
}

if (typeof module !== "undefined") module.exports = { detectIntent, normalizeText, INTENTS };
