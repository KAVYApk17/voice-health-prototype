"""
LLM-based intent recognition with a free, local model (Ollama), and two hybrids.

    classify(text)     -> the LLM classifies the request
    hybrid(text)       -> the emergency rules are final; everything else goes to
                          the LLM; if the LLM call fails, the rules answer
    rules_first(text)  -> the rules answer when they're confident (instant);
                          the LLM only when they aren't (slow, but understands
                          new phrasing); the rules again if the LLM fails

All three return the same shape as intent.detect_intent(), so
responses.build_response() works with any of them.

No account, no API key, no cost, and the caller's words never leave the
computer. Uses only Python's standard library.

Setup (once):
    1. Install Ollama from https://ollama.com/download
    2. ollama pull qwen2.5:3b

Try it (from the project folder):
    python -m assistant.llm_intent "I need to see a dog"
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

from .intent import INTENTS as RULE_INTENTS, LABELS, detect_intent

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")

# Same intent IDs as the rules, so the replies work with either.
INTENT_IDS = [iid for iid, _label, _rules in RULE_INTENTS] + ["unknown"]

SYSTEM_PROMPT = """You classify what a caller wants from a healthcare clinic's voice assistant.

The input is a speech-recognition transcript of one thing the caller said. Transcripts often have no punctuation, missing first words, filler words, and misheard words ("see a dog" for "see a doctor", "re fill" for "refill", "point meant" for "appointment", "subscription" for "prescription"). Classify what the caller most likely meant.

Intents:
- emergency: anything suggesting a medical emergency or risk of harm: chest pain or pressure, trouble breathing, stroke signs, severe bleeding, unconsciousness, overdose, severe allergic reaction, seizures, high fever in a baby, suicidal thoughts or self-harm. When in doubt between emergency and anything else, choose emergency.
- appointment_request: wants a new appointment or to see a doctor, nurse practitioner, specialist or dentist, including vague symptoms with no emergency signs ("I'm not feeling well").
- appointment_inquiry: asks about an existing appointment (when, where, what time, whether they have one).
- appointment_cancel: wants to cancel an appointment or says they can't attend, including "I don't need my appointment anymore".
- appointment_reschedule: wants to move an existing appointment to another time or day.
- prescription_refill: wants more of a medication, or is running out.
- prescription_status: asks whether a prescription or refill is ready, sent, approved, or can be picked up.
- speak_to_staff: wants a nurse, a receptionist, or any real person.
- confirm: a bare yes or agreement ("yes please", "sure", "go ahead"), answering an earlier question.
- deny: a bare no or decline ("no thanks", "not now").
- thanks: thanks or goodbye.
- greeting: a greeting with no request.
- unknown: none of the above, including general clinic questions (hours, costs, insurance, sick notes) and unrelated topics.

Pay attention to negation: "I don't want to cancel my appointment" is not appointment_cancel.

Return the intent, how certain you are, and a short reason (under 15 words)."""

# Ollama forces the model's answer to match this JSON schema.
OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": INTENT_IDS},
        "certainty": {"type": "string", "enum": ["high", "medium", "low"]},
        "reason": {"type": "string"},
    },
    "required": ["intent", "certainty", "reason"],
}

# The model's stated certainty on the 0-1 scale the replies use
# (below 0.6 the assistant asks a clarifying question instead of acting).
CERTAINTY_SCORE = {"high": 0.95, "medium": 0.7, "low": 0.4}

# Rules-first trusts the rules at or above this confidence
RULES_CONFIDENT = 0.6


class LLMError(Exception):
    pass


def classify(text):
    """Classify one transcript with the local LLM."""
    body = json.dumps({
        "model": MODEL,
        "stream": False,
        "format": OUTPUT_SCHEMA,
        "options": {"temperature": 0},  # same input, same answer
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Transcript: {json.dumps(text)}"},
        ],
    }).encode()
    request = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat", data=body, headers={"Content-Type": "application/json"}
    )

    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.load(response)
    except urllib.error.HTTPError as err:
        if err.code == 404:
            raise LLMError(f'Model "{MODEL}" is not downloaded. Run: ollama pull {MODEL}') from err
        raise LLMError(f"Ollama error {err.code}: {err.read()[:200]!r}") from err
    except urllib.error.URLError as err:
        raise LLMError(f"Can't reach Ollama at {OLLAMA_URL}. Is it installed and running? ({err.reason})") from err
    latency_ms = round((time.perf_counter() - started) * 1000)

    answer = json.loads(data["message"]["content"])
    iid = answer.get("intent") if answer.get("intent") in INTENT_IDS else "unknown"
    return {
        "id": iid,
        "label": LABELS[iid],
        "confidence": CERTAINTY_SCORE.get(answer.get("certainty"), 0.4),
        "matches": [],
        "reason": answer.get("reason", ""),
        "latency_ms": latency_ms,
        "source": f"LLM ({MODEL})",
    }


def _llm_or_rules(text, rules):
    try:
        return classify(text)
    except LLMError as err:
        return {**rules, "source": "rules (LLM unavailable)", "error": str(err)}


def hybrid(text):
    """Emergency rules are final; otherwise the LLM; the rules again if the LLM fails."""
    rules = detect_intent(text)
    if rules["id"] == "emergency":
        return {**rules, "source": "rules (emergency)"}
    return _llm_or_rules(text, rules)


def rules_first(text):
    """
    The rules answer when they recognise the request confidently (instant);
    the LLM only when they don't. Emergency rules are always final.
    """
    rules = detect_intent(text)
    if rules["id"] == "emergency":
        return {**rules, "source": "rules (emergency)"}
    if rules["id"] != "unknown" and rules["confidence"] >= RULES_CONFIDENT:
        return {**rules, "source": "rules"}
    return _llm_or_rules(text, rules)


def is_available():
    """True if Ollama is running and the model is downloaded."""
    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=2) as response:
            names = [m["name"] for m in json.load(response).get("models", [])]
        return MODEL in names or f"{MODEL}:latest" in names
    except (urllib.error.URLError, OSError, ValueError):
        return False


if __name__ == "__main__":
    request_text = " ".join(sys.argv[1:]) or "I need to see a doctor"
    try:
        result = classify(request_text)
    except LLMError as err:
        sys.exit(f"Error: {err}")
    print(f'"{request_text}"')
    print(f"  intent:     {result['id']}")
    print(f"  confidence: {result['confidence']}")
    print(f"  reason:     {result['reason']}")
    print(f"  time:       {result['latency_ms']} ms  (model: {MODEL})")
