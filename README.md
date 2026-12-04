# Voice Health Assistant: prototype

A voice assistant prototype for a healthcare clinic. It listens to a spoken request,
works out what the caller wants, and answers out loud. It can understand requests with
keyword rules, a free local LLM, or a mix of both.

```
microphone → speech recognition → understand the request → choose a reply → speak it
   (browser, JavaScript)            (Python: rules and/or a local LLM)      (browser)
```

## Project layout

```
voice-health-prototype/
├── README.md                 ← you are here
├── server.py                 ← runs the full app with the Python brain
├── index.html                ← redirects to web/ (keeps the GitHub Pages link working)
│
├── web/                      ← what runs in the browser (JavaScript)
│   ├── index.html            ← the page: mic, transcript, intent, reply, voice, log
│   ├── intent.js             ← in-browser copy of the rules (used when there's no Python server)
│   └── responses.js          ← in-browser copy of the replies
│
├── assistant/                ← the "brain" (Python)
│   ├── intent.py             ← rule-based intent recognition
│   ├── llm_intent.py         ← intent recognition with a local LLM, and the hybrids
│   └── responses.py          ← the spoken reply for each intent
│
├── evaluation/               ← how well does it understand?
│   ├── test-cases.json       ← 83 test requests with the right answers
│   ├── compare_llm.py        ← rules vs. LLM vs. hybrids
│   └── results/              ← saved comparison results
│
├── tests/                    ← automated tests
│   ├── test_intent.py        ← rules give the right intent
│   ├── test_responses.py     ← replies and multi-turn conversations
│   ├── test_parity.py        ← the Python and in-browser brains give identical answers
│   ├── intent.test.js        ← the same checks for the in-browser copy
│   ├── responses.test.js
│   └── js_rules_cli.js       ← helper for the parity test
│
└── docs/                     ← write-ups
    ├── TESTING.md            ← test rounds, live microphone tests, what was fixed
    ├── LLM-COMPARISON.md     ← rules vs. a local LLM: results and what they mean
    ├── REFLECTION.md         ← answers to the reflection questions
    └── FINAL-REFLECTION.md   ← how the components interact
```

**Why is the brain in both Python and JavaScript?** Browsers can only run JavaScript, and the
public demo on GitHub Pages can only serve files, not run Python. So the page uses the Python
brain when `server.py` is running, and its in-browser copy otherwise. `tests/test_parity.py`
checks that both copies give identical answers, so they can't drift apart.

## Run it

**Quick demo (no setup):** https://kavyapk17.github.io/voice-health-prototype/
Uses the in-browser rules. Open it in Chrome or Edge and allow the microphone.

**Full app with the Python brain:**
```
python server.py
```
Then open http://localhost:8000 in Chrome or Edge. Use the **Brain** menu to switch between
the rules, the rules plus a local LLM, and the in-browser copy.

**Optional: add the free local LLM.** Install [Ollama](https://ollama.com/download), then run
`ollama pull qwen2.5:3b` once. It runs on your computer: no account, no API key, no cost,
and nothing the caller says leaves the machine.

## Tests

```
python -m unittest discover tests     # Python brain + parity with the browser copy
npm test                              # in-browser copy (needs Node.js)
python evaluation/compare_llm.py      # rules vs. local LLM (needs Ollama, about 7 minutes)
```

## How it works

**Rules** (`assistant/intent.py`): each intent has keyword patterns with weights, for example
"see a doctor" = 4 points towards *Appointment request*. The highest total wins. It fixes common
speech-recognition mishearings first ("see a dog" → "see a doctor") and handles negation
("I don't want to cancel"). Instant, predictable, and easy to explain.

**Local LLM** (`assistant/llm_intent.py`): Qwen 2.5 3B, running through Ollama, reads the
request and picks one of the same intents, with a short reason. It understands phrasing nobody
wrote a rule for, but it's slower (about 4.4 seconds per request on a laptop without a
graphics card) and can make mistakes the rules never would.

