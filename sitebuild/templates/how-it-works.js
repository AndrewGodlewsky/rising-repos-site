{# How it works's examples (#214): four made-up repositories, each a button that lights the path it takes down the
   diagram. A button names only the box where it stops, in `data-stop`; "finish" is "On the board", which no way off
   marks. The flow has no branch that comes back, so an example passes through every box above its stop, in the
   diagram's own order, and the path is worked out from that order: a check added to or moved in the diagram needs no
   list of steps beside it (AndrewGodlewsky/RisingRepos#435). Pressing one presses it alone, shows its own readout,
   which the build wrote with the others, and marks the boxes and the links between them. It writes only attributes
   and classes, and no text, makes no request, and stores nothing. Breaks out is lit in the markup, so that the page
   is whole with scripts off. It waits for the page to be parsed, since it runs from the one script in the head. #}
document.addEventListener("DOMContentLoaded", function () {
  var buttons = [].slice.call(document.querySelectorAll(".examples button[data-example]"));
  var traces = [].slice.call(document.querySelectorAll(".trace"));
  var boxes = [].slice.call(document.querySelectorAll(".flow [data-step]"));
  var links = [].slice.call(document.querySelectorAll(".flow [data-to]"));
  var order = boxes.map(function (box) { return box.getAttribute("data-step"); });
  if (!buttons.length) return;
  function choose(button) {
    var stop = button.getAttribute("data-stop");
    var last = order.indexOf(stop);
    var name = button.getAttribute("data-example");
    buttons.forEach(function (each) { each.setAttribute("aria-pressed", String(each === button)); });
    traces.forEach(function (trace) { trace.hidden = trace.getAttribute("data-example") !== name; });
    boxes.forEach(function (box, at) {
      var step = order[at];
      var lit = at <= last;
      box.classList.toggle("lit", lit);
      box.classList.toggle("pass", lit && step !== stop);
      box.classList.toggle("stop", step === stop && step !== "finish");
    });
    links.forEach(function (link) {
      var to = order.indexOf(link.getAttribute("data-to"));
      link.classList.toggle("lit", to <= last);
    });
  }
  buttons.forEach(function (button) {
    button.addEventListener("click", function () { choose(button); });
  });
});
