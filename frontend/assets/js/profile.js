/**
 * User Profile page logic.
 */

import { apiRequest, getStoredUser, showToast } from "./api.js";
import { initAppLayout, refreshTopbarUser } from "./layout.js";

document.addEventListener("DOMContentLoaded", async () => {
  if (!initAppLayout("My Profile")) return;
  await loadProfile();

  document.getElementById("profileForm")?.addEventListener("submit", saveProfile);
});

async function loadProfile() {
  try {
    const data = await apiRequest("/profile");
    document.getElementById("fullName").value = data.full_name || "";
    document.getElementById("email").value = data.email || "";
    document.getElementById("targetRole").value = data.target_role || "";
    document.getElementById("experienceLevel").value = data.experience_level || "";
    document.getElementById("primarySkills").value = data.primary_skills || "";
    document.getElementById("bio").value = data.bio || "";
    document.getElementById("linkedinUrl").value = data.linkedin_url || "";
    document.getElementById("githubUrl").value = data.github_url || "";
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function saveProfile(event) {
  event.preventDefault();
  const btn = document.getElementById("saveProfileBtn");
  btn.disabled = true;

  try {
    const updated = await apiRequest("/profile", {
      method: "PUT",
      body: JSON.stringify({
        full_name: document.getElementById("fullName").value.trim(),
        target_role: document.getElementById("targetRole").value || null,
        experience_level: document.getElementById("experienceLevel").value || null,
        primary_skills: document.getElementById("primarySkills").value.trim() || null,
        bio: document.getElementById("bio").value.trim() || null,
        linkedin_url: document.getElementById("linkedinUrl").value.trim() || null,
        github_url: document.getElementById("githubUrl").value.trim() || null,
      }),
    });

    const user = getStoredUser() || {};
    user.full_name = updated.full_name;
    user.email = updated.email;
    localStorage.setItem("aimock_user", JSON.stringify(user));
    refreshTopbarUser(user);
    showToast("Profile updated successfully!", "success");
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    btn.disabled = false;
  }
}
