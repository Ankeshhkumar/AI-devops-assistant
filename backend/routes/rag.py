
from fastapi import APIRouter, HTTPException

from models.rag import RAGRequest, RAGResponse
from services.rag.retriever import search_documents
from services.rag.answer import generate_rag_answer

router = APIRouter(prefix="/rag", tags=["RAG"])


@router.post("/ask", response_model=RAGResponse)
def ask_rag(request: RAGRequest):
    try:
        # Step 1: Retrieve relevant knowledge
        chunks = search_documents(request.question, top_k=3)

        # Step 2: Generate an evidence-grounded answer
        result = generate_rag_answer(request.question, chunks)

        return result

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        print(f"RAG API Error: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to process RAG request."
        )

