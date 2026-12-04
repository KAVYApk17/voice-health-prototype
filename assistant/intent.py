"""
Rule-based intent recognition (Python version of intent.js).

Each intent has weighted regex rules. A rule that matches adds its weight to
that intent's score; the highest score wins. Ties go to the intent listed
first, so Emergency is checked first. Scores below MIN_SCORE count as "unknown".

Rules run on normalized text: lowercase, no punctuation ("doctor's" -> "doctors",
"can't" -> "cant"), common speech-recognition mishearings fixed, and negated
verbs masked.

intent.js has the same rules for the browser-only demo (GitHub Pages can't run
Python). test_parity.py checks that both give the same answers.

Try it:
    python intent.py "I need to see a dog"
"""

import math
import re
import sys

MIN_SCORE = 2

APPT = r"(appointment|appt|visit|checkup|check up|consultation)s?"
PROVIDER = r"(doctor|dr|physician|specialist|dentist|gp|pediatrician|dermatologist|cardiologist|therapist)s?"
RX = r"(prescription|medication|medicine|meds|pills|refill)s?"

# (id, label, [(pattern, weight), ...]) in priority order
INTENTS = [
    ("emergency", "Emergency", [
        (r"\b(chest pains?|chest (hurts?|pressure|tightness|is tight)|heart attack|stroke|seizure|cant breathe|cannot breathe|not breathing|(trouble|difficulty) breathing|choking|unconscious|passed out|fainted|overdos\w*|too many (pills|tablets|meds)|bleeding (badly|heavily|a lot)|allergic reaction|throat is (swelling|closing)|suicid\w*|kill myself|end my life)\b", 10),
        # A high fever in a baby needs urgent care
        (r"\b(baby|infant|newborn)\b.*\bfever\b|\bfever\b.*\b(baby|infant|newborn)\b", 10),
        (r"\b(emergency|ambulance|911)\b", 6),
    ]),
    ("appointment_cancel", "Appointment cancellation", [
        (rf"\bcancel\w*\b.*\b{APPT}\b", 5),
        (r"\bcancel\w*\b", 2),
        (rf"\b(cant|wont|cannot) (make|come to|attend)\b.*\b{APPT}\b", 4),
        (r"\b(cant|wont|cannot|not)( be able to)? (make it|come in|attend)\b", 4),
        # "I don't need an appointment anymore" (the negated verb is masked as NEG)
        (rf"\b(dont|do not|no longer) NEG( an| my| the| that)? {APPT}\b", 5),
    ]),
    ("appointment_reschedule", "Appointment reschedule", [
        (r"\b(reschedule|rebook|postpone)\w*\b", 6),
        (rf"\b(move|change|push back|switch)\b.*\b{APPT}\b", 4),
        (r"\bpush\b.*\b(back|forward|later|earlier)\b", 4),
        (r"\bdifferent (time|day|date)\b", 2),
    ]),
    ("appointment_inquiry", "Appointment inquiry", [
        (rf"\b(when|what time|what day|what date|where)\b.*\b{APPT}\b", 3),
        (rf"\b(my )?(next|upcoming|scheduled|existing) {APPT}\b", 3),
        (rf"\bdo i have\b.*\b{APPT}\b", 4),
        (rf"\b{APPT}\b.*\bdo i have\b", 4),
        (r"\bam i (booked|scheduled|seeing)\b", 4),
        (rf"\b(check|confirm|look up|remind me)\b.*\b{APPT}\b", 3),
        (r"\bcoming up\b", 2),
    ]),
    ("appointment_request", "Appointment request", [
        (rf"\b(see|visit|talk to|speak (to|with)|consult)\b( (a|an|the|my))? {PROVIDER}\b", 4),
        # "can't make my appointment" is a cancellation, not a booking.
        # (Python lookbehinds must be fixed-width, so one per word.)
        (rf"(?<!\bcant )(?<!\bwont )(?<!\bcannot )(?<!\bnot )\b(book|schedule|make|set up|arrange|request)\b.*\b({APPT}|{PROVIDER})\b", 4),
        (rf"\b(need|want|get|like)\b.*\b{APPT}\b", 2),
        # Appointment as the direct object ("I'd like a doctors appointment"),
        # so "need to cancel my appointment" doesn't count
        (rf"\b(need|want|get|like)( an| a| another| a new)?( \w+)? {APPT}\b", 2),
        (r"\bget (me )?in\b|\bsee (someone|somebody)\b", 3),
        (r"\b(can|could|may) i\b.*\b(book|schedule|make|get|see)\b", 2),
        (r"\b(im sick|i feel (sick|unwell|ill)|im (feeling|not feeling) (sick|unwell|ill|well))\b", 2),
        (r"\b(availability|available|openings?|slots?)\b", 2),
    ]),
    ("prescription_status", "Prescription status", [
        (rf"\b{RX}\b.*\b(status|ready|filled|sent|shipped|approved)\b", 4),
        (rf"\b(status|check|track)\b.*\b{RX}\b", 4),
        (rf"\bis my {RX}\b", 3),
        (r"\bpick( \w+)? up\b|\bpickup\b", 3),
        (r"\bstatus\b", 2),
    ]),
    ("prescription_refill", "Prescription refill", [
        (r"\b(refill|renew|top up)\w*\b", 5),
        (r"\brun(ning)? (out|low) (of|on)\b", 4),
        (rf"\b{RX}\b.*\b(almost|nearly|all) (gone|out)\b|\bout of (my )?{RX}\b", 4),
        (rf"\b(need|want|get)\b.*\b(more|new)\b.*\b{RX}\b", 3),
    ]),
    ("speak_to_staff", "Speak to a nurse / staff", [
        (r"\b(talk|speak|chat|connect me)\b.*\b(nurse|someone|somebody|person|human|representative|receptionist|staff|operator|agent)\b", 5),
        (r"\bnurse\b", 3),
    ]),
    # Conversation helpers. "yes"/"no" only mean something in context of the
    # previous reply, which responses.py handles.
    ("confirm", "Yes / confirm", [
        (r"^(yes|yeah|yep|yup|sure|ok|okay|please do|go ahead|do it|correct|thats right|sounds good)\b", 5),
    ]),
    ("deny", "No / decline", [
        (r"^(no|nope|nah|not now|never ?mind|dont)( thanks| thank you| thats all| please)?$", 5),
    ]),
    ("thanks", "Thanks / goodbye", [
        (r"\b(thanks|thank you|thats all|bye|goodbye)\b", 3),
    ]),
    ("greeting", "Greeting", [
        (r"^(hi|hello|hey|good (morning|afternoon|evening))\b", 2),
    ]),
]

