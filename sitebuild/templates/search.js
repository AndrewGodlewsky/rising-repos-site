{# Archive search client for /search/ (#242): sends no request until the reader submits a query or opens a shared
   search address with query parameters, and renders every owner-written field through textContent alone (P5, P6).
   The query service answers a search with no words with nothing, so a search without words sends no request and says
   to type a word, in place of saying that the archive holds nothing, and drops the answer to a search still on its
   way (#306). The status line's first words are the template's, read once here, so that they are written in one
   place (C17). A result's board day leads to that day's board with the repository's row opened (#308). Each search
   and each press of Previous or Next is a step of the browser's history, which Back and Forward return to, with the
   form and the results set to match the address (#425). #}
document.addEventListener("DOMContentLoaded", function () {
  var form = document.getElementById("archive-search");
  var q = document.getElementById("archive-q");
  var lang = document.getElementById("archive-lang");
  var since = document.getElementById("archive-since");
  var status = document.getElementById("archive-status");
  var results = document.getElementById("archive-results");
  var pager = document.getElementById("archive-pager");
  if (!form || !q || !lang || !since || !status || !results || !pager) return;
  var REPO_NAME = /^[A-Za-z0-9._-]+\/[A-Za-z0-9._-]+$/;
  {# A board day as the query service names it, whose month is one of the twelve, so that it can be worded. #}
  var ISO_DAY = /^\d{4}-(0[1-9]|1[0-2])-\d{2}$/;
  {# The months as the site's short date writes them, which the build writes into the page from the one list every
     date on the site is worded from (C17, #308). #}
  var MONTHS = (results.getAttribute("data-months") || "").split(" ");
  var token = 0;
  {# The address's query that the page last ran a search for, or read on load, so that a step Back or Forward that
     changes only the fragment, as "Back to the top" does, asks for nothing and leaves the form alone (#425). #}
  var shown = location.search;
  {# The pager's two buttons as `render` last drew them, which `keep` gives the keyboard back to (#425). #}
  var pressable = {};
  var firstStatus = status.textContent;
  var TYPE_A_WORD = "Type a word to search. A language or a board window narrows a search, and cannot run one on its own.";

  function make(tag, className, text) {
    var element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function currentParams(page) {
    var params = new URLSearchParams();
    var words = q.value.trim();
    if (words) params.set("q", words);
    if (lang.value) params.set("lang", lang.value);
    if (since.value) params.set("since", since.value);
    if (page && page > 1) params.set("page", String(page));
    return params;
  }

  {# After Previous or Next, the keyboard goes back to the button pressed, which the pager is drawn anew with, or to
     the status line that says the count when that button is now disabled or the pager is not drawn, so that it is
     not left on the page's body (#425). `pressed` is "prev" or "next". #}
  function keep(pressed) {
    var button = pressable[pressed];
    if (button && button.isConnected && !button.disabled) button.focus();
    else status.focus();
  }

  function render(data, page) {
    clear(results);
    clear(pager);
    pager.hidden = true;
    var items = data && Array.isArray(data.repositories) ? data.repositories : [];
    var matches = typeof data.matches === "number" ? data.matches : items.length;
    var totalPages = typeof data.pages === "number" ? data.pages : 1;
    var shownPage = typeof data.page === "number" ? data.page : page;
    if (!items.length) {
      status.textContent = "No repository in the archive matches that search.";
      return;
    }
    status.textContent = matches === 1
      ? "1 repository matched."
      : matches.toLocaleString("en-US") + " repositories matched (page " + shownPage + " of " + totalPages + ").";
    var fragment = document.createDocumentFragment();
    items.forEach(function (repo) {
      var li = make("li", "search-item");
      var top = make("div", "search-item-head");
      var fullName = typeof repo.full_name === "string" ? repo.full_name : "";
      {# A name held to owner/name is drawn as a board's row draws it, from the same rules: the owner and its slash
         muted, the name underlined, and the mark after it that it opens on GitHub in a new tab (#383). #}
      if (REPO_NAME.test(fullName)) {
        var slash = fullName.indexOf("/") + 1;
        var link = make("a", "search-name");
        link.appendChild(make("span", "ow", fullName.slice(0, slash)));
        link.appendChild(make("span", "nm", fullName.slice(slash)));
        link.href = "https://github.com/" + fullName;
        link.referrerPolicy = "strict-origin";
        link.target = "_blank";
        link.title = "Opens on GitHub";
        top.appendChild(link);
      } else {
        top.appendChild(make("span", "search-name", fullName));
      }
      var meta = make("div", "search-meta");
      if (typeof repo.language === "string" && repo.language) {
        meta.appendChild(make("span", "search-lang", repo.language));
      }
      if (typeof repo.stars === "number") {
        meta.appendChild(make("span", "num", repo.stars.toLocaleString("en-US") + " stars"));
      }
      {# The board day the repository was last on, as "28 Nov 2026" in a <time> that holds the day itself, linked to
         that board day with the repository's row opened by ?open=, as a shared address opens it. Only a name held
         to owner/name is put into the address; a board that does not list it opens no row (P5, P22, #308). #}
      if (typeof repo.last_board_day === "string" && ISO_DAY.test(repo.last_board_day)) {
        var day = repo.last_board_day;
        var seen = make("span", "search-seen", "Last on ");
        var dayLink = make("a", "");
        dayLink.href = "/days/" + day + "/" + (REPO_NAME.test(fullName) ? "?open=" + fullName : "");
        var when = make("time", "", Number(day.slice(8)) + " " + MONTHS[day.slice(5, 7) - 1] + " " + day.slice(0, 4));
        when.setAttribute("datetime", day);
        dayLink.appendChild(when);
        seen.appendChild(dayLink);
        if (typeof repo.last_rank === "number") {
          seen.appendChild(document.createTextNode(", rank " + repo.last_rank));
        }
        meta.appendChild(seen);
      }
      top.appendChild(meta);
      li.appendChild(top);
      var descText = typeof repo.description === "string" && repo.description.trim() ? repo.description : "";
      var desc = make("p", descText ? "search-desc" : "search-desc none", descText || "No description");
      if (descText) desc.dir = "auto";
      li.appendChild(desc);
      fragment.appendChild(li);
    });
    results.appendChild(fragment);

    if (totalPages > 1) {
      var prev = make("button", "search-page", "Previous");
      prev.type = "button";
      prev.disabled = shownPage <= 1;
      prev.addEventListener("click", function () { run(shownPage - 1, true, "prev"); });
      var info = make("span", "search-page-info", "Page " + shownPage + " of " + totalPages);
      var next = make("button", "search-page", "Next");
      next.type = "button";
      next.disabled = shownPage >= totalPages;
      next.addEventListener("click", function () { run(shownPage + 1, true, "next"); });
      pager.appendChild(prev);
      pager.appendChild(info);
      pager.appendChild(next);
      pressable = { prev: prev, next: next };
      pager.hidden = false;
    }
  }

  {# A search the reader runs, or a page they turn to, adds its address to the browser's history, so that Back
     returns to the one before; a search read from the address, on load or on Back, writes nothing (#425). `pressed`
     is the pager's button the reader pressed, if any, which `keep` gives the keyboard back to. #}
  function run(page, updateUrl, pressed) {
    var params = currentParams(page);
    if (updateUrl) {
      var nextSearch = params.toString() ? "?" + params.toString() : "";
      if (nextSearch !== location.search) {
        window.history.pushState(null, "", location.pathname + nextSearch);
      }
    }
    shown = location.search;
    if (!params.get("q")) {
      ++token;
      clear(results);
      clear(pager);
      pager.hidden = true;
      status.textContent = params.get("lang") || params.get("since") ? TYPE_A_WORD : firstStatus;
      return;
    }
    var apiParams = new URLSearchParams(params.toString());
    apiParams.set("format", "json");
    var id = ++token;
    status.textContent = "Searching the archive\u2026";
    fetch("/api/search?" + apiParams.toString(), { credentials: "same-origin" })
      .then(function (response) {
        if (!response.ok) throw new Error(response.status);
        return response.json();
      })
      .then(function (data) {
        if (id !== token) return;
        render(data, page);
        if (pressed !== undefined) keep(pressed);
      }, function () {
        if (id !== token) return;
        clear(results);
        clear(pager);
        pager.hidden = true;
        status.textContent = "The search service could not be reached right now. Every board day is still in History.";
        if (pressed !== undefined) keep(pressed);
      });
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    run(1, true);
  });

  {# The form is set from the address, on load and on each step Back or Forward, and gives the page the address
     names. A language or a board window only chooses among the menus' own options, and either menu that the address
     does not name reads all (P22, #425). #}
  function fromAddress() {
    var initial = new URLSearchParams(location.search);
    var initLang = (initial.get("lang") || "").toLowerCase();
    var initSince = initial.get("since") || "";
    q.value = initial.get("q") || "";
    lang.value = "";
    since.value = "";
    [].forEach.call(lang.options, function (opt) { if (opt.value && opt.value.toLowerCase() === initLang) lang.value = opt.value; });
    [].forEach.call(since.options, function (opt) { if (opt.value && opt.value === initSince) since.value = opt.value; });
    return Math.max(1, parseInt(initial.get("page") || "1", 10) || 1);
  }

  var initPage = fromAddress();
  if (q.value.trim() || lang.value || since.value) {
    run(initPage, false);
  }
  {# A step Back or Forward to an address with nothing in it runs no search, and puts back the first status line. A
     step that leaves the query as it is, which only a fragment can change, does nothing. #}
  window.addEventListener("popstate", function () {
    if (location.search !== shown) run(fromAddress(), false);
  });
});
