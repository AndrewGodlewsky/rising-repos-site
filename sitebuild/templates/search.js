{# Archive search client for /search/ (#242): sends no request until the reader submits a query or opens a shared
   search address with query parameters, and renders every owner-written field through textContent alone (P5, P6).
   A search without words or topics sends no request, and drops the answer to a search still on its way (#306,
   #600). The status line's first words are the template's, read once here, so that they are written in one
   place (C17). A result's board day leads to that day's board with the repository's row opened (#308). Each search
   and each press of Previous or Next is a step of the browser's history, which Back and Forward return to, with the
   form and the results set to match the address (#425). #}
document.addEventListener("DOMContentLoaded", function () {
  var form = document.getElementById("archive-search");
  var q = document.getElementById("archive-q");
  var lang = document.getElementById("archive-lang");
  var since = document.getElementById("archive-since");
  var order = document.getElementById("archive-order");
  var guide = document.getElementById("archive-guide");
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
  var names = JSON.parse(results.getAttribute("data-names"));
  var token = 0;
  {# The address's query that the page last ran a search for, or read on load, so that a step Back or Forward that
     changes only the fragment, as "Back to the top" does, asks for nothing and leaves the form alone (#425). #}
  var shown = location.search;
  {# The pager's two buttons as `render` last drew them, which `keep` gives the keyboard back to (#425). #}
  var pressable = {};
  var firstStatus = status.textContent;
  var TYPE_A_WORD = "Type a word or choose a subject. A language or a board window cannot run a search on its own.";

  function make(tag, className, text) {
    var element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  {# The first subjects are a list even with scripts off. Only choices from this list or a discovery reply can
     enter a search. The tab keeps them with its history entry, apart from the existing shared queries (#600). #}
  var field = document.getElementById("trail-field");
  var centre = field.querySelector(".trail-centre");
  var connections = field.querySelector("svg");
  var choices = document.getElementById("archive-topics");
  var heading = document.getElementById("topic-map");
  var hint = document.getElementById("trail-hint");
  var empty = document.getElementById("trail-empty");
  var chosen = document.getElementById("trail-chosen");
  var back = document.getElementById("trail-back");
  var narrow = document.getElementById("trail-narrow");
  var recentre = document.getElementById("trail-recentre");
  var draw = document.getElementById("trail-draw");
  var list = document.getElementById("trail-list");
  var firstHint = hint.textContent;
  var firstCentre = centre.firstElementChild.textContent;
  var archiveSize = centre.lastElementChild.textContent;
  var starting = Array.from(choices.children, function (item) {
    return { topic: item.dataset.topic, count: Number(item.lastElementChild.textContent.replace(/,/g, "")) };
  });
  {# Mark even the original entry. Returning to /search/#top is a step back to that search, whereas following
     the link to #top creates an unmarked fragment entry and keeps the map on screen (#425, #600). #}
  if (!history.state) history.replaceState({ topics: [], first: true }, "");
  var topics = history.state.topics;
  var pivot = false;

  function action(replace) {
    pivot = replace || topics.length === 6;
    narrow.disabled = topics.length === 6;
    narrow.setAttribute("aria-pressed", String(!pivot));
    recentre.setAttribute("aria-pressed", String(pivot));
    hint.textContent = pivot
      ? (narrow.disabled ? "Six topics selected. " : "") + "Start from one topic, keeping language and board window."
      : topics.length || q.value.trim() ? "Choose a topic to narrow these matches." : firstHint;
  }

  function layout(asList) {
    field.classList.toggle("as-list", asList);
    draw.setAttribute("aria-pressed", String(!asList));
    list.setAttribute("aria-pressed", String(asList));
  }

  function label(topic) {
    return topic.split(" > ").pop();
  }

  {# Position the buttons and their lines from the same points. In the text layout the very same buttons show
     their full paths, so that the order, counts and keyboard actions cannot drift between the two layouts (#600). #}
  function showMap(nodes, matches) {
    choices.inert = false;
    clear(choices);
    clear(connections);
    var initial = nodes === starting;
    var name = topics.length ? label(topics[topics.length - 1]) : initial ? firstCentre : "Search";
    centre.firstElementChild.textContent = name;
    centre.lastElementChild.textContent = initial ? archiveSize : matches.toLocaleString("en-US");
    field.classList.toggle("no-choices", !nodes.length);
    narrow.parentElement.hidden = draw.parentElement.hidden = hint.hidden = !nodes.length;
    empty.hidden = !!nodes.length;
    empty.textContent = initial ? "Search by name or task to find topics." : "No connected topics for this search.";
    nodes.forEach(function (node, i) {
      var angle = (i * 2 * Math.PI / nodes.length) - (nodes.length === 2 ? 0 : Math.PI / 2);
      var x = 50 + 34 * Math.cos(angle), y = 50 + 36 * Math.sin(angle);
      var line = document.createElementNS("http://www.w3.org/2000/svg", "path");
      line.setAttribute("d", "M50 50 L" + x + " " + y);
      connections.appendChild(line);
      var item = make("li");
      item.style.left = x + "%";
      item.style.top = y + "%";
      var button = make("button");
      button.type = "button";
      button.title = node.topic;
      var title = make("span", "trail-label");
      var short = label(node.topic);
      var count = node.count.toLocaleString("en-US");
      button.setAttribute("aria-label", short + " " + count);
      button.setAttribute("aria-description", node.topic + " · " + count + (node.count === 1 ? " repository" : " repositories"));
      if (short !== node.topic) {
        var subject = make("span", "trail-subject", node.topic.slice(0, -short.length));
        subject.setAttribute("aria-hidden", "true");
        title.appendChild(subject);
      }
      title.appendChild(document.createTextNode(short));
      button.appendChild(title);
      button.appendChild(make("span", "num", count));
      button.addEventListener("click", function () {
        var next = pivot ? [node.topic] : topics.concat(node.topic);
        if (pivot) q.value = "";
        heading.focus();
        run(1, true, undefined, next);
      });
      item.appendChild(button);
      choices.appendChild(item);
    });
  }

  narrow.addEventListener("click", function () { action(false); });
  recentre.addEventListener("click", function () { action(true); });
  draw.addEventListener("click", function () { layout(false); });
  list.addEventListener("click", function () { layout(true); });
  back.addEventListener("click", function () {
    heading.focus();
    history.go(history.state?.fragment ? -2 : -1);
  });
  document.getElementById("trail-clear").addEventListener("click", function () {
    heading.focus();
    run(1, true, undefined, []);
  });
  document.querySelectorAll(".trail-jump").forEach(function (link) {
    link.addEventListener("click", function (event) {
      event.preventDefault();
      var target = document.getElementById(link.hash.slice(1));
      target.focus();
      target.scrollIntoView();
    });
  });

  function currentParams(page) {
    var params = new URLSearchParams();
    var words = q.value.trim();
    if (words) params.set("q", words);
    if (lang.value) params.set("lang", lang.value);
    if (since.value) params.set("since", since.value);
    if (order.value) params.set("order", order.value);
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

  function boardLink(day, name) {
    var link = make("a");
    link.href = "/days/" + day + "/" + (REPO_NAME.test(name) ? "?open=" + name : "");
    var when = make("time", "", Number(day.slice(8)) + " " + MONTHS[day.slice(5, 7) - 1] + " " + day.slice(0, 4));
    when.setAttribute("datetime", day);
    link.appendChild(when);
    return link;
  }

  {# Profiles follow a repository's identity through moves. Each day opens the name that board used (#533). #}
  function historyFor(repo, fullName) {
    var box = make("details", "search-history");
    var list = make("p");
    var count = repo.board_count;
    box.appendChild(make("summary", "", count + (count === 1 ? " board day" : " board days")));
    box.appendChild(list);
    list.setAttribute("aria-live", "polite");
    var requested = false;
    box.addEventListener("toggle", function () {
      if (!box.open || requested) return;
      requested = true;
      list.textContent = "Loading board history…";
      fetch("/api/profile/" + repo.github_id + "?format=json").then(function (response) {
        if (!response.ok) throw new Error(response.status);
        return response.json();
      }).then(function (profile) {
        var earlier = Object.fromEntries(names[repo.github_id] || []);
        clear(list);
        profile.history.slice().reverse().forEach(function (entry) {
          if (!ISO_DAY.test(entry.day) || !Number.isInteger(entry.rank)) return;
          var link = boardLink(entry.day, earlier[entry.day] || fullName);
          link.appendChild(document.createTextNode(" · #" + entry.rank));
          list.appendChild(link);
        });
        if (!list.firstChild) throw new Error("Missing history");
      }).catch(function () {
        list.textContent = "Board history is unavailable. Close and reopen to try again.";
        requested = false;
      });
    });
    return box;
  }

  function render(data, page) {
    clear(results);
    clear(pager);
    pager.hidden = true;
    var items = data.results;
    var matches = typeof data.total === "number" ? data.total : items.length;
    var totalPages = Math.ceil(matches / data.page_size);
    var shownPage = typeof data.page === "number" ? data.page : page;
    if (!items.length) {
      status.textContent = "No repository in the archive matches that search.";
      return;
    }
    status.textContent = matches === 1
      ? "1 repository matched."
      : matches.toLocaleString("en-US") + " repositories matched (page " + shownPage + " of " + totalPages + ").";
    if (Number.isInteger(data.name_matches)) {
      status.textContent += " " + data.name_matches + (data.name_matches === 1 ? " name match." : " name matches.");
    }
    var fragment = document.createDocumentFragment();
    items.forEach(function (repo) {
      var li = make("li", "search-item");
      var top = make("div", "search-item-head");
      var fullName = typeof repo.repository === "string" ? repo.repository : "";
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
        seen.appendChild(boardLink(day, fullName));
        if (typeof repo.last_rank === "number") {
          seen.appendChild(document.createTextNode(", rank " + repo.last_rank));
        }
        meta.appendChild(seen);
      }
      if (Number.isInteger(repo.best_rank)) meta.appendChild(make("strong", "", "Best rank #" + repo.best_rank));
      top.appendChild(meta);
      li.appendChild(top);
      var descText = repo.generated_headline || repo.owner_description || "";
      var desc = make("p", descText ? "search-desc" : "search-desc none", descText || "No description");
      if (descText) desc.dir = "auto";
      li.appendChild(desc);
      if (Array.isArray(repo.matched) && repo.matched.length) {
        var why = "Matched " + repo.matched.join(", ") + ".";
        if (Array.isArray(repo.omitted) && repo.omitted.length) why += " Missing words: " + repo.omitted.join(", ") + ".";
        li.appendChild(make("p", "search-why", why));
      }
      if (Number.isSafeInteger(repo.github_id) && repo.github_id > 0 && repo.board_count > 0) {
        li.appendChild(historyFor(repo, fullName));
      }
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
  function run(page, updateUrl, pressed, selection) {
    var params = currentParams(page);
    if (selection) topics = selection;
    if (updateUrl) {
      var nextSearch = params.toString() ? "?" + params.toString() : "";
      if (selection || nextSearch !== location.search) {
        history.pushState({ topics: topics }, "", location.pathname + nextSearch);
      }
    }
    shown = location.search;
    back.hidden = !!history.state.first;
    chosen.parentElement.hidden = !topics.length;
    chosen.textContent = topics.join(" · ");
    action(false);
    guide.hidden = !!params.get("q") || !!topics.length;
    if (!guide.hidden) {
      ++token;
      clear(results);
      clear(pager);
      pager.hidden = true;
      showMap(starting);
      status.textContent = params.get("lang") || params.get("since") ? TYPE_A_WORD : firstStatus;
      return;
    }
    var apiParams = new URLSearchParams(params.toString());
    apiParams.set("format", "json");
    apiParams.set("graph", "topics");
    topics.forEach(function (topic) { apiParams.append("topic", topic); });
    var id = ++token;
    status.textContent = "Searching the archive\u2026";
    choices.inert = true;
    fetch("/api/discover?" + apiParams.toString(), { credentials: "same-origin" })
      .then(function (response) {
        if (!response.ok) throw new Error(response.status);
        return response.json();
      })
      .then(function (data) {
        if (id !== token) return;
        if (!data || !Array.isArray(data.results) || !(data.page_size > 0)) throw new Error("Invalid search results");
        render(data, page);
        var nodes = Array.isArray(data.graph?.nodes) ? data.graph.nodes : [];
        var next = nodes.filter(function (node) {
          return typeof node?.topic === "string" && node.topic.trim() && !topics.includes(node.topic)
            && Number.isSafeInteger(node.count) && node.count > 0;
        }).slice(0, 6);
        showMap(next, data.total ?? data.results.length);
        if (pressed !== undefined) keep(pressed);
      }).catch(function () {
        if (id !== token) return;
        clear(results);
        clear(pager);
        pager.hidden = true;
        showMap([], "");
        status.textContent = "The search service could not be reached right now. Every board day is still in History.";
        if (pressed !== undefined) keep(pressed);
      });
  }

  order.addEventListener("change", function () { run(1, true); });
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
    order.value = initial.get("order") || "";
    if (order.selectedIndex < 0) order.selectedIndex = 0;
    lang.value = "";
    since.value = "";
    [].forEach.call(lang.options, function (opt) { if (opt.value && opt.value.toLowerCase() === initLang) lang.value = opt.value; });
    [].forEach.call(since.options, function (opt) { if (opt.value && opt.value === initSince) since.value = opt.value; });
    return Math.max(1, parseInt(initial.get("page") || "1", 10) || 1);
  }

  run(fromAddress(), false);
  {# Two consecutive topics can have the same text query. A jump to a fragment alone keeps the reader's draft
     and the current map (#425, #600). #}
  window.addEventListener("popstate", function (event) {
    if (location.search === shown && location.hash && !event.state) {
      history.replaceState({ topics: topics, fragment: true, first: back.hidden }, "");
      return;
    }
    var next = event.state?.topics || [];
    if (location.search !== shown || JSON.stringify(next) !== JSON.stringify(topics)) {
      run(fromAddress(), false, undefined, next);
    }
  });
});
