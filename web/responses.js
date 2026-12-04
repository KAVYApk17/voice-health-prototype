/* ------------------------------------------------------------------
   Task 3: Response generation

   buildResponse(intent, text) returns a short reply written to be
   spoken aloud:
   - one main point per reply, ending with a question that moves
     the conversation forward
   - no abbreviations or symbols that read badly (mg, @, /)
   - a few openers per intent, so it doesn't sound the same every time
   - anything it would act on (cancel, refill) is confirmed first

   The patient record is DEMO DATA. A real version would load it
   from the scheduling and pharmacy systems.
------------------------------------------------------------------ */

const PATIENT = (() => {
  const appt = new Date();
  appt.setDate(appt.getDate() + 4);
  appt.setHours(10, 30, 0, 0);
  return {
    appointment: {
      date: appt,
      provider: "Dr. Patel",
      location: "the Main Street clinic",
    },
    prescription: {
      name: "lisinopril, 10 milligrams",
      shortName: "lisinopril",
      status: "ready for pickup",
      pharmacy: "your usual pharmacy",
    },
    nurseWaitMinutes: 3,
  };
})();

const WEEKDAYS = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"];

function apptWhen(a = PATIENT.appointment) {
  const day = a.date.toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });
  const time = a.date.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
  return `${day} at ${time}`;
}

