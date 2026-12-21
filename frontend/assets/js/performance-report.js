/**
 * Performance Report page controller.
 */

import { apiRequest, escapeHtml, formatScorePill, showToast } from "./api.js";
import { initAppLayout } from "./layout.js";

let scoreChart = null;

document.addEventListener("DOMContentLoaded", async () => {
  if (!initAppLayout("Performance Report")) return;

  const params = new URLSearchParams(window.location.search);
  const interviewId = params.get("interview_id");
  if (!interviewId) {
    showToast("Missing interview_id parameter.", "error");
    window.location.href = "/interview-history.html";
    return;
  }

  document.getElementById("openDetailedEvalBtn").href = `/answer-evaluation.html?interview_id=${interviewId}`;

  try {
    const report = await apiRequest(`/reports/interview/${interviewId}`);
    renderReport(report);
  } catch (err) {
    showToast(err.message, "error");
  }
});

function renderReport(report) {
  document.getElementById("reportTitle").textContent = `${report.job_role} — Performance Report`;
  document.getElementById("reportSubtitle").textContent =
    `${report.interview_type} • ${report.difficulty_level} • Generated ${new Date(report.generated_at).toLocaleString()}`;

  const mins = String(Math.floor((report.duration_seconds || 0) / 60)).padStart(2, "0");
  const secs = String((report.duration_seconds || 0) % 60).padStart(2, "0");

  document.getElementById("repPercentage").textContent = `${Number(report.performance_percentage).toFixed(1)}%`;
  document.getElementById("repDuration").textContent = `Duration: ${mins}:${secs}`;
  document.getElementById("repAvgScore").textContent = `${Number(report.average_score).toFixed(1)} / 10`;
  document.getElementById("repCorrectCount").textContent = `${report.correct_answers} / ${report.total_questions}`;
  document.getElementById("repAnsweredCount").textContent = `${report.answered_questions} / ${report.total_questions}`;

  const strongEl = document.getElementById("strongTopicsList");
  strongEl.innerHTML = report.strong_topics?.length
    ? report.strong_topics.map((t) => `<span class="badge text-bg-success">${escapeHtml(t)}</span>`).join("")
    : `<span class="text-muted small">None yet (score &ge; 7.0 qualifies as strong)</span>`;

  const weakEl = document.getElementById("weakTopicsList");
  weakEl.innerHTML = report.weak_topics?.length
    ? report.weak_topics.map((t) => `<span class="badge text-bg-danger">${escapeHtml(t)}</span>`).join("")
    : `<span class="text-muted small">No weak topics flagged!</span>`;

  const sugEl = document.getElementById("suggestionsList");
  sugEl.innerHTML = (report.improvement_suggestions || [])
    .map((s) => `<li class="mb-1">${escapeHtml(s)}</li>`)
    .join("");

  renderQuestionChart(report.question_evaluations || []);
  renderQuestionAccordion(report.question_evaluations || []);
}

function renderQuestionChart(items) {
  const ctx = document.getElementById("questionScoresChart");
  if (scoreChart) scoreChart.destroy();

  scoreChart = new window.Chart(ctx, {
    type: "bar",
    data: {
      labels: items.map((q) => `Q${q.question_order} (${q.topic.slice(0, 14)})`),
      datasets: [
        {
          label: "Score (/10)",
          data: items.map((q) => (q.evaluation ? q.evaluation.score : 0)),
          backgroundColor: items.map((q) => {
            const s = q.evaluation ? q.evaluation.score : 0;
            return s >= 7 ? "#10b981" : s >= 6 ? "#6d28d9" : "#ef4444";
          }),
          borderRadius: 8,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { min: 0, max: 10 } },
      plugins: { legend: { display: false } },
    },
  });
}

function renderQuestionAccordion(items) {
  const acc = document.getElementById("reportQuestionsAccordion");
  acc.innerHTML = items
    .map((item, idx) => {
      const score = item.evaluation ? item.evaluation.score : 0;
      const collapseId = `repCollapse${idx}`;
      return `
        <div class="accordion-item">
          <h2 class="accordion-header">
            <button class="accordion-button ${idx === 0 ? "" : "collapsed"}" type="button" data-bs-toggle="collapse" data-bs-target="#${collapseId}">
              <div class="d-flex justify-content-between align-items-center w-100 pe-3">
                <span class="fw-semibold">Q${item.question_order}: ${escapeHtml(item.topic)}</span>
                ${formatScorePill(score)}
              </div>
            </button>
          </h2>
          <div id="${collapseId}" class="accordion-collapse collapse ${idx === 0 ? "show" : ""}" data-bs-parent="#reportQuestionsAccordion">
            <div class="accordion-body small">
              <p class="fw-semibold mb-2">${escapeHtml(item.question_text)}</p>
              <p class="mb-2"><strong>Your Answer:</strong> ${item.user_answer ? escapeHtml(item.user_answer) : "<em class='text-muted'>Not answered</em>"}</p>
              ${
                item.evaluation
                  ? `
                <p class="mb-2 text-success"><strong>Feedback:</strong> ${escapeHtml(item.evaluation.positive_feedback)}</p>
                <p class="mb-0"><strong>Improved Answer:</strong> ${escapeHtml(item.evaluation.improved_answer)}</p>
              `
                  : `<p class="mb-0"><strong>Expected Answer:</strong> ${escapeHtml(item.expected_answer)}</p>`
              }
            </div>
          </div>
        </div>
      `;
    })
    .join("");
}
