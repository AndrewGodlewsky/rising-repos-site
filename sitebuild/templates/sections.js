{# The day bar sticks as the board scrolls. Measure the button before the list is painted and while it is
   open, since the browser could leave an implicitly anchored popover at the window's top left (#650). #}
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll(".section-links button").forEach(function (button) {
    var list = document.getElementById(button.getAttribute("popovertarget"));
    function place() {
      var box = button.getBoundingClientRect();
      list.style.setProperty("--button-left", box.left + "px");
      list.style.setProperty("--button-bottom", box.bottom + "px");
    }
    list.addEventListener("beforetoggle", function (event) {
      if (event.newState === "open") {
        place();
        window.addEventListener("scroll", place);
        window.addEventListener("resize", place);
      } else {
        window.removeEventListener("scroll", place);
        window.removeEventListener("resize", place);
      }
    });
  });
});
