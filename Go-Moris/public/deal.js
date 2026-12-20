const detailRoot = document.querySelector("#deal-detail");
const dealParams = new URLSearchParams(location.search);
const dealId = dealParams.get("id");
const detailCurrency = new Intl.NumberFormat("en-MU", {
  style: "currency",
  currency: "MUR",
  maximumFractionDigits: 0,
});
let selectedStay;

function text(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character]);
}

function inputDate(date) {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 10);
}

function dateLabel(value) {
  return new Intl.DateTimeFormat("en-MU", { day: "numeric", month: "short", year: "numeric" })
    .format(new Date(`${value}T00:00:00`));
}

function refreshQuote() {
  if (!selectedStay) return;
  const arrival = document.querySelector("#deal-check-in").value;
  const departure = document.querySelector("#deal-check-out").value;
  const guests = Number(document.querySelector("#deal-guests").value);
  const checkOut = document.querySelector("#deal-check-out");
  checkOut.min = arrival;

  if (!arrival || !departure || departure <= arrival) {
    document.querySelector("#deal-quote").textContent = "Choose valid dates to see your estimated total.";
    document.querySelector("#deal-book").disabled = true;
    return;
  }

  if (guests > selectedStay.capacity) {
    document.querySelector("#deal-quote").textContent = `This stay fits up to ${selectedStay.capacity} guests.`;
    document.querySelector("#deal-book").disabled = true;
    return;
  }

  const nights = Math.round((new Date(`${departure}T00:00:00`) - new Date(`${arrival}T00:00:00`)) / 86_400_000);
  const discountedNight = Math.round(
    selectedStay.price_per_night * (1 - selectedStay.deal.discount_percent / 100),
  );
  const total = discountedNight * nights;
  document.querySelector("#deal-quote").innerHTML =
    `<strong>${detailCurrency.format(total)}</strong> estimated for ${nights} ${nights === 1 ? "night" : "nights"} <span>· ${detailCurrency.format(discountedNight)} per night after ${selectedStay.deal.discount_percent}% offer</span>`;
  document.querySelector("#deal-book").disabled = false;
}

function renderDeal(stay) {
  selectedStay = stay;
  const deal = stay.deal;
  const discountedNight = Math.round(stay.price_per_night * (1 - deal.discount_percent / 100));
  const today = new Date();
  const arrival = new Date(today);
  arrival.setDate(today.getDate() + 14);
  const departure = new Date(arrival);
  departure.setDate(arrival.getDate() + 5);

  detailRoot.innerHTML = `
    <section class="deal-photo-panel">
      <img src="${text(stay.image)}" alt="${text(stay.name)} in ${text(stay.location)}" />
      <span class="deal-tag detail-deal-tag">${text(deal.tag)}</span>
      <span class="photo-caption">${text(stay.location)} · Mauritius</span>
    </section>
    <div class="deal-detail-content">
      <div class="eyebrow dark-eyebrow"><span class="eyebrow-line"></span> ${text(stay.region).toUpperCase()} · ${text(stay.category).toUpperCase()}</div>
      <h1>${text(stay.name)}</h1>
      <p class="deal-detail-subtitle">${text(stay.summary)}</p>
      <div class="detail-rating"><span aria-hidden="true">★</span> ${Number(stay.rating).toFixed(2)} <span>· ${stay.review_count} guest reviews</span></div>
      <div class="detail-offer">
        <span class="offer-spark" aria-hidden="true">✳</span>
        <div><strong>${text(deal.label)}</strong><p>Save ${deal.discount_percent}% on this sample rate when you choose your stay dates.</p></div>
      </div>
      <div class="detail-amenities">${stay.amenities.map((amenity) => `<span class="amenity">${text(amenity)}</span>`).join("")}</div>
      <section class="date-picker-card" aria-labelledby="date-picker-heading">
        <div class="date-picker-title"><div><span class="eyebrow dark-eyebrow">MAKE IT YOURS</span><h2 id="date-picker-heading">Your dates, <em>your people.</em></h2></div></div>
        <div class="date-picker-fields">
          <label>Check in<input id="deal-check-in" type="date" required min="${inputDate(today)}" value="${inputDate(arrival)}" /></label>
          <label>Check out<input id="deal-check-out" type="date" required min="${inputDate(arrival)}" value="${inputDate(departure)}" /></label>
          <label>Guests<select id="deal-guests">${Array.from({ length: Math.min(stay.capacity, 10) }, (_, index) => `<option value="${index + 1}" ${index === 1 ? "selected" : ""}>${index + 1} ${index === 0 ? "guest" : "guests"}</option>`).join("")}</select></label>
        </div>
        <p class="deal-quote" id="deal-quote"></p>
        <button class="dialog-submit" id="deal-book" type="button">Ask to book these dates <span aria-hidden="true">↗</span></button>
        <p class="form-note">Estimated totals use sample pricing. The host confirms availability and final rates.</p>
      </section>
    </div>`;

  document.querySelectorAll(".current-year").forEach((element) => {
    element.textContent = new Date().getFullYear();
  });
  ["#deal-check-in", "#deal-check-out", "#deal-guests"].forEach((selector) => {
    document.querySelector(selector).addEventListener("change", refreshQuote);
  });
  document.querySelector("#deal-book").addEventListener("click", openBooking);
  refreshQuote();
}

