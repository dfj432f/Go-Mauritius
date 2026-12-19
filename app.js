let offers = [];

const translations = {
  en: {
    navExplore: "Explore", navHow: "How it works", language: "Language", signIn: "Sign in",
    heroEyebrow: "YOUR ISLAND, YOUR WAY", heroLineOne: "Find your", heroLineTwo: "island moment.",
    heroDescription: "A little escape, a lot of Mauritius. Discover stays, day-outs and experiences chosen with local know-how.",
    heroProof: "Made for locals. Loved by visitors.", heroSticker: "Island<br>time", where: "Where to?", when: "When?", what: "What are you after?",
    allExperiences: "All experiences", stays: "Stays", dayPasses: "Day passes", activities: "Activities", search: "Search",
    localPicks: "A GOOD PLACE TO START", discoverTitle: "A little something for<br>every kind of day.", residentTitle: "I’m a resident", residentSubtitle: "See local offers",
    everything: "Everything", filterRegion: "Filter by region", allMauritius: "All Mauritius", noResults: "No island moments found",
    tryDifferent: "Try another search or clear a filter.", clearFilters: "Clear filters", demoNote: "Preview catalogue · Sample offers and prices are illustrative, not bookable.",
    ourPromise: "A MORE LOCAL WAY TO GET AWAY", localTitle: "Good plans.<br>Good people.<br><span>Good island.</span>",
    localDescription: "We’re building a better way to find the places and people that make Mauritius special. Local businesses, thoughtful picks and all the details up front.",
    explorePicks: "Explore the picks", footerLine: "Made with island feeling, in Mauritius.", dialogNote: "This preview is not a live offer. Booking will be available when verified partner inventory is connected.",
    verified: "Preview offer", details: "Discover", perPerson: "per person", night: "per night", results: count => `${count} local ${count === 1 ? "favourite" : "favourites"} to explore`,
    searchResults: count => `${count} ${count === 1 ? "match" : "matches"} for your search`, residentPrice: "resident offer · eligibility applies"
  },
  fr: {
    navExplore: "Explorer", navHow: "Comment ça marche", language: "Langue", signIn: "Connexion",
    heroEyebrow: "VOTRE ÎLE, À VOTRE FAÇON", heroLineOne: "Trouvez votre", heroLineTwo: "moment d’île.",
    heroDescription: "Une petite escapade, beaucoup de Maurice. Découvrez des séjours, des journées et des expériences sélectionnés avec un regard local.",
    heroProof: "Pensé pour les Mauriciens. Aimé des visiteurs.", heroSticker: "Temps<br>d’île", where: "Où aller ?", when: "Quand ?", what: "Quelle envie ?",
    allExperiences: "Toutes les expériences", stays: "Séjours", dayPasses: "Journées", activities: "Activités", search: "Rechercher",
    localPicks: "UN BON POINT DE DÉPART", discoverTitle: "Une idée pour<br>chaque envie d’évasion.", residentTitle: "Je suis résident", residentSubtitle: "Voir les offres locales",
    everything: "Tout", filterRegion: "Filtrer par région", allMauritius: "Tout Maurice", noResults: "Aucun moment d’île trouvé",
    tryDifferent: "Essayez une autre recherche ou retirez un filtre.", clearFilters: "Effacer les filtres", demoNote: "Catalogue aperçu · Offres et prix d’exemple, non réservables.",
    ourPromise: "L’ÉVASION AU PLUS PRÈS DE CHEZ VOUS", localTitle: "De belles idées.<br>De belles personnes.<br><span>Une belle île.</span>",
    localDescription: "Nous créons une meilleure façon de découvrir les lieux et les personnes qui rendent Maurice si spéciale. Des entreprises locales, des idées choisies et des détails clairs.",
    explorePicks: "Découvrir les idées", footerLine: "Avec un air de l’île, à Maurice.", dialogNote: "Cet aperçu n’est pas une offre en direct. Les réservations seront possibles lorsque les disponibilités de partenaires vérifiés seront connectées.",
    verified: "Offre aperçu", details: "Découvrir", perPerson: "par personne", night: "par nuit", results: count => `${count} ${count === 1 ? "adresse locale" : "adresses locales"} à découvrir`,
    searchResults: count => `${count} ${count === 1 ? "résultat" : "résultats"} pour votre recherche`, residentPrice: "offre résident · conditions applicables"
  }
};

