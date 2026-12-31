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
{# The repositories of the two lists that a search of the board finds, which are on the day's page and not among its rows
   (#797). apply() calls it with the search's words, whether a filter is chosen, and whether the board's later rows are
   still to come, and it gives how many it found. Until those rows are in, the line for a screen reader waits, as the
   filter's own count does, so that the filter's is heard first. A list's items are copied once, the first time a
   reader searches, so that a link the keyboard is on stays as the later rows of a long board come in. Each copy is of
   what the build wrote, and what the script adds is text (P5, P6). The words are looked for as in a row: in the name
   and the description, and not in the language, which data-l gives and which the line under a name starts with.

   A page opened at an address with a search is drawn as it arrives, before the script can search it. So the root is
   marked first, and the stylesheet draws nothing under the filter until the search is made: what it finds here would
   push down the rows (P11). #}
if (new URLSearchParams(location.search).get("q")) document.documentElement.setAttribute("data-asked", "");
function alsoFeatured(words, filtered, waiting) {
  document.documentElement.removeAttribute("data-asked");
  var part = document.getElementById("also");
  var found = part.querySelector("ul");
  if (words.length && !found.children.length) document.querySelectorAll(".beside li").forEach(function (item) {
    var list = item.closest("section");
    var title = list.querySelector("h2").firstChild.textContent.trim();
    var copy = item.cloneNode(true);
    var figures = copy.querySelector(".fig");
    var named = document.createElement("div");
    var from = document.createElement("span");
    var open = document.createElement("button");
    from.className = "from";
    from.textContent = title;
    open.type = "button";
    open.textContent = "Open " + title;
    open.setAttribute("popovertarget", list.id);
    while (copy.firstChild !== figures) named.appendChild(copy.firstChild);
    named.insertBefore(from, named.querySelector("a").nextSibling);
    named.insertBefore(document.createTextNode(" "), from);
    copy.insertBefore(named, figures);
    copy.appendChild(open);
    found.appendChild(copy);
  });
  var count = 0;
  [].forEach.call(found.children, function (item) {
    var language = item.getAttribute("data-l");
    var what = item.querySelector(".what");
    var text = (item.querySelector("a").textContent + " " +
      (what ? what.textContent.slice(language ? language.length + 3 : 0) : "")).toLowerCase();
    item.hidden = !words.length || !words.every(function (word) { return text.indexOf(word) >= 0; });
    if (!item.hidden) count++;
  });
  part.hidden = !count;
  part.querySelector("p span").hidden = !filtered;
  var said = document.getElementById("also-said");
  var says = count ? count + (count === 1 ? " repository" : " repositories") + " also featured on this day" : "";
  if (!waiting && said.textContent !== says) said.textContent = says;
  return count;
}
