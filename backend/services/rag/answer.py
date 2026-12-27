from services.ai_service import client, MODEL_NAME


def generate_rag_answer(question: str, retrieved_chunks: list):
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not retrieved_chunks:
        return {
            "answer": "I could not find relevant information in the knowledge base.",
            "sources": [],
        }

    evidence = []
    sources = []

    for index, chunk in enumerate(retrieved_chunks, start=1):
        source = {
            "citation": index,
            "title": chunk["title"],
            "section": chunk["section"],
            "source_file": chunk["source_file"],
            "source_urls": chunk["source_urls"],
            "similarity": chunk["similarity"],
        }

        sources.append(source)

        evidence.append(
            f"""
[SOURCE {index}]
Title: {chunk['title']}
Section: {chunk['section']}
Category: {chunk['category']}
Similarity: {chunk['similarity']}
Content:
{chunk['content']}
"""
        )

    context = "\n".join(evidence)

    system_prompt = """
You are an evidence-grounded DevOps troubleshooting assistant.

Answer the user's question using ONLY the supplied knowledge-base evidence.

Rules:
1. Do not invent technical facts or unsupported commands.
2. Cite supporting evidence using [1], [2], etc.
3. If the evidence is insufficient, explicitly say so.
4. Clearly distinguish documented facts from reasonable suggestions.
5. Never claim that a possible cause is a confirmed root cause.
6. Give practical troubleshooting steps when supported by evidence.
7. Do not fabricate source URLs or references.
8. Keep the answer clear and technically accurate.
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": f"""
User question:
{question}

Retrieved knowledge-base evidence:
{context}

Provide an evidence-grounded answer with citations.
""",
            },
        ],
        temperature=0.1,
        max_tokens=1200,
        extra_body={
            "reasoning": {"effort": "none"}
        },
    )

    answer = response.choices[0].message.content

    if not answer:
        raise RuntimeError("OpenRouter returned an empty RAG response.")

    return {
        "answer": answer.strip(),
        "sources": sources,
    }
