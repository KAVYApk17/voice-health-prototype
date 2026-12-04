"""Rule-based intent recognition: every request in evaluation/test-cases.json (dev set)."""

import json
import unittest
from pathlib import Path

from assistant.intent import detect_intent, normalize_text

CASES = json.loads((Path(__file__).parent.parent / "evaluation" / "test-cases.json").read_text(encoding="utf-8"))


class TestIntent(unittest.TestCase):
    def test_dev_cases(self):
        for case in CASES["dev"]:
            with self.subTest(text=case["text"]):
                self.assertEqual(detect_intent(case["text"])["id"], case["expected"])

    def test_speech_recognition_fixes(self):
        self.assertEqual(normalize_text("Re fill my subscription"), "refill my prescription")
        self.assertEqual(normalize_text("I need to see a dog."), "i need to see a doctor")
        self.assertEqual(normalize_text("cancel my point meant"), "cancel my appointment")

    def test_negation(self):
        self.assertEqual(detect_intent("I don't need an appointment anymore")["id"], "appointment_cancel")
        self.assertNotEqual(detect_intent("I don't want to cancel my appointment")["id"], "appointment_cancel")

    def test_emergency_wins_over_everything(self):
        self.assertEqual(detect_intent("I need to see a doctor, I think I'm having a heart attack")["id"], "emergency")


if __name__ == "__main__":
    unittest.main()
