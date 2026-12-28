{# The way to a signed-in person's own page, in the site's bar (#665, docs/adr/0014): "Admin" for the site's owner and
   "My profile" for a tester. A browser that signed in to the pilot keeps one mark, "pilot", which says which of the
   two signed in and when that ends, names nobody, and gives no access. Every other browser gets no link, and sends
   the pilot nothing. The link is made the moment the parser has passed the bar's own links, before the browser can
   draw what is under them (P11). "1" is the mark of a sign-in made before the mark said more. #}
function pilotMark() {
  try {
    var mark = /^(?:1|(tester|admin):(\d+))$/.exec(localStorage.getItem("pilot"));
    return mark && (!mark[2] || mark[2] * 1000 > Date.now()) ? mark[1] || "tester" : "";
  } catch (error) { return ""; }
}
function pilotTab() {
  var bar = document.querySelector(".site nav");
  var kind = pilotMark(), tab = bar && bar.querySelector(".own");
  if (!bar || !kind) { if (tab) tab.remove(); return; }
  if (!tab) {
    tab = bar.appendChild(document.createElement("a"));
    tab.className = "own";
  }
  tab.textContent = kind === "admin" ? "Admin" : "My profile";
  tab.href = kind === "admin" ? "/pilot/admin" : "/pilot/likes";
}
(function () {
  if (!pilotMark()) return;
  var watch = new MutationObserver(function () {
    if (!document.getElementById("theme")) return;
    watch.disconnect();
    pilotTab();
  });
  watch.observe(document.documentElement, { childList: true, subtree: true });
  window.addEventListener("storage", function (event) { if (event.key === "pilot" || event.key === null) pilotTab(); });
  window.addEventListener("pageshow", function (event) { if (event.persisted) pilotTab(); });
})();
