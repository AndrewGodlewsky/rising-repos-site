{% include "js/layout.js" %}
{% if ages %}
{# The age the address asks for (#418), marked on the root before the board is parsed, so that the stylesheet draws the
   line that names it from the first frame. Only a word the build wrote for the Age menu is read (P22), and apply()
   marks the age the menu holds once the page is parsed. #}
var askedAge = new URLSearchParams(location.search).get("age");
if ({{ ages|map(attribute="word")|list|tojson }}.indexOf(askedAge) >= 0) document.documentElement.setAttribute("data-age", askedAge);
{% endif %}
document.addEventListener("DOMContentLoaded", function () {
{% include "js/filter-controls.js" %}
{% include "js/opened-row.js" %}
  read();
  apply();
  openFromQuery(true);
});
