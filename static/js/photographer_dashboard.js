/* CaptureMoments — Photographer Studio Dashboard */

document.addEventListener("DOMContentLoaded", () => {
  const navButtons = document.querySelectorAll(".dash-nav-btn");
  const sections = document.querySelectorAll(".dash-section");

  function switchSection(sectionName) {
    navButtons.forEach((btn) => btn.classList.toggle("active", btn.dataset.section === sectionName));
    sections.forEach((sec) => {
      sec.style.display = sec.id === `section-${sectionName}` ? "block" : "none";
    });
  }

  navButtons.forEach((btn) => {
    btn.addEventListener("click", () => switchSection(btn.dataset.section));
  });

  if (window.location.hash === "#earnings") switchSection("earnings");
  if (window.location.hash === "#profile") switchSection("profile");

  // Default slot date to tomorrow
  const tomorrow = new Date(Date.now() + 86400000).toISOString().split("T")[0];
  const slotDateInput = document.getElementById("slotDate");
  if (slotDateInput) {
    slotDateInput.min = new Date().toISOString().split("T")[0];
    slotDateInput.value = tomorrow;
  }

  function renderBookingCard(b, actionsHtml = "") {
    return `
      <article class="booking-card" style="grid-template-columns: 1fr auto;">
        <div>
          <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 6px;">
            <h3 style="font-size: 1.2rem;">${escapeHtml(b.event_type)} &mdash; ${escapeHtml(b.client_name)}</h3>
            <span class="status-badge status-${escapeHtml(b.status)}">${escapeHtml(b.status)}</span>
          </div>
          <p style="font-size: 0.89rem; color: var(--text-secondary);">
            &#128197; ${escapeHtml(b.booking_date)} &bull; &#128337; ${escapeHtml(b.time_slot)} &bull; &#128205; ${escapeHtml(b.event_location)}
          </p>
          <p style="font-size: 0.85rem; color: var(--text-muted); margin-top: 4px;">
            Client Contact: ${escapeHtml(b.client_phone)} &bull; ${escapeHtml(b.client_email)}
            ${b.notes ? `<br />Requirements: ${escapeHtml(b.notes)}` : ""}
          </p>
        </div>
        <div class="booking-actions">
          <strong class="tabular-nums" style="font-size: 1.12rem;">${formatCurrency(b.price)}</strong>
          <div style="display: flex; gap: 8px; flex-wrap: wrap;">${actionsHtml}</div>
        </div>
      </article>
    `;
  }

  function renderEarningsChart(monthlySeries) {
    const container = document.getElementById("earningsChartContainer");
    if (!monthlySeries || !monthlySeries.length) {
      container.innerHTML = `<div class="empty-state">No earnings history available yet.</div>`;
      return;
    }

    const width = 680;
    const height = 250;
    const padL = 56;
    const padR = 24;
    const padT = 24;
    const padB = 42;
    const chartW = width - padL - padR;
    const chartH = height - padT - padB;
    const maxVal = Math.max(...monthlySeries.map((d) => Number(d.earnings)), 15000);
    const barSlot = chartW / monthlySeries.length;
    const barW = Math.min(48, barSlot * 0.56);

    const bars = monthlySeries.map((d, idx) => {
      const val = Number(d.earnings);
      const barH = Math.max(4, (val / maxVal) * chartH);
      const x = padL + idx * barSlot + (barSlot - barW) / 2;
      const y = padT + chartH - barH;
      return `
        <g>
          <rect x="${x}" y="${y}" width="${barW}" height="${barH}" rx="6" fill="#C48341"></rect>
          <text x="${x + barW / 2}" y="${y - 6}" text-anchor="middle" font-size="11" font-weight="700" fill="#1A1918">${formatCurrency(val)}</text>
          <text x="${x + barW / 2}" y="${height - 14}" text-anchor="middle" font-size="11" fill="#5C564F">${escapeHtml(d.label)}</text>
        </g>
      `;
    }).join("");

    container.innerHTML = `
      <svg viewBox="0 0 ${width} ${height}" style="width: 100%; height: auto; max-height: 280px; background: var(--bg-canvas); border-radius: 12px; border: 1px solid var(--border-light);">
        <line x1="${padL}" y1="${padT + chartH}" x2="${width - padR}" y2="${padT + chartH}" stroke="#D3C9BC" stroke-width="1.5" />
        <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + chartH}" stroke="#D3C9BC" stroke-width="1.5" />
        ${bars}
      </svg>
    `;
  }

  async function bookingAction(bookingId, action) {
    try {
      await apiFetch(`/api/photographer/bookings/${bookingId}/${action}`, { method: "POST" });
      showToast(`Booking ${action}ed successfully.`, "success");
      await loadDashboard();
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  async function loadDashboard() {
    try {
      const data = await apiFetch("/api/photographer/dashboard");
      const { profile, metrics, bookings, availability, earnings_series } = data;

      // Overview KPIs
      document.getElementById("kpiMonthEarnings").textContent = formatCurrency(metrics.month_earnings);
      document.getElementById("kpiMonthBookings").textContent = metrics.month_bookings;
      document.getElementById("kpiUpcoming").textContent = metrics.upcoming_count;
      document.getElementById("kpiCompleted").textContent = metrics.completed_count;
      document.getElementById("earningsMonthTotal").textContent = formatCurrency(metrics.month_earnings);
      document.getElementById("earningsCompletedTotal").textContent = metrics.completed_count;

      const pending = bookings.filter((b) => b.status === "pending");
      const confirmed = bookings.filter((b) => b.status === "confirmed");
      const history = bookings.filter((b) => ["completed", "cancelled", "rejected"].includes(b.status));
      const upcoming = bookings.filter((b) => ["pending", "confirmed"].includes(b.status));

      const pendingBadge = document.getElementById("pendingBadgeCount");
      if (pending.length > 0) {
        pendingBadge.style.display = "inline-block";
        pendingBadge.textContent = pending.length;
      } else {
        pendingBadge.style.display = "none";
      }

      // Section A: Upcoming Schedules Table
      const schedBody = document.getElementById("upcomingSchedulesBody");
      if (!upcoming.length) {
        schedBody.innerHTML = `<tr><td colspan="7" style="text-align: center; color: var(--text-muted); padding: 24px;">No upcoming scheduled shoots yet.</td></tr>`;
      } else {
        schedBody.innerHTML = upcoming.map((b) => `
          <tr>
            <td><strong>${escapeHtml(b.client_name)}</strong></td>
            <td>${escapeHtml(b.event_type)}</td>
            <td class="tabular-nums">${escapeHtml(b.booking_date)}</td>
            <td class="tabular-nums">${escapeHtml(b.time_slot)}</td>
            <td>${escapeHtml(b.event_location)}</td>
            <td><span class="status-badge status-${escapeHtml(b.status)}">${escapeHtml(b.status)}</span></td>
            <td>
              ${b.status === "confirmed"
                ? `<button type="button" class="btn btn-sage btn-sm dash-action-btn" data-id="${b.id}" data-action="complete">Mark Completed</button>`
                : `<button type="button" class="btn btn-primary btn-sm dash-action-btn" data-id="${b.id}" data-action="accept">Accept</button>`
              }
            </td>
          </tr>
        `).join("");
      }

      // Section B: Booking Management
      const incomingEl = document.getElementById("incomingRequestsList");
      incomingEl.innerHTML = pending.length
        ? pending.map((b) => renderBookingCard(b, `
            <button type="button" class="btn btn-sage btn-sm dash-action-btn" data-id="${b.id}" data-action="accept">Accept</button>
            <button type="button" class="btn btn-danger btn-sm dash-action-btn" data-id="${b.id}" data-action="reject">Reject</button>
          `)).join("")
        : `<div class="empty-state">No pending booking requests right now.</div>`;

      const confirmedEl = document.getElementById("confirmedBookingsList");
      confirmedEl.innerHTML = confirmed.length
        ? confirmed.map((b) => renderBookingCard(b, `
            <button type="button" class="btn btn-dark btn-sm dash-action-btn" data-id="${b.id}" data-action="complete">Mark Completed</button>
          `)).join("")
        : `<div class="empty-state">No confirmed upcoming bookings.</div>`;

      const historyEl = document.getElementById("bookingHistoryList");
      historyEl.innerHTML = history.length
        ? history.map((b) => renderBookingCard(b)).join("")
        : `<div class="empty-state">No completed or past bookings yet.</div>`;

      document.querySelectorAll(".dash-action-btn").forEach((btn) => {
        btn.addEventListener("click", () => bookingAction(btn.dataset.id, btn.dataset.action));
      });

      // Section C: Earnings Chart
      renderEarningsChart(earnings_series);

      // Section D: Profile Form Population
      document.getElementById("profilePreviewImg").src = profile.profile_photo;
      document.getElementById("profFullName").value = profile.full_name || "";
      document.getElementById("profPhone").value = profile.phone || "";
      document.getElementById("profLocation").value = profile.location || "";
      document.getElementById("profExperience").value = profile.experience_years ?? 0;
      document.getElementById("profSpecialization").value = profile.specialization || "Wedding & Pre-Wedding";
      document.getElementById("profPrice").value = profile.starting_price ?? 12000;
      document.getElementById("profPricingDetails").value = profile.pricing_details || "";
      document.getElementById("profAbout").value = profile.about || "";

      // Section D: Availability Table
      const availBody = document.getElementById("availabilityTableBody");
      if (!availability.length) {
        availBody.innerHTML = `<tr><td colspan="4" style="text-align: center; color: var(--text-muted); padding: 20px;">No slots added yet. Add your first open date above.</td></tr>`;
      } else {
        availBody.innerHTML = availability.map((slot) => `
          <tr>
            <td class="tabular-nums">${escapeHtml(slot.available_date)}</td>
            <td class="tabular-nums">${escapeHtml(slot.time_slot)}</td>
            <td>
              <span class="status-badge ${slot.is_booked ? "status-pending" : "status-confirmed"}">
                ${slot.is_booked ? "Reserved" : "Available"}
              </span>
            </td>
            <td>
              ${slot.is_booked
                ? `<span style="font-size: 0.82rem; color: var(--text-muted);">Locked by booking</span>`
                : `<button type="button" class="btn btn-outline btn-sm delete-slot-btn" data-id="${slot.id}">Remove</button>`
              }
            </td>
          </tr>
        `).join("");

        availBody.querySelectorAll(".delete-slot-btn").forEach((btn) => {
          btn.addEventListener("click", async () => {
            try {
              await apiFetch(`/api/photographer/availability/${btn.dataset.id}`, { method: "DELETE" });
              showToast("Availability slot removed.", "success");
              await loadDashboard();
            } catch (err) {
              showToast(err.message, "error");
            }
          });
        });
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  document.getElementById("profileUpdateForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      full_name: document.getElementById("profFullName").value.trim(),
      phone: document.getElementById("profPhone").value.trim(),
      location: document.getElementById("profLocation").value.trim(),
      experience_years: Number(document.getElementById("profExperience").value),
      specialization: document.getElementById("profSpecialization").value,
      starting_price: Number(document.getElementById("profPrice").value),
      pricing_details: document.getElementById("profPricingDetails").value.trim(),
      about: document.getElementById("profAbout").value.trim(),
    };
    try {
      await apiFetch("/api/photographer/profile", { method: "PUT", body });
      showToast("Profile updated successfully!", "success");
      document.getElementById("studioHeading").textContent = `Welcome, ${body.full_name}`;
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("photoUploadForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fileInput = document.getElementById("profilePhotoInput");
    if (!fileInput.files.length) return;
    const formData = new FormData();
    formData.append("photo", fileInput.files[0]);
    try {
      const data = await apiFetch("/api/photographer/profile/photo", {
        method: "POST",
        body: formData,
      });
      document.getElementById("profilePreviewImg").src = data.profile_photo;
      showToast("Profile photo uploaded!", "success");
      fileInput.value = "";
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("addSlotForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      available_date: document.getElementById("slotDate").value,
      time_slot: document.getElementById("slotTime").value,
    };
    try {
      await apiFetch("/api/photographer/availability", { method: "POST", body });
      showToast("Open time slot added!", "success");
      await loadDashboard();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  loadDashboard();
});
