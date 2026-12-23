"""Evaluate retrieval + abstention on held-out questions (data/heldout_questions.json).

Held-out questions were written after the corpus and were not used to build
or tune it. Metrics: top-1 runbook accuracy, Recall@3 (runbook level),
MRR, abstention accuracy on out-of-scope questions, false-answer rate.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from assistant import Assistant

def runbook_ranking(a, q):
    seen = []
    for _, c in a.search(q, k=20):
        if c["runbook_id"] not in seen:
            seen.append(c["runbook_id"])
    return seen

def main():
    a = Assistant()
    qs = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "heldout_questions.json")))
    in_scope = [x for x in qs if x["expected"]]
    oos = [x for x in qs if not x["expected"]]
    top1 = recall3 = mrr = answered = 0
    failures = []
    for x in in_scope:
        rank = runbook_ranking(a, x["question"])
        pos = rank.index(x["expected"]) + 1 if x["expected"] in rank else 99
        top1 += pos == 1; recall3 += pos <= 3; mrr += 1 / pos if pos < 99 else 0
        ans = a.answer(x["question"])
        answered += not ans["abstained"]
        if pos != 1 or ans["abstained"]:
            failures.append({"question": x["question"], "expected": x["expected"],
                             "retrieved_top3": rank[:3], "abstained": ans["abstained"],
                             "score": ans["score"]})
    abstained = sum(a.answer(x["question"])["abstained"] for x in oos)
    false_answers = [{"question": x["question"], "score": a.answer(x["question"])["score"],
                      "citations": a.answer(x["question"])["citations"]}
                     for x in oos if not a.answer(x["question"])["abstained"]]
    n = len(in_scope)
    report = {
        "heldout_in_scope": n, "heldout_out_of_scope": len(oos),
        "top1_accuracy": round(top1 / n, 3), "recall_at_3": round(recall3 / n, 3),
        "mrr": round(mrr / n, 3), "answered_in_scope_rate": round(answered / n, 3),
        "abstention_accuracy_out_of_scope": round(abstained / len(oos), 3) if oos else None,
        "failures": failures, "false_answers_out_of_scope": false_answers}
    out = os.path.join(os.path.dirname(__file__), "..", "docs", "evaluation_results.json")
    json.dump(report, open(out, "w"), indent=2)
    print(json.dumps({k: v for k, v in report.items() if k not in ("failures", "false_answers_out_of_scope")}, indent=2))
    print(f"failures: {len(failures)}; false answers OOS: {len(false_answers)}")
    for f in failures: print("FAIL", f)
    for f in false_answers: print("FALSE-ANSWER", f)
    return report

if __name__ == "__main__":
    main()