# Compile once
_COMPILED = [(iid, label, [(re.compile(p), w) for p, w in rules]) for iid, label, rules in INTENTS]
LABELS = {iid: label for iid, label, _ in INTENTS} | {"unknown": "Unknown"}

# Speech recognition often splits or swaps healthcare words.
ASR_FIXES = [
    (re.compile(r"\ba point ?(meant|ment)\b"), "an appointment"),
    (re.compile(r"\b(a ?)?point ?(meant|ment)(s?)\b"), r"appointment\g<3>"),
    (re.compile(r"\bappoint ments?\b"), "appointment"),
    (re.compile(r"\bre fill"), "refill"),
    (re.compile(r"\b(sub|per|pre )scription"), "prescription"),
    # Live test: "I need to see a doctor" was heard as "see a dog" (at 100% confidence).
    # In a clinic, seeing a "dog" or "doc" means a doctor.
    (re.compile(r"\bsee (a|the|my) (dog|doc|docker)\b"), r"see \1 doctor"),
]

# Mask negated verbs so they don't trigger rules:
#   "dont want to cancel my appointment" -> "NEGATED my appointment"
#   "dont need an appointment"           -> "dont NEG an appointment" (a cancel rule looks for this)
NEGATION = re.compile(
    r"\b(dont|do not|didnt|did not|no longer|never)( (want|need|have) to)? "
    r"(cancel|book|schedule|reschedule|refill|see|move|change|need|want)\b"
)


def normalize_text(s):
    t = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", s.lower())).strip()
    for pattern, fix in ASR_FIXES:
        t = pattern.sub(fix, t)
    return t


def _mask_negation(m):
    neg, want_to, verb = m.group(1), m.group(2), m.group(4)
    return f"{neg} NEG" if not want_to and verb in ("need", "want") else "NEGATED"


def detect_intent(text):
    """
    Classify a transcript.
    Returns a dict: id, label, confidence (0-1), matches, scores.
    Confidence is how far the winner leads the other intents,
    scaled down when the winning score is weak.
    """
    t = NEGATION.sub(_mask_negation, normalize_text(text))
    scores = {}
    best = None  # (id, score, matches)

    for iid, _label, rules in _COMPILED:
        score, matches = 0, []
        for pattern, weight in rules:
            m = pattern.search(t)
            if m:
                score += weight
                matches.append(m.group(0))
        scores[iid] = score
        if score > 0 and (best is None or score > best[1]):
            best = (iid, score, matches)

    if best is None or best[1] < MIN_SCORE:
        return {"id": "unknown", "label": "Unknown", "confidence": 0, "matches": [], "scores": scores}

    iid, score, matches = best
    total = sum(scores.values())
    confidence = (score / total) * min(1, score / 4)
    return {
        "id": iid,
        "label": LABELS[iid],
        "confidence": math.floor(confidence * 100 + 0.5) / 100,  # rounds like JavaScript's Math.round
        "matches": matches,
        "scores": scores,
    }


if __name__ == "__main__":
    request = " ".join(sys.argv[1:]) or "I need to see a doctor"
    r = detect_intent(request)
    print(f'"{request}" -> {r["id"]} (confidence {r["confidence"]}), matched {r["matches"]}')
