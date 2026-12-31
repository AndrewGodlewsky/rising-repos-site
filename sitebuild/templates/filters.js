{% include "js/layout.js" %}
{# The age and the owner the address asks for (#418, #637), marked on the root before the board is parsed, so that the
   stylesheet draws the line that names each from the first frame. The address only chooses among the words the build
   names on the root, which are the Age and Ownership menus' (P22), and apply() marks what the menus hold once the page is
   parsed. The script is the same text on every page, so the words are on the root and not in it. #}
(function () {
  var root = document.documentElement;
  var query = new URLSearchParams(location.search);
  var narrowed = ["age", "owner"].filter(function (name) {
    var asked = query.get(name);
    var offered = asked && (root.getAttribute("data-" + name + "s") || "").split(" ").indexOf(asked) >= 0;
    if (offered) root.setAttribute("data-" + name, asked);
    return offered;
  }).length;
  if (!narrowed) return;
  {# Whether the address asks for another filter beside it, or a search, so that the lines are drawn from the first
     frame as they stay (#798). Whether the board offers a language or a band is in its filter, which comes before the
     lines, so this waits for the lines as the notice of an old board waits for its own (P11). After it, apply() keeps
     the mark. #}
  var watch = new MutationObserver(function () {
    if (!document.getElementById("together")) return;
    watch.disconnect();
    var language = (query.get("lang") || "").toLowerCase();
    function some(selector, holds) { return [].some.call(document.querySelectorAll(selector), holds); }
    if (narrowed > 1 || (query.get("q") || "").trim() ||
      (query.get("show") === "new" && document.querySelector("[data-kind=new]")) ||
      some("[data-word]:not([hidden])", function (band) { return band.getAttribute("data-word") === query.get("band"); }) ||
      some("#language option", function (option) { return option.value && option.value.toLowerCase() === language; })) {
      root.setAttribute("data-together", "");
    }
  });
  watch.observe(root, { childList: true, subtree: true });
})();
document.addEventListener("DOMContentLoaded", function () {
{% include "js/filter-controls.js" %}
{% include "js/opened-row.js" %}
  read();
  if (moreUrl && needsTail()) ensureMore();
  apply();
  var opened = openFromQuery(true);
  if (moreUrl) {
    var wantOpen = !!(new URLSearchParams(location.search).get("open") && !opened);
    if (wantOpen) pendingOpenScroll = true;
    if (!tailPromise) {
      if (wantOpen) ensureMore();
      else armMore();
    }
  }
});
