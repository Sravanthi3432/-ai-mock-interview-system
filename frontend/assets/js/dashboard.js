/**
 * Dashboard page controller.
 */

import { apiRequest, escapeHtml, formatScorePill, showToast } from "./api.js";
import { initAppLayout } from "./layout.js";

let trendChartInstance = null;

document.addEventListener("DOMContentLoaded", async () => {
  if (!initAppLayout("Dashboard")) return;
  await Promise.all([loadDashboardSummary(), loadProfileSummary()]);
});

async function loadDashboardSummary() {
  try {
    const data = await apiRequest("/dashboard/summary");
    document.getElementById("welcomeHeading").textContent = `Welcome back, ${data.user_name}!`;
    if (data.target_role) {
      document.getElementById("targetRoleBadge").textContent = `Target: ${data.target_role}`;
    }

    document.getElementById("kpiCompleted").textContent = data.completed_interviews;
    document.getElementById("kpiTotalSessions").textContent = `${data.total_interviews} total sessions started`;
    document.getElementById("kpiAvgScore").textContent = Number(data.average_score || 0).toFixed(1);
    document.getElementById("kpiBestScore").textContent = Number(data.best_score || 0).toFixed(1);
    document.getElementById("kpiResumes").textContent = data.total_resumes;

    renderTrendChart(data.score_trend || []);
    renderRecentTable(data.recent_interviews || []);
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function loadProfileSummary() {
  try {
    const profile = await apiRequest("/profile");
    document.getElementById("profileCardName").textContent = profile.full_name || "—";
    document.getElementById("profileCardRole").textContent = profile.target_role || "Not configured";
    document.getElementById("profileCardSkills").textContent =
      profile.primary_skills || "Add your key technical skills in Profile Settings.";
  } catch {
    // Non-critical fallback
  }
}

function renderTrendChart(points) {
  const container = document.getElementById("chartContainer");
  const empty = document.getElementById("chartEmptyState");

  if (!points.length) {
    container.classList.add("d-none");
    empty.classList.remove("d-none");
    return;
  }

  container.classList.remove("d-none");
  empty.classList.add("d-none");

  const ctx = document.getElementById("scoreTrendChart");
  if (trendChartInstance) trendChartInstance.destroy();

  trendChartInstance = new window.Chart(ctx, {
    type: "line",
    data: {
      labels: points.map((p) => p.label),
      datasets: [
        {
          label: "Average Score (/10)",
          data: points.map((p) => p.average_score),
          borderColor: "#6d28d9",
          backgroundColor: "rgba(109, 40, 217, 0.14)",
          fill: true,
          tension: 0.35,
          pointRadius: 5,
          pointBackgroundColor: "#6d28d9",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { min: 0, max: 10, ticks: { stepSize: 2 } },
      },
      plugins: { legend: { display: false } },
    },
  });
}

function renderRecentTable(items) {
  const wrapper = document.getElementById("recentTableWrapper");
  const empty = document.getElementById("recentEmptyState");
  const tbody = document.getElementById("recentInterviewsBody");

  if (!items.length) {
    wrapper.classList.add("d-none");
    empty.classList.remove("d-none");
    return;
  }

  wrapper.classList.remove("d-none");
  empty.classList.add("d-none");

  tbody.innerHTML = items
    .map((iv) => {
      const isDone = iv.status === "completed";
      const statusBadge = isDone
        ? `<span class="badge text-bg-success">Completed</span>`
        : `<span class="badge text-bg-warning">In Progress</span>`;
      const scoreHtml = iv.average_score !== null ? formatScorePill(iv.average_score) : `<span class="text-muted small">Pending</span>`;
      const actionHtml = isDone
        ? `<a href="/performance-report.html?interview_id=${iv.id}" class="btn btn-sm btn-outline-purple">View Report</a>`
        : `<a href="/interview-session.html?interview_id=${iv.id}" class="btn btn-sm btn-purple">Resume</a>`;

      return `
        <tr>
          <td class="fw-semibold">${escapeHtml(iv.job_role)}</td>
          <td class="small">${escapeHtml(iv.interview_type)}</td>
          <td class="small">${escapeHtml(iv.difficulty_level)}</td>
          <td class="small">${iv.answered_count} / ${iv.total_questions}</td>
          <td>${scoreHtml}</td>
          <td>${statusBadge}</td>
          <td class="text-end">${actionHtml}</td>
        </tr>
      `;
    })
    .join("");
}