const grid = document.querySelector("#listing-grid");
const emptyState = document.querySelector("#empty-state");
const resultsNote = document.querySelector("#results-note");
const dialog = document.querySelector("#listing-dialog");
const authDialog = document.querySelector("#auth-dialog");
let language = "en";
let activeCategory = "all";
let searched = false;
let currentUser = null;
let csrfToken = "";

async function apiRequest(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.body) headers.set("Content-Type", "application/json");
  if (["POST", "PUT", "DELETE"].includes(options.method)) headers.set("X-CSRF-Token", csrfToken);
  const response = await fetch(path, { ...options, headers, credentials: "same-origin" });
  const payload = await response.json();
  if (!response.ok) {
    const error = new Error(payload.error?.message || "The request could not be completed.");
    error.status = response.status;
    error.code = payload.error?.code;
    throw error;
  }
  return payload;
}

async function refreshSession() {
  const session = await apiRequest("/api/v1/session");
  csrfToken = session.csrf_token;
  currentUser = session.user;
  renderAccount();
}

function renderAccount() {
  const signIn = document.querySelector(".sign-in-button");
  const accountName = document.querySelector("#account-name");
  const signOut = document.querySelector("#sign-out-button");
  signIn.hidden = Boolean(currentUser);
  accountName.hidden = !currentUser;
  signOut.hidden = !currentUser;
  accountName.textContent = currentUser ? currentUser.display_name : "";
  if (currentUser && !currentUser.email_verified) {
    document.querySelector("#auth-status").textContent = "Verify your email before requesting a booking.";
    document.querySelector("#resend-verification").hidden = false;
  } else {
    document.querySelector("#resend-verification").hidden = true;
  }
}

function showAuthMode(mode) {
  const login = mode === "login";
  document.querySelector("#login-form").hidden = !login;
  document.querySelector("#register-form").hidden = login;
  document.querySelector("#show-login").classList.toggle("active", login);
  document.querySelector("#show-register").classList.toggle("active", !login);
  document.querySelector("#auth-title").textContent = login ? "Welcome back" : "Create your account";
  document.querySelector("#auth-status").textContent = "";
  document.querySelector("#auth-status").classList.remove("error");
  document.querySelector("#verification-link").hidden = true;
  document.querySelector("#resend-verification").hidden = !currentUser || currentUser.email_verified;
}

function formatPrice(amount) {
  return `Rs ${amount.toLocaleString("en-MU")}`;
}

function visibleOffers() {
  const term = document.querySelector("#destination").value.trim().toLocaleLowerCase();
  const region = document.querySelector("#region-select").value;
  const resident = document.querySelector("#resident-toggle").checked;
  return offers.filter((offer) => {
    const searchable = [offer.name[language], offer.location[language], offer.region, offer.description[language]].join(" ").toLocaleLowerCase();
    return (activeCategory === "all" || offer.category === activeCategory)
      && (region === "all" || offer.region === region)
      && (!term || searchable.includes(term));
  }).map((offer) => ({ ...offer, shownPrice: resident ? offer.residentPrice : offer.price }));
}

