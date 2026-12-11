// Keyboard shortcuts on the review page: a, h, g and e grade the item and the
// space bar shows or hides the notes. Without JavaScript the buttons still work.
document.addEventListener("keydown", (event) => {
  if (event.defaultPrevented || event.repeat || event.ctrlKey || event.metaKey || event.altKey) {
    return;
  }
  const target = event.target instanceof Element ? event.target : document.body;
  if (target.closest("input, textarea, select, [contenteditable]")) {
    return;
  }
  if (event.key === " ") {
    const notes = document.querySelector(".reveal");
    // Leave the space bar to whatever control has focus.
    if (notes && !target.closest("a, button, summary")) {
      event.preventDefault();
      notes.open = !notes.open;
    }
    return;
  }
  if (!/^[a-z]$/i.test(event.key)) {
    return;
  }
  const button = document.querySelector(`.grade[data-key="${event.key.toLowerCase()}"]`);
  if (button) {
    event.preventDefault();
    button.click();
  }
});
