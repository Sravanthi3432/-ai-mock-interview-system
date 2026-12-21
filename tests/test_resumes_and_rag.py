"""Tests for PDF validation, AI resume analysis, and LangChain + ChromaDB RAG."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def _make_minimal_pdf(text: str) -> bytes:
    """Create a minimal valid single-page PDF 1.4 containing extractable ASCII text."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    lines = escaped.splitlines() or [escaped]
    stream_ops = ["BT", "/F1 12 Tf", "50 750 Td"]
    for idx, line in enumerate(lines):
        if idx > 0:
            stream_ops.append("0 -16 Td")
        stream_ops.append(f"({line}) Tj")
    stream_ops.append("ET")
    stream = "\n".join(stream_ops).encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("latin-1") + stream + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return bytes(pdf)


def test_resume_upload_rejects_non_pdf(client: TestClient):
    auth = register_and_login(client, email="resbad@example.com")
    resp = client.post(
        "/api/v1/resumes/upload",
        headers=auth["headers"],
        files={"file": ("notes.txt", b"Plain text resume", "text/plain")},
    )
    assert resp.status_code == 422


def test_resume_upload_extraction_and_personalized_interview(client: TestClient):
    auth = register_and_login(client, email="resok@example.com")
    resume_text = (
        "Rohan Kulkarni\n"
        "Skills: Python, FastAPI, MySQL, LangChain, Docker\n"
        "Education:\n"
        "B.Tech in Computer Science, 2026\n"
        "Projects:\n"
        "AI Mock Interview System using FastAPI and ChromaDB\n"
        "Experience:\n"
        "Backend Intern at CloudTech Labs"
    )
    pdf_bytes = _make_minimal_pdf(resume_text)

    upload_resp = client.post(
        "/api/v1/resumes/upload",
        headers=auth["headers"],
        files={"file": ("rohan_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_resp.status_code == 201, upload_resp.text
    resume = upload_resp.json()
    assert resume["candidate_name"] == "Rohan Kulkarni"
    assert "Python" in resume["extracted_skills"]
    assert "FastAPI" in resume["extracted_skills"]

    gen_resp = client.post(
        f"/api/v1/resumes/{resume['id']}/generate-questions",
        headers=auth["headers"],
        json={
            "job_role": "Python Developer",
            "difficulty_level": "Intermediate",
            "interview_type": "Technical Interview",
            "total_questions": 4,
        },
    )
    assert gen_resp.status_code == 201
    session = gen_resp.json()
    assert session["resume_id"] == resume["id"]
    assert len(session["questions"]) == 4


def test_rag_pdf_upload_retrieval_and_insufficiency_notice(client: TestClient, tmp_path, monkeypatch):
    # Isolate ChromaDB directory per test run
    from app.core.config import get_settings
    from app.rag.vector_store import vector_store

    settings = get_settings()
    monkeypatch.setattr(settings, "CHROMA_DB_DIR", str(tmp_path / "chroma_test"))
    vector_store._client = None
    vector_store._seeded_collections.clear()

    auth = register_and_login(client, email="rag@example.com")

    # 1. Upload custom study PDF
    study_pdf = _make_minimal_pdf(
        "Kubernetes Pods and Services Guide\n"
        "A Kubernetes Pod is the smallest deployable unit that wraps one or more containers.\n"
        "A Kubernetes Service exposes a set of Pods via a stable virtual IP and DNS name."
    )
    up_resp = client.post(
        "/api/v1/rag/upload",
        headers=auth["headers"],
        files={"file": ("k8s_notes.pdf", study_pdf, "application/pdf")},
    )
    assert up_resp.status_code == 201, up_resp.text
    assert up_resp.json()["chunk_count"] >= 1

    docs_resp = client.get("/api/v1/rag/documents", headers=auth["headers"])
    assert docs_resp.status_code == 200
    assert any(d["file_name"] == "k8s_notes.pdf" for d in docs_resp.json())

    # 2. Grounded query matching uploaded PDF
    chat_ok = client.post(
        "/api/v1/rag/chat",
        headers=auth["headers"],
        json={"question": "What is a Kubernetes Pod and Service?", "top_k": 3},
    )
    assert chat_ok.status_code == 200
    ok_body = chat_ok.json()
    assert ok_body["sufficient_context"] is True
    assert any(s["file_name"] == "k8s_notes.pdf" for s in ok_body["sources"])

    # 3. Unrelated query must trigger clear insufficiency warning
    chat_miss = client.post(
        "/api/v1/rag/chat",
        headers=auth["headers"],
        json={"question": "What is the recipe for strawberry cheesecake frosting?", "top_k": 3},
    )
    assert chat_miss.status_code == 200
    miss_body = chat_miss.json()
    assert miss_body["sufficient_context"] is False
    assert "do not contain sufficient information" in miss_body["answer"].lower()


def test_delete_resume_and_rag_document_ownership(client: TestClient, tmp_path, monkeypatch):
    from app.core.config import get_settings
    from app.rag.vector_store import vector_store

    settings = get_settings()
    monkeypatch.setattr(settings, "CHROMA_DB_DIR", str(tmp_path / "chroma_del"))
    vector_store._client = None
    vector_store._seeded_collections.clear()

    owner = register_and_login(client, email="del_owner@example.com")
    other = register_and_login(client, email="del_other@example.com")

    # Upload resume & test delete ownership
    res_pdf = _make_minimal_pdf("Meera Nair\nSkills: Python, SQL\nProjects:\nTask Tracker")
    res_up = client.post(
        "/api/v1/resumes/upload",
        headers=owner["headers"],
        files={"file": ("meera.pdf", res_pdf, "application/pdf")},
    )
    assert res_up.status_code == 201
    resume_id = res_up.json()["id"]

    assert client.delete(f"/api/v1/resumes/{resume_id}", headers=other["headers"]).status_code == 403
    assert client.delete(f"/api/v1/resumes/{resume_id}", headers=owner["headers"]).status_code == 200
    assert client.get(f"/api/v1/resumes/{resume_id}", headers=owner["headers"]).status_code == 404

    # Upload RAG PDF & test delete ownership
    rag_pdf = _make_minimal_pdf("Docker Compose uses YAML files to define multi-container applications.")
    rag_up = client.post(
        "/api/v1/rag/upload",
        headers=owner["headers"],
        files={"file": ("docker.pdf", rag_pdf, "application/pdf")},
    )
    assert rag_up.status_code == 201
    doc_id = rag_up.json()["doc_id"]

    assert client.delete("/api/v1/rag/documents/kb_python_interview_prep", headers=owner["headers"]).status_code == 403
    assert client.delete(f"/api/v1/rag/documents/{doc_id}", headers=other["headers"]).status_code == 403
    assert client.delete(f"/api/v1/rag/documents/{doc_id}", headers=owner["headers"]).status_code == 200
