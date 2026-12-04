"""
Response generation (Python version of responses.js).

build_response(intent, text) returns a short reply written to be spoken aloud:
- one main point per reply, ending with a question that moves the conversation forward
- no abbreviations or symbols that read badly (mg, @, /)
- a few openers per intent, so it doesn't sound the same every time
- anything it would act on (cancel, refill) is confirmed first

The patient record is DEMO DATA. A real version would load it from the
scheduling and pharmacy systems.

web/responses.js has the same replies for the browser-only demo.
"""

import random
import re
from datetime import datetime, timedelta

# ---------------------------------------------------------------- demo data
_appt = (datetime.now() + timedelta(days=4)).replace(hour=10, minute=30, second=0, microsecond=0)
PATIENT = {
    "appointment": {"date": _appt, "provider": "Dr. Patel", "location": "the Main Street clinic"},
    "prescription": {
        "name": "lisinopril, 10 milligrams",
        "short_name": "lisinopril",
        "status": "ready for pickup",
        "pharmacy": "your usual pharmacy",
    },
    "nurse_wait_minutes": 3,
}

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]  # Python's weekday() order


def appt_when():
    """e.g. 'Tuesday, December 8 at 10:30 AM'"""
    d = PATIENT["appointment"]["date"]
    hour12 = d.hour % 12 or 12
    return f"{d:%A}, {d:%B} {d.day} at {hour12}:{d.minute:02d} {'AM' if d.hour < 12 else 'PM'}"


# ---------------------------------------------------------------- details
# Words that can follow "doctor" but aren't names ("see a doctor today").
NOT_A_NAME = set((
    "a an the my your for about today tomorrow tonight now soon asap please this that next "
    "on at in to and or but so as is because again appointment appointments visit office who when if "
    "morning afternoon evening week me you him her them it "
    # a repeated or corrected word ("doctor doctor", "doctor nurse")
    "doctor doctors dr nurse physician specialist"
).split())


def _first(pattern, text):
    m = re.search(pattern, text)
    return m.group(1) if m else None


def extract_details(text):
    """Pull simple details out of the request so the reply can echo them back."""
    t = text.lower()
    day = _first(r"\b(today|tomorrow|tonight|this week|next week|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", t)
    # A named doctor ("doctor Manu", "Dr. Smith"). Saying the name back lets the caller catch a mishearing.
    # Only "dr" takes a full stop: in "see a doctor. Doctor." the full stop ends the sentence.
    named = _first(r"\b(?:doctor|dr\.?) ([a-z]+)\b", t)
    doctor_name = f"Dr. {named.capitalize()}" if named and named not in NOT_A_NAME and named not in WEEKDAYS else None
    return {
        "day": day,
        "day_phrase": (f"on {day.capitalize()}" if day in WEEKDAYS else day) if day else "",
        "time_of_day": _first(r"\b(morning|afternoon|evening)\b", t),
        "provider": _first(r"\b(dermatologist|cardiologist|dentist|pediatrician|therapist|specialist|physician|nurse practitioner)\b", t),
        "doctor_name": doctor_name,
    }


def _article(word):
    return "an" if word[0] in "aeiou" else "a"


_last_pick = {}


def vary(key, options, pick=None):
    """Pick a variant, avoiding the one used last time for the same intent."""
    if pick is not None:
        return options[pick % len(options)]
    i = random.randrange(len(options))
    if len(options) > 1 and i == _last_pick.get(key):
        i = (i + 1) % len(options)
    _last_pick[key] = i
    return options[i]


# ---------------------------------------------------------------- replies
# Short descriptions, used when the classifier isn't sure.
CLARIFY = {
    "appointment_request": "book an appointment",
    "appointment_inquiry": "check when your next appointment is",
    "appointment_cancel": "cancel an appointment",
    "appointment_reschedule": "reschedule an appointment",
    "prescription_refill": "refill a prescription",
    "prescription_status": "check on a prescription",
    "speak_to_staff": "talk to a nurse",
}


def _emergency(d, text, pick):
    if re.search(r"suicid|kill myself|end my life", text, re.I):
        return ("I'm really sorry you're going through this. You don't have to face it alone. "
                "Please call or text 988 right now to reach the Suicide and Crisis Lifeline. "
                "If you're in immediate danger, call 911.")
    return ("This sounds like it could be a medical emergency. Please hang up and call 911 right now, "
            "or ask someone near you to call. Don't wait for a callback from the clinic.")


