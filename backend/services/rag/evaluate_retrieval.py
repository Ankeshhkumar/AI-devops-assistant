import json
from pathlib import Path

from services.rag.retriever import search_documents


DATASET_PATH = Path("knowledge_base/evaluation/questions.json")
TOP_K = 3


def normalize(text):
    return text.lower().strip()


def evaluate():
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    questions = dataset["questions"]

    section_hits = 0
    keyword_scores = []
    reciprocal_ranks = []

    print("\n========== RAG RETRIEVAL EVALUATION ==========\n")

    for item in questions:
        question_id = item["id"]
        question = item["question"]
        expected_section = normalize(item["expected_section"])
        expected_keywords = item["expected_keywords"]

        results = search_documents(question, top_k=TOP_K)

        retrieved_sections = [
            normalize(chunk["section"]) for chunk in results
        ]

        retrieved_content = " ".join(
            chunk["content"] for chunk in results
        ).lower()

        # Check whether the expected section was retrieved
        matching_ranks = [
            index + 1
            for index, section in enumerate(retrieved_sections)
            if expected_section in section
        ]

        if matching_ranks:
            section_hits += 1
            reciprocal_ranks.append(1 / matching_ranks[0])
        else:
            reciprocal_ranks.append(0)

        # Check expected keyword coverage
        matched_keywords = [
            keyword for keyword in expected_keywords
            if keyword.lower() in retrieved_content
        ]

        keyword_score = (
            len(matched_keywords) / len(expected_keywords)
            if expected_keywords else 0
        )

        keyword_scores.append(keyword_score)
        
        missing_keywords = [
            keyword for keyword in expected_keywords
            if keyword.lower() not in retrieved_content
        ]

        print(f"Matched keywords: {matched_keywords}")
        print(f"Missing keywords: {missing_keywords}")

        status = "PASS" if matching_ranks else "MISS"

        print(f"Question {question_id}: {status}")
        print(f"Question: {question}")
        print(f"Expected section: {expected_section}")
        print(f"Retrieved sections: {retrieved_sections}")
        print(f"Keyword coverage: {keyword_score:.2%}")
        print("-" * 60)

    total = len(questions)

    section_hit_rate = section_hits / total if total else 0
    avg_keyword_coverage = (
        sum(keyword_scores) / total if total else 0
    )
    mrr = sum(reciprocal_ranks) / total if total else 0

    print("\n========== FINAL METRICS ==========")
    print(f"Total questions: {total}")
    print(f"Section hits @ {TOP_K}: {section_hits}/{total}")
    print(f"Section Hit Rate: {section_hit_rate:.2%}")
    print(f"Average Keyword Coverage: {avg_keyword_coverage:.2%}")
    print(f"Mean Reciprocal Rank (MRR): {mrr:.4f}")


if __name__ == "__main__":
    evaluate()

