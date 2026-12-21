/**
 * Interview Setup page controller.
 */

import { apiRequest, setLoading, showToast } from "./api.js";
import { initAppLayout } from "./layout.js";

let selectedRole = "Python Developer";

document.addEventListener("DOMContentLoaded", async () => {
  if (!initAppLayout("Interview Setup")) return;

  const roleCards = document.querySelectorAll("#roleCards .selector-card");
  roleCards.forEach((card) => {
    card.addEventListener("click", () => {
      roleCards.forEach((c) => c.classList.remove("selected"));
      card.classList.add("selected");
      selectedRole = card.dataset.role;
    });
  });

  const range = document.getElementById("questionCountRange");
  const label = document.getElementById("questionCountLabel");
  range?.addEventListener("input", () => {
    label.textContent = range.value;
  });

  await loadResumesForDropdown();

  const urlParams = new URLSearchParams(window.location.search);
  const preselectedResume = urlParams.get("resume_id");
  if (preselectedResume) {
    const selectEl = document.getElementById("resumeSelect");
    if (selectEl) selectEl.value = preselectedResume;
  }

  document.getElementById("interviewSetupForm")?.addEventListener("submit", handleCreateInterview);
});

async function loadResumesForDropdown() {
  const selectEl = document.getElementById("resumeSelect");
  if (!selectEl) return;
  try {
    const resumes = await apiRequest("/resumes");
    resumes.forEach((r) => {
      const opt = document.createElement("option");
      opt.value = String(r.id);
      opt.textContent = `${r.file_name}${r.candidate_name ? ` (${r.candidate_name})` : ""}`;
      selectEl.appendChild(opt);
    });
  } catch {
    // Resume route will be enabled in Phase 4; silently keep default option until then
  }
}

async function handleCreateInterview(event) {
  event.preventDefault();
  const difficulty = document.getElementById("difficultySelect").value;
  const interviewType = document.getElementById("typeSelect").value;
  const totalQuestions = Number(document.getElementById("questionCountRange").value);
  const resumeVal = document.getElementById("resumeSelect").value;

  setLoading(true, "Generating personalized AI interview questions...");
  try {
    const session = await apiRequest("/interviews", {
      method: "POST",
      body: JSON.stringify({
        job_role: selectedRole,
        difficulty_level: difficulty,
        interview_type: interviewType,
        total_questions: totalQuestions,
        resume_id: resumeVal ? Number(resumeVal) : null,
      }),
    });
    window.location.href = `/interview-session.html?interview_id=${session.id}`;
  } catch (err) {
    setLoading(false);
    showToast(err.message, "error");
  }
}
