"""Small repeatable LLM-assisted smoke evaluation. Run from project root after setting .env."""
import json
from pathlib import Path
from app.graph.workflow import run_support_workflow
from app.agents.nodes import knowledge_base

CASES = json.loads((Path(__file__).parent / "golden_dataset.json").read_text(encoding="utf-8"))

def main():
    results = []
    for case in CASES:
        output = run_support_workflow(case["query"])
        retrieval = output.get("retrieval", {})
        row = {
            "query": case["query"],
            "expected_agent": case["expected_agent"],
            "actual_agent": output["agent"],
            "agent_correct": output["agent"] == case["expected_agent"],
            "expected_source": case.get("expected_source"),
            "source_found": (case.get("expected_source") is None or case["expected_source"] in output["sources"]),
            "retrieval_mode": retrieval.get("mode"),
            "retrieval_relevant": retrieval.get("relevant", False),
            "best_retrieval_score": retrieval.get("best_score", 0.0),
            "answer_nonempty": bool(output.get("answer", "").strip()),
        }
        results.append(row)
        print(json.dumps(row, ensure_ascii=False))
    n = len(results)
    summary = {
        "cases": n,
        "agent_accuracy": round(sum(x["agent_correct"] for x in results) / n, 3),
        "source_recall_on_cases_with_expected_source": round(
            sum(x["source_found"] for x in results if x["expected_source"] is not None) /
            max(1, sum(x["expected_source"] is not None for x in results)), 3),
        "nonempty_answer_rate": round(sum(x["answer_nonempty"] for x in results) / n, 3),
    }
    out = Path("eval/results.json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "results": results}, indent=2), encoding="utf-8")
    print("SUMMARY", json.dumps(summary))
    print(f"Saved: {out}")

if __name__ == "__main__":
    main()
