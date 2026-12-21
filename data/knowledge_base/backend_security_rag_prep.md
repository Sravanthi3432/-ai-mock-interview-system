# Backend API, Security & RAG Architecture Guide

## REST API & Security Best Practices
- **Idempotency**: `GET`, `PUT`, and `DELETE` are idempotent HTTP methods (repeating the request leaves server state identical). `POST` is typically non-idempotent because it creates new resources.
- **JWT Authentication**: Stateless signed tokens (`HS256`/`RS256`) stored by clients and sent via `Authorization: Bearer <token>`. Combine short expiration times with a revocation/logout store or refresh rotation.
- **Preventing IDOR/BOLA**: Always enforce server-side ownership checks (`resource.user_id == current_user.id`) rather than trusting client-supplied IDs.

## Retrieval-Augmented Generation (RAG)
- **Pipeline**: Load documents -> split into overlapping chunks (`RecursiveCharacterTextSplitter`) -> generate vector embeddings -> store in a vector database (`ChromaDB`) -> retrieve top-k relevant chunks -> generate grounded LLM answers citing sources.
- **Grounding Principle**: If retrieved chunks lack sufficient evidence, the assistant must clearly state that the available documents do not contain enough information rather than hallucinating.
