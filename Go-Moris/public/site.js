async function updateAccountLink() {
  const accountLinks = document.querySelectorAll(".account-link");
  if (!accountLinks.length) return;

  try {
    const response = await fetch("/api/session");
    const { user } = await response.json();
    window.goMauritiusUser = user;
    if (user) {
      accountLinks.forEach((link) => {
        link.textContent = `Hi, ${user.name.split(" ")[0]}`;
        link.setAttribute("aria-label", "Open your account");
      });
    }
  } catch {
    window.goMauritiusUser = null;
  }
}

updateAccountLink();
