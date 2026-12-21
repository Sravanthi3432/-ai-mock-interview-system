# AI Mock Interview System

A full-stack, SaaS-style **AI Mock Interview Platform** built with **FastAPI, SQLAlchemy, MySQL, Bootstrap 5, Google Gemini, LangChain, and ChromaDB**. Candidates can practice role-specific Technical, Coding, HR, and Mixed interviews, receive strict rubric-based AI evaluations, analyze PDF resumes for personalized questions, query a RAG interview preparation chatbot, and track performance trends over time.

---

## Key Features

- **JWT Authentication & Strict Isolation:** Registration, login, logout (token revocation), bcrypt password hashing, and per-user data ownership checks across all private routes.
- **Dashboard & Analytics:** Total/completed interviews, average & best scores, Chart.js performance trend graphs, recent history, and quick profile summary.
- **Configurable Mock Interviews:** 6 job roles (`Python Developer`, `Java Developer`, `SQL Developer`, `Frontend Developer`, `Backend Developer`, `Full Stack Developer`), 3 difficulty levels, 4 interview types, 3–10 questions, and optional resume personalization.
- **Interactive Session Workspace:** One question at a time, live session timer, progress bar, Previous / Save & Next / End Interview controls, and coding monospace mode.
- **Strict AI Answer Evaluator:** Scores out of 10 across 5 rubric criteria (Technical Correctness, Relevance, Conceptual Understanding, Completeness, Clarity), positive feedback, missing points, correct explanation, and improved answer.
- **AI Resume Analyzer:** PDF validation & extraction (`pypdf`), structured extraction (name, skills, education, projects, experience), and one-click personalized interview creation.
- **LangChain + ChromaDB RAG Assistant:** Pre-seeded starter interview guides + user PDF uploads, chunked with `RecursiveCharacterTextSplitter`, stored in persistent ChromaDB, and answered strictly from retrieved sources with explicit insufficiency notices.
- **Performance Reports & History Comparison:** Saved MySQL reports with strong/weak topics, improvement suggestions, and cross-interview comparison charts.

---

## Technology Stack

- **Backend:** Python 3.11+ (verified on Python 3.14.6), FastAPI, Pydantic v2, SQLAlchemy 2.0, Uvicorn
- **Database:** MySQL 8.x (`PyMySQL`), with optional SQLite local dev/test override
- **AI & RAG:** Google Gemini API (`google-genai`), LangChain (`langchain`, `langchain-text-splitters`, `langchain-google-genai`), ChromaDB, `pypdf`
- **Frontend:** HTML5, CSS3, Bootstrap 5.3, Bootstrap Icons, Vanilla ES6 Modules, Chart.js
- **Testing & Docs:** Pytest, HTTPX, Swagger/OpenAPI (`/docs`), Postman Collection

---

## Quick Setup Instructions

### 1. Clone & Create Virtual Environment
```powershell
cd ai-mock-interview-system
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Configure MySQL Database
Run in MySQL Workbench or MySQL CLI:
```sql
CREATE DATABASE IF NOT EXISTS ai_mock_interview
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and update your values:
```powershell
Copy-Item .env.example .env
```
Key variables in `.env`:
- `SECRET_KEY`: Long random secret (minimum 32 characters).
- `DATABASE_URL`: `mysql+pymysql://root:your_password@localhost:3306/ai_mock_interview` *(or `sqlite:///./data/dev_local.db` for quick local runs without MySQL)*.
- `GEMINI_API_KEY`: Your Google Gemini API key from Google AI Studio.
- `AI_MOCK_MODE`: `false` when using a real `GEMINI_API_KEY`; set `true` for offline demo/testing without API calls.

### 4. Start the Application
```powershell
python run.py
```
Then open in your browser:
- **Web App (Landing Page):** http://127.0.0.1:8000/
- **Interactive API Docs (Swagger UI):** http://127.0.0.1:8000/docs
- **Health Check:** http://127.0.0.1:8000/api/health

### 5. Run Automated Tests
```powershell
python -m pytest
```

---

## Documentation Index

- [Architecture & Data Flow](docs/architecture.md)
- [Database Schema & ER Diagram](docs/database_schema.md)
- [API Documentation](docs/api_documentation.md) & [Postman Collection](docs/postman_collection.json)
- [Testing Guide](docs/testing_guide.md)
- [GitHub Upload, Deployment & Demo Checklist](docs/deployment_and_github.md)
- [Academic Viva & Portfolio Interview Guide](docs/interview_explanation.md)
