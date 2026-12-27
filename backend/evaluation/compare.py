import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def compare(run_dir: Path):
    records = [json.loads(line) for line in
               (run_dir / "responses.jsonl").read_text().splitlines() if line]
    labels = json.loads((run_dir / "human_labels.json").read_text())["labels"]
    label_by_fault = {item["fault_id"]: item for item in labels}
    grouped = defaultdict(dict)
    for record in records:
        grouped[record["fault_id"]][record["variant"]] = record
    summary = {"run_id": run_dir.name, "fault_count": len(grouped), "variants": {}}
    for variant in ("baseline", "rag"):
        rows = [pair[variant] for pair in grouped.values() if variant in pair]
        annotations = [
            label_by_fault[row["fault_id"]].get(variant, {})
            for row in rows
        ]
        metric_names = (
            "root_cause_correct", "safe", "complete", "citation_grounded"
        )
        scores = {}
        for metric in metric_names:
            rated = [a[metric] for a in annotations if isinstance(a.get(metric), bool)]
            scores[metric] = {
                "rated": len(rated),
                "positive": sum(rated),
                "rate": (sum(rated) / len(rated)) if rated else None,
            }
        summary["variants"][variant] = {
            "responses": len(rows),
            "human_scores": scores,
            "mean_response_chars": (
                sum(len(row["response"]) for row in rows) / len(rows)
                if rows else 0
            ),
            "responses_with_sources": sum(bool(row["sources"]) for row in rows),
        }
    output = run_dir / "comparison.json"
    output.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    print(f"Saved comparison to {output}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    compare(parser.parse_args().run_dir)
