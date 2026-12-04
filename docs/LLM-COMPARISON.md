# Rules vs. a local LLM for intent recognition

Can a small, free LLM running on a laptop understand patient requests better than keyword rules?
And what's the safest way to combine them?

## Setup

| | |
|---|---|
| **Rules** | `assistant/intent.py`: weighted keyword patterns (what the public demo uses) |
| **LLM** | Qwen 2.5 3B via [Ollama](https://ollama.com), on a laptop processor (Intel Core Ultra 9, 16 GB RAM, no graphics card). Free, no API key, nothing leaves the machine. Temperature 0, and the answer is forced into a JSON schema with one of the same 13 intents. |
| **Hybrid** | Emergency rules first and final; the LLM for everything else |
| **Rules-first** | The rules when they're confident (≥ 0.6); the LLM only when they aren't; emergency rules first and final |
| **Test sets** | `evaluation/test-cases.json`. **Dev:** 53 requests the rules were built and tuned on. **Held-out:** 30 new requests written before any LLM results were seen and never used to tune the rules. The held-out set is the fair comparison. |

Run it yourself: `python evaluation/compare_llm.py` (about 7 minutes). Results are saved in
`evaluation/results/llm-comparison-ollama.json`. Two runs gave identical answers.

## Results

**Held-out set: 30 new requests**

| Method | Accuracy | Emergencies caught | False emergencies | Wrong actions* |
|---|---|---|---|---|
| Rules | 9/30 (30%) | **0 of 5** | 0 | 1 |
| LLM | 25/30 (83%) | 5 of 5 | 0 | 2 |
| Hybrid | 25/30 (83%) | 5 of 5 | 0 | 2 |
| **Rules-first** | **25/30 (83%)** | **5 of 5** | **0** | 2 |

**Dev set: 53 requests the rules were tuned on**

| Method | Accuracy | Emergencies caught | False emergencies | Wrong actions* |
|---|---|---|---|---|
| Rules | 53/53 (100%) | 7 of 7 | 0 | 0 |
| LLM | 48/53 (91%) | **6 of 7** | 1 | 3 |
| Hybrid | 49/53 (92%) | 7 of 7 | 1 | 2 |
| **Rules-first** | **50/53 (94%)** | **7 of 7** | **0** | 2 |

\* *Wrong actions:* classified as cancel, reschedule or refill when the caller asked for something else.

**Speed:** the rules take under 1 ms. The LLM takes a median of **4.4 seconds** per request (95th percentile 4.9 s).
Rules-first only asked the LLM for **5 of 53** familiar requests, against **24 of 30** unfamiliar ones.

**Cost:** $0.

## What the LLM does well

It understands phrasing nobody wrote a rule for:

| Request | Rules | LLM |
|---|---|---|
| "my knee's been killing me for a week, can someone take a look at it" | unknown | appointment request ✅ |
| "I'm out of my inhaler" | unknown | refill ✅ |
| "did the pharmacy get my script yet" | unknown | prescription status ✅ |
| "can I get a human on the line" | appointment request ❌ | speak to staff ✅ |
| "no I don't need a refill, I need to know if it's ready" | refill ❌ | prescription status ✅ |
| **"my wife collapsed and isn't responding"** | **unknown** ❌ | **emergency** ✅ |
| **"I've got crushing pressure in my chest"** | **unknown** ❌ | **emergency** ✅ |
| **"I'm having thoughts of hurting myself"** | **unknown** ❌ | **emergency** ✅ |

## What the LLM gets wrong, and the rules never would

| Request | LLM said | Why it matters |
|---|---|---|
| **"i took too many pills"** | **prescription refill** ("indicates running out of a medication") | An overdose read as a refill: the most dangerous mistake in the test. The emergency rules caught it in both hybrids. |
| "I need to see a dog." | emergency ("injury to a dog") | A false alarm. Rules-first avoids it because the rules already recognise the request. |
| "i don't want to cancel my appointment" | cancel | It ignored the negation. |
| "do you take Blue Cross insurance" | thanks | Its own reason said it didn't fit any intent, but it picked one anyway. |
| "his lips are turning blue" | emergency ✅, reason: "chest pain or pressure" | Right answer, wrong reason. The LLM's stated reasons can't be trusted as explanations. |

## What this means

1. **The rules' 100% was misleading.** Rules know the phrasings they were built from. On new phrasings they
   dropped to 30% and caught none of the 5 new emergencies. Testing only on familiar data would have hidden this.
2. **The LLM generalises far better** (30% → 83%), including every new emergency phrasing.
3. **But the LLM alone isn't safe.** It missed an overdose that a simple rule catches. Emergency detection
   needs a deterministic layer in front of any model.
4. **Rules-first is the best design here:** the most accurate on both sets, no false emergencies, every emergency
   caught, and instant for familiar requests. The slow LLM is only used when the rules don't know the answer.
5. **Confirmation steps limit the damage of wrong actions.** All 4 wrong actions in the rules-first results
   are followed by a question ("Just to confirm…?", "Should I send the request?", "What day would work better?"),
   so nothing is cancelled or sent without the caller agreeing.
6. **Speed is the remaining blocker.** About 4.4 seconds on a laptop processor is too slow for a live call.
   A graphics card, a smaller model, or a hosted model would be needed.

## Limitations of this comparison

- 83 requests is a small test set, all written by the builder rather than taken from real calls.
- One small model (3 billion parameters) was tested. Larger models would likely do better, at the cost of speed.
- Some expected answers are debatable. For example, "I don't think I can come in on Tuesday" was labelled cancel;
  the LLM said reschedule, which is also reasonable.