/* Pull simple details out of the request so the reply can echo them back. */
function extractDetails(text) {
  const t = text.toLowerCase();
  const day = (t.match(/\b(today|tomorrow|tonight|this week|next week|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b/) || [])[1];
  const timeOfDay = (t.match(/\b(morning|afternoon|evening)\b/) || [])[1];
  const provider = (t.match(/\b(dermatologist|cardiologist|dentist|pediatrician|therapist|specialist|physician|nurse practitioner)\b/) || [])[1];
  // A named doctor ("doctor Manu", "Dr. Smith"). Saying the name back lets the caller catch a mishearing.
  // Only "dr" takes a full stop: in "see a doctor. Doctor." the full stop ends the sentence.
  const named = (t.match(/\b(?:doctor|dr\.?) ([a-z]+)\b/) || [])[1];
  const doctorName = named && !NOT_A_NAME.has(named) && !WEEKDAYS.includes(named) ? `Dr. ${cap(named)}` : undefined;
  return {
    day,
    dayPhrase: day ? (WEEKDAYS.includes(day) ? `on ${cap(day)}` : day) : "",
    timeOfDay,
    provider,
    doctorName,
  };
}

/* Words that can follow "doctor" but aren't names ("see a doctor today"). */
const NOT_A_NAME = new Set(("a an the my your for about today tomorrow tonight now soon asap please this that next " +
  "on at in to and or but so as is because again appointment appointments visit office who when if " +
  "morning afternoon evening week me you him her them it " +
  // a repeated or corrected word ("doctor doctor", "doctor nurse")
  "doctor doctors dr nurse physician specialist").split(" "));

const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const article = (w) => (/^[aeiou]/.test(w) ? "an" : "a");

/* Pick a variant, avoiding the one used last time for the same intent. */
const lastPick = {};
function vary(key, options, pick) {
  if (pick != null) return options[pick % options.length];
  let i = Math.floor(Math.random() * options.length);
  if (options.length > 1 && i === lastPick[key]) i = (i + 1) % options.length;
  lastPick[key] = i;
  return options[i];
}

/* Short descriptions, used when the classifier isn't sure. */
const CLARIFY = {
  appointment_request: "book an appointment",
  appointment_inquiry: "check when your next appointment is",
  appointment_cancel: "cancel an appointment",
  appointment_reschedule: "reschedule an appointment",
  prescription_refill: "refill a prescription",
  prescription_status: "check on a prescription",
  speak_to_staff: "talk to a nurse",
};

const RESPONSES = {
  emergency(d, text, pick) {
    if (/suicid|kill myself|end my life/i.test(text)) {
      return "I'm really sorry you're going through this. You don't have to face it alone. " +
        "Please call or text 988 right now to reach the Suicide and Crisis Lifeline. " +
        "If you're in immediate danger, call 911.";
    }
    return "This sounds like it could be a medical emergency. Please hang up and call 911 right now, " +
      "or ask someone near you to call. Don't wait for a callback from the clinic.";
  },

  appointment_request(d, text, pick) {
    const opener = vary("req", ["Sure, I can help with that.", "Happy to help.", "Of course."], pick);
    const who = d.doctorName ? ` with ${d.doctorName}`
      : d.provider ? ` with ${article(d.provider)} ${d.provider}` : "";
    const when = d.dayPhrase ? ` ${d.dayPhrase}` : "";
    if (!d.day) {
      return `${opener} Let's get you an appointment${who}. What day works best for you, ` +
        `and is this for a checkup or something specific that's bothering you?`;
    }
    if (!d.timeOfDay) {
      return `${opener} I'll look for appointments${who}${when}. Do you prefer morning or afternoon?`;
    }
    return `${opener} Let me check what's open${who}${when} in the ${d.timeOfDay}. One moment.`;
  },

  appointment_inquiry(d, text, pick) {
    const a = PATIENT.appointment;
    const opener = vary("inq", ["Let me check.", "Sure.", "One moment."], pick);
    return `${opener} Your next appointment is with ${a.provider} on ${apptWhen()}, at ${a.location}. ` +
      `Would you like me to send you a reminder the day before?`;
  },

  appointment_cancel(d, text, pick) {
    const a = PATIENT.appointment;
    const apptDay = WEEKDAYS[a.date.getDay()];
    if (d.day && WEEKDAYS.includes(d.day) && d.day !== apptDay) {
      return `I don't see an appointment ${d.dayPhrase}. Your next one is with ${a.provider} on ${apptWhen()}. ` +
        `Is that the one you'd like to cancel?`;
    }
    return `Okay. Just to confirm, you'd like to cancel your appointment with ${a.provider} on ${apptWhen()}? ` +
      `Say yes to cancel, or I can find you a new time instead.`;
  },

  appointment_reschedule(d, text, pick) {
    const a = PATIENT.appointment;
    const opener = vary("resch", ["No problem.", "Sure, we can move it.", "Of course."], pick);
    if (d.day) {
      return `${opener} I'll look for openings ${d.dayPhrase} to replace your appointment on ${apptWhen()}. ` +
        (d.timeOfDay ? `I'll check the ${d.timeOfDay} first.` : "Do you prefer morning or afternoon?");
    }
    return `${opener} Your current appointment is with ${a.provider} on ${apptWhen()}. ` +
      `What day would work better for you?`;
  },

  prescription_refill(d, text, pick) {
    const rx = PATIENT.prescription;
    const runningOut = /run(ning)? (out|low)/i.test(text);
    return `I can ask ${PATIENT.appointment.provider}'s office to refill your ${rx.name}. ` +
      (runningOut
        ? "It usually takes one to two business days, and if you run out first, your pharmacist may be able to give you a few days' supply. "
        : "Refills usually take one to two business days. ") +
      `Should I send the request?`;
  },

  prescription_status(d, text, pick) {
    const rx = PATIENT.prescription;
    const opener = vary("rxs", ["Good news.", "I checked for you."], pick);
    return `${opener} Your ${rx.shortName} is ${rx.status} at ${rx.pharmacy}. ` +
      `They'll hold it for seven days. Is there anything else I can help with?`;
  },

  speak_to_staff(d, text, pick) {
    return `Of course. I'm connecting you with a nurse now. The wait is about ${PATIENT.nurseWaitMinutes} minutes. ` +
      `While you wait, you can tell me what's going on and I'll pass it along so you don't have to repeat yourself.`;
  },

  greeting(d, text, pick) {
    return `Hi! I can help you book, change, or check on an appointment, refill a prescription, ` +
      `or connect you with a nurse. What can I do for you?`;
  },

  thanks(d, text, pick) {
    return /\b(bye|goodbye|thats all)\b/i.test(text.replace(/'/g, ""))
      ? "You're welcome. Take care, and feel better!"
      : "You're welcome. Is there anything else I can help with?";
  },

  unknown(d, text, pick) {
    const opener = vary("unk", ["Sorry, I didn't quite catch that.", "I'm not sure I understood."], pick);
    return `${opener} I can help you book, change, or check on an appointment, refill a prescription, ` +
      `or connect you with a nurse. What would you like to do?`;
  },
};

/* Replies that end in a yes/no question leave a "pending" action,
   so a following "yes" or "no" can be answered in context. */
const PENDING_AFTER = {
  appointment_inquiry: "reminder",
  appointment_cancel: "cancel",
  prescription_refill: "refill",
};

const FOLLOW_UPS = {
  reminder: {
    yes: () => ({ text: "Done. I'll send you a reminder the day before your appointment. Anything else I can help with?" }),
    no: () => ({ text: "No problem. Is there anything else I can help with?" }),
  },
  cancel: {
    yes: () => ({
      text: `Okay, your appointment on ${apptWhen()} is cancelled. Would you like to book a new time?`,
      pending: "book",
    }),
    no: () => ({ text: "Okay, I'll keep your appointment as it is. Is there anything else I can help with?" }),
  },
  refill: {
    yes: () => ({
      text: `Done. I've sent the refill request to ${PATIENT.appointment.provider}'s office. ` +
        "You'll get a text when it's ready to pick up.",
    }),
    no: () => ({ text: "Okay, I won't send it. Is there anything else I can help with?" }),
  },
  book: {
    yes: (pick) => answer("appointment_request", extractDetails(""), "", pick),
    no: () => ({ text: "Okay. Is there anything else I can help with?" }),
  },
  staff: {
    yes: (pick) => answer("speak_to_staff", extractDetails(""), "", pick),
    no: () => ({ text: "Okay. Try saying it in a few words, like book an appointment, or refill my prescription." }),
  },
};

const LOW_CONFIDENCE = 0.6;
const SYMPTOM = /\b(sick|unwell|ill|not feeling well|pain|hurts?|fever)\b/i;

function answer(id, d, text, pick) {
  return { text: RESPONSES[id](d, text, pick), kind: "answer", pending: PENDING_AFTER[id] };
}

/**
 * @param intent   result of detectIntent()
 * @param text     the original transcript
 * @param pick     optional variant index (for tests); random if omitted
 * @param context  { pending, misses } from earlier turns: what "yes"/"no" would answer,
 *                 and how many replies in a row didn't understand the caller
 * @returns {{ text: string, kind: "answer" | "clarify" | "urgent" | "fallback", pending?: string }}
 */
function buildResponse(intent, text, pick, context = {}) {
  const d = extractDetails(text);
  const pending = context.pending;

  if (intent.id === "emergency") return { text: RESPONSES.emergency(d, text, pick), kind: "urgent" };

  if (intent.id === "confirm" || intent.id === "deny") {
    const yes = intent.id === "confirm";
    if (pending && pending.startsWith("clarify:")) {
      // "clarify:<intent>:<original request>": answer the original request, keeping its details
      const [, id, ...rest] = pending.split(":");
      const original = rest.join(":");
      return yes
        ? answer(id, extractDetails(original), original, pick)
        : { text: "Sorry about that. Could you tell me in a few words what you need?", kind: "answer" };
    }
    if (pending && FOLLOW_UPS[pending]) {
      return { kind: "answer", ...FOLLOW_UPS[pending][yes ? "yes" : "no"](pick) };
    }
    return yes
      ? { text: "Sorry, I'm not sure what you're saying yes to. What can I help you with?", kind: "fallback" }
      : { text: "Okay. Is there anything else I can help with?", kind: "answer" };
  }

  if (intent.id === "unknown") {
    // Second miss in a row: repeating the same menu doesn't help, so offer a person
    if (context.misses >= 1) {
      return {
        text: "Sorry, I'm still having trouble understanding. Would you like me to connect you with a member of staff?",
        kind: "fallback",
        pending: "staff",
      };
    }
    return { text: RESPONSES.unknown(d, text, pick), kind: "fallback" };
  }
  if (intent.id === "greeting" || intent.id === "thanks") return { text: RESPONSES[intent.id](d, text, pick), kind: "answer" };

  if (intent.confidence < LOW_CONFIDENCE) {
    if (intent.id === "appointment_request" && SYMPTOM.test(text)) {
      return { text: "I'm sorry you're not feeling well. Would you like to book an appointment, " +
        "or talk to a nurse now about your symptoms?", kind: "clarify" };
    }
    return {
      text: `It sounds like you'd like to ${CLARIFY[intent.id]}. Is that right?`,
      kind: "clarify",
      pending: `clarify:${intent.id}:${text}`,
    };
  }
  return answer(intent.id, d, text, pick);
}

/* Spoken form of a reply: emergency numbers are read digit by digit
   ("nine one one", not "nine hundred eleven"). */
function toSpeech(text) {
  return text.replace(/\b(911|988)\b/g, (n) => n.split("").join(" "));
}

if (typeof module !== "undefined") module.exports = { buildResponse, extractDetails, toSpeech, RESPONSES, PATIENT };
