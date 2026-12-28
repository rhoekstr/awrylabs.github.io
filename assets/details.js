// Opens a details window while the mouse rests on a button marked data-hover. Clicking, tapping and the keyboard work without this.
// data-hover="beside" opens it to one side instead of above, for buttons in a list.
for (const button of document.querySelectorAll("[popovertarget][data-hover]")) {
  const box = document.getElementById(button.getAttribute("popovertarget"));
  if (!box.showPopover) break;
  let timer, peeking = false; // peeking: open only because the mouse is here, so it closes when the mouse leaves
  const later = (wait, act) => { clearTimeout(timer); timer = setTimeout(act, wait); };
  const place = () => box.classList.toggle("info--beside", button.dataset.hover === "beside");
  const leave = () => later(250, () => peeking && box.hidePopover());
  button.addEventListener("pointerenter", (event) => {
    if (event.pointerType !== "mouse") return;
    later(150, () => {
      if (box.matches(":popover-open")) return;
      place();
      box.showPopover({ source: button });
      peeking = true;
    });
  });
  button.addEventListener("pointerleave", leave);
  box.addEventListener("pointerenter", () => clearTimeout(timer));
  box.addEventListener("pointerleave", leave);
  button.addEventListener("click", (event) => { // a click keeps it open
    clearTimeout(timer);
    if (peeking) event.preventDefault();
    else place();
    peeking = false;
  });
  box.addEventListener("beforetoggle", (event) => { if (event.newState === "closed") peeking = false; });
}
