// Opens a details window while the mouse rests on a button marked data-hover. Clicking, tapping and the keyboard work without this.
// data-hover="beside" opens it to one side instead of below, for buttons in a list.
let kept = null; // the window someone opened with a click: it stays, and no other opens just because the mouse passes
for (const button of document.querySelectorAll("[popovertarget][data-hover]")) {
  const box = document.getElementById(button.getAttribute("popovertarget"));
  if (!box.showPopover) break;
  let timer;
  const later = (wait, act) => { clearTimeout(timer); timer = setTimeout(act, wait); };
  const isOpen = () => box.matches(":popover-open");
  const place = () => box.classList.toggle("info--beside", button.dataset.hover === "beside");
  const leave = () => later(250, () => kept !== box && isOpen() && box.hidePopover());
  button.addEventListener("pointerenter", (event) => {
    if (event.pointerType !== "mouse") return;
    later(150, () => {
      if (kept || isOpen()) return;
      place();
      box.showPopover({ source: button });
    });
  });
  button.addEventListener("pointerleave", leave);
  box.addEventListener("pointerenter", () => clearTimeout(timer));
  box.addEventListener("pointerleave", leave);
  button.addEventListener("click", (event) => {
    clearTimeout(timer);
    if (isOpen() && kept !== box) event.preventDefault(); // the mouse had already opened it
    else place();
    kept = box;
  });
  box.addEventListener("beforetoggle", (event) => { if (event.newState === "closed" && kept === box) kept = null; });
}
