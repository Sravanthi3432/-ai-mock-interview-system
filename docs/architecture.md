# Project Architecture

## Layered Modular Monolith

The **AI Mock Interview System** cleanly separates HTTP routing, business logic, AI orchestration, RAG indexing, persistence, and UI presentation:

1. **Frontend (`frontend/`)**: 12 HTML5/Bootstrap 5 pages powered by modular ES6 JavaScript (`api.js`, `layout.js`, and page-specific controllers). Communicates with FastAPI exclusively over `/api/v1/*` JSON/Multipart APIs using Bearer JWT tokens.
2. **API Transport Layer (`app/api/v1/`)**: FastAPI routers validating inputs with Pydantic v2 schemas, extracting the authenticated user via `get_current_user`, and returning standard HTTP status codes (`200`, `201`, `401`, `403`, `404`, `409`, `422`).
3. **Service Layer (`app/services/`)**: Enforces business rules, cross-entity orchestration, and strict ownership verification (`record.user_id == current_user.id`).
4. **AI Integration (`app/ai/`)**: Encapsulates `google-genai` prompts, JSON parsing, strict 5-dimension evaluation rubrics, and a safe deterministic fallback when `AI_MOCK_MODE=true` or `GEMINI_API_KEY` is unconfigured.
5. **RAG Engine (`app/rag/`)**: Extracts PDF text (`pypdf`), splits documents (`RecursiveCharacterTextSplitter`), generates embeddings (`GoogleGenerativeAIEmbeddings` in live mode; normalized n-gram hash vectors in mock mode), persists vectors in `ChromaDB`, and grounds answers strictly in retrieved chunks.
6. **Persistence (`app/models/`, `app/db/`)**: SQLAlchemy 2.0 ORM mapping 8 relational MySQL tables.

## System Architecture Diagram

```mermaid
flowchart TB
    Browser["Browser UI (12 Bootstrap 5 Pages + Chart.js)"] -->|HTTPS JSON / Multipart + JWT| FastAPI["FastAPI App (Uvicorn)"]
    FastAPI --> Auth["JWT Auth & Ownership Guard (app/api/deps.py)"]
    Auth --> Services["Service Layer (app/services/*)"]
    Services --> ORM["SQLAlchemy 2.0 ORM (app/models/*)"]
    ORM --> MySQL[("MySQL 8.x (8 Tables)")]
    Services --> AI["AI Modules (Question Gen, Evaluator, Resume Analyzer)"]
    AI --> Gemini["Google Gemini API (google-genai)"]
    Services --> RAG["RAG Chain & Document Processor (LangChain)"]
    RAG --> Chroma[("ChromaDB Persistent Store")]
    RAG --> Gemini
```

## Interview Lifecycle Sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as Frontend (JS)
    participant API as FastAPI Router
    participant AI as Gemini / AI Service
    participant DB as MySQL

    User->>UI: Configure Role, Difficulty, Type, Count
    UI->>API: POST /api/v1/interviews (Bearer JWT)
    API->>DB: Fetch recent questions to avoid repeats
    API->>AI: Generate non-repeating structured questions
    AI-->>API: Questions + Expected Answers + Criteria
    API->>DB: Persist Interview & InterviewQuestions
    API-->>UI: 201 Created (Session + Questions)
    loop For each question
        User->>UI: Write answer & click Next/Save
        UI->>API: POST /api/v1/interviews/{id}/answers
        API->>DB: Upsert UserAnswer
    end
    User->>UI: Click End Interview
    UI->>API: POST /api/v1/interviews/{id}/complete
    API->>AI: Evaluate all submitted answers strictly (/10)
    API->>DB: Save EvaluationResults & InterviewReport
    API-->>UI: Full Performance Report JSON
```
