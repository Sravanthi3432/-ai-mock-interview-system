/**
 * Authentication handlers for Register and Login pages.
 */

import { apiRequest, clearAuthSession, getToken, saveAuthSession, showToast } from "./api.js";

function isTokenUnexpired(token) {
  try {
    const parts = token.split(".");
    if (parts.length !== 3) return false;
    const base64 = parts[1].replaceAll("-", "+").replaceAll("_", "/");
    const payload = JSON.parse(atob(base64));
    if (!payload.exp) return true;
    return payload.exp * 1000 > Date.now();
  } catch {
    return false;
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  const isAuthPage =
    window.location.pathname.endsWith("login.html") || window.location.pathname.endsWith("register.html");

  if (isAuthPage) {
    const existingToken = getToken();
    if (existingToken) {
      if (!isTokenUnexpired(existingToken)) {
        clearAuthSession();
      } else {
        try {
          await apiRequest("/auth/me", { skipAuthRedirect: true });
          window.location.href = "/dashboard.html";
          return;
        } catch {
          clearAuthSession();
        }
      }
    }
  }

  const registerForm = document.getElementById("registerForm");
  if (registerForm) {
    registerForm.addEventListener("submit", handleRegister);
  }

  const loginForm = document.getElementById("loginForm");
  if (loginForm) {
    loginForm.addEventListener("submit", handleLogin);
  }
});

async function handleRegister(event) {
  event.preventDefault();
  const alertBox = document.getElementById("authAlert");
  const submitBtn = document.getElementById("registerSubmitBtn");

  const fullName = document.getElementById("fullName").value.trim();
  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;
  const confirmPassword = document.getElementById("confirmPassword").value;

  alertBox.classList.add("d-none");

  if (password !== confirmPassword) {
    showAlert(alertBox, "Passwords do not match.");
    return;
  }
  if (password.length < 8 || !/[a-zA-Z]/.test(password) || !/\d/.test(password)) {
    showAlert(alertBox, "Password must be at least 8 characters and include a letter and a number.");
    return;
  }

  submitBtn.disabled = true;
  submitBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-2"></span>Creating account...`;

  try {
    const res = await apiRequest("/auth/register", {
      method: "POST",
      skipAuthRedirect: true,
      body: JSON.stringify({
        full_name: fullName,
        email,
        password,
        confirm_password: confirmPassword,
      }),
    });
    saveAuthSession(res);
    showToast("Account created! Redirecting to dashboard...", "success");
    setTimeout(() => (window.location.href = "/dashboard.html"), 500);
  } catch (err) {
    showAlert(alertBox, err.message);
    submitBtn.disabled = false;
    submitBtn.textContent = "Create Account";
  }
}

async function handleLogin(event) {
  event.preventDefault();
  const alertBox = document.getElementById("authAlert");
  const submitBtn = document.getElementById("loginSubmitBtn");

  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;

  alertBox.classList.add("d-none");
  submitBtn.disabled = true;
  submitBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-2"></span>Signing in...`;

  try {
    const res = await apiRequest("/auth/login", {
      method: "POST",
      skipAuthRedirect: true,
      body: JSON.stringify({ email, password }),
    });
    saveAuthSession(res);
    showToast("Welcome back!", "success");
    setTimeout(() => (window.location.href = "/dashboard.html"), 400);
  } catch (err) {
    showAlert(alertBox, err.message);
    submitBtn.disabled = false;
    submitBtn.textContent = "Sign In";
  }
}

function showAlert(el, message) {
  el.textContent = message;
  el.classList.remove("d-none");
}
