{# The not-found page's part (#411): not-found.html says what it does. It runs from the page's one script, in the
   head, before the page's own text is parsed. At a board day's address, a real day in the shape the site writes,
   it waits for that text: the moment the parser inserts it, it shows the message whose days hold the address's day
   and hides the text, in the same task, before the browser can draw either, so nothing drawn moves. The address's
   day only chooses among the days the page holds, compared as text, which the shape keeps in the calendar's order,
   and the script writes no word of its own (P22, P6). At any other address it does nothing. #}
(function () {
  var found = /^\/days\/(\d{4}-\d{2}-\d{2})\/?$/.exec(location.pathname);
  if (!found) return;
  var day = found[1];
  {# Only a day there is: Date.parse alone takes "2026-02-30" for 2 March, so the day has to come back as it went. #}
  var time = Date.parse(day + "T00:00:00Z");
  if (isNaN(time) || new Date(time).toISOString().slice(0, 10) !== day) return;
  function show() {
    var ways = document.querySelectorAll(".lost");
    for (var i = 0; i < ways.length; i++) {
      var from = ways[i].getAttribute("data-from");
      var to = ways[i].getAttribute("data-to");
      if ((!from || day >= from) && (!to || day <= to)) {
        ways[i].removeAttribute("hidden");
        document.getElementById("lost").setAttribute("hidden", "");
        return;
      }
    }
  }
  if (document.getElementById("lost")) { show(); return; }
  var watch = new MutationObserver(function () {
    if (!document.getElementById("lost")) return;
    watch.disconnect();
    show();
  });
  watch.observe(document.documentElement, { childList: true, subtree: true });
  document.addEventListener("DOMContentLoaded", function () { watch.disconnect(); });
})();
