"""Replies: single requests, multi-turn conversations, and named doctors."""

import re
import unittest

from assistant.intent import detect_intent
from assistant.responses import RESPONSES, build_response, to_speech
from assistant.intent import INTENTS


def reply(text, **context):
    return build_response(detect_intent(text), text, pick=0, context=context)


def conversation(turns):
    """Run several turns, passing pending/misses along like the web page does."""
    pending, misses, r = None, 0, None
    for t in turns:
        intent = detect_intent(t)
        r = build_response(intent, t, pick=0, context={"pending": pending, "misses": misses})
        pending = r.get("pending")
        misses = misses + 1 if intent["id"] == "unknown" else 0
    return r["text"]


class TestReplies(unittest.TestCase):
    def test_every_intent_has_a_reply(self):
        for iid, _label, _rules in INTENTS:
            if iid not in ("confirm", "deny"):  # answered from context instead
                self.assertIn(iid, RESPONSES)

    def test_kinds(self):
        cases = {
            "I need to see a doctor": "answer",
            "When is my next appointment?": "answer",
            "Cancel my appointment": "answer",
            "I can't make my appointment tomorrow": "answer",
            "I have chest pain": "urgent",
            "I'm not feeling well": "clarify",
            "is there anything available on monday": "clarify",
            "What's the weather like": "fallback",
        }
        for text, kind in cases.items():
            with self.subTest(text=text):
                self.assertEqual(reply(text)["kind"], kind)

    def test_replies_are_speakable(self):
        for text in ["I need to see a doctor", "Can I book a dermatologist on Friday", "Refill my prescription",
                     "I'm running out of my blood pressure pills", "Talk to a nurse", "When is my next appointment"]:
            with self.subTest(text=text):
                r = reply(text)["text"]
                self.assertNotRegex(r, r"None|\{|\s{2}")          # no template leaks
                self.assertRegex(r, r"[?.!]$")                      # ends cleanly
                self.assertLessEqual(len(re.split(r"(?<!Dr)[.?!]\s", r)), 4)  # short enough to listen to

    def test_details_are_repeated_back(self):
        self.assertIn("with a dermatologist on Friday", reply("Can I book a dermatologist on Friday")["text"])
        self.assertIn("with Dr. Manu", reply("to see doctor Manu")["text"])
        for text in ["I need to see a doctor now", "I need to see the doctor about my knee", "I need to see a doctor. Doctor."]:
            self.assertNotRegex(reply(text)["text"], r"Dr\. (Now|About|Doctor)")

    def test_emergency_numbers(self):
        self.assertIn("911", reply("I have chest pain")["text"])
        self.assertIn("988", reply("I want to kill myself")["text"])
        self.assertEqual(to_speech("call 911 or text 988"), "call 9 1 1 or text 9 8 8")

    def test_conversations(self):
        cases = [
            (["Refill my prescription", "yes"], "sent the refill request"),
            (["Refill my prescription", "no"], "won't send it"),
            (["Cancel my appointment", "yes"], "is cancelled. Would you like to book"),
            (["Cancel my appointment", "yes", "yes"], "What day works best"),
            (["Cancel my appointment", "no thanks"], "keep your appointment"),
            (["When is my next appointment", "sure"], "send you a reminder"),
            (["is there anything available on monday", "yes"], "appointments on Monday"),
            (["yes"], "not sure what you're saying yes to"),
            (["what's the weather", "how about tomorrow"], "connect you with a member of staff"),
            (["what's the weather", "how about tomorrow", "yes"], "connecting you with a nurse"),
        ]
        for turns, expected in cases:
            with self.subTest(turns=turns):
                self.assertIn(expected, conversation(turns))


if __name__ == "__main__":
    unittest.main()
