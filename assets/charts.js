/**
 * Turns each <div data-chart="name"> into a live chart, made with Scrutable. What's inside it, such as a picture or a
 * table, stays until the chart is ready, and for good if the chart can't load. With a <button> inside, the chart
 * waits for a press. Otherwise it's drawn well before it scrolls into view.
 */
const SLOW = 30_000; // milliseconds
const wait = (time) => new Promise((done) => setTimeout(done, time));

let moved = 0;
addEventListener("scroll", () => { moved = performance.now(); }, { passive: true });
/** Waits until the page stops scrolling, for example to a heading. */
async function still() {
  while (performance.now() - moved < 150) await wait(50);
}

async function draw(box, pressed = false) {
  const dark = getComputedStyle(box).colorScheme === "dark";
  const chart = document.createElement("div");
  chart.style.cssText = "position: absolute; inset-inline: 0; visibility: hidden"; // it needs its real width, out of sight
  box.style.cssText = "position: relative; break-inside: avoid";
  box.append(chart);
  try {
    const ready = import(`/assets/charts/${box.dataset.chart}.js`).then(({ show }) => show(chart, { level: 3, mode: dark ? "dark" : "auto" }));
    await Promise.race([ready, wait(SLOW).then(() => { throw new Error(`The ${box.dataset.chart} chart took too long`); })]);
  } catch (error) {
    chart.remove();
    throw error;
  }
  await still();
  const page = document.documentElement, before = box.getBoundingClientRect().bottom;
  page.style.overflowAnchor = "none"; // some browsers move the page themselves, and once is enough
  box.replaceChildren(chart);
  chart.style.cssText = "";
  const { top, bottom } = box.getBoundingClientRect();
  if (pressed) { if (top < 0) box.scrollIntoView(); }
  // Keep what's on the screen where it is when a chart above it is taller or shorter than what it replaces.
  else if (before < innerHeight / 3) scrollBy({ top: bottom - before, behavior: "instant" });
  requestAnimationFrame(() => page.style.overflowAnchor = "");
  return chart;
}

const near = new IntersectionObserver((seen) => {
  for (const { isIntersecting, target } of seen) if (isIntersecting) {
    near.unobserve(target);
    draw(target).catch(console.warn);
  }
}, { rootMargin: "2000px" });

for (const box of document.querySelectorAll("[data-chart]")) {
  const button = box.querySelector("button");
  if (!button) { near.observe(box); continue; }
  let state = "waiting";
  button.hidden = false;
  button.addEventListener("click", async () => {
    if (state === "failed") return location.reload(); // some browsers remember a file that failed until then
    if (state === "opening") return;
    state = "opening";
    button.textContent = "Opening…";
    try {
      const chart = await draw(box, true);
      chart.setAttribute("role", "group");
      chart.setAttribute("aria-label", "Live map");
      chart.tabIndex = -1;
      chart.focus({ preventScroll: true });
    } catch {
      state = "failed";
      button.textContent = "That didn't load. Reload the page";
    }
  });
}
