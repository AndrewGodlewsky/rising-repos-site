  var table = document.querySelector("table.chart");
  var q = document.getElementById("q");
  {# The day bar's search box, which is drawn from 768 px up in the place of the filter's, which a phone draws. The two
     hold the same words, so that the box a reader sees is the search at whatever width the window has (#213). #}
  var bar = document.getElementById("day-q");
  function say(words) {
    [q, bar].forEach(function (box) { if (box && box.value !== words) box.value = words; });
    var query = words.trim() ? new URLSearchParams({ q: words.trim() }).toString() : "";
    document.querySelectorAll(".board-query .scope a").forEach(function (link) { link.search = query; });
  }
  var kinds = document.getElementById("kinds");
  var bands = document.getElementById("bands");
  var language = document.getElementById("language");
  {# The name chosen in the Language menu, which the stylesheet draws over the menu's own words, since those give the
     count too (#457). #}
  var languageName = document.querySelector(".lang-name");
  var sort = document.getElementById("sort");
  var shown = document.getElementById("shown");
  var none = document.getElementById("none-shown");
  var together = document.querySelector("#together strong");
  var root = document.documentElement;
  var layoutButtons = [].slice.call(document.querySelectorAll("#layout button"));
  if (!table || !q || !kinds || !bands || !language || !sort || !shown) return;
  {# The value of the choice of the rows that give no language, "none" unless a language of the board is that word in
     some case, and nothing on a board where every row gives a language (#457). #}
  var noLanguage = (language.querySelector("option[data-none]") || {}).value;
  {# The Age menu (#387) and the Ownership menu (#637), each where the board offers it: a board whose rows do not say
     when they were created has no Age menu, and one whose rows do not say who owns them no Ownership menu. Each row's
     age is a character of the table's data-a, and its owner one of data-owned, in the rows' built order, and an
     option's data-a holds the characters it shows. The two are alike in all else, so what is done to one is done to
     both, by its `name`, which is its id, its word in the address, and its mark on the root. #}
  var narrowing = [["age", "data-a"], ["owner", "data-owned"]].map(function (pair) {
    return {
      name: pair[0],
      menu: document.getElementById(pair[0]),
      note: document.getElementById(pair[0] + "-note"),
      marks: table.getAttribute(pair[1]) || ""
    };
  }).filter(function (by) { return by.menu; });
  {# The characters the option chosen in a menu shows, and nothing when the menu narrows nothing. #}
  function keptBy(by) { return by.menu.options[by.menu.selectedIndex].getAttribute("data-a") || ""; }
  {# The star bands, from their buttons: where each stops (data-below, none for the top band), and its word in the
     address (data-word, "30k-plus"), which the build makes from the band's limits. #}
  var bandButtonsByNumber = [].slice.call(bands.querySelectorAll("button[data-below]"));
  var below = bandButtonsByNumber.map(function (b) { return b.getAttribute("data-below") ? Number(b.getAttribute("data-below")) : Infinity; });
  var bandWords = bandButtonsByNumber.map(function (b) { return b.getAttribute("data-word"); });
  function bandOf(stars) { var band = 0; while (stars >= below[band]) band++; return band; }
  function indexRow(row, i) {
    row._rrIndex = i;
    var stars = Number(row.querySelector(".st").textContent.replace(/\D/g, ""));
    {# Its gain, read back from its growth cell for the "Most stars gained" order: a loss is written with the true
       minus, which parseFloat does not read, so it becomes the hyphen first, and the dash of no count reads as
       -Infinity so unknown gains sort last, even after losses (#239). #}
    var grew = row.querySelector("td.gr");
    var parsed = grew ? parseFloat(grew.textContent.replace(/[+,]/g, "").replace("−", "-")) : NaN;
    {# An unlisted language has a label in its cell, but no value to filter by (#517). #}
    var written = row.getAttribute("data-l") || "";
    var description = row.querySelector(".de");
    {# The search reads the name, which is the link's text, and the line under it: a summary's headline, or the
       repository's own description, and that description, in data-d, where the headline took its place (#487). The
       cell's own text would bring the New mark with it, and a search for "new" would then show every new row. #}
    var name = row.querySelector(".re a").textContent.trim();
    {# Its multiple, for the "Biggest multiple first" order (#445): the one the cell of its stars shows in that order,
       as the build wrote it in data-m, "629×" or "1,286×", so the order is the one a reader reads (#477). One below 0
       is written with the true minus, which becomes the hyphen first, as a gain's does, so that it sorts below 0
       (#455). A row that shows none, as one under formula 2's floor, reads as -Infinity, so it sorts after every row
       that shows one. #}
    var month = row.querySelector("td.mo");
    var multiple = month && month.getAttribute("data-m");
    {# Its forks, for the "Most forks gained" order (#458), as the build wrote them in data-f, "+1,636 forks in 2 days",
       whose figure leads. A row that gives none, as formula 2's do, reads as -Infinity, as a row with no multiple does. #}
    var forks = month && month.getAttribute("data-f");
    return {
      element: row,
      index: i,
      name: name,
      band: String(bandOf(stars)),
      language: written,
      marks: narrowing.map(function (by) { return by.marks.charAt(i); }),
      text: (name + " " +
        (description.classList.contains("none") ? "" : description.textContent) + " " +
        (description.getAttribute("data-d") || "")).toLowerCase(),
      stars: stars,
      daily: isNaN(parsed) ? -Infinity : parsed,
      often: Number(row.getAttribute("data-o")) || 0,
      multiple: multiple ? parseFloat(multiple.replace(/,/g, "").replace("−", "-")) : -Infinity,
      forks: forks ? parseFloat(forks.replace(/[+,]/g, "")) : -Infinity,
      fresh: !!row.querySelector(".re .new")
    };
  }
  var rows = [].slice.call(table.querySelectorAll("tbody tr")).map(indexRow);
  {# Every row on a board uses the same period, including those loaded later (#519). #}
  var period = table.querySelector("td.gr span");
  var body = table.tBodies[0];
  var moreUrl = table.getAttribute("data-more");
  var moreNote = document.getElementById("more-rows-note");
  var totalRows = Number((document.getElementById("count-all") || {}).textContent) || rows.length;
  var initialNew = (document.getElementById("count-new") || {}).textContent || "";
  var tailLoaded = !moreUrl;
  var tailPromise = null;
  var pendingOpenScroll = false;
  {# How many boards the "Most often" order counted, which the build writes on the table: 14, or fewer on the site's
     first board days (#186). #}
  var boardsCounted = Number(table.getAttribute("data-w"));
  var countsMade = false;
  {# Whether each row's forks have been placed under its line, which is done the first time "Most forks gained" is
     chosen, as the counts of "Most often" are (#458). #}
  var forksMade = false;
  var kindButtons = [].slice.call(kinds.querySelectorAll("button"));
  var bandButtons = [].slice.call(bands.querySelectorAll("button[data-band]"));
  var bandToggle = document.getElementById("band-toggle");
  var bandClear = document.getElementById("band-clear");
  var bandPanel = document.getElementById("band-panel");
  var bandTotal = document.getElementById("band-total");
  var kind = "";
  var band = "";
  {# The name of the currently opened row, from the built row's own link text, kept in ?open= for sharing (#238). #}
  var openedName = "";
  {# The order the table's rows currently sit in, starting in rank order as built (#244). #}
  var currentOrder = "rank";
  {# The headings a press sorts by (#810), each with the two orders the build named on it, the most first and the
     fewest. The order itself is the menu's alone, so a heading only chooses there, and shows what is chosen. #}
  var headings = [].map.call(table.tHead.querySelectorAll("[data-orders]"), function (heading) {
    return { cell: heading, orders: heading.getAttribute("data-orders").split(" ") };
  });
  {# Each order; ties keep rank order. A row that does not say its gain comes last by the fewest too. #}
  var orders = {
    rank: function () { return 0; },
    multiple: function (a, b) { return b.multiple - a.multiple; },
    gained: function (a, b) { return b.daily - a.daily; },
    "least-gained": function (a, b) { return Math.min(a.daily, b.daily) === -Infinity ? b.daily - a.daily : a.daily - b.daily; },
    forks: function (a, b) { return b.forks - a.forks; },
    often: function (a, b) { return b.often - a.often; },
    small: function (a, b) { return a.stars - b.stars; },
    large: function (a, b) { return b.stars - a.stars; }
  };

  {# The board's links to another board day: the day bar's previous, next, and Latest, the foot's previous and next,
     and the earlier-board note's link to the newest board. On a board's page only these have rel=prev, rel=next,
     the class latest, or sit in the note. #}
  var steps = document.querySelectorAll("[rel=prev],[rel=next],.latest,.earlier a");
  function apply() {
    var words = q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    var count = 0, all = 0, fresh = 0;
    var kept = narrowing.map(keptBy);
    {# Each band says how many rows choosing it would leave, so count before applying the chosen band (#634). #}
    var bandCounts = bandButtons.map(function () { return 0; });
    rows.forEach(function (row) {
      {# The rows that give no language have no data-l (#457). #}
      var matches = (language.value === "" || row.language === (language.value === noLanguage ? "" : language.value)) &&
        kept.every(function (marks, i) { return !marks || (row.marks[i] !== "" && marks.indexOf(row.marks[i]) >= 0); }) &&
        words.every(function (word) { return row.text.indexOf(word) >= 0; });
      var wanted = kind === "" || row.fresh;
      if (matches && wanted && bandButtonsByNumber.length) {
        bandCounts[0]++;
        bandCounts[Number(row.band) + 1]++;
      }
      var others = matches && (band === "" || row.band === band);
      var fits = others && wanted;
      row.element.hidden = !fits;
      if (fits) count++;
      if (others) { all++; if (row.fresh) fresh++; }
    });
    {# The buttons say what the search and the other filters leave: with Rust chosen, the Rust rows and the new ones.
       While a split board's tail is still in flight, hold the filter counts and empty-board notice steady so filtered
       views never flash 0 matches before more-rows.json resolves (AndrewGodlewsky/RisingRepos#387). #}
    var countAll = document.getElementById("count-all");
    var countNew = document.getElementById("count-new");
    var unfiltered = !kind && band === "" && !language.value && !kept.some(Boolean) && !words.length;
    var tailPending = !tailLoaded && !!tailPromise;
    bandToggle.textContent = selectedBand().textContent + (band === "" ? "" : " stars");
    bandClear.hidden = band === "";
    if (tailLoaded) {
      bandTotal.textContent = repositories(bandCounts[0]);
      bandButtons.forEach(function (button, i) {
        button.setAttribute("data-count", bandCounts[i]);
        button.setAttribute("aria-description", repositories(bandCounts[i]));
      });
    }
    if (!tailLoaded && unfiltered) {
      if (countAll) countAll.textContent = totalRows;
      if (countNew) countNew.textContent = initialNew;
    } else if (!tailPending) {
      if (countAll) countAll.textContent = all;
      if (countNew) countNew.textContent = fresh;
    }
    {# In the "Most often" order each row says the count it is sorted by, after its name and its New mark (#186). The
       counts are made the first time the order is chosen, for every row, so that a row a filter shows later has its
       own, and the table's class shows them in that order alone. The space keeps the count a word apart. #}
    var often = sort.value === "often";
    if (often && !countsMade) {
      countsMade = true;
      rows.forEach(function (row) {
        var head = row.element.querySelector("th.re");
        head.appendChild(document.createTextNode(" "));
        head.appendChild(make("span", "often",
          "on " + row.often + " of " + boardsCounted + (boardsCounted === 1 ? " board" : " boards")));
      });
    }
    table.classList.toggle("by-often", often);
    {# In the "Biggest multiple first" order the multiple each row shows under its drawing is set apart, as the count
       of "Most often" is shown in its order alone (#445). #}
    table.classList.toggle("by-multiple", sort.value === "multiple");
    {# In the "Most forks gained" order each row says the forks it is sorted by under its line of stars, in the place
       of what it gained in stars: the forks are placed the first time the order is chosen, for every row, so that a
       row a filter shows later has its own, and the table's class shows them in that order alone (#458). #}
    var byForks = sort.value === "forks";
    if (byForks && !forksMade) {
      forksMade = true;
      rows.forEach(function (row) { forked(row.element); });
    }
    table.classList.toggle("by-forks", byForks);
    headings.forEach(function (by) {
      var way = ["descending", "ascending"][by.orders.indexOf(sort.value)];
      if (way) by.cell.setAttribute("aria-sort", way); else by.cell.removeAttribute("aria-sort");
    });
    {# Only re-sort and re-attach rows when the order actually changes, so typing in the search box or toggling
       filters does not detach and re-insert every row in the table body (#244). #}
    var wanted = orders.hasOwnProperty(sort.value) ? sort.value : "rank";
    if (wanted !== currentOrder) {
      currentOrder = wanted;
      var order = orders[wanted];
      var fragment = document.createDocumentFragment();
      rows.slice().sort(function (a, b) { return order(a, b) || a.index - b.index; })
        .forEach(function (row) { fragment.appendChild(row.element); });
      body.appendChild(fragment);
    }
    {# Said to a screen reader only: the buttons carry the counts on the screen. Held steady while tail is in flight.
       Until a split board's later rows arrive it holds only its first rows, so it says "50 of 131 shown" and never
       that all are (#479). #}
    if (!tailPending) {
      var shownTotal = !tailLoaded && unfiltered ? totalRows : rows.length;
      var shownCount = count;
      shown.textContent = (shownCount === shownTotal ? "All " + shownCount + " shown" : shownCount + " of " + shownTotal + " shown") +
        (sort.value !== "rank" ? ", " + sort.options[sort.selectedIndex].text.toLowerCase().replace(/ first$/, "") + " first; each keeps its rank" : "");
    }
    {# The lists beside the board are searched as well, on a board day that has one, whose page alone carries the
       function (sections.js). The filters do not apply to them, and nothing here counts them (#797). #}
    var also = typeof alsoFeatured === "function" &&
      alsoFeatured(words, !!(kind || band !== "" || language.value || kept.some(Boolean)), tailPending);
    if (none) {
      none.hidden = count > 0 || tailPending;
      if (!count && !tailPending) none.firstElementChild.textContent = nothing(words.length, also);
    }
    languageName.textContent = wordsOf(language);
    {# The root's mark of the age chosen, and of the owner, from which the stylesheet draws the line that names it
       (#418, #637). #}
    narrowing.forEach(function (by) {
      if (by.menu.value) root.setAttribute("data-" + by.name, by.menu.value); else root.removeAttribute("data-" + by.name);
    });
    {# An age or an owner beside another filter or a search: one count of what they all leave, in the place of each
       one's count of the whole board (#798). It gives no figure while the later rows are on their way, and says that
       it counted the top rows alone when they could not be had. A form longer than board.html's data-room would move
       what follows it. #}
    if (together) {
      var narrowed = kept.filter(Boolean).length;
      root.toggleAttribute("data-together", narrowed > 1 || !!(narrowed && (kind || band !== "" || language.value || words.length)));
      together.textContent = (tailPending ? "…" : count) + " of " + (tailLoaded || tailPending ? totalRows : "top " + rows.length);
      together.parentNode.classList.toggle("one", count === 1 && !tailPending);
    }
    {# Each link to another board day carries the filters and the order, so that stepping a day keeps them (#148).
       apply() runs on load, on each change of the view, and on Back and Forward, so the links follow the view the
       page settled on. Without the script they stay the plain addresses the build wrote. #}
    var carried = String(view());
    steps.forEach(function (a) { a.href = a.pathname + (carried && "?" + carried); });
  }
  {# The words of the option a menu has chosen, without the count after them: "Python". #}
  function wordsOf(menu) {
    return menu.options[menu.selectedIndex].text.replace(/ \(\d+\)$/, "");
  }
  {# Place under a row's line of stars the forks the build wrote in its data-f, as the caption of its stars is laid
     out: the figure, and the words after it in a span of their own, "+976 " and "forks in 2 days" (#458). #}
  function forked(row) {
    var cell = row.querySelector("td.mo");
    var words = cell && cell.getAttribute("data-f");
    if (!words) return;
    var gap = words.indexOf(" ") + 1;
    var told = make("p", "fk", words.slice(0, gap));
    told.appendChild(make("span", "", words.slice(gap)));
    cell.appendChild(told);
  }
  function lowered(named) {
    return named.charAt(0).toLowerCase() + named.slice(1);
  }
  {# The line that says nothing matches names each part of the view that is chosen, by the words its control shows: New,
     an age (#387), an owner (#637), a band's label, a language (#33). A search is named "the search" and not by its
     words, which come from the address and so are not written into the page (P22): they stay in view in the search
     field. Where the search found a repository in the lists beside the board, the line is of the ranked board (#797). #}
  function nothing(searched, also) {
    var chosen = [];
    if (kind) chosen.push("New");
    {# An age and an owner as the line under the filter says each alone: "under 3 months old", "owned by an
       individual". #}
    narrowing.forEach(function (by) {
      if (by.menu.value) chosen.push(by.note.querySelectorAll("strong")[by.menu.selectedIndex - 1].textContent);
    });
    if (band !== "") chosen.push(bandButtonsByNumber[band].textContent + " stars");
    {# A language by its name, and the rows that give none by the menu's words, as "no language named" (#457). #}
    if (language.value) chosen.push(language.value === noLanguage ? lowered(wordsOf(language)) : language.value);
    var last = chosen.pop();
    var listed = chosen.length ? chosen.join(", ") + (chosen.length > 1 ? "," : "") + " and " + last : last;
    return "No repository on " + (also ? "the ranked" : "this") + " board matches " + (searched ? "the search" + (last ? " among " + listed : "") :
      "the filter" + (chosen.length ? "s" : "") + ": " + listed) + ".";
  }
  function press(buttons, name, value) {
    buttons.forEach(function (button) { button.setAttribute("aria-pressed", button.getAttribute(name) === value ? "true" : "false"); });
  }
  {# Lay the board out as the cards or as the list: the root's mark, which the stylesheet draws from, and the switch's
     pressed button. #}
  function lay(cards) {
    if (cards) root.setAttribute("data-layout", "cards"); else root.removeAttribute("data-layout");
    press(layoutButtons, "data-layout", cards ? "cards" : "");
  }
  {# The view is kept in the address's query, so that it can be shared, bookmarked, and walked with Back and
     Forward: show=new, age=90d, owner=org, band=1k-3k, lang=Rust, sort=gained, and q=the search, each left out at its
     default. The server sends the same page whatever the query says, and a value the page does not know is ignored, as
     is a band the board holds back. The links to other board days carry the view without the search: its words come
     from the address or the reader's typing, and stay in the search field alone (P22; the owner's answer on #148,
     26 November 2026). The rest is built from words the build wrote, never from the address, so a value the
     board does not hold is carried by no link. #}
  function read() {
    var query = new URLSearchParams(location.search);
    kind = query.get("show") === "new" && kindButtons.some(function (b) { return b.getAttribute("data-kind") === "new"; }) ? "new" : "";
    var number = bandWords.indexOf(query.get("band"));
    band = number >= 0 && !bandButtonsByNumber[number].hidden ? String(number) : "";
    var wanted = (query.get("lang") || "").toLowerCase();
    language.value = "";
    [].forEach.call(language.options, function (option) { if (option.value && option.value.toLowerCase() === wanted) language.value = option.value; });
    narrowing.forEach(function (by) {
      var asked = query.get(by.name);
      by.menu.value = "";
      [].forEach.call(by.menu.options, function (option) { if (option.value && option.value === asked) by.menu.value = option.value; });
    });
    {# An order the menu offers: a board whose rows show no multiple offers no "Biggest multiple first" (#445). #}
    var asked = query.get("sort");
    sort.value = [].some.call(sort.options, function (option) { return option.value === asked; }) ? asked : "rank";
    say(query.get("q") || "");
    press(kindButtons, "data-kind", kind);
    press(bandButtons, "data-band", band);
    lay(laidAsCards());
  }
  {# The query of the filters and the order, each left out at its default: one function for the address and the
     links alike, so that they cannot disagree (C17). #}
  function view() {
    var query = new URLSearchParams();
    if (kind) query.set("show", kind);
    narrowing.forEach(function (by) { if (by.menu.value) query.set(by.name, by.menu.value); });
    if (band !== "") query.set("band", bandWords[band]);
    if (language.value) query.set("lang", language.value);
    if (sort.value !== "rank") query.set("sort", sort.value);
    if (root.getAttribute("data-layout") === "cards") query.set("view", "cards");
    return query;
  }
  {# While a row is open, the address is the board day's own, which the build wrote as the folder of the board's
     history.json, and not the page's: the root shows whichever board is newest, so its ?open= named a row only until
     the next board day was out (#490, B6, P21). With no row open it is the page's own again. On a board day's own
     page the two are one address. #}
  var boardAddress = table.getAttribute("data-history").replace(/[^/]*$/, "");
  var ownAddress = location.pathname;
  function write(push) {
    var query = view();
    if (q.value.trim()) query.set("q", q.value.trim());
    if (openedName) query.set("open", openedName);
    var search = query.toString() ? "?" + query.toString() : "";
    var path = openedName ? boardAddress : ownAddress;
    if (path + search === location.pathname + location.search) return;
    window.history[push ? "pushState" : "replaceState"](null, "", path + search + location.hash);
  }
  function group(buttons, name, set) {
    buttons.forEach(function (button) {
      button.addEventListener("click", function () {
        set(button.getAttribute(name));
        press(buttons, name, button.getAttribute(name));
        ensureMore();
        apply();
        write(true);
      });
    });
  }
  group(kindButtons, "data-kind", function (value) { kind = value; });
  function repositories(n) { return n + (n === 1 ? " repository" : " repositories"); }
  function selectedBand() { return band === "" ? bandButtons[0] : bandButtonsByNumber[band]; }
  {# Keep the count out of the button's name. The description gives the same count that the grid draws (#634). #}
  bandButtons.forEach(function (button) { button.setAttribute("aria-label", button.textContent); });
  function showBands(open) {
    bandPanel.hidden = !open;
    bandToggle.setAttribute("aria-expanded", String(open));
    if (open) {
      ensureMore();
      selectedBand().focus();
    }
  }
  function leaveBands() {
    showBands(false);
    bandToggle.focus({ preventScroll: true });
  }
  bandToggle.addEventListener("click", function () { showBands(bandPanel.hidden); });
  bandClear.addEventListener("click", function () { bandButtons[0].click(); });
  group(bandButtons, "data-band", function (value) { band = value; leaveBands(); });
  function outsideBands(event) {
    if (!bandPanel.hidden && !bands.contains(event.target)) showBands(false);
  }
  document.addEventListener("pointerdown", outsideBands);
  document.addEventListener("focusin", outsideBands);
  bands.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !bandPanel.hidden) {
      event.preventDefault();
      leaveBands();
    } else if (event.key === "ArrowDown" && event.target === bandToggle) {
      event.preventDefault();
      showBands(true);
    } else if (bandPanel.contains(event.target) && event.key.startsWith("Arrow")) {
      event.preventDefault();
      var visible = bandButtons.filter(function (button) { return !button.hidden; });
      var columns = visible.filter(function (button) { return button.offsetTop === visible[0].offsetTop; }).length;
      var step = { ArrowRight: 1, ArrowLeft: -1, ArrowUp: -columns, ArrowDown: columns }[event.key];
      var next = visible.indexOf(event.target) + step;
      if (visible[next]) visible[next].focus();
    }
  });
  {# A search starts a new entry in the history, and its typing then refines that entry. #}
  [q, bar].forEach(function (box) {
    if (box) box.addEventListener("input", function () { say(box.value); var started = !new URLSearchParams(location.search).get("q"); ensureMore(); apply(); write(started); });
  });
  {# Leave board filters on this history entry. Only the words belong to the archive (#532). #}
  document.querySelectorAll(".board-query").forEach(function (field) {
    var box = field.querySelector("input");
    var local = field.querySelector("[aria-pressed]");
    {# Today is the reader's own date, not the date in UTC (#670). A time with no zone is read as the reader's, and
       noon is on every date, where a clock put forward at midnight leaves midnight out. #}
    if (new Date(local.dataset.day + "T12:00").toDateString() === new Date().toDateString()) local.textContent = "Today";
    local.addEventListener("click", function () { box.focus(); });
  });
  language.addEventListener("change", function () { ensureMore(); apply(); write(true); });
  {# Show any age, in the line that names the age chosen (#418), and Show every owner in the owner's (#637, #792):
     the board again at any, with the rest of the view kept, as a new entry in the history, as a change of the menu is.
     The button hides with its line, so the keyboard goes to the menu it reset. #}
  narrowing.forEach(function (by) {
    by.menu.addEventListener("change", function () { ensureMore(); apply(); write(true); });
    by.note.querySelector("button").addEventListener("click", function () {
      by.menu.value = "";
      apply();
      write(true);
      by.menu.focus();
    });
  });
  {# A press of the switch keeps the choice in this browser, or clears it for the list, as a press back to the
     browser's own theme does, so that a browser keeps nothing for a reader on the first view. It replaces the address's
     entry in the history and adds none: with a new entry, Back to the plain address would read the kept cards again,
     and seem to do nothing. #}
  layoutButtons.forEach(function (button) {
    button.addEventListener("click", function () {
      var cards = button.getAttribute("data-layout") === "cards";
      try { if (cards) localStorage.setItem("layout", "cards"); else localStorage.removeItem("layout"); } catch (error) {}
      lay(cards);
      apply();
      write(false);
    });
  });
  sort.addEventListener("change", function () { ensureMore(); apply(); write(true); });
  {# A press on a heading chooses its first order in the menu, a second its other, and a third the board's own. The
     headings stay in view down the board, so a press there goes back to the first rows, which are what it asked
     for. #}
  headings.forEach(function (by) {
    var button = by.button = make("button");
    button.type = "button";
    button.addEventListener("click", function () {
      sort.value = by.orders[by.orders.indexOf(sort.value) + 1] || "rank";
      sort.dispatchEvent(new Event("change"));
      if (table.tHead.getBoundingClientRect().top > table.getBoundingClientRect().top) table.scrollIntoView();
    });
  });
  {# A heading's words are in its button only while the headings are drawn. On a phone and in the cards the stylesheet
     clips them to a box of 1 px, for a screen reader alone, and there they are the plain words the build wrote, so
     that no button that nobody sees takes the keyboard. The size is read before the first frame is drawn, and
     whenever the window or the layout changes it. #}
  new ResizeObserver(function () {
    var drawn = table.tHead.offsetWidth > 1;
    headings.forEach(function (by) {
      if (by.button.isConnected === drawn) return;
      if (!drawn) return by.button.replaceWith.apply(by.button, by.button.childNodes);
      by.button.append.apply(by.button, by.cell.childNodes);
      by.cell.appendChild(by.button);
    });
  }).observe(table.tHead);
  window.addEventListener("popstate", function () {
    if (!bandPanel.hidden) leaveBands();
    read();
    if (!tailLoaded && needsTail()) {
      pendingOpenScroll = false;
      ensureMore();
    }
    apply();
    var openHit = openFromQuery(false);
    if (!tailLoaded && !tailPromise && new URLSearchParams(location.search).get("open") && !openHit) {
      pendingOpenScroll = false;
      ensureMore();
    }
  });
  {# Build a tail row element from pre-worded more-rows.json data using textContent alone, then index it with the
     shared indexRow helper so inline and tail rows share one model (P5, P6, C17, AndrewGodlewsky/RisingRepos#387). #}
  function buildTailRow(item, index, explained, box) {
    var tr = role(make("tr"), "row");
    tr.setAttribute("data-o", String(item.o || 0));
    if (item.l) tr.setAttribute("data-l", item.l);
    tr.appendChild(role(make("td", "rk", String(item.r)), "cell"));
    var th = role(make("th", "re"), "rowheader");
    th.scope = "row";
    var slash = item.n.indexOf("/");
    var owner = slash >= 0 ? item.n.slice(0, slash) : "";
    var repo = slash >= 0 ? item.n.slice(slash + 1) : item.n;
    var link = make("a");
    if (NAME.test(item.n)) {
      link.href = "https://github.com/" + item.n;
      link.referrerPolicy = "strict-origin";
    }
    link.target = "_blank";
    link.title = "Opens on GitHub";
    link.appendChild(make("span", "ow", owner + "/"));
    var nm = make("span", "nm", repo.slice(0, -3));
    nm.appendChild(make("span", "", repo.slice(-3)));
    link.appendChild(nm);
    th.appendChild(link);
    if (item.nw) {
      th.appendChild(document.createTextNode(" "));
      th.appendChild(make("b", "new", "New"));
    }
    if (countsMade) {
      th.appendChild(document.createTextNode(" "));
      th.appendChild(make("span", "often",
        "on " + (item.o || 0) + " of " + boardsCounted + (boardsCounted === 1 ? " board" : " boards")));
    }
    tr.appendChild(th);
    var de = role(make("td", item.d ? "de" : "de none", item.d || "No description"), "cell");
    if (item.d) de.dir = "auto";
    if (item.dd) de.setAttribute("data-d", item.dd);
    tr.appendChild(de);
    if (explained) {
      var wy = role(make("td", "wy"), "cell");
      var details = make("details");
      var summary = make("summary");
      summary.appendChild(make("span", "sr", "More on " + item.n));
      details.appendChild(summary);
      details.appendChild(make("div", "op"));
      wy.appendChild(details);
      tr.appendChild(wy);
      tr.appendChild(role(make("td", "lang", item.l || "No language"), "cell"));
      var growth = role(make("td", item.gc ? "gr " + item.gc : "gr", item.g), "cell");
      growth.appendChild(make("span", "", period.textContent));
      tr.appendChild(growth);
      tr.appendChild(stars(item, box));
    } else {
      tr.appendChild(role(make("td", "language", item.l || "No language"), "cell"));
    }
    tr.appendChild(role(make("td", "st", item.s), "cell"));
    if (forksMade) forked(tr);
    return indexRow(tr, index);
  }
  {# A tail row's line of its stars over 30 days (#477), as the continuation page's row draws it: the build drew its
     paths in the box `box` gives, and the script sets them as they are, each only when it is made of the commands
     and numbers a path of the line is written in, and places the words as text. #}
  var PATH = /^[MmlVHZh0-9 -]*$/;
  function stars(item, box) {
    var cell = role(make("td", "mo"), "cell");
    if (item.pm) cell.setAttribute("data-m", item.pm);
    if (item.f) cell.setAttribute("data-f", item.f);
    if (item.ml && PATH.test(item.ml) && PATH.test(item.mf) && /^[0-9 ]+$/.test(box)) {
      var drawing = shape("svg", { viewBox: box, "aria-hidden": "true" });
      drawing.appendChild(shape("path", { d: item.mf }));
      drawing.appendChild(shape("path", { d: item.ml }));
      cell.appendChild(drawing);
      cell.appendChild(make("span", "sr", item.mt));
      var gained = make("p", "", item.mg + " ");
      gained.appendChild(make("span", "", item.md));
      cell.appendChild(gained);
    }
    return cell;
  }
  function needsTail() {
    return !!(kind || band !== "" || language.value || narrowing.some(keptBy) || sort.value !== "rank" || q.value.trim());
  }
  var disarmMore = null;
  function ensureMore() {
    if (tailLoaded) return Promise.resolve();
    if (disarmMore) { disarmMore(); disarmMore = null; }
    if (!tailPromise) {
      {# While the later rows are on their way the table shows only the matches among its first rows, so it says it
         is busy until they are in or the fetch fails: a screen reader, and the owner's tests, wait for it (#479). #}
      table.setAttribute("aria-busy", "true");
      tailPromise = fetch(table.getAttribute("data-more"), { credentials: "same-origin" }).then(function (response) {
        if (!response.ok) throw new Error(response.status);
        return response.json();
      }).then(function (payload) {
        var fragment = document.createDocumentFragment();
        var start = rows.length;
        (payload.rows || []).forEach(function (item, offset) {
          var built = buildTailRow(item, start + offset, !!payload.explained, String(payload.box || ""));
          rows.push(built);
          fragment.appendChild(built.element);
        });
        body.appendChild(fragment);
        tailLoaded = true;
        tailPromise = null;
        {# The table names no file still to fetch once every row is in it, which is how the owner's tests know the
           board is whole (#479). #}
        table.removeAttribute("data-more");
        table.removeAttribute("aria-busy");
        if (moreNote) moreNote.classList.remove("more-failed");
        if (currentOrder !== "rank") currentOrder = "";
        apply();
        if (!openedName) openFromQuery(pendingOpenScroll);
        pendingOpenScroll = false;
      }, function () {
        tailPromise = null;
        table.removeAttribute("aria-busy");
        if (moreNote) moreNote.classList.add("more-failed");
        bandTotal.textContent = "Counts unavailable";
        apply();
        armMore();
      });
    }
    return tailPromise;
  }
  function armMore() {
    if (tailLoaded) return;
    function kick() { ensureMore(); }
    var controls = [q, bar, language, sort, kinds, bands].filter(Boolean);
    window.addEventListener("scroll", kick, { passive: true });
    document.addEventListener("pointerdown", kick, { passive: true });
    document.addEventListener("touchstart", kick, { passive: true });
    document.addEventListener("keydown", kick);
    controls.forEach(function (el) { el.addEventListener("focusin", kick); });
    disarmMore = function () {
      window.removeEventListener("scroll", kick);
      document.removeEventListener("pointerdown", kick);
      document.removeEventListener("touchstart", kick);
      document.removeEventListener("keydown", kick);
      controls.forEach(function (el) { el.removeEventListener("focusin", kick); });
    };
  }
  {# Keyboard shortcuts for the board (#240): / focuses the visible search box, Escape clears or leaves it,
     and [ / ] step to the board day before or after. Ignored while typing in a control or with a modifier held. #}
  document.addEventListener("keydown", function (event) {
    if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.altKey) return;
    var active = document.activeElement;
    if (event.key === "Escape" && (active === q || active === bar)) {
      if (active.value) {
        event.preventDefault();
        say("");
        apply();
        write(true);
      } else {
        active.blur();
      }
      return;
    }
    if (active && (active.tagName === "INPUT" || active.tagName === "TEXTAREA" || active.tagName === "SELECT" || active.isContentEditable)) return;
    if (event.key === "/") {
      var box = bar && bar.getClientRects().length ? bar : q;
      if (box && box.getClientRects().length) {
        event.preventDefault();
        box.focus();
        box.select();
      }
    } else if (event.key === "[" || event.key === "]") {
      var link = document.querySelector(event.key === "[" ? '.strip a[rel="prev"]' : '.strip a[rel="next"]');
      if (link) {
        event.preventDefault();
        location.href = link.href;
      }
    }
  });
  {# Clear search and filters: the whole board again, in the order chosen, as a new entry that Back leaves. The
     button hides with its line, so the keyboard goes to the All button, the first of the filter's controls, rather
     than to the search, which would open a phone's keyboard (#33). #}
  if (none) none.lastElementChild.addEventListener("click", function () {
    kind = band = language.value = "";
    narrowing.forEach(function (by) { by.menu.value = ""; });
    say("");
    press(kindButtons, "data-kind", kind);
    press(bandButtons, "data-band", band);
    apply();
    write(true);
    kindButtons[0].focus();
  });
