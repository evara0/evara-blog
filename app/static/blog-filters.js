// Browsers may restore edited form controls from the previous history entry.
// Keep those controls consistent with the server-rendered results for its URL.
window.addEventListener("pageshow", () => {
  const params = new URLSearchParams(location.search);
  const form = document.getElementById("blog-filters");
  form.elements.q.value = params.get("q") || "";
  const year = document.getElementById("blog-year");
  year.value = params.get("year") || "";
  const sort = document.getElementById("blog-sort");
  sort.value = params.get("sort") === "oldest" ? "oldest" : "newest";
});

for (const id of ["blog-year", "blog-sort"]) {
  document.getElementById(id).addEventListener("change", () => {
    document.getElementById("blog-filters").requestSubmit();
  });
}
