/**
 * Resume Upload & AI Analysis page controller.
 */

import { apiRequest, escapeHtml, setLoading, showToast } from "./api.js";
import { initAppLayout } from "./layout.js";

let activeResumeId = null;

document.addEventListener("DOMContentLoaded", async () => {
  if (!initAppLayout("Resume Analyzer")) return;

  await loadResumes();
  document.getElementById("resumeUploadForm")?.addEventListener("submit", handleResumeUpload);
  document.getElementById("launchResumeInterviewBtn")?.addEventListener("click", handleLaunchInterview);
  document.getElementById("deleteResumeBtn")?.addEventListener("click", handleDeleteActiveResume);
});

async function loadResumes(selectId = null) {
  try {
    const resumes = await apiRequest("/resumes");
    const listEl = document.getElementById("resumesList");
    const emptyEl = document.getElementById("resumesEmpty");

    if (!resumes.length) {
      activeResumeId = null;
      listEl.innerHTML = "";
      emptyEl.classList.remove("d-none");
      document.getElementById("resumeDetailEmpty").classList.remove("d-none");
      document.getElementById("resumeDetailContent").classList.add("d-none");
      return;
    }

    emptyEl.classList.add("d-none");
    const initialSelectedId = selectId || resumes[0].id;
    listEl.innerHTML = resumes
      .map((r) => `
        <button type="button" class="btn text-start border p-3 rounded-3 resume-item-btn ${r.id === initialSelectedId ? "border-primary bg-purple-soft" : "bg-white"}" data-id="${r.id}">
          <div class="fw-semibold text-dark small">${escapeHtml(r.file_name)}</div>
          <div class="text-muted" style="font-size:0.78rem;">${escapeHtml(r.candidate_name || "Parsed Resume")} &middot; ${r.extracted_skills.length} skills</div>
        </button>
      `)
      .join("");

    listEl.querySelectorAll(".resume-item-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const chosen = resumes.find((item) => item.id === Number(btn.dataset.id));
        if (chosen) showResumeDetails(chosen);
      });
    });

    const target = resumes.find((r) => r.id === selectId) || resumes[0];
    if (target) showResumeDetails(target);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function updateResumeSelectionHighlight(selectedId) {
  document.querySelectorAll("#resumesList .resume-item-btn").forEach((btn) => {
    const isSelected = Number(btn.dataset.id) === selectedId;
    btn.classList.toggle("border-primary", isSelected);
    btn.classList.toggle("bg-purple-soft", isSelected);
    btn.classList.toggle("bg-white", !isSelected);
  });
}

function showResumeDetails(resume) {
  activeResumeId = resume.id;
  updateResumeSelectionHighlight(resume.id);

  document.getElementById("resumeDetailEmpty").classList.add("d-none");
  document.getElementById("resumeDetailContent").classList.remove("d-none");

  document.getElementById("parsedCandidateName").textContent = resume.candidate_name || "Candidate Resume";
  document.getElementById("parsedFileName").textContent = `${resume.file_name} • Uploaded ${new Date(resume.created_at).toLocaleDateString()}`;

  const skillsEl = document.getElementById("parsedSkills");
  skillsEl.innerHTML = resume.extracted_skills?.length
    ? resume.extracted_skills.map((s) => `<span class="badge bg-purple-soft px-3 py-2">${escapeHtml(s)}</span>`).join("")
    : `<span class="text-muted small">No skills detected.</span>`;

  renderBulletList("parsedEducation", resume.education, "No education entries detected.");
  renderBulletList("parsedProjects", resume.projects, "No project entries detected.");
  renderBulletList("parsedExperience", resume.experience, "No work experience entries detected.");
}

function renderBulletList(elementId, items, emptyText) {
  const el = document.getElementById(elementId);
  if (!items || !items.length) {
    el.innerHTML = `<li class="text-muted">${escapeHtml(emptyText)}</li>`;
    return;
  }
  el.innerHTML = items.map((item) => `<li class="mb-1">${escapeHtml(item)}</li>`).join("");
}

async function handleResumeUpload(event) {
  event.preventDefault();
  const fileInput = document.getElementById("resumeFileInput");
  if (!fileInput.files.length) return;

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);

  setLoading(true, "Extracting and analyzing resume with AI...");
  try {
    const created = await apiRequest("/resumes/upload", {
      method: "POST",
      body: formData,
    });
    fileInput.value = "";
    showToast("Resume analyzed successfully!", "success");
    await loadResumes(created.id);
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    setLoading(false);
  }
}

async function handleDeleteActiveResume() {
  if (!activeResumeId) return;
  if (!window.confirm("Delete this uploaded resume? Past interviews created from it will remain in your history.")) {
    return;
  }
  try {
    await apiRequest(`/resumes/${activeResumeId}`, { method: "DELETE" });
    showToast("Resume deleted.", "success");
    await loadResumes();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handleLaunchInterview() {
  if (!activeResumeId) return;
  setLoading(true, "Generating personalized questions from your resume...");
  try {
    const session = await apiRequest(`/resumes/${activeResumeId}/generate-questions`, {
      method: "POST",
      body: JSON.stringify({
        job_role: document.getElementById("resJobRole").value,
        difficulty_level: document.getElementById("resDifficulty").value,
        interview_type: document.getElementById("resType").value,
        total_questions: 5,
      }),
    });
    window.location.href = `/interview-session.html?interview_id=${session.id}`;
  } catch (err) {
    setLoading(false);
    showToast(err.message, "error");
  }
}
