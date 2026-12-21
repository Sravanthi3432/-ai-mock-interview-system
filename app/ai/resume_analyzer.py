"""AI resume structured extraction using Gemini with deterministic regex fallback."""

import logging
import re
from typing import Any

from app.ai.gemini_client import gemini_client

logger = logging.getLogger(__name__)

_KNOWN_SKILLS = [
    "Python", "FastAPI", "Django", "Flask", "Java", "Spring Boot", "JavaScript", "TypeScript",
    "React", "Node.js", "HTML", "CSS", "Bootstrap", "SQL", "MySQL", "PostgreSQL", "MongoDB",
    "Docker", "Kubernetes", "Git", "AWS", "REST API", "LangChain", "ChromaDB", "Gemini",
    "Pytest", "Machine Learning", "Pandas", "NumPy", "C++", "SQLAlchemy", "Pydantic",
]


def analyze_resume_text(raw_text: str) -> dict[str, Any]:
    """Extract candidate details, skills, education, projects, and experience from resume text."""
    if not gemini_client.is_mock_mode:
        try:
            return _analyze_with_gemini(raw_text)
        except Exception as exc:
            logger.warning("Gemini resume extraction failed (%s); using deterministic parser.", exc)

    return _analyze_fallback(raw_text)


def _analyze_with_gemini(raw_text: str) -> dict[str, Any]:
    trimmed = raw_text[:12000]
    prompt = f"""Analyze the following candidate resume text and extract structured information.
Return ONLY valid JSON with these exact keys:
- "candidate_name": string or null
- "extracted_skills": array of strings (technical skills, languages, frameworks, databases, tools)
- "education": array of strings (degrees, institutions, graduation years)
- "projects": array of strings (concise project titles and tech highlights)
- "experience": array of strings (internships, roles, companies, and durations)

Resume Text:
\"\"\"{trimmed}\"\"\"
"""
    raw = gemini_client.generate_json(prompt, temperature=0.1)
    return {
        "candidate_name": (raw.get("candidate_name") or "").strip() or None,
        "extracted_skills": [str(s).strip() for s in (raw.get("extracted_skills") or []) if str(s).strip()][:25],
        "education": [str(e).strip() for e in (raw.get("education") or []) if str(e).strip()][:10],
        "projects": [str(p).strip() for p in (raw.get("projects") or []) if str(p).strip()][:10],
        "experience": [str(ex).strip() for ex in (raw.get("experience") or []) if str(ex).strip()][:10],
    }


def _analyze_fallback(raw_text: str) -> dict[str, Any]:
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    candidate_name = None
    for line in lines[:5]:
        if "@" not in line and not any(k in line.lower() for k in ("resume", "curriculum", "http", "phone")):
            if 2 <= len(line.split()) <= 4:
                candidate_name = line[:120]
                break

    found_skills = [
        skill for skill in _KNOWN_SKILLS if re.search(rf"\b{re.escape(skill)}\b", raw_text, re.IGNORECASE)
    ]

    education = _extract_section_lines(lines, ("education", "academic", "qualification"))
    projects = _extract_section_lines(lines, ("projects", "academic projects", "personal projects"))
    experience = _extract_section_lines(lines, ("experience", "work experience", "internship", "employment"))

    return {
        "candidate_name": candidate_name,
        "extracted_skills": found_skills,
        "education": education,
        "projects": projects,
        "experience": experience,
    }


def _extract_section_lines(lines: list[str], headers: tuple[str, ...]) -> list[str]:
    stop_headers = (
        "skills", "technical skills", "education", "projects", "experience",
        "certifications", "achievements", "summary", "objective", "contact",
    )
    items: list[str] = []
    capturing = False
    for line in lines:
        lower = line.lower().strip(":")
        if any(lower == h or lower.startswith(h + ":") for h in headers):
            capturing = True
            continue
        if capturing:
            if any(lower == s or lower.startswith(s + ":") for s in stop_headers):
                break
            cleaned = line.lstrip("•-* ").strip()
            if len(cleaned) >= 4:
                items.append(cleaned[:220])
            if len(items) >= 5:
                break
    return items
