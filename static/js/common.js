/* CaptureMoments — Shared Utilities */

function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showToast(message, type = "info") {
  const stack = document.getElementById("toastStack");
  if (!stack) return;
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  stack.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateY(8px)";
    toast.style.transition = "all 0.25s ease";
    setTimeout(() => toast.remove(), 260);
  }, 3600);
}

async function apiFetch(url, options = {}) {
  const config = {
    headers: {},
    credentials: "same-origin",
    ...options,
  };
  if (config.body && !(config.body instanceof FormData)) {
    config.headers["Content-Type"] = "application/json";
    if (typeof config.body !== "string") {
      config.body = JSON.stringify(config.body);
    }
  }
  const response = await fetch(url, config);
  let payload = {};
  try {
    payload = await response.json();
  } catch (_) {
    payload = {};
  }
  if (!response.ok) {
    const errMsg = payload.error || `Request failed (${response.status})`;
    throw new Error(errMsg);
  }
  return payload;
}

function formatCurrency(amount) {
  const num = Number(amount || 0);
  return "₹" + num.toLocaleString("en-IN", { maximumFractionDigits: 0 });
}

document.addEventListener("DOMContentLoaded", () => {
  const navToggle = document.getElementById("navToggle");
  const navbar = document.getElementById("siteNavbar");
  if (navToggle && navbar) {
    navToggle.addEventListener("click", () => {
      navbar.classList.toggle("menu-open");
    });
  }

  const logoutBtn = document.getElementById("logoutBtn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", async () => {
      try {
        await apiFetch("/api/auth/logout", { method: "POST" });
        window.location.href = "/";
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }
});
