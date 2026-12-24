// Starter site frontend — PHASE 4 website development
// Vanilla JavaScript only; no frontend frameworks.

(function () {
    "use strict";

    // Highlight the current page in the navigation.
    var links = document.querySelectorAll(".main-nav a");
    var currentPath = window.location.pathname;

    links.forEach(function (link) {
        if (link.getAttribute("href") === currentPath) {
            link.classList.add("active");
        }
    });

    // Simple interactive behavior: toggle the note section visibility.
    var notes = document.querySelectorAll(".note");
    notes.forEach(function (note) {
        note.style.cursor = "pointer";
        note.addEventListener("click", function () {
            var hidden = note.style.display === "none";
            note.style.display = hidden ? "block" : "none";
        });
    });
})();
