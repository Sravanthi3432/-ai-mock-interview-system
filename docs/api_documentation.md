# API Documentation (`/api/v1`)

Interactive Swagger UI is available at `/docs` and ReDoc at `/redoc` when the server is running.

All protected endpoints require the header:
`Authorization: Bearer <access_token>`

## 1. Health
- `GET /api/health` — Returns `{ "status": "ok", "ai_mode": "gemini" | "mock" }`.

## 2. Authentication (`/api/v1/auth`)
- `POST /api/v1/auth/register` (`201 Created`) — Register user (`full_name`, `email`, `password`, `confirm_password`).
- `POST /api/v1/auth/login` (`200 OK`) — Authenticate (`email`, `password`) and receive JWT token.
- `POST /api/v1/auth/logout` (`200 OK`) — Revoke current JWT token.
- `GET /api/v1/auth/me` (`200 OK`) — Fetch current authenticated user summary.

## 3. User Profile (`/api/v1/profile`)
- `GET /api/v1/profile` — Fetch profile details.
- `PUT /api/v1/profile` — Update `full_name`, `target_role`, `experience_level`, `bio`, `primary_skills`, `linkedin_url`, `github_url`.

## 4. Dashboard (`/api/v1/dashboard`)
- `GET /api/v1/dashboard/summary` — Returns KPIs, score trend points, and recent 5 interviews.

## 5. Interviews (`/api/v1/interviews`)
- `POST /api/v1/interviews` (`201 Created`) — Create interview (`job_role`, `difficulty_level`, `interview_type`, `total_questions`, optional `resume_id`).
- `GET /api/v1/interviews` — List user's interviews (optional `?job_role=...&status=...`).
- `GET /api/v1/interviews/{interview_id}` — Fetch interview questions and saved answers.
- `DELETE /api/v1/interviews/{interview_id}` — Delete an owned interview session and its report.
- `POST /api/v1/interviews/{interview_id}/answers` — Save, update, or clear an answer (`question_id`, `answer_text`, `time_spent_seconds`, `session_duration_seconds`).
- `POST /api/v1/interviews/{interview_id}/complete` — Evaluate all answers via AI, mark interview completed, and persist `InterviewReport`.

## 6. Evaluations & Reports (`/api/v1/evaluations`, `/api/v1/reports`)
- `GET /api/v1/evaluations/interview/{interview_id}` — Question-wise AI evaluation details.
- `GET /api/v1/reports` — List all saved reports for cross-interview comparison.
- `GET /api/v1/reports/interview/{interview_id}` — Detailed performance report for one interview.

## 7. Resumes (`/api/v1/resumes`)
- `POST /api/v1/resumes/upload` (`201 Created`, `multipart/form-data`) — Upload PDF (`file`), validate, extract structured fields.
- `GET /api/v1/resumes` — List user's uploaded resumes.
- `GET /api/v1/resumes/{resume_id}` — Fetch specific parsed resume.
- `DELETE /api/v1/resumes/{resume_id}` — Delete an owned uploaded resume.
- `POST /api/v1/resumes/{resume_id}/generate-questions` (`201 Created`) — Launch personalized interview from resume.

## 8. RAG Assistant (`/api/v1/rag`)
- `GET /api/v1/rag/documents` — List global starter materials and user-uploaded PDFs in ChromaDB.
- `POST /api/v1/rag/upload` (`201 Created`, `multipart/form-data`) — Upload study PDF, chunk, embed, and store in ChromaDB.
- `DELETE /api/v1/rag/documents/{doc_id}` — Delete a user-uploaded PDF from ChromaDB.
- `POST /api/v1/rag/chat` — Ask technical question (`question`, `top_k`); returns grounded answer, `sufficient_context` flag, and source citations.
