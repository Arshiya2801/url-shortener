document.querySelectorAll("[data-copy]").forEach((button) => {
  button.addEventListener("click", async () => {
    const status = document.querySelector("#copy-status");
    try {
      await navigator.clipboard.writeText(button.dataset.copy);
      status.textContent = "Short link copied.";
      button.textContent = "Copied";
    } catch {
      status.textContent = "Select and copy the link text.";
      button.textContent = "Copy unavailable";
    }
    window.setTimeout(() => { button.textContent = "Copy link"; }, 2000);
  });
});
