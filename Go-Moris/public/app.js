const searchForm = document.querySelector("#search-form");
const destinationInput = document.querySelector("#destination");
const checkInInput = document.querySelector("#check-in");
const checkOutInput = document.querySelector("#check-out");
const guestsInput = document.querySelector("#guests");
const stayGrid = document.querySelector("#stay-grid");
const resultsCount = document.querySelector("#results-count");
const loadingMessage = document.querySelector("#loading-message");
const bookingDialog = document.querySelector("#booking-dialog");
const bookingForm = document.querySelector("#booking-form");
const feedback = document.querySelector("#form-feedback");

const currency = new Intl.NumberFormat("en-MU", {
  style: "currency",
  currency: "MUR",
  maximumFractionDigits: 0,
});

function formatDate(value) {
  if (!value) return "";
  return new Intl.DateTimeFormat("en-MU", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(new Date(`${value}T00:00:00`));
}

function setDefaultDates() {
  const today = new Date();
  const checkIn = new Date(today);
  checkIn.setDate(today.getDate() + 14);
  const checkOut = new Date(checkIn);
  checkOut.setDate(checkIn.getDate() + 7);
  const toInputDate = (date) => {
    const localDate = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
    return localDate.toISOString().slice(0, 10);
  };

  const minimum = toInputDate(today);
  checkInInput.min = minimum;
  checkOutInput.min = minimum;
  checkInInput.value = toInputDate(checkIn);
  checkOutInput.value = toInputDate(checkOut);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => {
    const replacements = {
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    };
    return replacements[character];
  });
}

function getFavorites() {
  try {
    const saved = JSON.parse(localStorage.getItem("go-mauritius-favorites") || "[]");
    return new Set(Array.isArray(saved) ? saved : []);
  } catch {
    return new Set();
  }
}

function saveFavorites(favorites) {
  try {
    localStorage.setItem("go-mauritius-favorites", JSON.stringify([...favorites]));
  } catch {
    // Favorites are optional when browser storage is unavailable.
  }
}

function renderStays(stays) {
  resultsCount.textContent = `${stays.length} ${stays.length === 1 ? "stay" : "stays"} to explore`;

  if (stays.length === 0) {
    stayGrid.innerHTML =
      '<p class="empty-message">No stays found in that area. Try another part of the island.</p>';
    return;
  }

  const favorites = getFavorites();
  stayGrid.innerHTML = stays
    .map((stay) => {
      const isFavorite = favorites.has(stay.id);
      const deal = stay.deal;
      const discountedPrice = deal
        ? Math.round(stay.price_per_night * (1 - deal.discount_percent / 100))
        : stay.price_per_night;
      const amenities = stay.amenities
        .slice(0, 3)
        .map((amenity) => `<span class="amenity">${escapeHtml(amenity)}</span>`)
        .join("");

      return `
        <article class="stay-card">
          <div class="stay-photo-wrap">
            <img class="stay-photo" src="${escapeHtml(stay.image)}" alt="${escapeHtml(stay.name)} in ${escapeHtml(stay.location)}" loading="lazy" />
            <span class="stay-badge">${escapeHtml(stay.badge)}</span>
            ${deal ? `<a class="deal-tag stay-deal-tag" href="/deal.html?id=${encodeURIComponent(stay.id)}">${escapeHtml(deal.tag)}</a>` : ""}
            <button
              class="favorite-button${isFavorite ? " is-favorite" : ""}"
              type="button"
              data-favorite="${escapeHtml(stay.id)}"
              aria-label="${isFavorite ? "Remove from" : "Add to"} favourites"
              aria-pressed="${isFavorite}"
            >${isFavorite ? "♥" : "♡"}</button>
          </div>
          <div class="stay-details">
            <div class="stay-topline">
              <span>${escapeHtml(stay.category)} &nbsp;·&nbsp; ${escapeHtml(stay.location)}</span>
              <span class="stay-rating"><span aria-hidden="true">★</span> ${Number(stay.rating).toFixed(2)}</span>
            </div>
            <h3 class="stay-title">${deal ? `<a href="/deal.html?id=${encodeURIComponent(stay.id)}">${escapeHtml(stay.name)}</a>` : escapeHtml(stay.name)}</h3>
            <p class="stay-summary">${escapeHtml(stay.summary)}</p>
            ${deal ? `<a class="stay-deal-link" href="/deal.html?id=${encodeURIComponent(stay.id)}">${escapeHtml(deal.label)} · Save ${deal.discount_percent}% <span aria-hidden="true">↗</span></a>` : ""}
            <div class="stay-amenities">${amenities}</div>
            <div class="stay-bottom">
              <span class="stay-price">${deal ? `<del>${currency.format(stay.price_per_night)}</del> ` : ""}<strong>${currency.format(discountedPrice)}</strong> / night</span>
              <button
                class="book-button"
                type="button"
                data-book="${escapeHtml(stay.id)}"
                data-name="${escapeHtml(stay.name)}"
              >Ask to book <span aria-hidden="true">↗</span></button>
            </div>
          </div>
        </article>`;
    })
    .join("");
}

