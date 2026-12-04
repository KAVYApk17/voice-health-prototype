# Final reflection: how the parts fit together, and what it means for healthcare voice AI

## What surprised me most about how the core components work together

I expected to build four separate parts (speech recognition, intent recognition, response and text-to-speech)
and connect them in a line. What surprised me was how much they **depend on each other**.
Most problems started in one part and had to be fixed in another.

### Errors travel downstream without warning

Each part treats the output of the one before it as fact. In my first live test, the speech recognizer heard
**"to see doctor Manu"**. The intent part correctly labelled it an appointment request,
and the reply part confidently offered an appointment "with Dr. Manu". Each step did its job,
but nothing in the chain knew whether "Manu" was a real name or a mishearing of "now".

### The fix is rarely in the part that caused the problem

| Problem | Where it started | Where I fixed it |
|---|---|---|
| Mishearings ("re fill", "point meant") | Speech recognition | Intent recognition (a correction list before matching) |
| Possibly wrong names or details | Speech recognition | Response (say the detail back so the caller can correct it) |
| Uncertain intent | Intent recognition | Response (ask a clarifying question instead of acting) |
| Mic transcribing the assistant's own voice | Text-to-speech | The page's coordination code (pause the mic while speaking, then resume) |
| "911" read as "nine hundred eleven" | Response text | A separate spoken version of the text |
| "Yes" meant nothing on its own | Intent recognition | Response (remember the last question) |

So the quality of a voice assistant isn't the sum of its parts.
It depends on **how the parts handle each other's mistakes**.

### Confidence doesn't carry through the pipeline

The speech recognizer has a confidence score, and so does my intent recognizer, but they never meet.
Chrome reported 0% for a correct transcript, and my intent recognizer reported 100% on top of it.
A real system should combine them, so that a shaky transcript lowers the certainty of everything after it.
My prototype doesn't do this yet, and I wouldn't have noticed the gap without building it.

### Speaking and listening share one channel

Speech recognition and text-to-speech look independent in code, but they share the same room.
The assistant's voice becomes the next input unless you manage turn-taking carefully.
Voice is a **conversation in time**, not a series of separate requests and answers.

### The most important improvement wasn't about AI accuracy

Making sure "my chest hurts" is never missed wasn't solved by a smarter model.
It was solved by **order and priority**: emergency rules run first and always win, and the reply is a fixed, reviewed message.
In healthcare, the coordination logic around the AI matters as much as the AI itself.

## How this will influence my approach to voice technology in healthcare

### 1. Evaluate the whole pipeline, not each part separately

A vendor's word error rate on a standard benchmark says little about whether a patient can book an appointment.
I will measure end-to-end results:

- **Task completion:** did the caller get what they needed without a human?
- **Critical misses:** how often is an emergency or safety phrase missed? The target is zero, tested separately.
- **Wrong actions:** how often does the system *do* the wrong thing (cancel, refill), not just misunderstand?
- **Time to a human:** how quickly can a caller reach a person when the system fails?

### 2. Test with our patients' speech, not the demo's

My prototype passed all 28 of my own tests, then handled only about half of 49 new, realistic requests.
Tests written by the builder reflect the builder's phrasing. Before trusting any product, I would build a test set from
**real calls**: phone-quality audio, different accents, older adults, background noise, people speaking on behalf of a family member,
and medication names. A polished demo shows the easy part. The difficult cases are where the risk is.

### 3. Ask vendors harder questions

- Where does the audio go? Will you sign a business associate agreement (BAA)? Is our data used to train your models?
- Do you expose confidence scores and alternative transcriptions, and are they reliable?
- Can we add medical vocabulary (drug names, local doctors' names)?
- How do you handle negation ("I *don't* want to cancel"), corrections, and interruptions?
- Is emergency detection a separate safety layer, independent of the main model? Who reviewed it clinically?
- Can we see *why* the system chose an intent, so we can audit mistakes?

### 4. Design for the cost of mistakes, not the average case

Not all errors cost the same. I would set different rules for different actions:
- **Reading out information** (appointment times, medications) requires identity verification first.
- **Changing something** (cancel, refill) requires saying the details back and getting explicit confirmation.
- **Safety concerns** go straight to a fixed escalation path.
- **Anything uncertain** gets a clarifying question or a person, never a guess.

### 5. Start narrow, keep humans in the loop, then expand

I would start with two or three high-volume, low-risk tasks, such as appointment reminders and "when is my next appointment".
I would run it alongside staff first, with humans reviewing failed calls. Then I'd expand based on measured results, not on the demo.
Clinicians, front-desk staff and patients should help define the intents and review the responses,
because they know how real conversations go and where the risks are.

## In one sentence

Building this showed me that voice AI in healthcare is less about having an accurate model and more about **how the system behaves when a part is wrong**.
I will judge and build voice technology on that basis.
