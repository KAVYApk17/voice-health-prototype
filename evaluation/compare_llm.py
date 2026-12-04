"""
Rules vs. LLM vs. hybrids: intent recognition comparison.

Run from the project folder:
    python evaluation/compare_llm.py             # rules + free local LLM (needs Ollama)
    python evaluation/compare_llm.py --dry-run   # rules only, no LLM

Uses the test requests in evaluation/test-cases.json:
  - dev:      53 requests the rules were built and tuned on
  - held_out: 30 new requests never used to tune the rules (the fair comparison)

Methods:
  - Rules:       the keyword rules (assistant/intent.py)
  - LLM:         a local model via Ollama (assistant/llm_intent.py)
  - Hybrid:      emergency rules first and final, the LLM for everything else
  - Rules-first: the rules when they're confident, the LLM only when they aren't

Saves per-request results to evaluation/results/llm-comparison-ollama.json.
"""

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from assistant import llm_intent  # noqa: E402
from assistant.intent import detect_intent  # noqa: E402

HERE = Path(__file__).resolve().parent

# Mistakes where the assistant would *do* something the caller didn't ask for
ACTIONS = {"appointment_cancel", "appointment_reschedule", "prescription_refill"}


def score(rows, method):
    correct = sum(r[method] == r["expected"] for r in rows)
    emergencies = [r for r in rows if r["expected"] == "emergency"]
    caught = sum(r[method] == "emergency" for r in emergencies)
    false_alarms = sum(r[method] == "emergency" and r["expected"] != "emergency" for r in rows)
    wrong_actions = sum(r[method] != r["expected"] and r[method] in ACTIONS for r in rows)
    return {
        "accuracy": f"{correct}/{len(rows)} ({round(100 * correct / len(rows))}%)",
        "emergencies": f"{caught}/{len(emergencies)}",
        "false_alarms": false_alarms,
        "wrong_actions": wrong_actions,
    }


def print_table(title, rows, methods):
    print(f"\n{title}")
    print(f"  {'Method':<12} {'Accuracy':<15} {'Emergencies caught':<19} {'False emergencies':<18} Wrong actions")
    for name, key in methods:
        s = score(rows, key)
        print(f"  {name:<12} {s['accuracy']:<15} {s['emergencies']:<19} {s['false_alarms']:<18} {s['wrong_actions']}")


def main():
    dry_run = "--dry-run" in sys.argv
    cases = json.loads((HERE / "test-cases.json").read_text(encoding="utf-8"))
    rows = [{"set": "dev", **c} for c in cases["dev"]] + [{"set": "held_out", **c} for c in cases["held_out"]]
    for row in rows:
        rules = detect_intent(row["text"])
        row["rules"], row["rules_confidence"] = rules["id"], rules["confidence"]

    dev = [r for r in rows if r["set"] == "dev"]
    held_out = [r for r in rows if r["set"] == "held_out"]

    if dry_run:
        print_table(f"DEV set ({len(dev)} requests the rules were tuned on)", dev, [("Rules", "rules")])
        print_table(f"HELD-OUT set ({len(held_out)} new requests)", held_out, [("Rules", "rules")])
        print("\n(dry run: no LLM calls made)")
        return

    print(f"LLM: {llm_intent.MODEL} via Ollama (free, runs on this computer)")
    try:
        llm_intent.classify("I need to see a doctor")  # warm-up: loads the model into memory
    except llm_intent.LLMError as err:
        sys.exit(f"\nCan't run the LLM: {err}")

    for i, row in enumerate(rows, 1):
        try:
            out = llm_intent.classify(row["text"])
            row.update(llm=out["id"], reason=out["reason"], latency_ms=out["latency_ms"])
        except llm_intent.LLMError as err:
            row.update(llm="ERROR", error=str(err))
        llm = row["rules"] if row["llm"] == "ERROR" else row["llm"]

        # The same decisions as llm_intent.hybrid() and llm_intent.rules_first(),
        # made from the answers already collected (so the LLM runs once per request)
        row["hybrid"] = "emergency" if row["rules"] == "emergency" else llm
        rules_confident = row["rules"] != "unknown" and row["rules_confidence"] >= llm_intent.RULES_CONFIDENT
        row["rules_first_used_llm"] = row["rules"] != "emergency" and not rules_confident
        row["rules_first"] = llm if row["rules_first_used_llm"] else row["rules"]
        print(f"\r  classified {i}/{len(rows)}", end="", flush=True)
    print()

    methods = [("Rules", "rules"), ("LLM", "llm"), ("Hybrid", "hybrid"), ("Rules-first", "rules_first")]
    print_table(f"DEV set ({len(dev)} requests the rules were tuned on)", dev, methods)
    print_table(f"HELD-OUT set ({len(held_out)} new requests)", held_out, methods)

    times = [r["latency_ms"] for r in rows if "latency_ms" in r]
    if times:
        p95 = sorted(times)[int(len(times) * 0.95)]
        print(f"\nLLM time per request: median {statistics.median(times):.0f} ms, "
              f"95th percentile {p95} ms (rules: under 1 ms)")
    print("LLM cost: $0 (runs locally)")
    for name, subset in (("dev", dev), ("held-out", held_out)):
        used = sum(r["rules_first_used_llm"] for r in subset)
        print(f"Rules-first asked the LLM for {used}/{len(subset)} {name} requests")
    errors = [r for r in rows if r["llm"] == "ERROR"]
    if errors:
        print(f"LLM errors: {len(errors)} (first: {errors[0]['error']})")

    print("\nMisses (any method):")
    for r in rows:
        if any(r[m] != r["expected"] for _, m in methods):
            print(f'  [{r["set"]}] "{r["text"]}"')
            print(f'     expected {r["expected"]} | rules {r["rules"]} | LLM {r["llm"]} | '
                  f'hybrid {r["hybrid"]} | rules-first {r["rules_first"]}'
                  + (f'\n     LLM reason: "{r["reason"]}"' if r.get("reason") else ""))

    out_file = HERE / "results" / "llm-comparison-ollama.json"
    out_file.parent.mkdir(exist_ok=True)
    out_file.write_text(json.dumps({"model": llm_intent.MODEL, "results": rows}, indent=2), encoding="utf-8")
    print(f"\nPer-request results saved to {out_file.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
