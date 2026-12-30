{# Languages' table (#652). The page holds a row for every language, the most repositories first, and is whole with
   scripts off: this part sorts the rows, finds them by name, and shows all of them or the first ten. Which rows are
   the first ten is the stylesheet's to say, by their place in the table, so that the page draws ten from the first
   frame and still draws ten once they are sorted. The table takes `all` when every row the filter leaves should show.
   A heading offers a sort when the build gives it the words of its two orders, and the script makes its words a
   button here, so that no button is in the page without the script. A press sorts by it, a second turns the order
   round, and a third brings back the order the build wrote, which no column gives. Rows level in a column keep that
   order. The script compares the figures a reader sees. "On the newest board" leaves the rows whose count there is
   above 0, all of them, as the filter leaves all it finds (#770). The script writes the count of the rows that show,
   where they are, and words the build wrote, as text, and keeps nothing. #}
document.addEventListener("DOMContentLoaded", function () {
  var table = document.querySelector("table.langs");
  var said = document.getElementById("languages-shown");
  if (!table || !said) return;
  var body = table.tBodies[0];
  var rows = [].slice.call(body.rows);
  var find = document.getElementById("languages-find");
  var all = document.querySelector("#languages-all button");
  var newest = document.querySelector("#languages-newest button");
  var order = document.getElementById("languages-order").textContent;
  var most = +table.getAttribute("data-first");
  var by = null;

  function pressed(button) { return !!button && button.getAttribute("aria-pressed") === "true"; }
  function name(row) { return row.cells[0].firstChild.textContent.toLowerCase(); }
  function figure(row, at) { return parseFloat(row.cells[at].firstChild.data.replace(/,/g, "").replace("\u2212", "-")); }

  function show() {
    var words = find ? find.value.trim().toLowerCase() : "";
    var listed = pressed(newest);
    var found = 0;
    rows.forEach(function (row) {
      row.hidden = name(row).indexOf(words) < 0 || (listed && !figure(row, 3));
      if (!row.hidden) found += 1;
    });
    {# The filter and the newest board's languages are each looked for among every language, so while the filter holds
       words, or the button is pressed, there is no more to show. #}
    if (all) all.disabled = !!words || listed;
    var whole = !all || all.disabled || pressed(all);
    table.classList.toggle("all", whole);
    var shown = whole ? found : Math.min(found, most);
    var way = by ? by.getAttribute("data-" + by.getAttribute("aria-sort")) : order;
    said.textContent = found
      ? "Showing " + (shown < rows.length ? shown + " of " : "") + rows.length
        + (listed ? ", on the newest board, " : ", ") + way
      : "No language on " + (listed ? "the newest board" : "these boards") + " has a name like that.";
  }

  function sort(heading) {
    var at = heading.cellIndex;
    {# A name is read from A and a figure from the largest, so each is what the first press gives. #}
    var ways = at ? ["descending", "ascending"] : ["ascending", "descending"];
    var way = ways[heading === by ? ways.indexOf(heading.getAttribute("aria-sort")) + 1 : 0];
    if (by) by.removeAttribute("aria-sort");
    by = way ? heading : null;
    if (by) by.setAttribute("aria-sort", way);
    var turn = way === "descending" ? -1 : 1;
    var sorted = rows.slice();
    if (by) {
      sorted.sort(function (one, other) {
        var a = at ? figure(one, at) : name(one);
        var b = at ? figure(other, at) : name(other);
        return a < b ? -turn : a > b ? turn : 0;
      });
    }
    sorted.forEach(function (row) { body.appendChild(row); });
    show();
  }

  table.querySelectorAll("th[data-ascending]").forEach(function (heading) {
    var button = document.createElement("button");
    button.type = "button";
    button.textContent = heading.textContent;
    heading.textContent = "";
    heading.appendChild(button);
    button.addEventListener("click", function () { sort(heading); });
  });
  if (find) find.addEventListener("input", show);
  [all, newest].forEach(function (button) {
    if (!button) return;
    button.addEventListener("click", function () {
      button.setAttribute("aria-pressed", String(!pressed(button)));
      show();
    });
  });
});
