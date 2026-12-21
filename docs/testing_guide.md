# Testing Documentation

## Automated Test Suite (`pytest`)

The project includes 14 integration tests in `tests/` using an isolated SQLite database per test function and `AI_MOCK_MODE=true` so tests run deterministically without external API keys or network calls:

| Test File | Coverage |
| :--- | :--- |
| `tests/test_auth.py` | Registration, duplicate email rejection (`409`), login, logout token revocation (`401`), invalid login (`401`), profile GET/PUT, private route guard |
| `tests/test_interviews.py` | Interview creation, non-repeating question selection across interviews, saving/updating answers, cross-user `403` isolation, dashboard summary counts |
| `tests/test_evaluations_and_reports.py` | Strict AI grading (high score for accurate answer, low score for irrelevant answer), report persistence, evaluation/report retrieval, `403` isolation |
| `tests/test_resumes_and_rag.py` | Non-PDF rejection (`422`), valid PDF resume parsing & personalized interview launch, RAG PDF indexing into ChromaDB, grounded retrieval, insufficiency warning on unrelated queries |

## Running Tests

```powershell
# Run full suite
.\.venv\Scripts\python.exe -m pytest

# Run a single module
.\.venv\Scripts\python.exe -m pytest tests/test_auth.py
```

Note: `pytest.ini` configures `-p no:langsmith` to avoid loading `langsmith`'s optional `xxhash` pytest plugin on Windows systems with strict Application Control policies.