function renderOffers() {
  const t = translations[language];
  const items = visibleOffers();
  grid.innerHTML = items.map((offer) => `
    <article class="listing-card">
      <div class="card-image-wrap">
        <img class="card-image" src="${offer.image}" alt="${offer.alt}" loading="lazy">
        <span class="card-tag">${offer.type[language]}</span>
        <span class="verified-tag">✦ ${t.verified}</span>
      </div>
      <div class="card-body">
        <p class="card-region">${offer.location[language]}</p>
        <h3 class="card-title">${offer.name[language]}</h3>
        <p class="card-description">${offer.description[language]}</p>
        <div class="card-footer">
          <span class="card-price">${formatPrice(offer.shownPrice)}<small>${offer.unit[language]}</small></span>
          <button class="card-details" type="button" data-offer="${offer.id}">${t.details}<span aria-hidden="true">↗</span></button>
        </div>
      </div>
    </article>
  `).join("");
  grid.hidden = items.length === 0;
  emptyState.hidden = items.length !== 0;
  resultsNote.textContent = searched ? t.searchResults(items.length) : t.results(items.length);
}

async function loadOffers() {
  const response = await apiRequest("/api/v1/listings");
  offers = response.listings;
  renderOffers();
}

async function initialize() {
  resultsNote.textContent = "Loading local experiences…";
  try {
    await refreshSession();
    const verificationToken = new URLSearchParams(location.search).get("verify");
    if (verificationToken) {
      try {
        await apiRequest("/api/v1/auth/verify", {
          method: "POST",
          body: JSON.stringify({ token: verificationToken })
        });
        history.replaceState(null, "", location.pathname);
        document.querySelector("#auth-status").textContent = "Email verified. Your account is ready.";
      } catch (error) {
        document.querySelector("#auth-status").textContent = error.message;
        document.querySelector("#auth-status").classList.add("error");
        authDialog.showModal();
      }
      await refreshSession();
    }
    await loadOffers();
  } catch (error) {
    console.error("Could not initialize Go Mauritius:", error);
    grid.hidden = true;
    emptyState.hidden = true;
    resultsNote.textContent = "Could not connect to Go Mauritius. Start the local server and refresh.";
  }
}

function setLanguage(nextLanguage) {
  language = nextLanguage;
  document.documentElement.lang = language;
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    const value = translations[language][element.dataset.i18n];
    if (value) element.innerHTML = value;
  });
  document.querySelector("#destination").placeholder = language === "en" ? "Try Grand Baie, Le Morne…" : "Essayez Grand Baie, Le Morne…";
  renderOffers();
}

function openOffer(offerId) {
  const offer = offers.find((item) => item.id === offerId);
  if (!offer) return;
  const t = translations[language];
  document.querySelector("#dialog-image").src = offer.image;
  document.querySelector("#dialog-image").alt = offer.alt;
  document.querySelector("#dialog-category").textContent = offer.type[language].toLocaleUpperCase();
  document.querySelector("#dialog-title").textContent = offer.name[language];
  document.querySelector("#dialog-location").textContent = offer.location[language];
  document.querySelector("#dialog-description").textContent = offer.description[language];
  const resident = document.querySelector("#resident-toggle").checked;
  const amount = resident ? offer.residentPrice : offer.price;
  document.querySelector("#dialog-price").textContent = `${formatPrice(amount)} · ${offer.unit[language]}`;
  if (resident) {
    const note = document.querySelector(".dialog-disclaimer");
    note.textContent = `${t.residentPrice}. ${t.dialogNote}`;
  } else {
    document.querySelector(".dialog-disclaimer").textContent = t.dialogNote;
  }
  dialog.showModal();
}

