/**
 * Detailed Answer Evaluation page controller.
 */

import { apiRequest, escapeHtml, formatScorePill, showToast } from "./api.js";
import { initAppLayout } from "./layout.js";

document.addEventListener("DOMContentLoaded", async () => {
  if (!initAppLayout("Answer Evaluation")) return;

  const params = new URLSearchParams(window.location.search);
  const interviewId = params.get("interview_id");
  if (!interviewId) {
    showToast("Missing interview_id parameter.", "error");
    window.location.href = "/interview-history.html";
    return;
  }

  document.getElementById("backToReportLink").href = `/performance-report.html?interview_id=${interviewId}`;

  try {
    const data = await apiRequest(`/evaluations/interview/${interviewId}`);
    document.getElementById("evalHeaderTitle").textContent = `${data.job_role} — Answer Evaluation`;
    document.getElementById("evalHeaderMeta").textContent = `${data.interview_type} • ${data.difficulty_level} • ${data.items.length} Questions`;
    renderEvaluations(data.items || []);
  } catch (err) {
    showToast(err.message, "error");
  }
});

function renderEvaluations(items) {
  const container = document.getElementById("evaluationList");
  if (!items.length) {
    container.innerHTML = `<div class="saas-card empty-state"><i class="bi bi-clipboard-x"></i>No questions found.</div>`;
    return;
  }

  const rubricLabels = {
    technical_correctness: "Technical Correctness",
    relevance: "Relevance",
    conceptual_understanding: "Conceptual Depth",
    completeness: "Completeness",
    clarity: "Clarity",
  };

  container.innerHTML = items
    .map((item) => {
      const ev = item.evaluation;
      const scoreBadge = ev ? formatScorePill(ev.score) : `<span class="score-pill score-low">0.0 / 10 (Unanswered)</span>`;
      const missingList = ev?.missing_points?.length
        ? `<ul class="mb-0 ps-3">${ev.missing_points.map((p) => `<li>${escapeHtml(p)}</li>`).join("")}</ul>`
        : `<span class="text-muted small">No major gaps identified.</span>`;

      const rubricBars = ev?.rubric_breakdown
        ? Object.entries(ev.rubric_breakdown)
            .map(([key, val]) => {
              const pct = Math.min(100, Math.max(0, Number(val) * 10));
              return `
                <div class="col-md-6">
                  <div class="d-flex justify-content-between small mb-1">
                    <span>${escapeHtml(rubricLabels[key] || key)}</span>
                    <span class="fw-semibold">${Number(val).toFixed(1)}/10</span>
                  </div>
                  <div class="progress" style="height:6px;">
                    <div class="progress-bar" style="width:${pct}%;background-color:#6d28d9;"></div>
                  </div>
                </div>
              `;
            })
            .join("")
        : "";

      return `
        <div class="saas-card p-4">
          <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-3">
            <div>
              <span class="badge bg-purple-soft me-2">Q${item.question_order}</span>
              <span class="badge text-bg-light border me-2">${escapeHtml(item.question_type)}</span>
              <span class="badge text-bg-light border">${escapeHtml(item.topic)}</span>
            </div>
            ${scoreBadge}
          </div>

          <h5 class="fw-bold mb-3">${escapeHtml(item.question_text)}</h5>

          <div class="bg-light rounded-3 p-3 mb-3 border">
            <div class="small fw-bold text-muted text-uppercase mb-1">Your Answer</div>
            <div class="mb-0">${item.user_answer ? escapeHtml(item.user_answer) : "<em class='text-muted'>No answer submitted.</em>"}</div>
          </div>

          ${
            ev
              ? `
            <div class="row g-3 mb-3">${rubricBars}</div>
            <div class="row g-3">
              <div class="col-md-6">
                <div class="p-3 rounded-3 bg-success bg-opacity-10 h-100">
                  <div class="fw-bold text-success small mb-1"><i class="bi bi-check-circle me-1"></i>Positive Feedback</div>
                  <div class="small">${escapeHtml(ev.positive_feedback)}</div>
                </div>
              </div>
              <div class="col-md-6">
                <div class="p-3 rounded-3 bg-warning bg-opacity-10 h-100">
                  <div class="fw-bold text-warning-emphasis small mb-1"><i class="bi bi-exclamation-triangle me-1"></i>Missing Important Points</div>
                  <div class="small">${missingList}</div>
                </div>
              </div>
              <div class="col-md-6">
                <div class="p-3 rounded-3 border h-100">
                  <div class="fw-bold text-navy small mb-1"><i class="bi bi-lightbulb me-1 text-purple"></i>Correct Explanation</div>
                  <div class="small">${escapeHtml(ev.correct_explanation)}</div>
                </div>
              </div>
              <div class="col-md-6">
                <div class="p-3 rounded-3 bg-purple-soft h-100">
                  <div class="fw-bold text-purple small mb-1"><i class="bi bi-stars me-1"></i>Suggested Improved Answer</div>
                  <div class="small text-dark">${escapeHtml(ev.improved_answer)}</div>
                </div>
              </div>
            </div>
          `
              : `
            <div class="p-3 rounded-3 border bg-light small">
              <strong>Reference Explanation:</strong> ${escapeHtml(item.expected_answer)}
            </div>
          `
          }
        </div>
      `;
    })
    .join("");
}
