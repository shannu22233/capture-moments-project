/* CaptureMoments — Client & Photographer Authentication */

document.addEventListener("DOMContentLoaded", () => {
  const params = new URLSearchParams(window.location.search);
  let activeRole = params.get("role") === "photographer" ? "photographer" : "client";
  let activeMode = params.get("mode") === "register" ? "register" : "login";

  const roleClientBtn = document.getElementById("roleClientBtn");
  const rolePhotographerBtn = document.getElementById("rolePhotographerBtn");
  const tabLoginBtn = document.getElementById("tabLoginBtn");
  const tabRegisterBtn = document.getElementById("tabRegisterBtn");

  const loginForm = document.getElementById("loginForm");
  const clientRegisterForm = document.getElementById("clientRegisterForm");
  const photographerRegisterForm = document.getElementById("photographerRegisterForm");

  const panelHeadline = document.getElementById("authPanelHeadline");
  const panelSubtext = document.getElementById("authPanelSubtext");
  const loginSubmitBtn = document.getElementById("loginSubmitBtn");
  const demoCredText = document.getElementById("demoCredText");
  const fillDemoBtn = document.getElementById("fillDemoBtn");

  function syncUI() {
    roleClientBtn.classList.toggle("active", activeRole === "client");
    rolePhotographerBtn.classList.toggle("active", activeRole === "photographer");
    tabLoginBtn.classList.toggle("active", activeMode === "login");
    tabRegisterBtn.classList.toggle("active", activeMode === "register");

    if (activeRole === "client") {
      panelHeadline.textContent = "Discover & Book Top Photographers";
      panelSubtext.textContent = "Create a client account to explore portfolios, check open dates, and manage your photography sessions.";
      loginSubmitBtn.textContent = "Sign In as Client";
      demoCredText.textContent = "client@capturemoments.in / Client@123";
    } else {
      panelHeadline.textContent = "Manage Your Photography Studio";
      panelSubtext.textContent = "Sign in as a photographer to manage availability, accept bookings, upload photos, and track earnings.";
      loginSubmitBtn.textContent = "Sign In as Photographer";
      demoCredText.textContent = "aarav@capturemoments.in / Photo@123";
    }

    loginForm.style.display = activeMode === "login" ? "block" : "none";
    clientRegisterForm.style.display = activeMode === "register" && activeRole === "client" ? "block" : "none";
    photographerRegisterForm.style.display = activeMode === "register" && activeRole === "photographer" ? "block" : "none";
  }

  roleClientBtn.addEventListener("click", () => {
    activeRole = "client";
    syncUI();
  });

  rolePhotographerBtn.addEventListener("click", () => {
    activeRole = "photographer";
    syncUI();
  });

  tabLoginBtn.addEventListener("click", () => {
    activeMode = "login";
    syncUI();
  });

  tabRegisterBtn.addEventListener("click", () => {
    activeMode = "register";
    syncUI();
  });

  fillDemoBtn.addEventListener("click", () => {
    if (activeRole === "client") {
      document.getElementById("loginEmail").value = "client@capturemoments.in";
      document.getElementById("loginPassword").value = "Client@123";
    } else {
      document.getElementById("loginEmail").value = "aarav@capturemoments.in";
      document.getElementById("loginPassword").value = "Photo@123";
    }
  });

  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = document.getElementById("loginEmail").value.trim();
    const password = document.getElementById("loginPassword").value;
    try {
      const data = await apiFetch("/api/auth/login", {
        method: "POST",
        body: { email, password, role: activeRole },
      });
      showToast("Signed in successfully!", "success");
      window.location.href = data.redirect_url;
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  clientRegisterForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      full_name: document.getElementById("clientFullName").value.trim(),
      email: document.getElementById("clientEmail").value.trim(),
      phone: document.getElementById("clientPhone").value.trim(),
      password: document.getElementById("clientPassword").value,
    };
    try {
      const data = await apiFetch("/api/auth/client/register", { method: "POST", body });
      showToast("Welcome to CaptureMoments!", "success");
      window.location.href = data.redirect_url;
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  photographerRegisterForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      full_name: document.getElementById("photoFullName").value.trim(),
      phone: document.getElementById("photoPhone").value.trim(),
      email: document.getElementById("photoEmail").value.trim(),
      location: document.getElementById("photoLocation").value.trim(),
      experience_years: Number(document.getElementById("photoExperience").value),
      specialization: document.getElementById("photoSpecialization").value,
      password: document.getElementById("photoPassword").value,
    };
    try {
      const data = await apiFetch("/api/auth/photographer/register", { method: "POST", body });
      showToast("Photographer studio created!", "success");
      window.location.href = data.redirect_url;
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  syncUI();
});