function openBooking() {
  const form = document.querySelector("#booking-form");
  form.elements["stay-id"].value = selectedStay.id;
  form.elements["check-in"].value = document.querySelector("#deal-check-in").value;
  form.elements["check-out"].value = document.querySelector("#deal-check-out").value;
  form.elements.guests.value = document.querySelector("#deal-guests").value;
  document.querySelector("#dialog-stay-name").textContent = selectedStay.name;
  document.querySelector("#booking-dates").textContent =
    `${dateLabel(form.elements["check-in"].value)} — ${dateLabel(form.elements["check-out"].value)} · ${form.elements.guests.value} guests · ${selectedStay.deal.discount_percent}% sample offer`;
  form.elements["guest-name"].value = window.goMauritiusUser?.name || "";
  form.elements.email.value = window.goMauritiusUser?.email || "";
  const feedback = document.querySelector("#form-feedback");
  feedback.textContent = "";
  feedback.className = "form-feedback";
  document.querySelector("#booking-dialog").showModal();
}

async function submitBooking(event) {
  event.preventDefault();
  const form = event.currentTarget;
  if (!form.reportValidity()) return;
  const button = form.querySelector('button[type="submit"]');
  const feedback = document.querySelector("#form-feedback");
  button.disabled = true;
  feedback.textContent = "Sending your request…";
  feedback.className = "form-feedback is-visible";

  const formData = new FormData(form);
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
    feedback.textContent = `${data.message} Estimated total: ${detailCurrency.format(data.estimated_total)}. Reference: ${data.request_id}.`;
    feedback.className = "form-feedback is-visible";
  } catch (error) {
    feedback.textContent = error.message;
    feedback.className = "form-feedback is-visible is-error";
  } finally {
    button.disabled = false;
  }
}

document.querySelector("#close-dialog").addEventListener("click", () => {
  document.querySelector("#booking-dialog").close();
});
document.querySelector("#booking-dialog").addEventListener("click", (event) => {
  if (event.target === event.currentTarget) event.currentTarget.close();
});
document.querySelector("#booking-form").addEventListener("submit", submitBooking);

async function loadDeal() {
  if (!dealId) {
    detailRoot.innerHTML = '<p class="empty-message">Choose a deal from the <a href="/deals.html">deals page</a> to see its details.</p>';
    return;
  }
  try {
    const response = await fetch(`/api/stays/${encodeURIComponent(dealId)}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Couldn't find that stay.");
    if (!data.stay.deal) {
      detailRoot.innerHTML = '<p class="empty-message">This stay does not have a deal at the moment. <a href="/deals.html">Browse current deals</a>.</p>';
      return;
    }
    renderDeal(data.stay);
  } catch (error) {
    detailRoot.innerHTML = `<p class="empty-message">${text(error.message)} <a href="/deals.html">Browse deals</a>.</p>`;
  }
}
loadDeal();
