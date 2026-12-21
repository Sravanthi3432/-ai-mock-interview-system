/**
 * Interview History & Comparison page controller.
 */

import { apiRequest, escapeHtml, formatScorePill, showToast } from "./api.js";
import { initAppLayout } from "./layout.js";

let comparisonChart = null;

document.addEventListener("DOMContentLoaded", async () => {
  if (!initAppLayout("Interview History")) return;

  document.getElementById("filterRole")?.addEventListener("change", loadInterviews);
  document.getElementById("filterStatus")?.addEventListener("change", loadInterviews);

  await Promise.all([loadComparisonReports(), loadInterviews()]);
});

async function loadComparisonReports() {
  try {
    const reports = await apiRequest("/reports");
    const wrap = document.getElementById("comparisonChartWrap");
    const empty = document.getElementById("comparisonEmpty");

    if (!reports.length) {
      wrap.classList.add("d-none");
      empty.classList.remove("d-none");
      return;
    }

    wrap.classList.remove("d-none");
    empty.classList.add("d-none");

    const ordered = [...reports].reverse();
    const ctx = document.getElementById("historyComparisonChart");
    if (comparisonChart) comparisonChart.destroy();

    comparisonChart = new window.Chart(ctx, {
      type: "bar",
      data: {
        labels: ordered.map((r, i) => `#${i + 1} ${r.job_role.split(" ")[0]} (${r.difficulty_level[0]})`),
        datasets: [
          {
            label: "Average Score (/10)",
            data: ordered.map((r) => r.average_score),
            backgroundColor: "#6d28d9",
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: { y: { min: 0, max: 10 } },
      },
    });
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function loadInterviews() {
  const role = document.getElementById("filterRole").value;
  const statusVal = document.getElementById("filterStatus").value;

  const qs = new URLSearchParams();
  if (role) qs.set("job_role", role);
  if (statusVal) qs.set("status", statusVal);

  try {
    const items = await apiRequest(`/interviews${qs.toString() ? `?${qs.toString()}` : ""}`);
    const wrap = document.getElementById("historyTableWrap");
    const empty = document.getElementById("historyEmpty");
    const tbody = document.getElementById("historyTableBody");

    if (!items.length) {
      wrap.classList.add("d-none");
      empty.classList.remove("d-none");
      return;
    }

    wrap.classList.remove("d-none");
    empty.classList.add("d-none");

    tbody.innerHTML = items
      .map((iv) => {
        const isDone = iv.status === "completed";
        const dateStr = new Date(iv.started_at).toLocaleDateString();
        const statusBadge = isDone
          ? `<span class="badge text-bg-success">Completed</span>`
          : `<span class="badge text-bg-warning">In Progress</span>`;
        const scoreCell = iv.average_score !== null ? formatScorePill(iv.average_score) : `<span class="text-muted small">—</span>`;
        const actions = isDone
          ? `
            <a href="/performance-report.html?interview_id=${iv.id}" class="btn btn-sm btn-purple me-1">Report</a>
            <a href="/answer-evaluation.html?interview_id=${iv.id}" class="btn btn-sm btn-outline-purple me-1">Evaluations</a>
          `
          : `<a href="/interview-session.html?interview_id=${iv.id}" class="btn btn-sm btn-purple me-1">Resume</a>`;

        return `
          <tr>
            <td class="small text-muted">${escapeHtml(dateStr)}</td>
            <td class="fw-semibold">${escapeHtml(iv.job_role)}</td>
            <td class="small">${escapeHtml(iv.interview_type)}</td>
            <td class="small">${escapeHtml(iv.difficulty_level)}</td>
            <td class="small">${iv.answered_count} / ${iv.total_questions}</td>
            <td>${scoreCell}</td>
            <td>${statusBadge}</td>
            <td class="text-end">
              ${actions}
              <button type="button" class="btn btn-sm btn-outline-danger delete-interview-btn" data-id="${iv.id}" title="Delete Interview">
                <i class="bi bi-trash"></i>
              </button>
            </td>
          </tr>
        `;
      })
      .join("");

    tbody.querySelectorAll(".delete-interview-btn").forEach((btn) => {
      btn.addEventListener("click", () => handleDeleteInterview(Number(btn.dataset.id)));
    });
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handleDeleteInterview(interviewId) {
  if (!window.confirm("Delete this interview session and its evaluation report?")) return;
  try {
    await apiRequest(`/interviews/${interviewId}`, { method: "DELETE" });
    showToast("Interview deleted.", "success");
    await Promise.all([loadComparisonReports(), loadInterviews()]);
  } catch (err) {
    showToast(err.message, "error");
  }
}
