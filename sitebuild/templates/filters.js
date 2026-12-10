{% include "js/layout.js" %}
{# The age the address asks for (#418), marked on the root before the board is parsed, so that the stylesheet draws the
   line that names it from the first frame. The address only chooses among the ages the build names on the root, which
   are the Age menu's (P22), and apply() marks the age the menu holds once the page is parsed. The script is the same
   text on every page, so the ages are on the root and not in it. #}
var askedAge = new URLSearchParams(location.search).get("age");
if (askedAge && (document.documentElement.getAttribute("data-ages") || "").split(" ").indexOf(askedAge) >= 0) {
  document.documentElement.setAttribute("data-age", askedAge);
}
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
