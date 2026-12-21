"""RAG retrieval + grounded Gemini answer generation with strict insufficiency notice."""

import logging
import re

from app.ai.gemini_client import gemini_client
from app.rag.vector_store import vector_store
from app.schemas.rag import RagChatResponse, RagSourceCitation

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "what", "when", "where", "which", "who", "whom", "whose", "why", "how",
    "is", "are", "was", "were", "the", "and", "for", "with", "from", "that",
    "this", "about", "explain", "describe", "tell", "give", "does", "can", "you",
}

INSUFFICIENT_INFO_MESSAGE = (
    "The available knowledge base and uploaded documents do not contain sufficient information "
    "to answer this question accurately. Please upload a relevant study PDF or ask about topics "
    "covered in your indexed materials."
)


def _content_tokens(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z0-9_+#]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in _STOPWORDS}


def answer_with_rag(user_id: int, question: str, top_k: int = 4) -> RagChatResponse:
    """Retrieve relevant chunks from ChromaDB and generate a strictly grounded answer."""
    candidates = vector_store.query_relevant_chunks(user_id=user_id, question=question, top_k=top_k)

    q_tokens = _content_tokens(question)
    filtered: list[dict] = []
    for item in candidates:
        chunk_tokens = _content_tokens(item["text"])
        overlap = len(q_tokens & chunk_tokens)
        # Require meaningful similarity AND at least one overlapping domain term (or high vector similarity)
        if item["similarity"] >= 0.25 and (overlap >= 1 or item["similarity"] >= 0.55):
            filtered.append(item)

    if not filtered:
        return RagChatResponse(
            question=question,
            answer=INSUFFICIENT_INFO_MESSAGE,
            sufficient_context=False,
            sources=[],
        )

    sources = [
        RagSourceCitation(
            file_name=c["file_name"],
            scope=c["scope"],
            page=c["page"],
            excerpt=c["text"][:220] + ("..." if len(c["text"]) > 220 else ""),
            relevance_score=round(float(c["similarity"]), 3),
        )
        for c in filtered
    ]

    if not gemini_client.is_mock_mode:
        try:
            answer = _generate_grounded_gemini_answer(question, filtered)
            insufficient = "do not contain sufficient information" in answer.lower()
            return RagChatResponse(
                question=question,
                answer=answer,
                sufficient_context=not insufficient,
                sources=[] if insufficient else sources,
            )
        except Exception as exc:
            logger.warning("Gemini RAG generation failed (%s); using grounded extractive fallback.", exc)

    answer = _generate_extractive_answer(question, filtered)
    return RagChatResponse(
        question=question,
        answer=answer,
        sufficient_context=True,
        sources=sources,
    )


def _generate_grounded_gemini_answer(question: str, chunks: list[dict]) -> str:
    context_blocks = []
    for idx, ch in enumerate(chunks, start=1):
        page_info = f" (page {ch['page']})" if ch.get("page") else ""
        context_blocks.append(f"[Source {idx}: {ch['file_name']}{page_info}]\n{ch['text']}")

    context_text = "\n\n---\n\n".join(context_blocks)
    prompt = f"""You are a technical interview preparation assistant using Retrieval-Augmented Generation (RAG).
Answer the user's question STRICTLY using ONLY the retrieved context sources below.
Prioritize user-uploaded sources if present.
If the context does NOT contain enough information to answer the question reliably, respond with:
"The available documents do not contain sufficient information to answer this question."

Cite source filenames inline (e.g. [Source: filename]).

Retrieved Context:
{context_text}

User Question:
{question}
"""
    return gemini_client.generate_text(prompt, temperature=0.2)


def _generate_extractive_answer(question: str, chunks: list[dict]) -> str:
    q_tokens = _content_tokens(question)
    best_sentences: list[str] = []
    seen = set()

    for ch in chunks:
        sentences = re.split(r"(?<=[.!?])\s+|\n+", ch["text"])
        scored = []
        for sent in sentences:
            cleaned = sent.strip("-*# ")
            if len(cleaned) < 15:
                continue
            overlap = len(q_tokens & _content_tokens(cleaned))
            scored.append((overlap, cleaned, ch["file_name"]))
        scored.sort(key=lambda x: x[0], reverse=True)
        for overlap, sent_text, fname in scored[:2]:
            if overlap > 0 and sent_text not in seen:
                seen.add(sent_text)
                best_sentences.append(f"{sent_text} [{fname}]")

    if not best_sentences:
        top = chunks[0]
        return f"Based on your knowledge source ({top['file_name']}):\n{top['text']}"

    return "Based on your retrieved interview materials:\n\n" + "\n".join(f"- {s}" for s in best_sentences[:5])