async function loadStays(destination = destinationInput.value.trim()) {
  loadingMessage.hidden = false;
  stayGrid.replaceChildren();
  resultsCount.textContent = "";

  const params = new URLSearchParams({
    destination,
    guests: guestsInput.value,
  });

  try {
    const response = await fetch(`/api/stays?${params}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Couldn't load stays.");
    renderStays(data.stays);
  } catch (error) {
    stayGrid.innerHTML = `<p class="empty-message">${escapeHtml(error.message)} Please try again.</p>`;
  } finally {
    loadingMessage.hidden = true;
  }
}

function openBooking(stayId, stayName) {
  document.querySelector("#booking-stay-id").value = stayId;
  document.querySelector("#booking-check-in").value = checkInInput.value;
  document.querySelector("#booking-check-out").value = checkOutInput.value;
  document.querySelector("#booking-guests").value = guestsInput.value;
  document.querySelector("#dialog-stay-name").textContent = stayName;
  document.querySelector("#booking-dates").textContent =
    `${formatDate(checkInInput.value)} — ${formatDate(checkOutInput.value)} · ${guestsInput.value} ${guestsInput.value === "1" ? "guest" : "guests"}`;

  feedback.textContent = "";
  feedback.className = "form-feedback";
  bookingForm.reset();
  document.querySelector("#booking-stay-id").value = stayId;
  document.querySelector("#booking-check-in").value = checkInInput.value;
  document.querySelector("#booking-check-out").value = checkOutInput.value;
  document.querySelector("#booking-guests").value = guestsInput.value;
  bookingForm.elements["guest-name"].value = window.goMauritiusUser?.name || "";
  bookingForm.elements.email.value = window.goMauritiusUser?.email || "";
  bookingDialog.showModal();
}

searchForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!searchForm.reportValidity()) return;
  if (checkOutInput.value <= checkInInput.value) {
    checkOutInput.setCustomValidity("Check-out must be after check-in.");
    checkOutInput.reportValidity();
    checkOutInput.setCustomValidity("");
    return;
  }

  document.querySelectorAll(".filter-chip").forEach((chip) => {
    chip.classList.toggle("is-active", chip.dataset.destination === "");
  });
  loadStays();
  document.querySelector("#stays").scrollIntoView({ behavior: "smooth" });
});

document.querySelectorAll(".filter-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    const destination = chip.dataset.destination || "";
    destinationInput.value = "";
    document.querySelectorAll(".filter-chip").forEach((item) => {
      item.classList.toggle("is-active", item === chip);
    });
    loadStays(destination);
  });
});

stayGrid.addEventListener("click", (event) => {
  const favoriteButton = event.target.closest("[data-favorite]");
  if (favoriteButton) {
    const favorites = getFavorites();
    const stayId = favoriteButton.dataset.favorite;
    if (favorites.has(stayId)) favorites.delete(stayId);
    else favorites.add(stayId);
    saveFavorites(favorites);
    favoriteButton.classList.toggle("is-favorite", favorites.has(stayId));
    favoriteButton.setAttribute("aria-pressed", String(favorites.has(stayId)));
    favoriteButton.setAttribute(
      "aria-label",
      `${favorites.has(stayId) ? "Remove from" : "Add to"} favourites`,
    );
    favoriteButton.textContent = favorites.has(stayId) ? "♥" : "♡";
    return;
  }

  const bookButton = event.target.closest("[data-book]");
  if (bookButton) openBooking(bookButton.dataset.book, bookButton.dataset.name);
});

document.querySelector("#close-dialog").addEventListener("click", () => {
  bookingDialog.close();
});

bookingDialog.addEventListener("click", (event) => {
  if (event.target === bookingDialog) bookingDialog.close();
});

bookingForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!bookingForm.reportValidity()) return;

  const submitButton = bookingForm.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  feedback.textContent = "Sending your request…";
  feedback.className = "form-feedback is-visible";

  const formData = new FormData(bookingForm);
  const payload = {
    stay_id: formData.get("stay-id"),
    guest_name: formData.get("guest-name"),
    email: formData.get("email"),
    check_in: formData.get("check-in"),
    check_out: formData.get("check-out"),
    guests: Number(formData.get("guests")),
    message: formData.get("message"),
  };

  try {
    const response = await fetch("/api/bookings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Couldn't send your request.");

    feedback.textContent = `${data.message} Estimated total: ${currency.format(data.estimated_total)}. Reference: ${data.request_id}.`;
    feedback.className = "form-feedback is-visible";
    bookingForm.reset();
  } catch (error) {
    feedback.textContent = error.message;
    feedback.className = "form-feedback is-visible is-error";
  } finally {
    submitButton.disabled = false;
  }
});

checkInInput.addEventListener("change", () => {
  checkOutInput.min = checkInInput.value || checkInInput.min;
  if (checkOutInput.value <= checkInInput.value) {
    const nextDay = new Date(`${checkInInput.value}T00:00:00`);
    nextDay.setDate(nextDay.getDate() + 1);
    const localDate = new Date(nextDay.getTime() - nextDay.getTimezoneOffset() * 60_000);
    checkOutInput.value = localDate.toISOString().slice(0, 10);
  }
});

document.querySelector("#current-year").textContent = new Date().getFullYear();
document.querySelectorAll(".current-year").forEach((element) => {
  element.textContent = new Date().getFullYear();
});
setDefaultDates();
loadStays("");
