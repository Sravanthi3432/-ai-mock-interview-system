"""RAG document management and interview prep chatbot routes."""

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.api.deps import get_current_user
from app.models.user import User
from app.rag.document_processor import split_pdf_into_chunks
from app.rag.rag_chain import answer_with_rag
from app.rag.vector_store import vector_store
from app.schemas.auth import MessageResponse
from app.schemas.rag import RagChatRequest, RagChatResponse, RagDocumentInfo, RagUploadResponse
from app.utils.file_validator import validate_and_save_pdf

router = APIRouter(prefix="/rag", tags=["RAG Assistant"])


@router.get("/documents", response_model=list[RagDocumentInfo])
def list_rag_documents(
    current_user: User = Depends(get_current_user),
) -> list[RagDocumentInfo]:
    """List starter preparation guides and user-uploaded PDFs in ChromaDB."""
    docs = vector_store.list_accessible_documents(current_user.id)
    return [RagDocumentInfo(**d) for d in docs]


@router.post("/upload", response_model=RagUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_rag_pdf(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> RagUploadResponse:
    """Upload a study PDF, chunk it, embed it, and store in ChromaDB."""
    original_name, _saved_path, pdf_bytes = await validate_and_save_pdf(file, subfolder=f"rag/user_{current_user.id}")
    chunks = split_pdf_into_chunks(pdf_bytes)
    doc_id, count = vector_store.add_user_document(current_user.id, original_name, chunks)
    return RagUploadResponse(
        doc_id=doc_id,
        file_name=original_name,
        chunk_count=count,
        message=f"Indexed {count} chunks from '{original_name}' into ChromaDB.",
    )


@router.delete("/documents/{doc_id}", response_model=MessageResponse)
def delete_rag_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    """Delete a user-uploaded PDF document from ChromaDB."""
    vector_store.delete_user_document(current_user.id, doc_id)
    return MessageResponse(message="Document removed from knowledge base.")


@router.post("/chat", response_model=RagChatResponse)
def chat_with_rag(
    payload: RagChatRequest,
    current_user: User = Depends(get_current_user),
) -> RagChatResponse:
    """Answer technical interview questions grounded in ChromaDB documents."""
    return answer_with_rag(user_id=current_user.id, question=payload.question, top_k=payload.top_k)
