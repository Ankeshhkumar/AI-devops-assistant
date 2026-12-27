
import json
import re

from services.ai_service import client, MODEL_NAME
from services.rag.retriever import search_documents


def sanitize_evidence(value):
    """
    Remove common credential patterns before sending
    diagnostic evidence to the external LLM.
    """

    if not isinstance(value, str):
        value = str(value)

    patterns = [
        r"(?i)(password\s*[:=]\s*)\S+",
        r"(?i)(api[_-]?key\s*[:=]\s*)\S+",
        r"(?i)(token\s*[:=]\s*)\S+",
        r"(?i)(authorization\s*[:=]\s*)\S+",
        r"(?i)(secret\s*[:=]\s*)\S+",
    ]

    for pattern in patterns:
        value = re.sub(pattern, r"\1[REDACTED]", value)

    return value[:12000]


def reason_about_kubernetes_issue(payload=None):
    """
    Analyze Kubernetes diagnostic evidence using
    the existing OpenRouter LLM and RAG knowledge base.

    This agent is read-only. It does not execute commands
    or modify Kubernetes resources.
    """

    payload = payload or {}

    resource_name = payload.get("resource_name")
    namespace = payload.get("namespace", "default")
    resource_type = payload.get("resource_type", "pod")

    if not resource_name:
        raise ValueError("resource_name is required")

    findings = payload.get("findings", [])
    evidence = payload.get("evidence", [])

    if not isinstance(findings, list):
        raise ValueError("findings must be a list")

    if not isinstance(evidence, list):
        raise ValueError("evidence must be a list")

    safe_findings = [
        sanitize_evidence(item)
        for item in findings
    ]

    safe_evidence = [
        sanitize_evidence(item)
        for item in evidence
    ]

    diagnostic_context = f"""
Kubernetes resource:
Name: {resource_name}
Namespace: {namespace}
Resource type: {resource_type}

Diagnostic findings:
{json.dumps(safe_findings, indent=2)}

Diagnostic evidence:
{json.dumps(safe_evidence, indent=2)}
"""

    # Retrieve relevant DevOps knowledge.
    search_query = (
        f"Kubernetes troubleshooting for {resource_type} "
        f"{resource_name}. "
        f"Findings: {' '.join(safe_findings)}"
    )

    retrieved_chunks = search_documents(
        search_query,
        top_k=3
    )

    sources = []

    knowledge_evidence = []

    for index, chunk in enumerate(retrieved_chunks, start=1):

        sources.append({
            "citation": index,
            "title": chunk["title"],
            "section": chunk["section"],
            "source_file": chunk["source_file"],
            "source_urls": chunk["source_urls"],
            "similarity": chunk["similarity"],
        })

        knowledge_evidence.append({
            "citation": index,
            "title": chunk["title"],
            "section": chunk["section"],
            "content": sanitize_evidence(chunk["content"]),
            "similarity": chunk["similarity"],
        })

    system_prompt = """
You are an AI Kubernetes troubleshooting reasoning agent.

Analyze the supplied diagnostic evidence and retrieved
knowledge-base documents.

Return ONLY a valid JSON object with these fields:

{
  "likely_root_cause": "Most likely explanation",
  "explanation": "Technical explanation",
  "recommended_actions": [
    "Specific recommended troubleshooting action"
  ],
  "risk_level": "LOW, MEDIUM, or HIGH",
  "confidence": 0.0,
  "evidence_citations": [1]
}

Rules:
1. Never claim a possible cause is confirmed.
2. Use diagnostic evidence and retrieved knowledge only.
3. Do not invent commands, events, or system conditions.
4. If evidence is insufficient, clearly state that.
5. Do not recommend destructive or automatic actions.
6. Do not execute commands or modify infrastructure.
7. Recommendations must require human review.
8. Confidence must be between 0.0 and 1.0.
9. Use citation numbers from retrieved knowledge.
10. Return valid JSON only.
"""

    user_prompt = f"""
Analyze this Kubernetes issue.

DIAGNOSTIC INFORMATION:
{diagnostic_context}

RETRIEVED KNOWLEDGE-BASE DOCUMENTS:
{json.dumps(knowledge_evidence, indent=2)}

Identify the likely root cause and recommend safe
troubleshooting actions.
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
                "content": user_prompt,
            },
        ],
        temperature=0.1,
        max_tokens=1500,
        extra_body={
            "reasoning": {"effort": "none"}
        },
    )

    answer = response.choices[0].message.content

    if not answer:
        raise RuntimeError(
            "OpenRouter returned an empty reasoning response"
        )

    # Parse the model's JSON response.
    try:
        result = json.loads(answer.strip())

    except json.JSONDecodeError:
        raise RuntimeError(
            "Reasoning model did not return valid JSON"
        )

    required_fields = [
        "likely_root_cause",
        "explanation",
        "recommended_actions",
        "risk_level",
        "confidence",
        "evidence_citations",
    ]

    for field in required_fields:
        if field not in result:
            raise RuntimeError(
                f"Reasoning response missing field: {field}"
            )

    if not isinstance(result["recommended_actions"], list):
        raise RuntimeError(
            "recommended_actions must be a list"
        )

    if not isinstance(result["evidence_citations"], list):
        raise RuntimeError(
            "evidence_citations must be a list"
        )

    if not isinstance(result["confidence"], (int, float)):
        raise RuntimeError(
            "confidence must be numeric"
        )

    if not 0 <= result["confidence"] <= 1:
        raise RuntimeError(
            "confidence must be between 0 and 1"
        )

    if result["risk_level"] not in ("LOW", "MEDIUM", "HIGH"):
        raise RuntimeError(
            "Invalid risk_level returned by reasoning model"
        )

    valid_citations = {
        source["citation"]
        for source in sources
    }

    if not set(result["evidence_citations"]).issubset(valid_citations):
        raise RuntimeError(
            "Reasoning response contains invalid evidence citations"
        )

    return {
        "resource_name": resource_name,
        "namespace": namespace,
        "resource_type": resource_type,
        "reasoning": result,
        "sources": sources,
        "human_approval_required": True,
        "remediation_executed": False,
    }

