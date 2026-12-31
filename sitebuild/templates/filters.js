{% include "js/layout.js" %}
{# The age and the owner the address asks for (#418, #637), marked on the root before the board is parsed, so that the
   stylesheet draws the line that names each from the first frame. The address only chooses among the words the build
   names on the root, which are the Age and Ownership menus' (P22), and apply() marks what the menus hold once the page is
   parsed. The script is the same text on every page, so the words are on the root and not in it. #}
["age", "owner"].forEach(function (name) {
  var asked = new URLSearchParams(location.search).get(name);
  if (asked && (document.documentElement.getAttribute("data-" + name + "s") || "").split(" ").indexOf(asked) >= 0) {
    document.documentElement.setAttribute("data-" + name, asked);
  }
});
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
