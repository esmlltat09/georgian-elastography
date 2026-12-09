// Native disclosure and link navigation keep working when scripting is unavailable.
const menus = document.querySelectorAll("details.site-menu, details.language-picker");

for (const menu of menus) {
  const toggle = menu.querySelector("summary");

  // Keep disclosures exclusive in browsers that lack named details groups.
  menu.addEventListener("toggle", () => {
    if (menu.open) {
      for (const other of menus) {
        if (other !== menu && other.open) other.open = false;
      }
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && menu.open) {
      menu.open = false;
      toggle.focus();
      event.preventDefault();
    }
  });

  document.addEventListener("click", (event) => {
    if (!menu.open || event.defaultPrevented || event.button !== 0 ||
        event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    if (!menu.contains(event.target) || event.target.closest("nav a[href]")) {
      menu.open = false;
    }
  });

  document.addEventListener("focusin", (event) => {
    if (menu.open && !menu.contains(event.target)) menu.open = false;
  });
}
