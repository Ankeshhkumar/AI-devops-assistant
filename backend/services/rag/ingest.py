import hashlib
import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastembed import TextEmbedding

BACKEND_DIR = Path(__file__).resolve().parents[2]
DOCUMENTS_DIR = Path(os.getenv(
    "RAG_DOCUMENTS_DIR", str(BACKEND_DIR / "knowledge_base" / "documents")
))
DATABASE_PATH = Path(os.getenv(
    "RAG_DATABASE_PATH",
    str(BACKEND_DIR / "knowledge_base" / "index" / "rag.db"),
))
MODEL_NAME = "BAAI/bge-small-en-v1.5"
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150


def parse_document(path):
    text = path.read_text(encoding="utf-8")
    metadata = {
        "title": path.stem, "category": "General",
        "document_type": "technical_document", "source_urls": [],
    }
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            frontmatter, text = parts[1], parts[2].strip()
            for line in frontmatter.splitlines():
                key, separator, value = line.partition(":")
                if not separator:
                    continue
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key in metadata and key != "source_urls":
                    metadata[key] = value
            metadata["source_urls"] = re.findall(
                r"^\s*-\s*(https?://\S+)\s*$",
                frontmatter, re.MULTILINE,
            )
    return metadata, text


def split_into_chunks(text):
    chunks = []
    for section in re.split(r"(?m)^##\s+", text):
        section = section.strip()
        if not section:
            continue
        lines = section.splitlines()
        title = lines[0].strip()
        body = "\n".join(lines[1:]).strip() or title
        content = f"Section: {title}\n\n{body}"
        start = 0
        while start < len(content):
            end = start + CHUNK_SIZE
            chunk = content[start:end].strip()
            if chunk:
                chunks.append({"section": title, "content": chunk})
            if end >= len(content):
                break
            start = end - CHUNK_OVERLAP
    return chunks


def create_database():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                chunk_id TEXT PRIMARY KEY, source_file TEXT NOT NULL,
                title TEXT, category TEXT, section TEXT, document_type TEXT,
                source_urls TEXT, content TEXT NOT NULL, embedding TEXT NOT NULL,
                embedding_model TEXT NOT NULL, created_at TEXT NOT NULL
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
            print(f"Processing: {path.name}")
            metadata, document_text = parse_document(path)
            chunks = split_into_chunks(document_text)
            if not chunks:
                print("No content chunks found. Skipping.")
                continue
            embeddings = list(model.embed([chunk["content"] for chunk in chunks]))
            connection.execute(
                "DELETE FROM chunks WHERE source_file = ?", (path.name,)
            )
            for chunk, embedding in zip(chunks, embeddings):
                content = chunk["content"]
                chunk_id = hashlib.sha256(
                    f"{path.name}:{chunk['section']}:{content}".encode()
                ).hexdigest()
                connection.execute("""
                    INSERT INTO chunks (
                        chunk_id, source_file, title, category, section,
                        document_type, source_urls, content, embedding,
                        embedding_model, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    chunk_id, path.name, metadata["title"],
                    metadata["category"], chunk["section"],
                    metadata["document_type"],
                    json.dumps(metadata["source_urls"]), content,
                    json.dumps(embedding.tolist()), MODEL_NAME,
                    datetime.now(timezone.utc).isoformat(),
                ))
                total_chunks += 1
            print(f"Created {len(chunks)} chunks.")
        connection.commit()
    print(f"Ingestion completed: {total_chunks} chunks; database {DATABASE_PATH}")


if __name__ == "__main__":
    ingest_documents()
