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

const visitList = document.querySelector("[data-visit-counts-url]");
const counters = visitList?.querySelectorAll("[data-link-id]");

if (counters?.length) {
  const linkRows = visitList.querySelector("[data-link-rows]");
  const rowsById = new Map(
    [...linkRows.children].map((row) => [row.dataset.linkRow, row]),
  );
  let updating = false;
  const timer = window.setInterval(updateVisits, 2000);
  document.addEventListener("visibilitychange", updateVisits);

  async function updateVisits() {
    if (updating || document.hidden) return;
    updating = true;
    try {
      const response = await fetch(visitList.dataset.visitCountsUrl, { cache: "no-store" });
      if (response.status === 401) {
        window.clearInterval(timer);
        document.removeEventListener("visibilitychange", updateVisits);
        return;
      }
      if (!response.ok) return;
      const { counts, order } = await response.json();
      for (const counter of counters) {
        const count = counts[counter.dataset.linkId];
        if (!Number.isInteger(count)) continue;
        const label = count === 1 ? "1 visit" : `${count} visits`;
        if (counter.textContent !== label) counter.textContent = label;
      }
      if (order && !linkRows.contains(document.activeElement)) {
        let position = linkRows.firstElementChild;
        for (const id of order) {
          const row = rowsById.get(String(id));
          if (!row) continue;
          if (row === position) {
            position = position.nextElementSibling;
          } else {
            linkRows.insertBefore(row, position);
          }
        }
      }
    } catch {
      // Keep the last known counts and retry on the next interval.
    } finally {
      updating = false;
    }
  }
}
