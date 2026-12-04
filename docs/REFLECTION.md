# Reflection

## 1. What aspects of speech recognition were more challenging than expected?

**The transcript is a guess, not a record.** I expected speech recognition to be the "solved" part
and intent recognition to be the hard part. In practice, every later stage depends on a transcript that is often wrong.
The first live test came back as "to see doctor Manu", with the start of the sentence missing.
Was that a doctor's name, or "doctor now"? The system can't tell. Testing with speech-style text surfaced
mishearings like "re fill" (refill), "point meant" (appointment) and "subscription" (prescription).
Medication names like "lisinopril" are likely to be the worst of all, and they're the words that matter most.

**Confidence scores aren't dependable.** I planned to use the speech engine's confidence to decide when to ask again.
But Chrome reported 0% for a correct transcript, because it often doesn't score results when live transcription is on.
I couldn't build logic on a number the browser doesn't reliably give me.

**Turn-taking is its own problem.** When has the person finished speaking? If you start talking before the mic is live,
the first words are lost. When the assistant answers out loud, the mic can transcribe the assistant's own voice.
I had to pause the mic while it speaks, resume it afterwards, and let the user interrupt.

**Limited control over the engine.** The browser API only works in Chrome and Edge, needs an internet connection,
and sends the audio to the browser vendor's servers. That's a serious issue for health information.
The vocabulary hints I added (a grammar list of medical words) are ignored by most engines,
so I couldn't make it better at recognising medical terms.

## 2. How did you decide what intents to include, and how might you expand this?

**How I chose them.** I started from the two examples in the brief (request vs. inquiry) and the most common reasons
people call a clinic front desk: scheduling, prescriptions, and speaking to a nurse. I split intents by **what the system
has to do**, not by wording. Cancel and reschedule are separate because they lead to different actions,
even though people word them similarly. I added **Emergency** even though it wasn't asked for, because its cost of error is
completely different: a missed emergency is far worse than any other mistake. It's checked first and always wins.

**Testing added intents I hadn't planned.** "Yes", "no", "thanks" and "hello" only became intents after testing showed that
"Should I send the refill request?" → "yes" got the help menu. Some intents only appear once you look at real conversations,
not single requests.

**How I'd expand it in a real application.**
- **Start from real data.** Take a sample of real call transcripts, label why people called, and rank the reasons by volume.
  Likely additions: test results, billing and insurance, referrals, clinic hours and directions, and calls on behalf of a child or parent.
- **Extract details, not just intents.** Capture the date ("next Tuesday" turned into a real date), doctor, medication and patient,
  and ask for whatever is missing.
- **Replace keyword rules with a trained classifier or an LLM** once there's labelled data. Keep the emergency rules as a safety net that runs first.
- **Measure it.** Keep a labelled test set, track accuracy per intent, and see which intents get confused with each other.
- **Always offer a human.** Anything the system can't handle should go to a person, not into a loop.

## 3. What would you need to add to make this prototype production-ready?

- **Privacy and compliance:** HIPAA compliance, a business associate agreement with any speech or AI vendor,
  encryption, data retention rules, audit logs, and consent to record. The current browser API sends audio
  to a third party, so it can't be used with real patients.
- **Identity verification:** confirm who is calling (for example date of birth plus a code sent by text)
  before reading out any appointment or medication details.
- **Real integrations:** the scheduling system and health record (for example via FHIR) and pharmacy systems, in place of the demo record.
- **Phone support:** most patients will call by phone, not use a web page. Phone audio is lower quality and needs a speech model tuned for it.
- **A real conversation manager:** collect details over several turns, handle corrections ("no, I said Thursday"), and know when to give up and transfer.
- **Clinical safety review:** emergency handling written against approved triage protocols and reviewed by clinicians,
  with no medical advice and an always-available route to a person.
- **Inclusion and accessibility:** testing with different accents, older callers, people with speech impairments,
  and other languages (at least Spanish in the US), plus adjustable speaking speed and a "repeat that" option.
- **Reliability and monitoring:** fast responses (under about a second), a fallback when the speech service is down,
  dashboards for recognition and intent accuracy, and human review of failed calls.
- **A more natural voice:** neural text-to-speech, with proper control over how dates, times and numbers are read.

## 4. How does this hands-on experience change your understanding of voice AI complexity?

**A working demo is the easy 20%.** The full pipeline (mic → text → intent → reply → voice) worked within the first few steps.
My first version passed all of its own tests. But in a wider test of 49 new requests, it handled only about half of the realistic phrasings.
It also missed 4 of 9 emergencies. Tests I write myself reflect the way I phrase things, not the way patients do.

**Errors compound and are invisible.** A mishearing leads to the wrong intent, which leads to the wrong action. On a screen, users can see
what the system understood. With voice they can't, so the system has to say it back ("an appointment with Dr. Manu…")
and confirm before acting.

**Conversation is the product, not classification.** Much of the effort went into things that aren't "AI":
remembering the last question, turn-taking, interruptions, and what to do when unsure.

**In healthcare, safety shapes the design.** Asking an extra clarifying question costs a few seconds.
Missing "my chest hurts" could cost far more. That imbalance decided several design choices:
emergency checked first, confirmation before cancelling, a human always available.

**Most of production readiness is outside the model.** Privacy, identity checks, integrations, phone audio, accessibility
and monitoring are where most of the real work would be. I now see voice AI as a systems and safety problem
with an AI component, not an AI problem with some plumbing.
