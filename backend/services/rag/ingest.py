import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastembed import TextEmbedding


BACKEND_DIR = Path(__file__).resolve().parents[2]
DOCUMENTS_DIR = BACKEND_DIR / "knowledge_base" / "documents"
DATABASE_PATH = BACKEND_DIR / "knowledge_base" / "index" / "rag.db"

MODEL_NAME = "BAAI/bge-small-en-v1.5"
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150


def parse_document(path):
    text = path.read_text(encoding="utf-8")

    metadata = {
        "title": path.stem,
        "category": "General",
        "document_type": "technical_document",
        "source_urls": [],
    }

    # Read basic YAML-style frontmatter without requiring PyYAML.
    if text.startswith("---"):
        parts = text.split("---", 2)

        if len(parts) == 3:
            frontmatter = parts[1]
            text = parts[2].strip()

            for line in frontmatter.splitlines():
                key, separator, value = line.partition(":")

                if not separator:
                    continue

                key = key.strip()
                value = value.strip().strip('"').strip("'")

                if key == "source_urls":
                    continue

                if key in metadata:
                    metadata[key] = value

                if key == "title":
                    metadata["title"] = value

            metadata["source_urls"] = re.findall(
                r"^\s*-\s*(https?://\S+)\s*$",
                frontmatter,
                re.MULTILINE,
            )

    return metadata, text


def split_into_chunks(text):
    sections = re.split(r"(?m)^##\s+", text)
    chunks = []

    for section in sections:
        section = section.strip()

        if not section:
            continue

        lines = section.splitlines()
        section_title = lines[0].strip()
        section_content = "\n".join(lines[1:]).strip()

        if not section_content:
            section_content = section_title

        content = f"Section: {section_title}\n\n{section_content}"

        start = 0

        while start < len(content):
            end = start + CHUNK_SIZE
            chunk = content[start:end].strip()

            if chunk:
                chunks.append({
                    "section": section_title,
                    "content": chunk,
                })

            if end >= len(content):
                break

            start = end - CHUNK_OVERLAP

    return chunks


def create_database():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                chunk_id TEXT PRIMARY KEY,
                source_file TEXT NOT NULL,
                title TEXT,
                category TEXT,
                section TEXT,
                document_type TEXT,
                source_urls TEXT,
                content TEXT NOT NULL,
                embedding TEXT NOT NULL,
                embedding_model TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.commit()


def ingest_documents():
    files = sorted(DOCUMENTS_DIR.glob("*.md"))

    if not files:
        print(f"No Markdown documents found in {DOCUMENTS_DIR}")
        return

    print(f"Loading embedding model: {MODEL_NAME}")
    model = TextEmbedding(model_name=MODEL_NAME)

    create_database()

    total_chunks = 0

    with sqlite3.connect(DATABASE_PATH) as connection:
        for path in files:
            print(f"\nProcessing: {path.name}")

            metadata, document_text = parse_document(path)
            chunks = split_into_chunks(document_text)

            if not chunks:
                print("No content chunks found. Skipping.")
                continue

            embeddings = list(
                model.embed([chunk["content"] for chunk in chunks])
            )

            # Replace previous chunks from this file during re-ingestion.
            connection.execute(
                "DELETE FROM chunks WHERE source_file = ?",
                (path.name,),
            )

            for chunk, embedding in zip(chunks, embeddings):
                content = chunk["content"]

                chunk_id = hashlib.sha256(
                    f"{path.name}:{chunk['section']}:{content}".encode("utf-8")
                ).hexdigest()

                connection.execute("""
                    INSERT INTO chunks (
                        chunk_id, source_file, title, category,
                        section, document_type, source_urls,
                        content, embedding, embedding_model, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    chunk_id,
                    path.name,
                    metadata["title"],
                    metadata["category"],
                    chunk["section"],
                    metadata["document_type"],
                    json.dumps(metadata["source_urls"]),
                    content,
                    json.dumps(embedding.tolist()),
                    MODEL_NAME,
                    datetime.now(timezone.utc).isoformat(),
                ))

                total_chunks += 1

            print(f"Created {len(chunks)} chunks.")

        connection.commit()

    print("\nIngestion completed.")
    print(f"Total chunks processed: {total_chunks}")
    print(f"Database: {DATABASE_PATH}")


if __name__ == "__main__":
    ingest_documents()
