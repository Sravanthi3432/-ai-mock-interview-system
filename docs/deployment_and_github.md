# GitHub Upload, Deployment & Demo Recording Guide

## 1. GitHub Upload Instructions

```powershell
cd C:\Users\mukka\.gemini\antigravity\scratch\ai-mock-interview-system
git init
git add .
git status   # Verify .env, .venv/, data/uploads/, data/chroma_db/ are NOT staged
git commit -m "feat: complete AI Mock Interview System with FastAPI, MySQL, Gemini, and ChromaDB RAG"
git branch -M main
git remote add origin https://github.com/<your-username>/ai-mock-interview-system.git
git push -u origin main
```

---

## 2. Production Deployment Instructions (Render / Railway / VPS)

1. **Provision MySQL Database** (e.g., AWS RDS, Railway MySQL, or Aiven MySQL) and create database `ai_mock_interview`.
2. **Set Environment Variables** on your hosting platform:
   - `APP_ENV=production`
   - `DEBUG=false`
   - `SECRET_KEY=<32+ char cryptographically random string>`
   - `DATABASE_URL=mysql+pymysql://<user>:<password>@<host>:3306/ai_mock_interview`
   - `GEMINI_API_KEY=<your-google-gemini-key>`
   - `AI_MOCK_MODE=false`
3. **Start Command**:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
4. **Persistent Volume (Recommended for RAG):** Mount a persistent disk at `/app/data` so ChromaDB vectors and uploaded PDFs survive restarts.

---

## 3. Demo Video Recording Checklist (3–5 Minutes)

1. **Landing Page (`/`):** Show hero, features, and click **Get Started**.
2. **Registration & Profile (`/register.html`, `/profile.html`):** Create account, fill target role and skills.
3. **Resume Analyzer (`/resume-upload.html`):** Upload a sample PDF resume, show extracted skills/projects, click **Generate Personalized Questions & Start**.
4. **Interactive Interview (`/interview-session.html`):** Show timer, progress bar, answer 1 strong question and 1 intentionally weak/irrelevant question, click **End Interview**.
5. **Performance Report & Evaluation (`/performance-report.html`, `/answer-evaluation.html`):** Highlight strict score difference, rubric breakdown bars, missing points, strong/weak topics, and improved answer.
6. **RAG Prep Chatbot (`/rag-chatbot.html`):** Upload a study PDF, ask a question answered from that PDF (show citations), then ask an unrelated question to demonstrate the **Insufficient Document Context** safeguard.
7. **Dashboard & History (`/dashboard.html`, `/interview-history.html`):** Show updated KPIs, score trend chart, and cross-interview comparison chart.