def _appointment_request(d, text, pick):
    opener = vary("req", ["Sure, I can help with that.", "Happy to help.", "Of course."], pick)
    if d["doctor_name"]:
        who = f" with {d['doctor_name']}"
    elif d["provider"]:
        who = f" with {_article(d['provider'])} {d['provider']}"
    else:
        who = ""
    when = f" {d['day_phrase']}" if d["day_phrase"] else ""
    if not d["day"]:
        return (f"{opener} Let's get you an appointment{who}. What day works best for you, "
                "and is this for a checkup or something specific that's bothering you?")
    if not d["time_of_day"]:
        return f"{opener} I'll look for appointments{who}{when}. Do you prefer morning or afternoon?"
    return f"{opener} Let me check what's open{who}{when} in the {d['time_of_day']}. One moment."


def _appointment_inquiry(d, text, pick):
    a = PATIENT["appointment"]
    opener = vary("inq", ["Let me check.", "Sure.", "One moment."], pick)
    return (f"{opener} Your next appointment is with {a['provider']} on {appt_when()}, at {a['location']}. "
            "Would you like me to send you a reminder the day before?")


def _appointment_cancel(d, text, pick):
    a = PATIENT["appointment"]
    appt_day = WEEKDAYS[a["date"].weekday()]
    if d["day"] and d["day"] in WEEKDAYS and d["day"] != appt_day:
        return (f"I don't see an appointment {d['day_phrase']}. Your next one is with {a['provider']} on {appt_when()}. "
                "Is that the one you'd like to cancel?")
    return (f"Okay. Just to confirm, you'd like to cancel your appointment with {a['provider']} on {appt_when()}? "
            "Say yes to cancel, or I can find you a new time instead.")


def _appointment_reschedule(d, text, pick):
    a = PATIENT["appointment"]
    opener = vary("resch", ["No problem.", "Sure, we can move it.", "Of course."], pick)
    if d["day"]:
        follow = f"I'll check the {d['time_of_day']} first." if d["time_of_day"] else "Do you prefer morning or afternoon?"
        return f"{opener} I'll look for openings {d['day_phrase']} to replace your appointment on {appt_when()}. {follow}"
    return (f"{opener} Your current appointment is with {a['provider']} on {appt_when()}. "
            "What day would work better for you?")


def _prescription_refill(d, text, pick):
    rx = PATIENT["prescription"]
    running_out = re.search(r"run(ning)? (out|low)", text, re.I)
    middle = ("It usually takes one to two business days, and if you run out first, your pharmacist may be able "
              "to give you a few days' supply. " if running_out else "Refills usually take one to two business days. ")
    return f"I can ask {PATIENT['appointment']['provider']}'s office to refill your {rx['name']}. {middle}Should I send the request?"


def _prescription_status(d, text, pick):
    rx = PATIENT["prescription"]
    opener = vary("rxs", ["Good news.", "I checked for you."], pick)
    return (f"{opener} Your {rx['short_name']} is {rx['status']} at {rx['pharmacy']}. "
            "They'll hold it for seven days. Is there anything else I can help with?")


def _speak_to_staff(d, text, pick):
    return (f"Of course. I'm connecting you with a nurse now. The wait is about {PATIENT['nurse_wait_minutes']} minutes. "
            "While you wait, you can tell me what's going on and I'll pass it along so you don't have to repeat yourself.")


def _greeting(d, text, pick):
    return ("Hi! I can help you book, change, or check on an appointment, refill a prescription, "
            "or connect you with a nurse. What can I do for you?")


def _thanks(d, text, pick):
    if re.search(r"\b(bye|goodbye|thats all)\b", text.replace("'", ""), re.I):
        return "You're welcome. Take care, and feel better!"
    return "You're welcome. Is there anything else I can help with?"


def _unknown(d, text, pick):
    opener = vary("unk", ["Sorry, I didn't quite catch that.", "I'm not sure I understood."], pick)
    return (f"{opener} I can help you book, change, or check on an appointment, refill a prescription, "
            "or connect you with a nurse. What would you like to do?")


RESPONSES = {
    "emergency": _emergency,
    "appointment_request": _appointment_request,
    "appointment_inquiry": _appointment_inquiry,
    "appointment_cancel": _appointment_cancel,
    "appointment_reschedule": _appointment_reschedule,
    "prescription_refill": _prescription_refill,
    "prescription_status": _prescription_status,
    "speak_to_staff": _speak_to_staff,
    "greeting": _greeting,
    "thanks": _thanks,
    "unknown": _unknown,
}

# ---------------------------------------------------------------- follow-ups
# Replies that end in a yes/no question leave a "pending" action,
# so a following "yes" or "no" can be answered in context.
PENDING_AFTER = {
    "appointment_inquiry": "reminder",
    "appointment_cancel": "cancel",
    "prescription_refill": "refill",
}


