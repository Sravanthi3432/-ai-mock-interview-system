# Project Interview & Viva Explanation Guide

## 1. Elevator Pitch (30 Seconds)
"I built the **AI Mock Interview System**, a full-stack SaaS web application using **FastAPI, SQLAlchemy, MySQL, Bootstrap 5, Google Gemini, LangChain, and ChromaDB**. Unlike a basic chatbot, it simulates a complete structured technical interview workflow—generating non-repeating role-specific questions, evaluating candidate answers strictly across a 5-point rubric, analyzing PDF resumes for personalized interviews, persisting performance reports in MySQL, and offering a grounded RAG study assistant."

## 2. Common Technical Questions & Strong Answers

### Why FastAPI + SQLAlchemy instead of Flask/Django?
- FastAPI gives native **Pydantic v2** request/response validation, automatic OpenAPI/Swagger documentation (`/docs`), async file-upload handling, and clean dependency injection (`Depends(get_db)`, `Depends(get_current_user)`).
- SQLAlchemy 2.0 ORM prevents SQL injection via parameterized queries and models all 8 tables with explicit foreign keys and cascade deletes.

### How do you prevent users from accessing each other's interviews or reports?
- Every private route extracts `current_user` from the signed JWT Bearer token.
- Service queries enforce `resource.user_id == current_user.id` and return `403 Forbidden` on mismatch.
- Logging out revokes the JWT's unique `jti` claim immediately.

### How does your AI evaluation avoid giving high scores to nonsense answers?
- The evaluation prompt explicitly instructs Gemini to grade strictly across 5 rubric criteria (`technical_correctness`, `relevance`, `conceptual_understanding`, `completeness`, `clarity`) and cap off-topic or empty answers at `0–2.5/10`.
- Even in offline `AI_MOCK_MODE`, our fallback evaluator computes token overlap against expected answers and criteria, ensuring irrelevant responses receive low scores (`<= 2.5/10`).

### How does your RAG pipeline prevent hallucinations?
- PDFs are parsed with `pypdf`, split into 750-character overlapping chunks via LangChain's `RecursiveCharacterTextSplitter`, and embedded into **ChromaDB** using cosine similarity.
- User-uploaded PDFs receive a relevance priority boost. If no chunks pass the similarity/keyword threshold, the system skips hallucinated generation and returns an explicit notice stating the available documents lack sufficient information.