**Rules-first hybrid** (the default when the LLM is available): the rules answer when they're
confident; the LLM is only asked when they aren't. Emergency rules always run first and are final.

**Replies** (`assistant/responses.py`): short, written to be spoken, usually ending with a question.
They repeat back details (day, time, doctor), confirm before cancelling or refilling, ask when
unsure, offer a member of staff after two misunderstandings in a row, and give a fixed safety
message for emergencies. The assistant remembers its last question, so "yes" and "no" act on it.
Appointment and prescription details come from a **demo patient record**, not a real system.

## Rules vs. a local LLM: headline results

On 30 requests that neither approach was tuned on:

| | Rules | Local LLM | Rules-first hybrid |
|---|---|---|---|
| Accuracy | 30% | 83% | **83%** |
| New emergency phrasings caught | 0 of 5 | 5 of 5 | **5 of 5** |
| False emergencies | 0 | 0 | 0 |
| Time per request | under 1 ms | about 4.4 s | instant when the rules know it |

On its own, the LLM read "I took too many pills" as a refill request. The rules-first hybrid caught it,
because the emergency rules always run first.

Full results, the LLM's mistakes and what they mean: [docs/LLM-COMPARISON.md](docs/LLM-COMPARISON.md).

## Completion criteria (original exercise)

| Criterion | Where it's met |
|---|---|
| Functional speech recognition that captures user input | `web/index.html`: Web Speech API with live transcript, confidence and alternative transcriptions. Tested live in Chrome. |
| Intent classification for at least 3 healthcare requests | `assistant/intent.py` (and `web/intent.js`): **8 healthcare intents** plus 4 conversational ones; also an LLM classifier in `assistant/llm_intent.py`. |
| Appropriate text responses for each intent | `assistant/responses.py` (and `web/responses.js`): a spoken-style reply for every intent. |
| At least 2 challenges and how they were addressed | [Challenges](#challenges) below; details in [docs/TESTING.md](docs/TESTING.md) and [docs/LLM-COMPARISON.md](docs/LLM-COMPARISON.md). |

## Challenges

### 1. Speech recognition output is messy
Transcripts have no punctuation, drop the first words, and mishear words: "refill" came back as
"re fill", and in live tests "I need to see a doctor" came back as "I need to see a dog" at 100%
confidence. **What I did:** a correction list fixes known mishearings before matching; replies repeat
key details back so the caller can catch a mistake; and the speech engine's confidence score isn't
trusted on its own, since it reported 0% for a correct transcript and 100% for a wrong one.

### 2. Keywords overlap between intents
"I need to cancel my appointment" contains the same words as a booking request, "I can't **make**
my appointment" looked like booking, and "I **don't** need an appointment anymore" offered to book one.
**What I did:** weighted scoring, negation masking, ignoring booking verbs after "can't", and asking a
clarifying question when confidence is low.

### 3. Missing an emergency is the worst failure
Testing found missed emergencies twice: first 4 of 9 test phrasings, later 5 of 5 new phrasings
("my wife collapsed and isn't responding"). **What I did:** emergency rules run first and always win,
with a fixed "call 911" reply; and for phrasing the rules don't know, a local LLM caught all 5. The
LLM alone, though, read "I took too many pills" as a refill request, which is why the emergency
rules stay in front of it.

### 4. Rules only know what you've shown them
The rules scored 100% on the 53 requests they were built from and 30% on 30 new ones.
**What I did:** kept a held-out test set the rules were never tuned on, and added a local LLM for
requests the rules don't recognise.

## Limitations

- The LLM is too slow on a laptop processor for a live phone call (about 4.4 s); it would need a
  graphics card or a hosted model.
- There is no caller identity check. A real system must verify who is calling before reading out
  appointments or medications.
- Patient data is a hard-coded demo record.
- The browser speech recognition sends audio to the browser vendor, which isn't suitable for real
  patient data.
