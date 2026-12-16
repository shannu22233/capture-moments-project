/* CaptureMoments — Photographer Profile, Calendar & Booking */

document.addEventListener("DOMContentLoaded", () => {
  let availabilityList = Array.isArray(window.INITIAL_AVAILABILITY) ? window.INITIAL_AVAILABILITY : [];
  const photographerId = window.PHOTOGRAPHER_ID;

  const calMonthLabel = document.getElementById("calMonthLabel");
  const calendarDaysGrid = document.getElementById("calendarDaysGrid");
  const calPrevBtn = document.getElementById("calPrevBtn");
  const calNextBtn = document.getElementById("calNextBtn");
  const timeSlotsContainer = document.getElementById("timeSlotsContainer");
  const selectedDateLabel = document.getElementById("selectedDateLabel");
  const bookingAvailabilityInput = document.getElementById("bookingAvailabilityId");
  const bookingForm = document.getElementById("bookingForm");

  // Lightbox setup
  const lightboxModal = document.getElementById("lightboxModal");
  const lightboxImg = document.getElementById("lightboxImg");
  document.querySelectorAll(".portfolio-item").forEach((item) => {
    item.addEventListener("click", () => {
      lightboxImg.src = item.dataset.src;
      lightboxModal.classList.add("open");
    });
  });
  lightboxModal?.addEventListener("click", () => {
    lightboxModal.classList.remove("open");
  });

  const now = new Date();
  let viewYear = now.getFullYear();
  let viewMonth = now.getMonth();
  let selectedDateStr = null;

  // Jump initial calendar view to first open date if available
  const firstOpen = availabilityList.find((s) => !s.is_booked);
  if (firstOpen) {
    const [y, m] = firstOpen.available_date.split("-").map(Number);
    if (y && m) {
      viewYear = y;
      viewMonth = m - 1;
      selectedDateStr = firstOpen.available_date;
    }
  }

  function groupSlotsByDate() {
    const map = {};
    for (const slot of availabilityList) {
      if (!map[slot.available_date]) map[slot.available_date] = [];
      map[slot.available_date].push(slot);
    }
    return map;
  }

  function renderSlotsForDate(dateStr) {
    selectedDateStr = dateStr;
    bookingAvailabilityInput.value = "";
    const slots = groupSlotsByDate()[dateStr] || [];
    selectedDateLabel.textContent = dateStr ? `(${dateStr})` : "";

    if (!slots.length) {
      timeSlotsContainer.innerHTML = `<p style="font-size: 0.86rem; color: var(--text-muted);">No time slots listed for this date.</p>`;
      return;
    }

    timeSlotsContainer.innerHTML = slots.map((slot) => {
      if (slot.is_booked) {
        return `<button type="button" class="slot-btn booked" disabled title="Already reserved">${escapeHtml(slot.time_slot)} (Booked)</button>`;
      }
      return `<button type="button" class="slot-btn" data-slot-id="${slot.id}">${escapeHtml(slot.time_slot)}</button>`;
    }).join("");

    timeSlotsContainer.querySelectorAll(".slot-btn:not(.booked)").forEach((btn) => {
      btn.addEventListener("click", () => {
        timeSlotsContainer.querySelectorAll(".slot-btn").forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
        bookingAvailabilityInput.value = btn.dataset.slotId;
      });
    });
  }

  function renderCalendar() {
    const monthNames = [
      "January", "February", "March", "April", "May", "June",
      "July", "August", "September", "October", "November", "December"
    ];
    calMonthLabel.textContent = `${monthNames[viewMonth]} ${viewYear}`;

    const firstDayIdx = new Date(viewYear, viewMonth, 1).getDay();
    const totalDays = new Date(viewYear, viewMonth + 1, 0).getDate();
    const slotMap = groupSlotsByDate();

    let html = "";
    for (let i = 0; i < firstDayIdx; i++) {
      html += `<span></span>`;
    }

    for (let d = 1; d <= totalDays; d++) {
      const mm = String(viewMonth + 1).padStart(2, "0");
      const dd = String(d).padStart(2, "0");
      const dateStr = `${viewYear}-${mm}-${dd}`;
      const daySlots = slotMap[dateStr] || [];
      const hasOpen = daySlots.some((s) => !s.is_booked);
      const allBooked = daySlots.length > 0 && !hasOpen;

      let cls = "cal-day";
      let disabledAttr = "";
      if (hasOpen) {
        cls += " has-slots";
      } else if (allBooked) {
        cls += " fully-booked";
        disabledAttr = "disabled";
      } else {
        cls += " disabled";
        disabledAttr = "disabled";
      }
      if (dateStr === selectedDateStr) cls += " selected";

      html += `<button type="button" class="${cls}" data-date="${dateStr}" ${disabledAttr}>${d}</button>`;
    }

    calendarDaysGrid.innerHTML = html;

    calendarDaysGrid.querySelectorAll(".cal-day:not([disabled])").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedDateStr = btn.dataset.date;
        renderCalendar();
        renderSlotsForDate(selectedDateStr);
      });
    });

    if (selectedDateStr) {
      renderSlotsForDate(selectedDateStr);
    }
  }

  calPrevBtn.addEventListener("click", () => {
    viewMonth -= 1;
    if (viewMonth < 0) {
      viewMonth = 11;
      viewYear -= 1;
    }
    renderCalendar();
  });

  calNextBtn.addEventListener("click", () => {
    viewMonth += 1;
    if (viewMonth > 11) {
      viewMonth = 0;
      viewYear += 1;
    }
    renderCalendar();
  });

  async function refreshAvailability() {
    try {
      const data = await apiFetch(`/api/photographers/${photographerId}/availability`);
      availabilityList = data.availability || [];
      renderCalendar();
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  bookingForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const availabilityId = bookingAvailabilityInput.value;
    if (!availabilityId) {
      showToast("Please select an available date and time slot first.", "error");
      return;
    }

    const body = {
      photographer_id: photographerId,
      availability_id: Number(availabilityId),
      event_type: document.getElementById("bookingEventType").value,
      event_location: document.getElementById("bookingEventLocation").value.trim(),
      notes: document.getElementById("bookingNotes").value.trim(),
    };

    try {
      await apiFetch("/api/bookings", { method: "POST", body });
      showToast("Booking request submitted! Redirecting to My Bookings...", "success");
      await refreshAvailability();
      setTimeout(() => {
        window.location.href = "/client/bookings";
      }, 900);
    } catch (err) {
      showToast(err.message, "error");
      await refreshAvailability();
    }
  });

  renderCalendar();
});
