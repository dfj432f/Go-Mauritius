const accountFeedback = document.querySelector("#account-feedback");
const accountForms = document.querySelector("#account-forms");
const accountProfile = document.querySelector("#account-profile");
const loginPanel = document.querySelector("#login-panel");
const registerPanel = document.querySelector("#register-panel");

function showFeedback(message, isError = false) {
  accountFeedback.textContent = message;
  accountFeedback.className = `account-feedback is-visible${isError ? " is-error" : ""}`;
}

function showProfile(user) {
  accountForms.hidden = true;
  accountProfile.hidden = false;
  document.querySelector("#profile-name").textContent = user.name;
  document.querySelector("#profile-email").textContent = user.email;
}

function showTab(tab) {
  const isRegister = tab === "register";
  loginPanel.hidden = isRegister;
  registerPanel.hidden = !isRegister;
  document.querySelector("#login-tab").classList.toggle("is-active", !isRegister);
  document.querySelector("#register-tab").classList.toggle("is-active", isRegister);
  document.querySelector("#login-tab").setAttribute("aria-selected", String(!isRegister));
  document.querySelector("#register-tab").setAttribute("aria-selected", String(isRegister));
  accountFeedback.className = "account-feedback";
  accountFeedback.textContent = "";
}

async function submitAccountForm(event, endpoint) {
  event.preventDefault();
  const form = event.currentTarget;
  if (!form.reportValidity()) return;

  const button = form.querySelector('button[type="submit"]');
  button.disabled = true;
  showFeedback("One moment…");
  const payload = Object.fromEntries(new FormData(form));

  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Couldn't complete that request.");
    showProfile(data.user);
    window.goMauritiusUser = data.user;
  } catch (error) {
    showFeedback(error.message, true);
  } finally {
    button.disabled = false;
  }
}

document.querySelector("#login-tab").addEventListener("click", () => showTab("login"));
document.querySelector("#register-tab").addEventListener("click", () => showTab("register"));
document.querySelector("#login-form").addEventListener("submit", (event) => {
  submitAccountForm(event, "/api/login");
});
document.querySelector("#register-form").addEventListener("submit", (event) => {
  submitAccountForm(event, "/api/register");
});
document.querySelector("#signout-button").addEventListener("click", async () => {
  const response = await fetch("/api/logout", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: "{}",
  });
  if (!response.ok) {
    showFeedback("Couldn't sign out. Please try again.", true);
    return;
  }
  window.goMauritiusUser = null;
  accountProfile.hidden = true;
  accountForms.hidden = false;
  showTab("login");
});

document.querySelectorAll(".current-year").forEach((element) => {
  element.textContent = new Date().getFullYear();
});

fetch("/api/session")
  .then((response) => response.json())
  .then(({ user }) => {
    window.goMauritiusUser = user;
    if (user) showProfile(user);
  })
  .catch(() => {
    window.goMauritiusUser = null;
  });
