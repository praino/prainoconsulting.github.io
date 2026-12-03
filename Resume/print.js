const printButton = document.querySelector(".print");
if (printButton) {
  printButton.hidden = false;
  printButton.addEventListener("click", () => window.print());
}

let expandedForPrint = [];
window.addEventListener("beforeprint", () => {
  const closed = [...document.querySelectorAll("details:not([open])")];
  expandedForPrint.push(...closed);
  closed.forEach((detail) => {
    detail.open = true;
  });
});
window.addEventListener("afterprint", () => {
  expandedForPrint.forEach((detail) => {
    detail.open = false;
  });
  expandedForPrint = [];
});