document.querySelectorAll(".category-tab").forEach((button) => {
  button.addEventListener("click", () => {
    activeCategory = button.dataset.category;
    document.querySelectorAll(".category-tab").forEach((tab) => tab.classList.toggle("active", tab === button));
    document.querySelector("#category-select").value = activeCategory;
    renderOffers();
  });
});
document.querySelector("#category-select").addEventListener("change", (event) => {
  activeCategory = event.target.value;
  document.querySelectorAll(".category-tab").forEach((tab) => tab.classList.toggle("active", tab.dataset.category === activeCategory));
  renderOffers();
});
document.querySelector("#region-select").addEventListener("change", renderOffers);
document.querySelector("#resident-toggle").addEventListener("change", renderOffers);
document.querySelector("#search-button").addEventListener("click", () => {
  searched = true;
  renderOffers();
  document.querySelector("#discovery-title").scrollIntoView({ behavior: "smooth", block: "start" });
});
document.querySelector("#destination").addEventListener("keydown", (event) => {
  if (event.key === "Enter") document.querySelector("#search-button").click();
});
document.querySelector("#clear-filters").addEventListener("click", () => {
  document.querySelector("#destination").value = "";
  document.querySelector("#region-select").value = "all";
  document.querySelector("#category-select").value = "all";
  document.querySelector("#resident-toggle").checked = false;
  activeCategory = "all";
  searched = false;
  document.querySelectorAll(".category-tab").forEach((tab) => tab.classList.toggle("active", tab.dataset.category === "all"));
  renderOffers();
});
document.querySelector("#language-select").addEventListener("change", (event) => setLanguage(event.target.value));
grid.addEventListener("click", (event) => {
  const button = event.target.closest("[data-offer]");
  if (button) openOffer(button.dataset.offer);
});
document.querySelector("#dialog-close").addEventListener("click", () => dialog.close());
dialog.addEventListener("click", (event) => {
  if (event.target === dialog) dialog.close();
});
document.querySelector("#menu-button").addEventListener("click", (event) => {
  const menu = document.querySelector(".main-nav");
  const open = menu.classList.toggle("open");
  event.currentTarget.setAttribute("aria-expanded", String(open));
});

document.querySelector(".sign-in-button").addEventListener("click", () => {
  showAuthMode("login");
  authDialog.showModal();
});
document.querySelector("#auth-close").addEventListener("click", () => authDialog.close());
document.querySelector("#show-login").addEventListener("click", () => showAuthMode("login"));
document.querySelector("#show-register").addEventListener("click", () => showAuthMode("register"));
document.querySelector("#login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const status = document.querySelector("#auth-status");
  status.classList.remove("error");
  status.textContent = "Signing in…";
  try {
    await apiRequest("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: document.querySelector("#login-email").value,
        password: document.querySelector("#login-password").value
      })
    });
    await refreshSession();
    authDialog.close();
  } catch (error) {
    status.textContent = error.message;
    status.classList.add("error");
  }
});
document.querySelector("#register-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const status = document.querySelector("#auth-status");
  const link = document.querySelector("#verification-link");
  status.classList.remove("error");
  status.textContent = "Creating your account…";
  link.hidden = true;
  try {
    const response = await apiRequest("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({
        display_name: document.querySelector("#register-name").value,
        email: document.querySelector("#register-email").value,
        password: document.querySelector("#register-password").value
      })
    });
    await refreshSession();
    status.textContent = "Account created. Verify your email before requesting a booking.";
    if (response.development_verification_url) {
      link.href = response.development_verification_url;
      link.textContent = "Verify this local test account";
      link.hidden = false;
    }
  } catch (error) {
    status.textContent = error.message;
    status.classList.add("error");
  }
});
document.querySelector("#resend-verification").addEventListener("click", async () => {
  const status = document.querySelector("#auth-status");
  const link = document.querySelector("#verification-link");
  status.classList.remove("error");
  status.textContent = "Sending verification…";
  try {
    const response = await apiRequest("/api/v1/auth/verify/resend", { method: "POST", body: "{}" });
    if (response.development_verification_url) {
      link.href = response.development_verification_url;
      link.textContent = "Verify this local test account";
      link.hidden = false;
    }
    status.textContent = response.email_verified ? "Your email is verified." : "Check your email for the verification link.";
  } catch (error) {
    status.textContent = error.message;
    status.classList.add("error");
  }
});
document.querySelector("#sign-out-button").addEventListener("click", async () => {
  try {
    await apiRequest("/api/v1/auth/logout", { method: "POST", body: "{}" });
    await refreshSession();
  } catch (error) {
    const status = document.querySelector("#auth-status");
    status.textContent = error.message;
    status.classList.add("error");
    authDialog.showModal();
  }
});

initialize();
