/* CaptureMoments — Client Discovery & Search Dashboard */

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("photographerFilterForm");
  const searchInput = document.getElementById("filterSearch");
  const locationInput = document.getElementById("filterLocation");
  const categorySelect = document.getElementById("filterCategory");
  const ratingSelect = document.getElementById("filterRating");
  const maxPriceSelect = document.getElementById("filterMaxPrice");
  const resetBtn = document.getElementById("resetFiltersBtn");
  const resultsGrid = document.getElementById("photographersResultsGrid");
  const resultsCount = document.getElementById("resultsCount");

  // Apply initial URL query parameters (e.g. from category links on landing page)
  const params = new URLSearchParams(window.location.search);
  if (params.get("category")) categorySelect.value = params.get("category");
  if (params.get("location")) locationInput.value = params.get("location");
  if (params.get("search")) searchInput.value = params.get("search");

  function renderPhotographers(list) {
    resultsCount.textContent = `${list.length} photographer${list.length === 1 ? "" : "s"} available`;

    if (!list.length) {
      resultsGrid.innerHTML = `
        <div class="empty-state" style="grid-column: 1 / -1;">
          <h3 style="margin-bottom: 8px;">No photographers matched your filters</h3>
          <p>Try widening your price range, clearing the location filter, or browsing another specialization.</p>
        </div>
      `;
      return;
    }

    resultsGrid.innerHTML = list.map((p) => `
      <article class="photographer-card">
        <div class="card-photo-wrap">
          <img src="${escapeHtml(p.profile_photo)}" alt="${escapeHtml(p.full_name)}" />
          <span class="card-badge-spec">${escapeHtml(p.specialization)}</span>
          <span class="card-rating-pill"><span class="star">&#9733;</span> ${Number(p.rating).toFixed(1)} (${p.review_count})</span>
        </div>
        <div class="card-body">
          <h3 class="card-title">${escapeHtml(p.full_name)}</h3>
          <div class="card-meta-list">
            <span>&#128205; ${escapeHtml(p.location)}</span>
            <span>&#128247; ${p.experience_years} yrs exp</span>
          </div>
          <p style="font-size: 0.87rem; color: var(--text-muted); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;">
            ${escapeHtml(p.about || "")}
          </p>
          <div class="card-footer">
            <div class="price-tag">
              <small>Starting at</small>
              <strong class="tabular-nums">${formatCurrency(p.starting_price)}</strong>
            </div>
            <a href="/photographer/${p.id}" class="btn btn-dark btn-sm">View Profile</a>
          </div>
        </div>
      </article>
    `).join("");
  }

  async function loadPhotographers() {
    const query = new URLSearchParams();
    if (searchInput.value.trim()) query.set("search", searchInput.value.trim());
    if (locationInput.value.trim()) query.set("location", locationInput.value.trim());
    if (categorySelect.value) query.set("category", categorySelect.value);
    if (ratingSelect.value) query.set("min_rating", ratingSelect.value);
    if (maxPriceSelect.value) query.set("max_price", maxPriceSelect.value);

    try {
      const data = await apiFetch(`/api/photographers?${query.toString()}`);
      renderPhotographers(data.photographers || []);
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    loadPhotographers();
  });

  [categorySelect, ratingSelect, maxPriceSelect].forEach((el) => {
    el.addEventListener("change", loadPhotographers);
  });

  resetBtn.addEventListener("click", () => {
    searchInput.value = "";
    locationInput.value = "";
    categorySelect.value = "";
    ratingSelect.value = "";
    maxPriceSelect.value = "";
    loadPhotographers();
  });

  loadPhotographers();
});
