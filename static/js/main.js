// ============================================================
// AI Obesity Prediction System - main.js
// Handles: dark/light mode toggle, form submit loading states,
// live BMI preview, and small UX helpers.
// ============================================================

document.addEventListener("DOMContentLoaded", () => {
  // ---- Dark / Light mode toggle ----
  const themeToggle = document.getElementById("themeToggle");
  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const html = document.documentElement;
      const current = html.getAttribute("data-bs-theme");
      const next = current === "dark" ? "light" : "dark";
      html.setAttribute("data-bs-theme", next);
      localStorage.setItem("obesityai-theme", next);
      fetch("/toggle-theme", { method: "POST" }).catch(() => {});
    });
  }
  // Apply stored theme preference on load
  const stored = localStorage.getItem("obesityai-theme");
  if (stored) {
    document.documentElement.setAttribute("data-bs-theme", stored);
  }

  // ---- Show loading overlay on prediction form submit ----
  const predictForm = document.getElementById("predictForm");
  if (predictForm) {
    predictForm.addEventListener("submit", () => {
      const overlay = document.getElementById("loadingOverlay");
      if (overlay) overlay.style.display = "flex";
    });
  }

  // ---- Live BMI calculator on predict form ----
  const heightInput = document.getElementById("height");
  const weightInput = document.getElementById("weight");
  const bmiPreview = document.getElementById("bmiPreview");

  function updateBmiPreview() {
    if (!heightInput || !weightInput || !bmiPreview) return;
    const h = parseFloat(heightInput.value);
    const w = parseFloat(weightInput.value);
    if (h > 0 && w > 0) {
      const bmi = (w / ((h / 100) ** 2)).toFixed(1);
      bmiPreview.textContent = bmi;
      bmiPreview.closest(".bmi-preview-box")?.classList.remove("d-none");
    }
  }
  if (heightInput && weightInput) {
    heightInput.addEventListener("input", updateBmiPreview);
    weightInput.addEventListener("input", updateBmiPreview);
    updateBmiPreview();
  }

  // ---- Auto-dismiss alerts ----
  document.querySelectorAll(".alert").forEach((alertEl) => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
      bsAlert.close();
    }, 6000);
  });
});

// ---- Generic table search filter (used on history page) ----
function filterTable(inputId, tableId) {
  const input = document.getElementById(inputId);
  const table = document.getElementById(tableId);
  if (!input || !table) return;
  input.addEventListener("keyup", () => {
    const term = input.value.toLowerCase();
    table.querySelectorAll("tbody tr").forEach((row) => {
      row.style.display = row.textContent.toLowerCase().includes(term) ? "" : "none";
    });
  });
}
