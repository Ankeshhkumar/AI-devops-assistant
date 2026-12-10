
from pydantic import BaseModel, Field
from typing import List


class RAGRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=3,
        max_length=2000,
        description="DevOps question to search in the knowledge base"
    )


class RAGSource(BaseModel):
    citation: int
    title: str
    section: str
    source_file: str
    source_urls: List[str]
    similarity: float


class RAGResponse(BaseModel):
    answer: str
    sources: List[RAGSource]

