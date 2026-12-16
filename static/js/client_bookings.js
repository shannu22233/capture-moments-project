/* CaptureMoments — Client My Bookings Dashboard */

document.addEventListener("DOMContentLoaded", () => {
  let allBookings = [];
  let currentFilter = "upcoming";

  const listContainer = document.getElementById("clientBookingsList");
  const reviewModal = document.getElementById("reviewModal");
  const reviewForm = document.getElementById("reviewForm");
  const closeReviewModalBtn = document.getElementById("closeReviewModalBtn");

  function updateCounts() {
    const upcoming = allBookings.filter((b) => b.status === "pending" || b.status === "confirmed").length;
    const completed = allBookings.filter((b) => b.status === "completed").length;
    const cancelled = allBookings.filter((b) => b.status === "cancelled" || b.status === "rejected").length;
    document.getElementById("countUpcoming").textContent = upcoming;
    document.getElementById("countCompleted").textContent = completed;
    document.getElementById("countCancelled").textContent = cancelled;
    document.getElementById("countAll").textContent = allBookings.length;
  }

  function filteredBookings() {
    if (currentFilter === "upcoming") {
      return allBookings.filter((b) => b.status === "pending" || b.status === "confirmed");
    }
    if (currentFilter === "completed") {
      return allBookings.filter((b) => b.status === "completed");
    }
    if (currentFilter === "cancelled") {
      return allBookings.filter((b) => b.status === "cancelled" || b.status === "rejected");
    }
    return allBookings;
  }

  function renderBookings() {
    const items = filteredBookings();
    if (!items.length) {
      listContainer.innerHTML = `
        <div class="empty-state">
          <h3 style="margin-bottom: 8px;">No bookings in this view</h3>
          <p style="margin-bottom: 16px;">Explore our curated photographers to schedule your next session.</p>
          <a href="/client/dashboard" class="btn btn-primary btn-sm">Explore Photographers</a>
        </div>
      `;
      return;
    }

    listContainer.innerHTML = items.map((b) => {
      const canCancel = b.status === "pending" || b.status === "confirmed";
      const canReview = b.status === "completed" && !b.has_review;

      return `
        <article class="booking-card">
          <img src="${escapeHtml(b.photographer_photo)}" alt="${escapeHtml(b.photographer_name)}" class="booking-thumb" />
          <div>
            <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 6px;">
              <h3 style="font-size: 1.25rem;">${escapeHtml(b.event_type)}</h3>
              <span class="status-badge status-${escapeHtml(b.status)}">${escapeHtml(b.status)}</span>
            </div>
            <p style="font-size: 0.92rem; color: var(--text-secondary);">
              Photographer: <strong><a href="/photographer/${b.photographer_id}" style="text-decoration: underline;">${escapeHtml(b.photographer_name)}</a></strong>
              (${escapeHtml(b.photographer_specialization)}) &bull; ${escapeHtml(b.photographer_phone)}
            </p>
            <p style="font-size: 0.88rem; color: var(--text-secondary); margin-top: 4px;">
              &#128197; ${escapeHtml(b.booking_date)} &bull; &#128337; ${escapeHtml(b.time_slot)} &bull; &#128205; ${escapeHtml(b.event_location)}
            </p>
            ${b.notes ? `<p style="font-size: 0.84rem; color: var(--text-muted); margin-top: 4px;">Notes: ${escapeHtml(b.notes)}</p>` : ""}
          </div>
          <div class="booking-actions">
            <strong class="tabular-nums" style="font-size: 1.15rem;">${formatCurrency(b.price)}</strong>
            <div style="display: flex; gap: 8px; flex-wrap: wrap;">
              <a href="/photographer/${b.photographer_id}" class="btn btn-outline btn-sm">Profile</a>
              ${canCancel ? `<button type="button" class="btn btn-danger btn-sm cancel-booking-btn" data-id="${b.id}">Cancel</button>` : ""}
              ${canReview ? `<button type="button" class="btn btn-primary btn-sm open-review-btn" data-id="${b.id}" data-name="${escapeHtml(b.photographer_name)}">Leave Review</button>` : ""}
              ${b.has_review ? `<span class="stat-chip" style="font-size: 0.78rem;">Reviewed &#10003;</span>` : ""}
            </div>
          </div>
        </article>
      `;
    }).join("");

    listContainer.querySelectorAll(".cancel-booking-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/bookings/${btn.dataset.id}/cancel`, { method: "POST" });
          showToast("Booking cancelled and slot released.", "success");
          await loadBookings();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    listContainer.querySelectorAll(".open-review-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.getElementById("reviewBookingId").value = btn.dataset.id;
        document.getElementById("reviewModalSubtitle").textContent = `Sharing feedback for ${btn.dataset.name}`;
        reviewModal.classList.add("open");
      });
    });
  }

  async function loadBookings() {
    try {
      const data = await apiFetch("/api/client/bookings");
      allBookings = data.bookings || [];
      updateCounts();
      renderBookings();
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  document.querySelectorAll(".tab-pill").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab-pill").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      currentFilter = tab.dataset.filter;
      renderBookings();
    });
  });

  closeReviewModalBtn.addEventListener("click", () => reviewModal.classList.remove("open"));
  reviewModal.addEventListener("click", (e) => {
    if (e.target === reviewModal) reviewModal.classList.remove("open");
  });

  reviewForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      booking_id: Number(document.getElementById("reviewBookingId").value),
      rating: Number(document.getElementById("reviewRating").value),
      comment: document.getElementById("reviewComment").value.trim(),
    };
    try {
      await apiFetch("/api/reviews", { method: "POST", body });
      showToast("Thank you for your review!", "success");
      reviewModal.classList.remove("open");
      reviewForm.reset();
      await loadBookings();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  loadBookings();
});
