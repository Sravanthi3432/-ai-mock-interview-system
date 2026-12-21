"""ChromaDB persistent vector store and embedding management."""

from datetime import datetime, timezone
import hashlib
import logging
import math
import re
from typing import Any
from uuid import uuid4

import chromadb
from fastapi import status
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.core.config import get_settings
from app.core.exceptions import AppError, ForbiddenError, NotFoundError
from app.rag.document_processor import TextChunk, split_markdown_into_chunks

logger = logging.getLogger(__name__)


def _hash_embed(text: str, dim: int = 256) -> list[float]:
    """Deterministic local normalized n-gram embedding for offline dev/test mode."""
    vec = [0.0] * dim
    tokens = re.findall(r"[a-zA-Z0-9_+#]+", text.lower())
    features: list[str] = list(tokens)
    for tok in tokens:
        if len(tok) >= 4:
            for i in range(len(tok) - 2):
                features.append(tok[i : i + 3])

    for feat in features:
        digest = hashlib.sha256(feat.encode("utf-8")).digest()
        bucket = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if (digest[4] % 2 == 0) else -1.0
        vec[bucket] += sign

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class ChromaVectorStore:
    """Manages ChromaDB collections, starter prep materials, user uploads, and similarity search."""

    def __init__(self) -> None:
        self._client: chromadb.PersistentClient | None = None
        self._seeded_collections: set[str] = set()

    def _get_client(self) -> chromadb.PersistentClient:
        if self._client is None:
            settings = get_settings()
            self._client = chromadb.PersistentClient(path=str(settings.chroma_path))
        return self._client

    def _get_collection(self):
        settings = get_settings()
        collection_name = "interview_prep_dev" if settings.use_mock_ai else "interview_prep_live"
        try:
            client = self._get_client()
            collection = client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            if collection_name not in self._seeded_collections:
                self._ensure_starter_materials(collection)
                self._seeded_collections.add(collection_name)
            return collection
        except AppError:
            raise
        except Exception as exc:
            logger.exception("Failed to initialize ChromaDB collection '%s': %s", collection_name, exc)
            raise AppError(
                "Vector knowledge base is currently unavailable.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            ) from exc

    def _embed_texts(self, texts: list[str], is_query: bool = False) -> list[list[float]]:
        settings = get_settings()
        if settings.use_mock_ai:
            return [_hash_embed(t) for t in texts]

        try:
            embedder = GoogleGenerativeAIEmbeddings(
                model=settings.GEMINI_EMBEDDING_MODEL,
                google_api_key=settings.GEMINI_API_KEY,
            )
            if is_query and len(texts) == 1:
                return [embedder.embed_query(texts[0])]
            return embedder.embed_documents(texts)
        except Exception as exc:
            logger.exception("Gemini embedding generation failed: %s", exc)
            raise AppError(
                "Embedding service is temporarily unavailable. Check your Gemini API configuration.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            ) from exc

    def _ensure_starter_materials(self, collection) -> None:
        settings = get_settings()
        existing = collection.get(where={"scope": "global"}, limit=1)
        if existing and existing.get("ids"):
            return

        kb_dir = settings.knowledge_base_path
        if not kb_dir.exists():
            return

        for md_file in sorted(kb_dir.glob("*.md")):
            text = md_file.read_text(encoding="utf-8")
            chunks = split_markdown_into_chunks(text)
            if not chunks:
                continue
            self._store_chunks(
                collection=collection,
                doc_id=f"kb_{md_file.stem}",
                file_name=md_file.name,
                chunks=chunks,
                scope="global",
                user_id=0,
            )

    def _store_chunks(
        self,
        collection,
        doc_id: str,
        file_name: str,
        chunks: list[TextChunk],
        scope: str,
        user_id: int,
    ) -> int:
        texts = [c.text for c in chunks]
        embeddings = self._embed_texts(texts, is_query=False)
        timestamp = datetime.now(timezone.utc).isoformat()

        ids = [f"{doc_id}_c{c.chunk_index}" for c in chunks]
        metadatas = [
            {
                "doc_id": doc_id,
                "file_name": file_name,
                "scope": scope,
                "user_id": str(user_id),
                "page": c.page if c.page is not None else 0,
                "chunk_index": c.chunk_index,
                "uploaded_at": timestamp,
            }
            for c in chunks
        ]
        try:
            collection.add(ids=ids, documents=texts, embeddings=embeddings, metadatas=metadatas)
        except Exception as exc:
            logger.exception("Failed to store chunks for doc '%s' in ChromaDB: %s", doc_id, exc)
            raise AppError(
                "Failed to index document chunks into vector store.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            ) from exc
        return len(chunks)

    def add_user_document(self, user_id: int, file_name: str, chunks: list[TextChunk]) -> tuple[str, int]:
        """Store chunks from a user-uploaded PDF in ChromaDB."""
        collection = self._get_collection()
        doc_id = f"u{user_id}_{uuid4().hex[:10]}"
        count = self._store_chunks(
            collection=collection,
            doc_id=doc_id,
            file_name=file_name,
            chunks=chunks,
            scope="user",
            user_id=user_id,
        )
        return doc_id, count

    def list_accessible_documents(self, user_id: int) -> list[dict[str, Any]]:
        """List global knowledge-base materials and user-uploaded PDFs."""
        collection = self._get_collection()
        try:
            result = collection.get(
                where={"$or": [{"scope": "global"}, {"user_id": str(user_id)}]},
                include=["metadatas"],
            )
        except Exception as exc:
            logger.exception("Failed to list documents from ChromaDB for user %s: %s", user_id, exc)
            raise AppError(
                "Could not retrieve indexed documents.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            ) from exc

        grouped: dict[str, dict[str, Any]] = {}
        for meta in result.get("metadatas") or []:
            doc_id = meta.get("doc_id", "unknown")
            if doc_id not in grouped:
                grouped[doc_id] = {
                    "doc_id": doc_id,
                    "file_name": meta.get("file_name", "document"),
                    "scope": meta.get("scope", "global"),
                    "chunk_count": 0,
                    "uploaded_at": meta.get("uploaded_at"),
                }
            grouped[doc_id]["chunk_count"] += 1

        return sorted(
            grouped.values(),
            key=lambda d: (0 if d["scope"] == "user" else 1, d["file_name"]),
        )

    def delete_user_document(self, user_id: int, doc_id: str) -> None:
        """Delete a user-uploaded document's chunks from ChromaDB with ownership checks."""
        collection = self._get_collection()
        try:
            existing = collection.get(where={"doc_id": doc_id}, include=["metadatas"])
        except Exception as exc:
            logger.exception("Failed to look up RAG document '%s': %s", doc_id, exc)
            raise AppError(
                "Failed to access vector store.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            ) from exc

        ids = existing.get("ids") or []
        metas = existing.get("metadatas") or []
        if not ids:
            raise NotFoundError("Document not found in knowledge base.")

        first_meta = metas[0]
        if first_meta.get("scope") == "global":
            raise ForbiddenError("Built-in starter preparation guides cannot be deleted.")
        if first_meta.get("user_id") != str(user_id):
            raise ForbiddenError("You do not have permission to delete this document.")

        try:
            collection.delete(where={"$and": [{"doc_id": doc_id}, {"user_id": str(user_id)}]})
        except Exception as exc:
            logger.exception("Failed to delete RAG document '%s' from ChromaDB: %s", doc_id, exc)
            raise AppError(
                "Failed to remove document from knowledge base.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            ) from exc

    def query_relevant_chunks(self, user_id: int, question: str, top_k: int = 4) -> list[dict[str, Any]]:
        """Retrieve top-k relevant chunks, prioritizing user-uploaded documents."""
        collection = self._get_collection()
        query_vec = self._embed_texts([question], is_query=True)[0]

        results: list[dict[str, Any]] = []
        for scope_name, where_clause, priority_boost in [
            ("user", {"$and": [{"scope": "user"}, {"user_id": str(user_id)}]}, 0.08),
            ("global", {"scope": "global"}, 0.0),
        ]:
            try:
                scope_existing = collection.get(where=where_clause, include=[])
                available = len(scope_existing.get("ids") or [])
                if available == 0:
                    continue

                res = collection.query(
                    query_embeddings=[query_vec],
                    n_results=min(top_k, available),
                    where=where_clause,
                    include=["documents", "metadatas", "distances"],
                )
            except Exception as exc:
                logger.exception(
                    "ChromaDB query failed for scope='%s' user_id=%s: %s",
                    scope_name,
                    user_id,
                    exc,
                )
                raise AppError(
                    "Failed to search knowledge base documents.",
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                ) from exc

            docs = (res.get("documents") or [[]])[0]
            metas = (res.get("metadatas") or [[]])[0]
            dists = (res.get("distances") or [[]])[0]

            for doc_text, meta, dist in zip(docs, metas, dists):
                similarity = max(0.0, 1.0 - float(dist))
                results.append(
                    {
                        "text": doc_text,
                        "file_name": meta.get("file_name", "document"),
                        "scope": meta.get("scope", "global"),
                        "page": meta.get("page") or None,
                        "similarity": similarity,
                        "rank_score": similarity + priority_boost,
                    }
                )

        results.sort(key=lambda r: r["rank_score"], reverse=True)
        return results[:top_k]


vector_store = ChromaVectorStore()