def _answer(intent_id, d, text, pick):
    reply = {"text": RESPONSES[intent_id](d, text, pick), "kind": "answer"}
    if intent_id in PENDING_AFTER:
        reply["pending"] = PENDING_AFTER[intent_id]
    return reply


FOLLOW_UPS = {
    "reminder": {
        "yes": lambda pick: {"text": "Done. I'll send you a reminder the day before your appointment. Anything else I can help with?"},
        "no": lambda pick: {"text": "No problem. Is there anything else I can help with?"},
    },
    "cancel": {
        "yes": lambda pick: {"text": f"Okay, your appointment on {appt_when()} is cancelled. Would you like to book a new time?",
                             "pending": "book"},
        "no": lambda pick: {"text": "Okay, I'll keep your appointment as it is. Is there anything else I can help with?"},
    },
    "refill": {
        "yes": lambda pick: {"text": f"Done. I've sent the refill request to {PATIENT['appointment']['provider']}'s office. "
                                     "You'll get a text when it's ready to pick up."},
        "no": lambda pick: {"text": "Okay, I won't send it. Is there anything else I can help with?"},
    },
    "book": {
        "yes": lambda pick: _answer("appointment_request", extract_details(""), "", pick),
        "no": lambda pick: {"text": "Okay. Is there anything else I can help with?"},
    },
    "staff": {
        "yes": lambda pick: _answer("speak_to_staff", extract_details(""), "", pick),
        "no": lambda pick: {"text": "Okay. Try saying it in a few words, like book an appointment, or refill my prescription."},
    },
}

LOW_CONFIDENCE = 0.6
SYMPTOM = re.compile(r"\b(sick|unwell|ill|not feeling well|pain|hurts?|fever)\b", re.I)


def build_response(intent, text, pick=None, context=None):
    """
    intent   result of detect_intent() or an LLM classifier: needs "id" and "confidence"
    text     the original transcript
    pick     optional variant index (for tests); random if omitted
    context  {"pending": ..., "misses": ...} from earlier turns: what "yes"/"no" would
             answer, and how many replies in a row didn't understand the caller
    Returns {"text", "kind": answer|clarify|urgent|fallback, "pending" (optional)}.
    """
    context = context or {}
    d = extract_details(text)
    pending = context.get("pending")
    iid = intent["id"]

    if iid == "emergency":
        return {"text": _emergency(d, text, pick), "kind": "urgent"}

    if iid in ("confirm", "deny"):
        yes = iid == "confirm"
        if pending and pending.startswith("clarify:"):
            # "clarify:<intent>:<original request>": answer the original request, keeping its details
            _, original_id, original = pending.split(":", 2)
            if yes:
                return _answer(original_id, extract_details(original), original, pick)
            return {"text": "Sorry about that. Could you tell me in a few words what you need?", "kind": "answer"}
        if pending in FOLLOW_UPS:
            return {"kind": "answer", **FOLLOW_UPS[pending]["yes" if yes else "no"](pick)}
        if yes:
            return {"text": "Sorry, I'm not sure what you're saying yes to. What can I help you with?", "kind": "fallback"}
        return {"text": "Okay. Is there anything else I can help with?", "kind": "answer"}

    if iid == "unknown":
        # Second miss in a row: repeating the same menu doesn't help, so offer a person
        if context.get("misses", 0) >= 1:
            return {"text": "Sorry, I'm still having trouble understanding. "
                            "Would you like me to connect you with a member of staff?",
                    "kind": "fallback", "pending": "staff"}
        return {"text": _unknown(d, text, pick), "kind": "fallback"}

    if iid in ("greeting", "thanks"):
        return {"text": RESPONSES[iid](d, text, pick), "kind": "answer"}

    if intent["confidence"] < LOW_CONFIDENCE:
        if iid == "appointment_request" and SYMPTOM.search(text):
            return {"text": "I'm sorry you're not feeling well. Would you like to book an appointment, "
                            "or talk to a nurse now about your symptoms?", "kind": "clarify"}
        return {"text": f"It sounds like you'd like to {CLARIFY[iid]}. Is that right?",
                "kind": "clarify", "pending": f"clarify:{iid}:{text}"}

    return _answer(iid, d, text, pick)


def to_speech(text):
    """Spoken form of a reply: emergency numbers read digit by digit ("nine one one")."""
    return re.sub(r"\b(911|988)\b", lambda m: " ".join(m.group(1)), text)
