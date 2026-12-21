/**
 * Centralized API client, JWT storage helpers, toast notifications, and loading overlay.
 */

const API_BASE = "/api/v1";
const TOKEN_KEY = "aimock_access_token";
const USER_KEY = "aimock_user";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveAuthSession(tokenResponse) {
  localStorage.setItem(TOKEN_KEY, tokenResponse.access_token);
  localStorage.setItem(USER_KEY, JSON.stringify(tokenResponse.user));
}

export function clearAuthSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export function requireAuth() {
  const token = getToken();
  if (!token) {
    window.location.href = "/login.html";
    return false;
  }
  return true;
}

export function showToast(message, type = "info") {
  let container = document.getElementById("toastContainer");
  if (!container) {
    container = document.createElement("div");
    container.id = "toastContainer";
    container.className = "toast-container position-fixed top-0 end-0 p-3";
    container.style.zIndex = "2100";
    document.body.appendChild(container);
  }

  const colorMap = {
    success: "text-bg-success",
    error: "text-bg-danger",
    warning: "text-bg-warning",
    info: "text-bg-primary",
  };
  const bgClass = colorMap[type] || "text-bg-dark";

  const toastEl = document.createElement("div");
  toastEl.className = `toast align-items-center ${bgClass} border-0 shadow`;
  toastEl.setAttribute("role", "alert");
  toastEl.innerHTML = `
    <div class="d-flex">
      <div class="toast-body fw-medium">${escapeHtml(message)}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
    </div>
  `;
  container.appendChild(toastEl);

  if (window.bootstrap?.Toast) {
    const instance = new window.bootstrap.Toast(toastEl, { delay: 4000 });
    instance.show();
    toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
  } else {
    setTimeout(() => toastEl.remove(), 4000);
  }
}

export function setLoading(active, message = "Processing with AI...") {
  let overlay = document.getElementById("globalLoadingOverlay");
  if (!overlay) {
    overlay = document.createElement("div");
    overlay.id = "globalLoadingOverlay";
    overlay.className = "loading-overlay";
    overlay.innerHTML = `
      <div class="bg-white rounded-4 p-4 text-center shadow-lg" style="min-width: 260px;">
        <div class="spinner-border text-purple mb-3" role="status"></div>
        <div id="globalLoadingText" class="fw-semibold text-dark"></div>
      </div>
    `;
    document.body.appendChild(overlay);
  }
  const textEl = document.getElementById("globalLoadingText");
  if (textEl) textEl.textContent = message;
  overlay.classList.toggle("active", Boolean(active));
}

export async function apiRequest(path, options = {}) {
  const token = getToken();
  const headers = new Headers(options.headers || {});

  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json();
  }

  if (response.status === 401 && !options.skipAuthRedirect) {
    clearAuthSession();
    window.location.href = "/login.html";
    throw new Error(data?.detail || "Session expired. Please log in again.");
  }

  if (!response.ok) {
    const detail = Array.isArray(data?.detail)
      ? data.detail.map((d) => d.msg || d).join("; ")
      : data?.detail || `Request failed (${response.status})`;
    throw new Error(detail);
  }

  return data;
}

export function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function formatScorePill(score) {
  const num = Number(score || 0);
  const cls = num >= 7 ? "score-high" : num >= 5 ? "score-mid" : "score-low";
  return `<span class="score-pill ${cls}">${num.toFixed(1)} / 10</span>`;
}
