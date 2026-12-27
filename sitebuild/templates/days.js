{# History's choice of the count its days show and are shaded by (#721): every repository of a board, or those that
   were new on it. The build writes both counts, both shades, and both sets of words into the page, so this part only
   marks the root element, from which the stylesheet draws one or the other, and says which button is pressed. The
   address asks for the new ones with show=new, in the words of a board's own filter, so a link to them can be shared,
   and a reader who opens a board and comes back finds them again. Only that word is read, and any other value is
   Total (P22). The mark is set before the calendar is parsed, so that the first frame drawn is the one asked for. A
   press adds an entry to the browser's history, as a board's filters do, so that Back undoes it. Nothing is kept in
   the browser, and nothing is requested. #}
function newAsked() { return new URLSearchParams(location.search).get("show") === "new"; }
if (newAsked()) document.documentElement.setAttribute("data-show", "new");
document.addEventListener("DOMContentLoaded", function () {
  var root = document.documentElement;
  var buttons = [].slice.call(document.querySelectorAll("#counts button"));
  function show() {
    var kind = newAsked() ? "new" : "";
    if (kind) root.setAttribute("data-show", kind); else root.removeAttribute("data-show");
    buttons.forEach(function (button) {
      button.setAttribute("aria-pressed", String(button.getAttribute("data-kind") === kind));
    });
  }
  buttons.forEach(function (button) {
    button.addEventListener("click", function () {
      if (button.getAttribute("aria-pressed") === "true") return;
      var kind = button.getAttribute("data-kind");
      window.history.pushState(null, "", location.pathname + (kind ? "?show=" + kind : "") + location.hash);
      show();
    });
  });
  window.addEventListener("popstate", show);
  if (buttons.length) show();
});
