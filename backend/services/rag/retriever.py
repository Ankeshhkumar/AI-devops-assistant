import json
import os
import sqlite3
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding


BACKEND_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = Path(os.getenv(\n    "RAG_DATABASE_PATH",\n    str(BACKEND_DIR / "knowledge_base" / "index" / "rag.db"),\n))

MODEL_NAME = "BAAI/bge-small-en-v1.5"
MODEL_CACHE_DIR = os.getenv(
    "FASTEMBED_CACHE_DIR",
    str(Path.home() / ".cache" / "fastembed")
)

_embedding_model = None



def get_embedding_model():
    global _embedding_model

    if _embedding_model is None:
        print("Loading FastEmbed model...")
        _embedding_model = TextEmbedding(
            model_name=MODEL_NAME,
            cache_dir=MODEL_CACHE_DIR,
        )

    return _embedding_model



def cosine_similarity(vector_a, vector_b):
    vector_a = np.asarray(vector_a, dtype=np.float32)
    vector_b = np.asarray(vector_b, dtype=np.float32)

    denominator = np.linalg.norm(vector_a) * np.linalg.norm(vector_b)

    if denominator == 0:
        return 0.0

    return float(np.dot(vector_a, vector_b) / denominator)


def search_documents(query: str, top_k: int = 3):
    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k < 1 or top_k > 20:
        raise ValueError("top_k must be between 1 and 20.")

    if not DATABASE_PATH.exists():
        raise FileNotFoundError(
            f"RAG database not found: {DATABASE_PATH}"
        )

    model = get_embedding_model()

    query_embedding = list(model.query_embed([query.strip()]))[0]

    results = []

    with sqlite3.connect(DATABASE_PATH) as connection:
        rows = connection.execute("""
            SELECT
                chunk_id,
                source_file,
                title,
                category,
                section,
                document_type,
                source_urls,
                content,
                embedding
            FROM chunks
        """).fetchall()

    for row in rows:
        (
            chunk_id,
            source_file,
            title,
            category,
            section,
            document_type,
            source_urls,
            content,
            stored_embedding,
        ) = row

        document_embedding = json.loads(stored_embedding)

        score = cosine_similarity(
            query_embedding,
            document_embedding,
        )

        results.append({
            "chunk_id": chunk_id,
            "source_file": source_file,
            "title": title,
            "category": category,
            "section": section,
            "document_type": document_type,
            "source_urls": json.loads(source_urls),
            "content": content,
            "similarity": round(score, 4),
        })

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True,
    )

    return results[:top_k]


if __name__ == "__main__":
    question = "Why is my Kubernetes pod stuck in CrashLoopBackOff?"

    matches = search_documents(question, top_k=3)

    print("\nQuestion:", question)
    print("\nRetrieved documents:")

    for index, result in enumerate(matches, start=1):
        print(f"\n--- Result {index} ---")
        print("Title:", result["title"])
        print("Section:", result["section"])
        print("Similarity:", result["similarity"])
        print("Content:", result["content"])
        print("Sources:", result["source_urls"])
