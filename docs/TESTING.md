# Task 4: Test and refine

## How it was tested

- **49 new requests** in 4 groups: everyday paraphrases, speech-recognition-style
  transcripts (lowercase, no punctuation, filler words, misheard words),
  safety-critical symptoms, and tricky or ambiguous phrasing.
- **Multi-turn conversations** (for example "refill my prescription" → "yes").
- **In the page** (headless Edge): typed input → intent → reply → log, with no script errors.
- Automated checks: `node tests/intent.test.js` (now 53 cases) and `node tests/responses.test.js`
  (reply quality and 10 conversations). All failures found below are now regression cases.

Real microphone input and the spoken voice could not be tested automatically. See the manual checklist at the end.

## Results

| Group | Before | After |
|---|---|---|
| Everyday paraphrases (15) | 6 handled | 15 |
| Speech-style transcripts (12) | 8 correct, 3 needed a clarifying question, 1 failed | 12 correct |
| Safety-critical (9) | **5 of 9 recognised as emergencies** | 9 of 9 |
| Tricky / conversational (13) | 1 handled, 7 wrong, 5 out of scope | 7 handled, 1 wrong, 5 out of scope |

"Handled" means the right reply, or a clarifying question about the right intent.

## What worked well

- The core phrasings from the brief, filler words ("um… uh"), and "when's" / "whens".
- Clear emergencies ("chest pains", "can't breathe", "stroke") and the 988 crisis line.
- Replies that repeat back details ("a dermatologist on Friday") sound natural.
- Asking a clarifying question when confidence is low, instead of guessing.
- Asking for confirmation before cancelling or refilling.

## What didn't, and what was changed

| Problem found | Example | Fix |
|---|---|---|
| **Missed emergencies** | "my chest hurts", "I took too many pills", "my throat is swelling", "my baby has a fever of 104" | More emergency phrases (chest pressure, overdose, allergic reaction, seizure, fainting, fever in an infant) |
| **Negation ignored** | "I don't need an appointment anymore" offered to *book* one | Negated verbs are masked. "Don't need an appointment" now means cancel, and "don't want to cancel" no longer cancels |
| Common paraphrases not recognised | "am I booked for anything", "I won't be able to make it", "my medication is almost gone", "can I pick up my meds" | Added rules for each |
| Speech-recognition mishearings | "re fill", "point meant", "subscription status" | A small correction list runs before matching |
| "Can't make my appointment" read partly as booking (because of "make") | Led to an extra "is that right?" before cancelling | Booking verbs are ignored after "can't / won't" |
| "yes" / "no" / "thanks" / "hello" got the help menu | "Should I send the request?" → "yes" → help menu | Added these intents, and the assistant now remembers its last question so "yes"/"no" act on it |
| Confirming a clarifying question lost the details | "anything available on Monday?" → "yes" → "What day works best?" | The original request is kept, so it now asks "morning or afternoon on Monday?" |
| "Keep listening" mode stopped after every reply | The mic turns off while the assistant speaks so it doesn't hear itself, and never came back on | The mic resumes automatically when the reply finishes |

## Live microphone test (Chrome)

The first real voice test transcribed as **"to see doctor Manu"** (alternative: "to see Dr Manu"),
recognised as *Appointment request*.

| Observation | Change |
|---|---|
| Confidence showed **0%** | Chrome often reports 0 for final results when live (interim) results are on. That means "not reported", not "0% sure". The log now says *not reported*. |
| The reply ignored the doctor's name | Named doctors are now repeated back ("…an appointment with Dr. Manu"). If the name was misheard, the caller can correct it. Words like "now", "today" and "about" after "doctor" are not treated as names. |
| The start of the sentence may be missing ("I need…") | Speech recognition only captures audio once the mic is live. Wait for the red pulsing mic before speaking. |

### Live test 2

| Transcript (as Chrome heard it) | What happened | Change |
|---|---|---|
| "I need to see a **dog**." (twice) | Misheard "doctor", **reported at 100% confidence**. Got the help menu both times. | "See a dog / doc" is now read as "see a doctor". It's a clinic, so that's by far the likeliest meaning. |
| Same request failed twice in a row | The same menu again doesn't help a caller who's already struggling | On a second miss in a row, the assistant offers a member of staff, and "yes" connects them |
| "I need to see a doctor. **Doctor.**" | The reply said "an appointment with **Dr. Doctor**". The full stop after "doctor" was read as "Dr." | Only "Dr" can take a full stop, and words like "doctor" and "nurse" are never treated as names |
| "Need to schedule an appointment?" | Worked, even with "I" dropped and a question mark added | None needed |

**Lesson:** this time Chrome reported 100% confidence for a wrong transcript. In the first test, it reported 0% for a correct one.
Speech confidence alone can't decide whether to trust a transcript. The system has to check what it understood
(intent confidence, saying details back, clarifying questions) and escalate to a person when it keeps failing.

## Known gaps (not fixed)

- **General clinic questions** (opening hours, cost, doctor's name, sick notes) get the help menu. Next step: add a "clinic info" intent with an FAQ.
- **"Cancel my prescription"** is treated as an appointment cancellation. It asks first, so nothing wrong happens, but the guess is wrong.
- **"I don't want to cancel my appointment"** now gets the help menu. That's safe, but "Okay, I'll keep it" would be better.
- **Keyword rules have limits.** Each new phrasing needs a new rule. With a few hundred real transcripts, a trained classifier (or an LLM with these intents as labels) would generalise better. The emergency check should stay rule-based either way, as a safety net that runs first.
- **Mock data.** Appointment and prescription details are a hard-coded demo record.
- **No identity check.** A real system must verify who is calling before reading out appointments or medications.

## Manual voice checklist (Chrome or Edge, with a microphone)

1. Say each test phrase at normal speed. Is the transcript right, and what confidence does the log show?
2. Try medication names (for example "lisinopril", "metformin"). Speech recognition often gets these wrong.
3. Try with background noise, and with a quiet or fast voice.
4. Turn on "Keep listening", then have a 3-turn conversation: "refill my prescription" → "yes" → "thank you".
   Check that the mic turns back on after each reply, and doesn't transcribe the assistant's voice.
5. Listen to the replies. Are dates, times, "Dr. Patel" and "911" read naturally? Is any reply too long?
6. Click the mic while the assistant is talking. It should stop talking straight away.
