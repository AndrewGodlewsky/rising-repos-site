  {# An opened row's history, from the board day's history.json, fetched once on first hover/touch or opening, and
     its repository summary from /summaries/<bucket>.json (AndrewGodlewsky/RisingRepos#387). #}
  var history = null;
  var summaryCache = {};
  var BUCKET = /^[0-9a-f]{2}$/;
  var REPO_ID = /^\d+$/;
  function load() {
    if (!history) {
      history = fetch(table.getAttribute("data-history"), { credentials: "same-origin" }).then(function (response) {
        if (!response.ok) throw new Error(response.status);
        return response.json();
      });
      history.catch(function () { history = null; });
    }
    return history;
  }
  function loadSummary(br) {
    if (!br || !BUCKET.test(br[0]) || !REPO_ID.test(br[1])) return Promise.resolve(null);
    var bucket = br[0], id = br[1];
    if (!summaryCache[bucket]) {
      summaryCache[bucket] = fetch("/summaries/" + bucket + ".json", { credentials: "same-origin" }).then(function (response) {
        if (!response.ok) throw new Error(response.status);
        return response.json();
      });
      summaryCache[bucket].catch(function () { delete summaryCache[bucket]; });
    }
    return summaryCache[bucket].then(function (payload) { return (payload && payload[id]) || null; }, function () { return null; });
  }
  var expandable = !table.classList.contains("plain");
  function rowOf(tr) { return tr && typeof tr._rrIndex === "number" ? rows[tr._rrIndex] : null; }
  var lastPrefetchTr = null;
  var hoverTimer = null;
  var hoverTr = null;
  function prefetchRow(tr) {
    if (!expandable || !tr || tr === lastPrefetchTr) return;
    lastPrefetchTr = tr;
    var row = rowOf(tr);
    if (!row) return;
    load().then(function (data) {
      var entry = data && data.rows && data.rows[row.index];
      if (entry && entry.br) loadSummary(entry.br);
    }, function () { if (lastPrefetchTr === tr) lastPrefetchTr = null; });
  }
  function cancelHover() {
    if (hoverTimer) { clearTimeout(hoverTimer); hoverTimer = null; }
    hoverTr = null;
  }
  {# Every word and figure an opened row shows comes worded in the file, as the board words the same ones
     (sitebuild/history.py's history_file), and the script places them: it writes of its own only the gains, the
     counts, and the dates of the candles it draws, from the file's counts and names of days (P6, #487). #}
  function make(tag, className, text) {
    var element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }
  function role(element, name) { element.setAttribute("role", name); return element; }
  function hide(element) { element.setAttribute("aria-hidden", "true"); return element; }
  var SVG = "http://www.w3.org/2000/svg";
  {# A row's name as owner/name and nothing else, which the data contract already holds it to: only such a name is
     put into an address, of the query service's or of a board day's ?open= (P5, #242). #}
  var NAME = /^[A-Za-z0-9._-]+\/[A-Za-z0-9._-]+$/;
  {# A figure of the opened row, named by its caption through aria-labelledby, so that its name does not rest on a
     browser taking it from the figcaption. #}
  var captions = 0;
  function figureOf(className, title) {
    var box = make("figure", className);
    var caption = make("figcaption", "part-title", title);
    caption.id = "caption-" + (++captions);
    box.setAttribute("aria-labelledby", caption.id);
    box.appendChild(caption);
    return box;
  }
  function shape(tag, attributes) {
    var element = document.createElementNS(SVG, tag);
    Object.keys(attributes).forEach(function (name) { element.setAttribute(name, attributes[name]); });
    return element;
  }

  function headingIcon(path) {
    var icon = shape("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" });
    icon.appendChild(shape("path", { d: path }));
    return icon;
  }
  function calendarIcon() {
    var icon = headingIcon("M8 3v4m8-4v4M3 10h18m-13 4h1m3 0h1m3 0h1m-9 3h1m3 0h1");
    icon.appendChild(shape("rect", { x: 3, y: 5, width: 18, height: 16, rx: 3 }));
    return icon;
  }
  function topic(title, path, className) {
    var box = role(make("div", className), "group");
    box.setAttribute("aria-label", title);
    box.appendChild(make("p", "part-title", title)).prepend(headingIcon(path));
    return box;
  }

  {# What the summary says the repository is, with an accent edge, with no heading and no repeat of the
     headline the closed row already shows; and how it works, under its candles (#487). Every field is untrusted text a
     model wrote from a repository's README, placed through make()/textContent alone, with no link made (P5, P6,
     AndrewGodlewsky/RisingRepos#374). `how` splits on blank lines into paragraphs. #}
  function brief(s) {
    var box = make("div", "brief");
    var text = s.what_it_is || "", end = text.search(/[.!?](?=\s|$)/);
    var p = box.appendChild(make("p"));
    if (end < 0) p.textContent = text;
    else {
      p.appendChild(make("span", "", text.slice(0, end + 1)));
      p.appendChild(document.createTextNode(text.slice(end + 1)));
    }
    return box;
  }
  function how(s) {
    var box = make("div", "how");
    box.appendChild(make("p", "part-title", "How it works")).prepend(headingIcon("M7 6l-6 6 6 6m10-12 6 6-6 6M14 4l-4 16"));
    (s.how || "").split(/\n{2,}/).forEach(function (p) { box.appendChild(make("p", "", p)); });
    return box;
  }
  {# The domains and labels of the summary's groups, at the head of the column of facts: each domain once, by its
     name, with the labels of its groups under it, in the order the summary gives them. A group is "Domain > Label", as
     the build resolves it from taxonomy.json, or a domain alone. A summary holds three groups at most, so all show
     (#487). #}
  function domains(groups) {
    var box = topic("Domains and labels", "M3 4h8l10 10-7 7L3 10Z M8 8a1 1 0 1 0 0 .01", "dm");
    var lists = [];
    groups.forEach(function (path) {
      var at = path.indexOf(" > ");
      var domain = at < 0 ? path : path.slice(0, at);
      var found = lists.filter(function (list) { return list[0] === domain; })[0];
      if (!found) {
        box.appendChild(make("p", "dn", domain));
        found = [domain, box.appendChild(make("ul"))];
        lists.push(found);
      }
      if (at >= 0) found[1].appendChild(make("li", "", path.slice(at + 3)));
    });
    return box;
  }
  {# The sequence in history.json varies by formula and by which facts a row has. Use the terms the build
     supplies, so a missing fact leaves no gap and a new one is still shown under Repository (#487). #}
  function factsByTopic(facts) {
    var box = make("div", "fa"), board = [], growth = [], gains = [], repo = [];
    facts.forEach(function (fact) {
      var term = fact[0];
      if (term === "Best board rank") board[0] = fact;
      else if (term.startsWith("On the last ")) board[1] = fact;
      else if (term.startsWith("Since ")) board[2] = fact;
      else if (term === "First on a board") board[3] = fact;
      else if (term === "Multiple" || term === "Pace for size" || term === "Forks gained" || term === "Star band") growth.push(fact);
      else if (term.startsWith("Gained in ")) gains.push(fact);
      else repo.push(fact);
    });
    function add(title, path, entries) {
      if (!entries.length) return;
      var group = box.appendChild(topic(title, path));
      var list = group.appendChild(make("dl"));
      entries.forEach(function (fact) {
        var term = fact[0], kind = "";
        if (term === "Best board rank" || term.startsWith("On the last ")) kind = "standing";
        else if (term.startsWith("Since ") || term === "Listed before as") kind = "wide";
        else if (term === "First on a board" || term === "Created" || term === "Last pushed") kind = "date";
        var pair = list.appendChild(make("div", kind));
        pair.appendChild(make("dt", "", term));
        var value = pair.appendChild(make("dd", fact[2], fact[1]));
        if (term === "Best board rank") value.classList.add("best-rank");
        if (term === "Multiple" || term === "Pace for size") value.classList.add("num");
        if (fact[1] === "Not known") value.classList.add("unknown");
      });
      return group;
    }
    add("Board history", "M3 20v-8h6v8m0 0V5h6v15m0 0V9h6v11M2 20h20", board);
    add("Growth", "M3 19h18M3 15l6-6 4 4 7-8m-6 0h6v6", growth.concat(gains));
    var repository = add("Repository", "M5 18V5a2 2 0 0 1 2-2h12v14H7a2 2 0 1 0 0 4h12M17 17v4M9 7h6", repo);
    {# The count's words are short, so that it fits its half of the line as the facts beside it do, and what it covers
       is said once, under the Repository facts (AndrewGodlewsky/RisingRepos#432). #}
    if (repo.some(function (fact) { return fact[0] === "Contributors"; })) {
      repository.appendChild(make("p", "drawing-note", "Contributors are the people who committed to the default branch, over all its history."));
    }
    return box;
  }
  {# A day's gain as its candle's label writes it: in full under 1,000, to one place of thousands under 10,000 with a
     nought after the point left off, and in whole thousands from there, as +1.3k or +12k, with the true minus for a
     loss (#487). A count is parted by commas, and a gain in a reader's words is signed in full. #}
  function short(gain) {
    var size = Math.abs(gain), sign = gain > 0 ? "+" : gain < 0 ? "−" : "";
    if (size < 1000) return sign + size;
    if (size < 10000) return sign + (size / 1000).toFixed(1).replace(/\.0$/, "") + "k";
    return sign + Math.round(size / 1000) + "k";
  }
  function thousands(n) { return String(Math.abs(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
  function signed(n) { return (n > 0 ? "+" : n < 0 ? "−" : "") + thousands(n); }
  {# Its stars over the last 30 days, as candles (#487): one a day, from the day before's count to that day's, in the
     accent for a gain and the red for a loss, a flat mark for a day that gained none, and a gap where either count is
     missing. The file holds one count a day, so a candle has no wicks. Over each candle stands that day's gain. The
     chart is drawn once its row has opened, at the width it is shown at, a unit to a pixel, so that its type stays the
     size the stylesheet sets at any width of window, and its right margin is as wide as its longest count: where a
     candle has under 20 px, as on a phone or a tablet held upright, its gains are turned on end. Three quiet rules
     mark the lowest count, the highest, and the middle, with their counts in the right margin, and the dates of the
     first, the middle, and the last candle stand under them. Pointing at a day shows its date, its two counts, and its
     gain, which a screen reader hears in a list, after the chart's words and its biggest day's: `spans` names each of
     the 31 days, `words` are the line of stars' words, and `best` its biggest day (#419). The figure's plot carries
     `paint`, which `open` calls once the row is open, when the plot has a width to measure. #}
  function candles(counts, spans, words, best) {
    var box = figureOf("candles", "Its stars over the last 30 days");
    box.firstChild.prepend(headingIcon("M3 19h18M3 15l6-6 4 4 7-8m-6 0h6v6"));
    var days = [];
    for (var at = 1; at < counts.length; at++) {
      if (counts[at] !== null && counts[at - 1] !== null) days.push({ at: at, from: counts[at - 1], to: counts[at] });
    }
    if (!days.length || !spans) {
      box.appendChild(make("p", "drawing-note", "Fewer than two days in a row were counted, so there are no candles to draw."));
      return box;
    }
    var known = counts.filter(function (n) { return n !== null; });
    var low = Math.min.apply(null, known), high = Math.max.apply(null, known);
    var marks = high === low ? [low] : [low, (low + high) / 2, high];
    days.forEach(function (day) {
      day.gain = day.to - day.from;
      day.said = spans[day.at] + ": " + thousands(day.from) + " to " + thousands(day.to) + " stars, " + signed(day.gain);
    });
    var plot = make("div", "candles-plot");
    var tip = make("div", "tip");
    tip.setAttribute("aria-hidden", "true");
    tip.hidden = true;
    plot.paint = function () {
      {# A unit to a pixel, or a phone's width where the plot cannot be measured. A count in the margin takes about
         6.6 px a figure, at 11 px in Rising Mono, and the candles start a little in from the left, so that the first
         day's gain, turned on end, stays inside. #}
      var width = Math.round(plot.clientWidth) || 340, inset = 6;
      var longest = Math.max.apply(null, marks.map(function (n) { return thousands(Math.round(n)).length; }));
      var margin = Math.ceil(longest * 6.6) + 12, step = (width - margin - inset) / (counts.length - 1);
      var turned = step < 20, room = turned ? 40 : 20, bottom = 141 + room, height = bottom + 22;
      function y(n) { return high === low ? (bottom + room) / 2 : room + 8 + (1 - (n - low) / (high - low)) * (bottom - room - 16); }
      function x(day) { return inset + (day - 1) * step; }
      var svg = shape("svg", { viewBox: "0 0 " + width + " " + height, "aria-hidden": "true" });
      {# Mark the time before the first pair of counts without moving the dates or drawing a zero gain (#534). #}
      if (days[0].at > 1) {
        var id = "gap-" + box.firstChild.id;
        var pattern = shape("pattern", { id: id, width: 7, height: 7, patternUnits: "userSpaceOnUse" });
        pattern.appendChild(shape("path", { d: "M0 7L7 0", stroke: "var(--line)" }));
        svg.appendChild(shape("defs", {})).appendChild(pattern);
        svg.appendChild(shape("rect", { width: x(days[0].at), y: room + 8, height: bottom - room - 16, fill: "url(#" + id + ")", opacity: 0.54 }));
      }
      marks.forEach(function (n) {
        svg.appendChild(shape("line", { "class": "grid", x1: 0, x2: width - margin + 4, y1: y(n), y2: y(n) }));
        svg.appendChild(shape("text", { "class": "axis", x: width - margin + 8, y: y(n) + 4 })).textContent = thousands(Math.round(n));
      });
      [[1, 0, "start"], [16, x(16) + step / 2, "middle"], [counts.length - 1, width - margin, "end"]].forEach(function (end) {
        svg.appendChild(shape("text", { "class": "axis", x: end[1], y: height - 4, "text-anchor": end[2] })).textContent = spans[end[0]].slice(4);
      });
      days.forEach(function (day) {
        var group = svg.appendChild(shape("g", { "class": "day" }));
        var from = y(day.from), to = y(day.to), bar = Math.max(3, step * 0.62), left = x(day.at) + (step - bar) / 2;
        var middle = left + bar / 2, top = Math.min(from, to) - 5;
        if (day.gain === 0) group.appendChild(shape("line", { "class": "flat", x1: left, x2: left + bar, y1: from, y2: from }));
        else group.appendChild(shape("rect", { "class": day.gain > 0 ? "up" : "down", x: left, y: Math.min(from, to), width: bar, height: Math.max(2, Math.abs(to - from)), rx: 1.5 }));
        day.label = group.appendChild(shape("text", turned
          ? { "class": "gl", transform: "translate(" + (middle + 3.5) + " " + top + ") rotate(-90)" }
          : { "class": "gl", x: middle, y: top, "text-anchor": "middle" }));
        day.label.textContent = short(day.gain);
        var hit = group.appendChild(shape("rect", { "class": "hit", x: x(day.at), y: 0, width: step, height: bottom }));
        hit.addEventListener("mouseenter", function () {
          var share = (x(day.at) + step / 2) / width * 100;
          tip.textContent = day.said;
          tip.style.left = share + "%";
          tip.className = "tip" + (share > 66 ? " end" : share < 33 ? " start" : "");
          tip.hidden = false;
          group.classList.add("hot");
        });
        hit.addEventListener("mouseleave", function () { tip.hidden = true; group.classList.remove("hot"); });
      });
      plot.insertBefore(svg, tip);
      {# Where the candles stand too close for every gain, a gain that would touch one already written is left out
         (#487). The biggest day's, the later of two alike, is written first, then the board day's, then the rest from
         the board day back, so that a crowded chart keeps about every other gain. Each day's gain is still in the
         words a reader who points at it reads, and in the list. A plot with no size, which is not shown, keeps all. #}
      var biggest = days.reduce(function (best, day) { return day.gain >= best.gain ? day : best; }, days[0]);
      var order = [biggest].concat(days.slice().reverse().filter(function (day) { return day !== biggest; }));
      var kept = [];
      order.forEach(function (day) {
        var box = day.label.getBoundingClientRect();
        if (!box.width && !box.height) return;
        var touches = kept.some(function (other) {
          return box.left < other.right + 1 && other.left < box.right + 1 && box.top < other.bottom && other.top < box.bottom;
        });
        if (touches) day.label.parentNode.removeChild(day.label);
        else kept.push(box);
      });
    };
    var list = make("ul", "sr");
    list.setAttribute("aria-label", "Its stars, day by day");
    days.forEach(function (day) { list.appendChild(make("li", "", day.said)); });
    plot.appendChild(tip);
    box.appendChild(plot);
    if (best) {
      var note = make("p", "drawing-note", best[2]);
      note.setAttribute("aria-hidden", "true");
      box.appendChild(note);
    }
    if (words) box.appendChild(make("p", "sr", best ? words[2] + " " + (best[3] || best[2]) : words[2]));
    box.appendChild(list);
    return box;
  }

  {# Its activity on GitHub over the 30 UTC days before the board day, as an activity calendar of boxes, a week to a
     line, Monday first, from the board's history.json (AndrewGodlewsky/RisingRepos#405). `act` gives the day's combined
     level and the four counts, each 30 numbers or 30 nulls, `said` each day in the build's words, and `words` every
     other word, once for the board. Five buttons choose a view: under All activity, pressed at first, a day's shade is
     its level, on one scale for every repository; each other button shades its measure alone, each day against the
     row's own busiest day of it. One formula shades both, by `top`, the top of the view's scale: 4, the level's own,
     under All activity, and the row's busiest day under a measure (#475). Shade or Count chooses whether each box
     also writes its count, the four measures summed under All activity or the one measure's, in full under 1,000 and in
     thousands to one place from there, as a candle's gain is written; a day with none writes nothing, and the choice
     holds for every row opened after it on the page (#487). A view with no counts, a row not read and a measure GitHub
     has none of, draws no days and says why, so that it is never read as days with none; a view with none on every day
     says that under its days. A screen reader hears each day in a list: a list and not a table, so that the opened
     row's one table stays the boards it was on. Each box shows its day of the month in a corner, and a key under the
     days runs from Less to More and names the 30 days, both in the build's words; a line under them gives the counts
     of one day, the last at first, and then the day a reader points at, taps, or reaches with the Tab and arrow keys,
     which stop on the days once and move a day or a week (#495). The days are reachable, so they are not hidden from
     a screen reader, as they were; each hides only its own date and count, and has no name, so that a day reached
     from the keyboard is spoken once, by the line, a polite live region. #}
  var counting = false;
  function activity(act, said, words) {
    var box = figureOf("activity", "");
    var toggle = box.firstChild.appendChild(make("button", "act-toggle"));
    toggle.appendChild(calendarIcon());
    var title = toggle.appendChild(make("span", "act-title", words.title));
    title.id = "activity-title-" + captions;
    box.setAttribute("aria-labelledby", title.id);
    var action = toggle.appendChild(make("span", "act-action", "Show calendar"));
    var panel = box.appendChild(make("div", "act-panel"));
    panel.id = "activity-" + captions;
    panel.hidden = true;
    toggle.type = "button";
    toggle.setAttribute("aria-controls", panel.id);
    toggle.setAttribute("aria-expanded", "false");
    toggle.addEventListener("click", function () {
      panel.hidden = !panel.hidden;
      toggle.setAttribute("aria-expanded", String(!panel.hidden));
      action.textContent = panel.hidden ? "Show calendar" : "Hide calendar";
    });
    if (!act) {
      panel.appendChild(make("p", "act-note", words.none));
      return box;
    }
    var head = make("div", "act-head");
    var views = head.appendChild(role(make("div", "segments act-views"), "group"));
    views.setAttribute("aria-label", words.pick);
    var modes = head.appendChild(role(make("div", "segments act-mode"), "group"));
    modes.setAttribute("aria-label", words.view);
    var grid = make("div", "act-days");
    words.weekdays.forEach(function (name) { hide(grid.appendChild(make("span", "wd", name))); });
    for (var blank = 0; blank < words.first; blank++) grid.appendChild(make("span", "blank"));
    var list = make("ul", "sr");
    list.setAttribute("aria-label", words.list);
    var cells = act[0].map(function (_, n) {
      var cell = grid.appendChild(make("span", "act"));
      hide(cell.appendChild(make("span", "d", words.dates[n])));
      hide(cell.appendChild(make("span", "n")));
      cell.tabIndex = -1;
      if (said) list.appendChild(make("li", "", said[n]));
      return cell;
    });
    list.hidden = !said;
    var key = make("p", "act-key");
    var ramp = hide(key.appendChild(make("span", "", words.key[0])));
    for (var shade = 0; shade < 5; shade++) ramp.appendChild(make("span", "sw a-" + shade));
    ramp.appendChild(make("span", "", words.key[1]));
    key.appendChild(make("span", "", words.key[2]));
    var line = role(make("p", "act-day"), "status");
    line.setAttribute("aria-live", "polite");
    var chosen = cells.length - 1;
    function chooseDay(n) {
      cells[chosen].tabIndex = -1;
      cells[chosen = n].tabIndex = 0;
      line.textContent = said ? said[n] : "";
    }
    {# A day pointed at while the keyboard is on another takes the keyboard too, so that the ring and the line name
       one day; an arrow key held with Alt, Ctrl, or Meta is the browser's, as Alt and Left is Back (#495). #}
    function pick(event) {
      var n = cells.indexOf(event.target.closest(".act"));
      if (n < 0) return;
      if (grid.contains(document.activeElement) && document.activeElement !== cells[n]) cells[n].focus();
      else chooseDay(n);
    }
    grid.addEventListener("pointerover", pick);
    grid.addEventListener("focusin", pick);
    var steps = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 };
    grid.addEventListener("keydown", function (event) {
      if (event.altKey || event.ctrlKey || event.metaKey) return;
      var step = steps[event.key], to = step && cells[cells.indexOf(event.target) + step];
      if (step) event.preventDefault();
      if (to) to.focus();
    });
    chooseDay(chosen);
    var note = make("p", "act-note");
    var shown = 0;
    function count(n) {
      if (shown) return act[shown][n] || 0;
      return (act[1][n] || 0) + (act[2][n] || 0) + (act[3][n] || 0) + (act[4][n] || 0);
    }
    function show() {
      press(views, shown);
      press(modes, counting ? 1 : 0);
      var counts = act[shown];
      var none = counts[0] === null;
      var top = shown ? Math.max.apply(null, counts) : 4;
      grid.hidden = key.hidden = line.hidden = none;
      note.hidden = !none && counts.some(Boolean);
      note.textContent = none ? words.nothing[shown] : words.quiet;
      if (none) return;
      cells.forEach(function (cell, n) {
        var written = counting ? count(n) : 0;
        cell.className = "act a-" + (counts[n] && Math.ceil(4 * counts[n] / top));
        cell.lastChild.textContent = written ? short(written).replace("+", "") : "";
      });
    }
    function press(group, at) {
      Array.prototype.forEach.call(group.children, function (button, n) { button.setAttribute("aria-pressed", String(n === at)); });
    }
    function buttons(group, labels, choose) {
      labels.forEach(function (label, n) {
        var button = group.appendChild(make("button", "", label));
        button.type = "button";
        button.addEventListener("click", function () { choose(n); show(); });
      });
    }
    buttons(views, words.labels, function (n) { shown = n; });
    buttons(modes, words.views, function (n) { counting = n === 1; });
    [head, grid, key, line, note, list].forEach(function (part) { panel.appendChild(part); });
    show();
    return box;
  }

{% include "js/card-tools.js" %}
{% include "js/row-card.js" %}

  {# The row's own link, to copy or to share, at the head of what it opens on (#491). It is the board day's own
     address, which keeps its board for good, also for a row opened on the root, whose address names a row only until
     the next board day is out (#490, B6). It is made from the folder the build wrote in data-history and the row's
     own name, held to owner/name, and never from the address bar (P5, P22). The README card keeps its own copy
     controls apart, as the owner asked on the issue. A copy says so on its button, at the width the button had, and
     to a screen reader; one the browser refuses selects the address under the buttons and says to copy it. "Share…"
     is drawn only where the browser has a share sheet. #}
  function rowLink(name) {
    var address = table.dataset.site + boardAddress + "?open=" + name;
    var group = role(make("div", "row-link"), "group");
    group.setAttribute("aria-label", "Link to this row");
    var actions = group.appendChild(make("div", "row-link-actions"));
    var copy = actions.appendChild(make("button", "", "Copy link to this row"));
    copy.type = "button";
    if (typeof navigator.share === "function") {
      var share = actions.appendChild(make("button", "", "Share…"));
      share.type = "button";
      share.addEventListener("click", function () {
        navigator.share({ title: name, url: address }).catch(function () {});
      });
    }
    var shown = group.appendChild(make("span", "row-link-address", address));
    var status = group.appendChild(role(make("span", "row-link-status sr"), "status"));
    status.setAttribute("aria-live", "polite");
    var back = 0;
    copy.addEventListener("click", function () {
      clearTimeout(back);
      status.textContent = "";
      new Promise(function (done) { done(navigator.clipboard.writeText(address)); }).then(function () {
        copy.style.minWidth = copy.getBoundingClientRect().width + "px";
        copy.textContent = status.textContent = "Copied";
        status.className = "row-link-status sr";
        back = setTimeout(function () {
          copy.textContent = "Copy link to this row";
          copy.style.minWidth = status.textContent = "";
        }, 2000);
      }, function () {
        status.textContent = "Copy the selected link.";
        status.className = "row-link-status";
        getSelection().selectAllChildren(shown);
      });
    });
    return group;
  }

  function draw(row, data, opened, summary) {
    var entry = data.rows[row.index];
    var days = data.days, dates = data.dates;
    var on = entry.on;
    var listed = {};
    on.forEach(function (e) { listed[e[0]] = e; });
    {# A board day it links to opens with its row opened by ?open=, under the name that board listed it by: the file's
       `named` gives it where a board listed it under another, as a repository renamed since is listed on its earlier
       boards (#462). Only a name held to owner/name goes into the address, as a search result's does, and a board
       that lists no row by it opens at its top (P5, P22). #}
    function dayAddress(day) {
      var name = (entry.named && entry.named[day]) || row.name;
      return "/days/" + day + "/" + (NAME.test(name) ? "?open=" + name : "");
    }

    {# What it is, its candles, how it works, and its board days, down the left; the domains and labels of its summary
       and its facts, each a term and its value, and a loss's class, in a column on the right (#487). #}
    var left = make("div", "lt"), side = make("div", "side");
    opened.appendChild(left);
    opened.appendChild(side);
    if (NAME.test(row.name)) left.appendChild(rowLink(row.name));
    if (summary) left.appendChild(brief(summary));
    if (entry.stars) left.appendChild(candles(entry.stars, data.spans, entry.month, entry.best));
    if (summary) left.appendChild(how(summary));
    var latest = entry.latest || row.name;
    if (NAME.test(latest)) side.appendChild(readmePreview(latest));
    if (summary && summary.groups && summary.groups.length) side.appendChild(domains(summary.groups));
    side.appendChild(factsByTopic(entry.facts));

    {# The running 30 board days, oldest first: a day a board listed it carries its rank that day and links to that
       board; the others are quiet. The table above it says the same in words, so the strip is hidden from readers.
       On a phone the strip wraps into rows of ten, or of six on the narrowest, and each row starts with the board
       day of its first cell, as the build words it, so a day with no board moves no label. So each cell that can
       start a row of either has one before it, which the stylesheet draws for the rows it lays out (#443). #}
    var run = figureOf("run", "Its rank on the last " + days.length + " board days");
    var strip = make("div", "run-days");
    strip.setAttribute("aria-hidden", "true");
    days.forEach(function (day, place) {
      var e = listed[place];
      var cell;
      if (place % 10 === 0 || place % 6 === 0) {
        strip.appendChild(make("span", "rd" + (place % 10 ? "" : " ten") + (place % 6 ? "" : " six"), dates[place][0]));
      }
      if (e) {
        cell = make("a", e[1] <= 10 ? "on top" : "on", String(e[1]));
        cell.href = dayAddress(day);
        cell.tabIndex = -1;
        cell.title = dates[place][1] + ": rank " + e[1];
      } else {
        cell = make("span", "", "");
        cell.title = dates[place][1] + ": not on the board";
      }
      strip.appendChild(cell);
    });
    run.appendChild(strip);
    var axis = make("div", "run-axis");
    axis.setAttribute("aria-hidden", "true");
    axis.appendChild(make("span", "", dates[0][0]));
    axis.appendChild(make("span", "", dates[dates.length - 1][0]));
    run.appendChild(axis);
    opened.appendChild(run);

    {# The boards it was on, newest first. On a phone the stylesheet stacks each board day, and draws over each
       figure its column's heading, which its cell carries in data-h (#27). So the table and each of its parts names
       its role, as the board's own do: some browsers stop telling assistive technology that a table whose display
       changes is a table. #}
    var list = role(make("table", "more-days"), "table");
    list.appendChild(make("caption", "part-title", "The boards it was on, of the last " + days.length)).prepend(calendarIcon());
    var names = ["Board day", "Rank", "Total stars", "Stars a day", "Multiple"];
    var head = role(role(list.createTHead(), "rowgroup").insertRow(), "row");
    names.forEach(function (name) {
      var th = role(make("th", "", name), "columnheader"); th.scope = "col"; head.appendChild(th);
    });
    var rowsBody = role(list.createTBody(), "rowgroup");
    on.slice().reverse().forEach(function (e) {
      var tr = role(rowsBody.insertRow(), "row");
      var th = role(make("th"), "rowheader"); th.scope = "row";
      var link = make("a", "", dates[e[0]][1]);
      link.href = dayAddress(days[e[0]]);
      th.appendChild(link);
      tr.appendChild(th);
      var figures = [make("td", "num", String(e[1])), make("td", "num", e[2]), make("td", "num gain " + e[4], e[3]), make("td", "num", e[5])];
      figures.forEach(function (td, at) {
        td.setAttribute("data-h", names[at + 1]);
        tr.appendChild(role(td, "cell"));
      });
    });
    var wrap = make("div", "more-days-wrap");
    wrap.appendChild(list);
    {# A repository also on boards older than those: how many, the first, and its best rank on any board, as the file
       words them, and where every board day is (#221). The room that keeps its link's focus ring whole is the
       stylesheet's, on .more-days-wrap (#232). #}
    if (entry.before) {
      var before = make("p", "drawing-note", entry.before + " Every board day is in ");
      var all = make("a", "", "History");
      all.href = "/days/";
      before.appendChild(all);
      before.appendChild(document.createTextNode("."));
      wrap.appendChild(before);
      {# Progressive enhancement via the same-origin query service (/api/repo/, #242): only requested when a reader
         explicitly asks to expand boards older than the 30-day window. Kept after the note paragraph so the note text
         stays whole (#221). #}
      if (NAME.test(row.name)) {
        var more = make("button", "more-before", "Show all earlier boards");
        more.type = "button";
        more.addEventListener("click", function () {
          more.disabled = true;
          more.textContent = "Loading earlier boards\u2026";
          fetch("/api/repo/" + row.name + "?format=json", { credentials: "same-origin" })
            .then(function (response) {
              if (!response.ok) throw new Error(response.status);
              return response.json();
            })
            .then(function (payload) {
              var repo = payload && payload.repository;
              var items = (repo && Array.isArray(repo.history) ? repo.history : []).filter(function (h) {
                return h && typeof h.board_day === "string" && /^\d{4}-\d{2}-\d{2}$/.test(h.board_day) && h.board_day < days[0];
              }).sort(function (a, b) { return a.board_day < b.board_day ? 1 : -1; });
              var prevErr = wrap.querySelector(".more-before-err");
              if (prevErr) wrap.removeChild(prevErr);
              if (items.length) {
                var ul = make("ul", "earlier-list");
                items.forEach(function (h) {
                  var li = make("li");
                  var link = make("a", "", h.board_day);
                  link.href = dayAddress(h.board_day);
                  li.appendChild(link);
                  li.appendChild(document.createTextNode(" (#" + String(h.rank) + ")"));
                  ul.appendChild(li);
                });
                wrap.appendChild(ul);
              }
              if (more.parentNode) more.parentNode.removeChild(more);
            }, function () {
              more.disabled = false;
              more.textContent = "Try loading earlier boards again";
              if (!wrap.querySelector(".more-before-err")) {
                wrap.appendChild(make("p", "drawing-note more-before-err", "Earlier boards could not be loaded right now."));
              }
            });
        });
        wrap.appendChild(more);
      }
    }
    left.appendChild(wrap);
    {# The build gives the file the activity calendar's words whenever a row has `act`, so this one test is enough
       (#475). #}
    if ("act" in entry) opened.appendChild(activity(entry.act, entry.act_said, data.activity));
    {# Use the space below the table when the strip fits, allowing 24 px per rank and 2 px between ranks.
       Only the two columns decide this. Opening the calendar must never move its own button (#487, #534). #}
    function fit() {
      var room = side.offsetHeight - left.offsetHeight;
      var width = 30 * 24 + 29 * 2;
      opened.classList.toggle("tucked", left.clientWidth >= width &&
        room >= run.offsetHeight + parseFloat(getComputedStyle(opened).rowGap));
    }
    if (window.ResizeObserver) {
      var sizes = new ResizeObserver(fit);
      sizes.observe(left);
      sizes.observe(side);
    }
    return fit;
  }
  {# A row the reader opened is brought into view once it has opened, in the list and the cards alike (#357): its top
     comes to rest 16 px under what stays stuck at the top of the window, the day bar and, in the list from 768 px up,
     the column headings under it, and its detail runs down from there. A row that fits in the window as opened leaves
     the page where it is. The scroll is smooth, and one step for a reader who asks for less motion (P16). The row is
     measured in the next frame, and only the last row opened before it, so that a reader who opens many rows from the
     keyboard does not have the board laid out again for each. #}
  var dayBar = document.querySelector(".strip");
  var revealing = null;
  function reveal(details) {
    if (!revealing) requestAnimationFrame(function () {
      var shown = revealing, head = table.tHead, look = head && getComputedStyle(head);
      revealing = null;
      if (!shown.open) return;
      var box = shown.closest("tr").getBoundingClientRect();
      var top = Math.max(dayBar ? dayBar.offsetHeight : 0,
        look && look.position === "sticky" ? parseFloat(look.top) + head.offsetHeight : 0);
      if (box.top >= top && box.bottom <= innerHeight) return;
      var still = matchMedia("(prefers-reduced-motion: reduce)").matches;
      scrollBy({ top: box.top - top - 16, behavior: still ? "auto" : "smooth" });
    });
    revealing = details;
  }
  {# A row opens once its detail is drawn, or once the file has failed, never before: the browser's own opening is
     held back, and the row is opened here, and brought into view when the reader's own press opened it. #}
  function open(details, shown) {
    if (details.getAttribute("data-drawn")) { details.open = true; if (shown) reveal(details); return; }
    if (details.getAttribute("aria-busy")) return;
    details.setAttribute("aria-busy", "true");
    var row = rowOf(details.closest("tr"));
    if (!row) { details.removeAttribute("aria-busy"); return; }
    var opened = details.querySelector(".op");
    load().then(function (data) {
      var entry = data.rows[row.index];
      return (entry && entry.br ? loadSummary(entry.br) : Promise.resolve(null)).then(function (summary) {
        var stale = opened.querySelector(".more-wait");
        if (stale) opened.removeChild(stale);
        var fit = draw(row, data, opened, summary);
        {# The candles are drawn once the row is open, at the width their plot is shown at. #}
        details.open = true;
        Array.prototype.forEach.call(opened.querySelectorAll(".candles-plot"), function (plot) { plot.paint(); });
        fit();
        details.setAttribute("data-drawn", "1");
      });
    }, function () {
      if (!opened.querySelector(".more-wait")) {
        opened.appendChild(make("p", "more-wait", "The rest of this row could not be loaded."));
      }
    }).then(function () {
      details.removeAttribute("aria-busy");
      details.open = true;
      if (shown) reveal(details);
    });
  }
  {# Warm up lean history.json and this row's small summary bucket on hover dwell (75 ms), keyboard focus, or touch
     intent so sweeping the pointer across rows never causes a fetch storm, while clicking opens with minimal wait
     (AndrewGodlewsky/RisingRepos#387). #}
  if (expandable) {
    body.addEventListener("pointerover", function (event) {
      var tr = event.target && event.target.closest && event.target.closest("tbody > tr");
      if (!tr || tr === hoverTr) return;
      cancelHover();
      hoverTr = tr;
      hoverTimer = setTimeout(function () { hoverTimer = null; prefetchRow(tr); }, 75);
    });
    body.addEventListener("pointerleave", cancelHover);
    body.addEventListener("focusin", function (event) {
      var tr = event.target && event.target.closest && event.target.closest("tbody > tr");
      if (tr) prefetchRow(tr);
    });
    body.addEventListener("touchstart", function (event) {
      var tr = event.target && event.target.closest && event.target.closest("tbody > tr");
      if (tr) prefetchRow(tr);
    }, { passive: true });
  }
  body.addEventListener("click", function (event) {
    var summary = event.target.closest("td.wy summary");
    if (!summary) return;
    var details = summary.parentNode;
    if (details.open) return;
    event.preventDefault();
    open(details, true);
  });

  {# A click anywhere on a row's own line opens or closes it, as its chevron does; a link, a control, or a click in
     what it opened keeps its own job, and so does selecting text. #}
  body.addEventListener("click", function (event) {
    var target = event.target;
    if (target.closest("a, summary, button, input, select, .op")) return;
    var selected = window.getSelection && String(window.getSelection());
    if (selected) return;
    var tr = target.closest("tr");
    var details = tr && tr.querySelector("td.wy details");
    if (details) { if (details.open) details.open = false; else open(details, true); }
  });
  {# Keep ?open= synced with whichever visible row is open via replaceState, using only the built row's own name
     so no untrusted query string is ever written back (P22, #238). #}
  body.addEventListener("toggle", function (event) {
    var details = event.target;
    if (!details || details.tagName !== "DETAILS") return;
    var row = rowOf(details.closest("tr"));
    if (!row) return;
    if (details.open) {
      openedName = row.name;
      write(false);
    } else if (openedName === row.name) {
      var other = rows.filter(function (r) {
        var d = !r.element.hidden && r.element.querySelector("td.wy details");
        return d && d.open;
      });
      openedName = other.length ? other[other.length - 1].name : "";
      write(false);
    }
  }, true);
  {# Deep-link to a specific row via ?open=<owner>/<name>: match only against existing visible rows and silently
     ignore any unknown or hidden value (P22, #238). #}
  function openFromQuery(scroll) {
    var wanted = (new URLSearchParams(location.search).get("open") || "").trim().toLowerCase();
    if (!wanted) return false;
    var match = rows.filter(function (r) { return r.name.toLowerCase() === wanted; })[0];
    if (!match || match.element.hidden) return false;
    var details = match.element.querySelector("td.wy details");
    if (!details) return false;
    open(details);
    if (scroll) match.element.scrollIntoView({ block: "center" });
    return true;
  }
  table.classList.add("clickable");
