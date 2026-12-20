const dealsGrid = document.querySelector("#deals-grid");
const dealsLoading = document.querySelector("#deals-loading");
const priceFormat = new Intl.NumberFormat("en-MU", {
  style: "currency",
  currency: "MUR",
  maximumFractionDigits: 0,
});

function safeText(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character]);
}

async function loadDeals() {
  try {
    const response = await fetch("/api/deals");
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Couldn't load the deals.");

    dealsGrid.innerHTML = data.deals.map((stay) => {
      const offer = stay.deal;
      const discountedPrice = Math.round(stay.price_per_night * (1 - offer.discount_percent / 100));
      return `
        <article class="deal-card">
          <a class="deal-image-link" href="/deal.html?id=${encodeURIComponent(stay.id)}" aria-label="See ${safeText(stay.name)} deal">
            <img class="deal-image" src="${safeText(stay.image)}" alt="${safeText(stay.name)} in ${safeText(stay.location)}" loading="lazy" />
            <span class="deal-tag">${safeText(offer.tag)}</span>
          </a>
          <div class="deal-card-copy">
            <div class="stay-topline">
              <span>${safeText(stay.region)} · ${safeText(stay.category)}</span>
              <span class="stay-rating"><span aria-hidden="true">★</span> ${Number(stay.rating).toFixed(2)}</span>
            </div>
            <h3>${safeText(offer.label)}</h3>
            <p class="deal-property">${safeText(stay.name)} · ${safeText(stay.location)}</p>
            <p class="deal-summary">${safeText(stay.summary)}</p>
            <div class="deal-price-row">
              <span><del>${priceFormat.format(stay.price_per_night)}</del> <strong>${priceFormat.format(discountedPrice)}</strong><small> / night</small></span>
              <a class="deal-open-button" href="/deal.html?id=${encodeURIComponent(stay.id)}">View deal <span aria-hidden="true">↗</span></a>
            </div>
          </div>
        </article>`;
    }).join("");
  } catch (error) {
    dealsGrid.innerHTML = `<p class="empty-message">${safeText(error.message)} Please try again.</p>`;
  } finally {
    dealsLoading.hidden = true;
  }
}

document.querySelectorAll(".current-year").forEach((element) => {
  element.textContent = new Date().getFullYear();
});
loadDeals();
