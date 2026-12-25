// Loaded in the head, so the page never flashes in the wrong colours.
const systemDark = window.matchMedia("(prefers-color-scheme: dark)");
const currentTheme = () => localStorage.getItem("theme") || (systemDark.matches ? "dark" : "light");

function showTheme() {
    const theme = currentTheme();
    document.documentElement.dataset.bsTheme = theme;
    const button = document.getElementById("theme-button");
    if (button) {
        button.setAttribute("aria-pressed", String(theme === "dark"));
        button.firstElementChild.className = `fas ${theme === "dark" ? "fa-sun" : "fa-moon"}`;
    }
    document.dispatchEvent(new Event("themechange"));
}

showTheme();
systemDark.addEventListener("change", showTheme);
document.addEventListener("DOMContentLoaded", () => {
    showTheme();
    document.getElementById("theme-button").addEventListener("click", () => {
        localStorage.setItem("theme", currentTheme() === "dark" ? "light" : "dark");
        showTheme();
    });
});
