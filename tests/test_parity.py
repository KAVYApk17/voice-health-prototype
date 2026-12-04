"""
The browser brain (web/*.js) and the Python brain (assistant/*.py) must agree.

The web page uses the Python brain when server.py is running and the JavaScript
copy otherwise (e.g. on GitHub Pages). This test runs both on every test request
and checks they give the same intent, confidence and reply. Needs Node.js.
"""

import json
import shutil
import subprocess
import unittest
from pathlib import Path

from assistant.intent import detect_intent
from assistant.responses import build_response

ROOT = Path(__file__).parent.parent
CASES = json.loads((ROOT / "evaluation" / "test-cases.json").read_text(encoding="utf-8"))
TEXTS = [c["text"] for c in CASES["dev"] + CASES["held_out"]] + [
    "to see doctor Manu", "Can I book a dermatologist on Friday morning", "I'm running out of my pills",
    "I want to kill myself", "I need to cancel my appointment on Friday", "Can I move my appointment to next week",
]


def javascript_answers(texts):
    result = subprocess.run(
        ["node", str(ROOT / "tests" / "js_rules_cli.js")],
        input=json.dumps(texts), capture_output=True, text=True, encoding="utf-8", check=True,
    )
    return json.loads(result.stdout)


@unittest.skipUnless(shutil.which("node"), "Node.js not installed")
class TestParity(unittest.TestCase):
    def test_python_and_javascript_agree(self):
        for text, js in zip(TEXTS, javascript_answers(TEXTS)):
            py = detect_intent(text)
            with self.subTest(text=text):
                self.assertEqual(py["id"], js["id"])
                self.assertEqual(py["confidence"], js["confidence"])
                # JavaScript may put a narrow no-break space before AM/PM
                self.assertEqual(build_response(py, text, pick=0)["text"], js["reply"].replace(" ", " "))


if __name__ == "__main__":
    unittest.main()
