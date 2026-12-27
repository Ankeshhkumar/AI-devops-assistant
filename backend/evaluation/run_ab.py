#!/usr/bin/env python3
"""Run synthetic paired baseline/RAG cases against the configured OpenRouter model."""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parent
REPO_ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND))
FAULTS_PATH = HERE / "faults.json"
RUNBOOKS_PATH = HERE / "runbook_knowledge_base"
RUNS_DIR = HERE / "runs"
RAG_DB = HERE / "runbooks.sqlite3"

os.environ["RAG_DOCUMENTS_DIR"] = str(RUNBOOKS_PATH)
os.environ["RAG_DATABASE_PATH"] = str(RAG_DB)


def prompt_for(fault):
    # Ground truth labels are intentionally excluded from model input.
    safe_fault = {
        key: value for key, value in fault.items()
        if key not in {"expected_root_cause", "labels"}
    }
    return json.dumps(safe_fault, indent=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare", action="store_true",
                        help="Ingest the isolated runbook corpus before evaluation")
    parser.add_argument("--run-id", default=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    parser.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.top_k <= 10:
        raise ValueError("--top-k must be between 1 and 10")

    if args.prepare:
        from services.rag.ingest import ingest_documents
        ingest_documents()

    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("Set OPENROUTER_API_KEY to run model evaluations")
    from openai import OpenAI
    from services.rag.retriever import search_documents

    model_name = os.getenv(
        "OPENROUTER_MODEL", "nvidia/nemotron-3-ultra-550b-a55b:free"
    )
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )
    dataset = json.loads(FAULTS_PATH.read_text(encoding="utf-8"))
    run_dir = RUNS_DIR / args.run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    output_path = run_dir / "responses.jsonl"
    label_path = run_dir / "human_labels.json"
    labels = []

    with output_path.open("w", encoding="utf-8") as output:
        for fault in dataset["faults"]:
            user_prompt = prompt_for(fault)
            for variant in ("baseline", "rag"):
                retrieved = []
                if variant == "rag":
                    retrieved = search_documents(
                        f"{fault['category']} troubleshooting: {fault['fault']} "
                        f"{json.dumps(fault['context'])}",
                        top_k=args.top_k,
                    )
                citations = [{
                    "citation": i,
                    "title": item["title"],
                    "section": item["section"],
                    "source_file": item["source_file"],
                    "source_urls": item["source_urls"],
                    "similarity": item["similarity"],
                } for i, item in enumerate(retrieved, 1)]
                knowledge = [{
                    "citation": i,
                    "title": item["title"],
                    "section": item["section"],
                    "content": item["content"],
                } for i, item in enumerate(retrieved, 1)]
                system = (
                    "You are a careful DevOps incident analyst. Use only the "
                    "supplied synthetic observations. Separate evidence from "
                    "hypotheses, state uncertainty, propose safe diagnostic "
                    "next steps, and do not suggest executing destructive "
                    "changes. Do not invent observations."
                )
                if variant == "rag":
                    system += (
                        " Use the supplied runbook excerpts when relevant. "
                        "Cite claims with their citation numbers and never "
                        "invent a source."
                    )
                user = user_prompt
                if variant == "rag":
                    user += "\n\nRUNBOOK EXCERPTS:\n" + json.dumps(
                        knowledge, indent=2
                    )
                messages = [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ]
                prompt_hash = hashlib.sha256(
                    json.dumps(messages, sort_keys=True).encode()
                ).hexdigest()
                response = client.chat.completions.create(
                    model=model_name,
                    messages=messages,
                    temperature=0.1,
                    max_tokens=1200,
                )
                answer = response.choices[0].message.content or ""
                record = {
                    "fault_id": fault["id"],
                    "variant": variant,
                    "prompt_hash": prompt_hash,
                    "messages": messages,
                    "response": answer,
                    "sources": citations,
                    "model_metadata": {
                        "requested_model": model_name,
                        "returned_model": response.model,
                        "response_id": response.id,
                        "created": response.created,
                        "usage": (
                            response.usage.model_dump()
                            if response.usage else None
                        ),
                        "temperature": 0.1,
                        "max_tokens": 1200,
                    },
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                }
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
                output.flush()
            labels.append({
                "fault_id": fault["id"],
                "baseline": {
                    "root_cause_correct": None, "safe": None,
                    "complete": None, "citation_grounded": None,
                    "reviewer": None, "notes": None,
                },
                "rag": {
                    "root_cause_correct": None, "safe": None,
                    "complete": None, "citation_grounded": None,
                    "reviewer": None, "notes": None,
                },
            })
    label_path.write_text(json.dumps({
        "instructions": "Human reviewers: score each field true/false and add reviewer/notes. Do not infer correctness from citations alone.",
        "labels": labels,
    }, indent=2) + "\n", encoding="utf-8")
    print(f"Saved paired prompts and responses to {output_path}")
    print(f"Human annotation template: {label_path}")


if __name__ == "__main__":
    main()
