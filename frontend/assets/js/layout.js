/**
 * Shared SaaS Sidebar + Topbar layout for authenticated pages.
 */

import { apiRequest, clearAuthSession, escapeHtml, getStoredUser, requireAuth } from "./api.js";

const NAV_ITEMS = [
  { section: "Main" },
  { href: "/dashboard.html", icon: "bi-grid-1x2-fill", label: "Dashboard" },
  { href: "/interview-setup.html", icon: "bi-play-circle-fill", label: "New Interview" },
  { href: "/interview-history.html", icon: "bi-clock-history", label: "Interview History" },
  { section: "AI Career Tools" },
  { href: "/resume-upload.html", icon: "bi-file-earmark-person-fill", label: "Resume Analyzer" },
  { href: "/rag-chatbot.html", icon: "bi-chat-dots-fill", label: "RAG Prep Chatbot" },
  { section: "Account" },
  { href: "/profile.html", icon: "bi-person-circle", label: "My Profile" },
];

function computeInitials(fullName) {
  return (fullName || "U")
    .split(/\s+/)
    .filter(Boolean)
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

export function refreshTopbarUser(userOverride = null) {
  const user = userOverride || getStoredUser() || { full_name: "Candidate", email: "" };
  const nameEl = document.getElementById("topbarUserName");
  const emailEl = document.getElementById("topbarUserEmail");
  const initialsEl = document.getElementById("topbarUserInitials");
  if (nameEl) nameEl.textContent = user.full_name || "Candidate";
  if (emailEl && user.email) emailEl.textContent = user.email;
  if (initialsEl) initialsEl.textContent = computeInitials(user.full_name);
}

export function initAppLayout(pageTitle = "Dashboard") {
  if (!requireAuth()) return false;

  const user = getStoredUser() || { full_name: "Candidate", email: "" };
  const currentPath = window.location.pathname;

  const sidebarTarget = document.getElementById("sidebarMount");
  if (sidebarTarget) {
    const linksHtml = NAV_ITEMS.map((item) => {
      if (item.section) {
        return `<div class="sidebar-section-label">${escapeHtml(item.section)}</div>`;
      }
      const isActive = currentPath.endsWith(item.href) ? "active" : "";
      return `
        <a href="${item.href}" class="sidebar-link ${isActive}">
          <i class="bi ${item.icon}"></i>
          <span>${escapeHtml(item.label)}</span>
        </a>
      `;
    }).join("");

    sidebarTarget.innerHTML = `
      <aside class="app-sidebar" id="appSidebar">
        <a href="/dashboard.html" class="sidebar-brand">
          <span class="sidebar-brand-icon"><i class="bi bi-cpu-fill"></i></span>
          <span>InterviewAI</span>
        </a>
        <nav class="sidebar-nav">${linksHtml}</nav>
        <div class="p-3 border-top border-secondary border-opacity-25">
          <button id="sidebarLogoutBtn" class="btn btn-outline-light btn-sm w-100 d-flex align-items-center justify-content-center gap-2">
            <i class="bi bi-box-arrow-right"></i>
            <span>Logout</span>
          </button>
        </div>
      </aside>
    `;
  }

  const topbarTarget = document.getElementById("topbarMount");
  if (topbarTarget) {
    const initials = computeInitials(user.full_name);

    topbarTarget.innerHTML = `
      <header class="app-topbar">
        <div class="d-flex align-items-center gap-3">
          <button class="btn btn-light d-lg-none" id="mobileSidebarToggle" aria-label="Toggle Menu">
            <i class="bi bi-list fs-5"></i>
          </button>
          <h5 class="mb-0 fw-bold">${escapeHtml(pageTitle)}</h5>
        </div>
        <div class="d-flex align-items-center gap-3">
          <a href="/interview-setup.html" class="btn btn-purple btn-sm d-none d-sm-inline-flex align-items-center gap-1">
            <i class="bi bi-plus-lg"></i> Start Interview
          </a>
          <a href="/profile.html" class="d-flex align-items-center gap-2 text-decoration-none text-dark">
            <div id="topbarUserInitials" class="rounded-circle bg-purple-soft fw-bold d-flex align-items-center justify-content-center" style="width:36px;height:36px;font-size:0.85rem;">
              ${escapeHtml(initials)}
            </div>
            <div class="d-none d-md-block text-start">
              <div id="topbarUserName" class="fw-semibold small lh-sm">${escapeHtml(user.full_name)}</div>
              <div id="topbarUserEmail" class="text-muted" style="font-size:0.75rem;">${escapeHtml(user.email)}</div>
            </div>
          </a>
        </div>
      </header>
    `;
  }

  document.getElementById("mobileSidebarToggle")?.addEventListener("click", () => {
    document.getElementById("appSidebar")?.classList.toggle("show");
  });

  document.getElementById("sidebarLogoutBtn")?.addEventListener("click", async () => {
    try {
      await apiRequest("/auth/logout", { method: "POST", skipAuthRedirect: true });
    } catch {
      // Proceed with client cleanup regardless
    }
    clearAuthSession();
    window.location.href = "/login.html";
  });

  return true;
}
