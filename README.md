# Voice Health Assistant: prototype

A browser prototype of a voice assistant for a healthcare clinic.
It listens to a spoken request, works out what the caller wants, and answers out loud.

```
microphone → speech recognition → intent recognition → response → text-to-speech
 (Web Speech API)                    (intent.js)         (responses.js)  (Web Speech API)
```

## Run it

1. Open `index.html` in **Chrome or Edge** on a desktop. Other browsers don't support speech recognition yet.
2. Click the mic, wait for it to pulse red, and speak, for example "I need to see a doctor".
3. No microphone? Type in the text box, or click a test phrase.

Tests (needs Node.js):

```
node intent.test.js       # 50 requests → expected intent
node responses.test.js    # 17 replies + 10 multi-turn conversations
```

## Completion criteria

| Criterion | Where it's met |
|---|---|
| Functional speech recognition that captures user input | `index.html`: Web Speech API with live (interim) transcript, final transcript, confidence and alternative transcriptions in the log. Tested live in Chrome. Typed input is a fallback. |
| Intent classification for at least 3 healthcare requests | `intent.js`: **8 healthcare intents**: appointment request, inquiry, cancel and reschedule; prescription refill and status; speak to a nurse; and emergency. Plus 4 conversational ones (yes, no, thanks, greeting). |
| Appropriate text responses for each intent | `responses.js`: a reply written to be spoken for every intent. Replies repeat back details (day, time, doctor), confirm before acting, ask when unsure, and give a fixed safety message for emergencies. |
| At least 2 challenges and how they were addressed | [Challenges](#challenges) below. Full test notes are in [TESTING.md](TESTING.md). |

## How it works

**Intent recognition** (`intent.js`) is rule-based. Each intent has keyword patterns with weights,
for example "see a doctor" = 4 points towards *Appointment request*. The highest total wins. Below 2 points,
the result is *Unknown*. Confidence measures how clearly the winner beats the other intents.
The matched words are shown on screen, so you can see why it chose that intent.

**Responses** (`responses.js`) are short (3–4 sentences at most) and usually end with a question.
The assistant remembers its last question, so a following "yes" or "no" acts on it.
Appointment and prescription details come from a **demo patient record**, not a real system.

## Challenges

### 1. Speech recognition output is messy

**Problem.** Real transcripts have no punctuation, may drop the first words, and mishear words.
For example, "refill" came back as "re fill", "appointment" as "point meant", and "prescription" as "subscription".
The first live test came back as "to see doctor Manu". Chrome also reported **0% confidence** for that result,
which looked like a failure.

**What I did.**
- All text is normalised before matching (lowercase, no punctuation, so "doctor's" becomes "doctors").
- A small correction list fixes known mishearings before matching.
- Replies repeat back key details, such as "an appointment with Dr. Manu". If the mic misheard, the caller hears the mistake and can correct it.
- A confidence of 0 now displays as "not reported" instead of 0%. Chrome uses 0 when it hasn't scored the result.
- The log keeps the speech engine's alternative transcriptions, to help debug mishearings.

### 2. Keywords overlap between intents

**Problem.** Simple keyword matching confused similar requests.
"I need to cancel my appointment" contains the same words as a booking request ("need", "appointment").
"I **can't make** my appointment" looked like *making* an appointment.
"I **don't** need an appointment anymore" offered to book one.

**What I did.**
- **Weighted scoring:** strong signals like "cancel" outweigh weak ones like "need".
- **Negation masking:** "don't want to cancel" stops the word "cancel" from counting.
- Booking verbs are ignored after "can't" or "won't".
- **Clarify instead of guess:** below 60% confidence, the assistant asks "It sounds like you'd like to cancel an appointment. Is that right?"

### 3. Missing an emergency is the worst failure

**Problem.** In testing, 4 of 9 emergency phrasings were missed. "My chest hurts", "I took too many pills",
"my throat is swelling" and "my baby has a fever of 104" got the general help menu.

**What I did.**
- The emergency intent is checked first and has the highest weight, so it beats everything else.
  "I need to see a doctor, I think I'm having a heart attack" is treated as an emergency.
- The emergency phrase list was expanded and added to the regression tests. 9 of 9 are now caught.
- The reply is a fixed "call 911 now" message, not a variant. Mentions of suicide get the 988 crisis line.

### 4. A conversation needs more than one turn

**Problem.** The assistant asks questions ("Should I send the refill request?"), but each request was handled on its own.
So "yes" got the help menu. And in hands-free mode, the microphone could hear the assistant's own voice.

**What I did.**
- Each reply records what a "yes" or "no" would mean. The page passes that to the next turn.
- The mic pauses while the assistant speaks and turns back on afterwards. Clicking the mic interrupts the assistant.

## Limitations and next steps

- Rule-based matching only knows the phrasings it was given. With real call transcripts,
  a trained classifier (or an LLM with these intents as labels) would cope better.
  The emergency rules should stay as a safety net that runs first.
- General clinic questions (opening hours, cost) aren't handled yet. They get the help menu.
- There is no caller identity check. A real system must verify who is calling before reading out appointments or medications.
- Patient data is a hard-coded demo record.

See [TESTING.md](TESTING.md) for the full test results and a manual voice-test checklist.

## Files

| File | Purpose |
|---|---|
| `index.html` | The page: microphone, transcript, intent, reply, text-to-speech, conversation log |
| `intent.js` | Intent recognition rules |
| `responses.js` | Reply templates, demo patient record, yes/no follow-ups |
| `intent.test.js`, `responses.test.js` | Automated tests |
| `TESTING.md` | Task 4 test results and findings |
| `REFLECTION.md` | Answers to the reflection questions |
| `FINAL-REFLECTION.md` | How the components interact, and what it means for voice AI in healthcare |
