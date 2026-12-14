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

  {# What the summary says the repository is, in a card with an accent edge, with no heading and no repeat of the
     headline the closed row already shows; and how it works, under its candles (#487). Every field is untrusted text a
     model wrote from a repository's README, placed through make()/textContent alone, with no link made (P5, P6,
     AndrewGodlewsky/RisingRepos#374). `how` splits on blank lines into paragraphs. #}
  function card(s) {
    var box = make("div", "brief");
    box.appendChild(make("p", "", s.what_it_is || ""));
    return box;
  }
  function how(s) {
    var box = make("div", "how");
    box.appendChild(make("p", "part-title", "How it works"));
    (s.how || "").split(/\n{2,}/).forEach(function (p) { box.appendChild(make("p", "", p)); });
    return box;
  }
  {# The domains and labels of the summary's groups, at the head of the column of facts: each domain once, by its
     name, with the labels of its groups under it, in the order the summary gives them. A group is "Domain > Label", as
     the build resolves it from taxonomy.json, or a domain alone. A summary holds three groups at most, so all show
     (#487). #}
  function domains(groups) {
    var box = role(make("div", "dm"), "group");
    box.setAttribute("aria-label", "Domains and labels");
    box.appendChild(make("p", "dh", "Domains and labels"));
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
      var turned = step < 20, room = turned ? 40 : 20, bottom = 190 + room, height = bottom + 22;
      function y(n) { return high === low ? (bottom + room) / 2 : room + 8 + (1 - (n - low) / (high - low)) * (bottom - room - 16); }
      function x(day) { return inset + (day - 1) * step; }
      var svg = shape("svg", { viewBox: "0 0 " + width + " " + height, "aria-hidden": "true" });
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

  {# Its activity on GitHub over the 30 UTC days before the board day, as an activity calendar of small boxes, a week to
     a line, Monday first, from the board's history.json (AndrewGodlewsky/RisingRepos#405). `act` gives the day's
     combined level and the four counts, each 30 numbers or 30 nulls, `said` each day in the build's words, and `words`
     every other word, once for the board. Until a button is chosen, a day's shade is its level, on one scale for every
     repository; a button shades its measure alone, each day against the row's own busiest day of it, and a second press
     of the same button returns: one formula, since the level's own scale is 4. A view with no counts, a row not read
     and a measure GitHub has none of, draws no days and says why, so that it is never read as days with none; a view
     with none on every day, the combined view of a row that did nothing among them, says that under its days. A screen
     reader hears each day in a list, in the words a box's title gives on hover: a list and not a table, so that the
     opened row's one table stays the boards it was on. #}
  {# PROTOTYPE, never merged: three ways to draw an opened row's activity on GitHub, chosen by #variant=A, B, or C in
     the address, with a bar at the foot of the page to switch between them on 127.0.0.1 or localhost alone. Each has
     a Numbers switch that writes in each square the count it is shaded by: all four measures summed, or the one
     measure chosen. A: the weeks, bigger, across the column. B: one line of the 30 days, under the candles. C: all
     four measures at once, a line each, and no buttons. #}
  var PROTO = (location.hash.match(/variant=([1-4])/) || [0, "1"])[1];
  var PROTO_NAMES = { 1: "# at the end of the measures", 2: "Shade or Count, as List or Cards", 3: "A quiet line under the days", 4: "Counts while pointing at the days" };
  var protoNumbers = false;
  (function protoBar() {
    if (["127.0.0.1", "localhost"].indexOf(location.hostname) < 0) return;
    var keys = ["1", "2", "3", "4"];
    var bar = make("div", "proto-bar");
    function go(step) {
      location.hash = "variant=" + keys[(keys.indexOf(PROTO) + step + keys.length) % keys.length];
      location.reload();
    }
    var back = bar.appendChild(make("button", "", "←"));
    back.type = "button";
    back.addEventListener("click", function () { go(-1); });
    bar.appendChild(make("span", "", "Activity " + PROTO + ": " + PROTO_NAMES[PROTO]));
    var forth = bar.appendChild(make("button", "", "→"));
    forth.type = "button";
    forth.addEventListener("click", function () { go(1); });
    document.body.appendChild(bar);
    document.addEventListener("keydown", function (event) {
      if (event.target.closest && event.target.closest("input, textarea, [contenteditable]")) return;
      if (event.key === "ArrowLeft") go(-1);
      if (event.key === "ArrowRight") go(1);
    });
  })();
  function protoCount(act, view, n) {
    if (view) return act[view][n] || 0;
    return (act[1][n] || 0) + (act[2][n] || 0) + (act[3][n] || 0) + (act[4][n] || 0);
  }
  function protoLevel(act, view, n) {
    if (!view) return act[0][n];
    var busiest = Math.max.apply(null, act[view].map(function (c) { return c || 0; }));
    var count = act[view][n] || 0;
    return count && Math.ceil(4 * count / busiest);
  }
  function protoWritten(count) {
    return count >= 1000 ? Math.round(count / 100) / 10 + "k" : String(count);
  }
  function protoCell(cell, act, view, n) {
    var count = protoCount(act, view, n);
    cell.className = "act a-" + protoLevel(act, view, n) + (protoNumbers && count ? " num" : "");
    cell.textContent = protoNumbers && count ? protoWritten(count) : "";
  }
  function protoToggle(onChange) {
    var button = make("button", "proto-numbers", "Numbers");
    button.type = "button";
    button.setAttribute("aria-pressed", String(protoNumbers));
    button.addEventListener("click", function () {
      protoNumbers = !protoNumbers;
      button.setAttribute("aria-pressed", String(protoNumbers));
      onChange();
    });
    return button;
  }
  function protoPicker(words, onPick) {
    var views = role(make("div", "segments proto-pick"), "group");
    views.setAttribute("aria-label", words.pick);
    var buttons = ["All activity"].concat(words.labels).map(function (label, n) {
      var button = views.appendChild(make("button", "", label));
      button.type = "button";
      button.setAttribute("aria-pressed", String(n === 0));
      button.addEventListener("click", function () {
        buttons.forEach(function (other, m) { other.setAttribute("aria-pressed", String(m === n)); });
        onPick(n);
      });
      return button;
    });
    return views;
  }
  function protoDay(said, n) { return said ? said[n].split(":")[0] : ""; }
  function protoAxis(said, count) {
    var axis = make("div", "proto-axis");
    axis.setAttribute("aria-hidden", "true");
    [0, Math.floor(count / 2), count - 1].forEach(function (n) { axis.appendChild(make("span", "", protoDay(said, n))); });
    return axis;
  }
  function protoNote(act, view, words, note) {
    var none = act[view][0] === null;
    var quiet = !none && !act[view].some(Boolean);
    note.hidden = !none && !quiet;
    note.textContent = none ? words.nothing[view] : words.quiet;
  }

  function activityA(act, said, words, box) {
    var view = 0;
    var head = box.appendChild(make("div", "proto-head"));
    var grid = make("div", "proto-weeks");
    grid.setAttribute("aria-hidden", "true");
    ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].forEach(function (name) { grid.appendChild(make("span", "wd", name)); });
    for (var blank = 0; blank < words.first; blank++) grid.appendChild(make("span", "blank"));
    var cells = act[0].map(function (_, n) {
      var cell = grid.appendChild(make("span", "act"));
      cell.title = said ? said[n] : "";
      return cell;
    });
    var note = make("p", "act-note"), key = make("p", "act-key");
    function paint() {
      cells.forEach(function (cell, n) { protoCell(cell, act, view, n); });
      protoNote(act, view, words, note);
      key.textContent = words.legends[view] + " " + words.key;
    }
    var picker = head.appendChild(protoPicker(words, function (n) { view = n; paint(); }));
    if (PROTO === "1") {
      var count = picker.appendChild(make("button", "proto-count-seg", "#"));
      count.type = "button";
      count.title = "Show the count in each day";
      count.setAttribute("aria-label", "Counts");
      count.setAttribute("aria-pressed", String(protoNumbers));
      count.addEventListener("click", function () {
        protoNumbers = !protoNumbers;
        count.setAttribute("aria-pressed", String(protoNumbers));
        paint();
      });
    }
    if (PROTO === "2") {
      var mode = role(make("div", "segments proto-mode"), "group");
      mode.setAttribute("aria-label", "Show each day as");
      var modes = ["Shade", "Count"].map(function (label, n) {
        var button = mode.appendChild(make("button", "", label));
        button.type = "button";
        button.setAttribute("aria-pressed", String(n === (protoNumbers ? 1 : 0)));
        button.addEventListener("click", function () {
          protoNumbers = n === 1;
          modes.forEach(function (other, m) { other.setAttribute("aria-pressed", String(m === n)); });
          paint();
        });
        return button;
      });
      head.appendChild(mode);
    }
    box.appendChild(grid);
    if (PROTO === "3") {
      var quiet = make("button", "proto-quiet", "Show the counts");
      quiet.type = "button";
      quiet.addEventListener("click", function () {
        protoNumbers = !protoNumbers;
        quiet.textContent = protoNumbers ? "Hide the counts" : "Show the counts";
        paint();
      });
      box.appendChild(quiet);
    }
    if (PROTO === "4") {
      protoNumbers = true;
      grid.classList.add("proto-reveal");
      grid.tabIndex = 0;
      grid.addEventListener("click", function () { grid.classList.toggle("shown"); });
    }
    box.appendChild(note);
    paint();
  }

  function activityB(act, said, words, box) {
    var view = 0;
    var head = box.appendChild(make("div", "proto-head"));
    var strip = make("div", "proto-strip");
    strip.setAttribute("aria-hidden", "true");
    var cells = act[0].map(function (_, n) {
      var cell = strip.appendChild(make("span", "act"));
      cell.title = said ? said[n] : "";
      var day = protoDay(said, n).slice(0, 3);
      if (day === "Sat" || day === "Sun") cell.setAttribute("data-weekend", "");
      return cell;
    });
    var note = make("p", "act-note"), key = make("p", "act-key");
    function paint() {
      cells.forEach(function (cell, n) { protoCell(cell, act, view, n); });
      protoNote(act, view, words, note);
      key.textContent = words.legends[view] + " " + words.key;
    }
    head.appendChild(protoPicker(words, function (n) { view = n; paint(); }));
    head.appendChild(protoToggle(paint));
    [strip, protoAxis(said, act[0].length), note, key].forEach(function (part) { box.appendChild(part); });
    paint();
  }

  function activityC(act, said, words, box) {
    var head = box.appendChild(make("div", "proto-head"));
    head.appendChild(make("p", "proto-lede", "Every measure, a line each. A measure's line is shaded against its own busiest day; the top line on one scale for every repository."));
    var matrix = box.appendChild(make("div", "proto-matrix"));
    matrix.setAttribute("aria-hidden", "true");
    var lines = [["All activity", 0]].concat(words.labels.map(function (label, n) { return [label, n + 1]; }));
    var painters = lines.map(function (line) {
      var view = line[1];
      matrix.appendChild(make("span", "proto-name" + (view ? "" : " all"), line[0]));
      var row = matrix.appendChild(make("div", "proto-cells"));
      var none = act[view][0] === null;
      var total = 0;
      var cells = act[0].map(function (_, n) {
        total += protoCount(act, view, n);
        var cell = row.appendChild(make("span", "act"));
        cell.title = said ? said[n] : "";
        return cell;
      });
      matrix.appendChild(make("span", "proto-total", none ? "—" : protoWritten(total)));
      return function () { cells.forEach(function (cell, n) { protoCell(cell, act, view, n); }); };
    });
    matrix.appendChild(make("span", "proto-name"));
    matrix.appendChild(protoAxis(said, act[0].length));
    matrix.appendChild(make("span", "proto-total proto-sum", "30 days"));
    function paint() { painters.forEach(function (one) { one(); }); }
    head.appendChild(protoToggle(paint));
    box.appendChild(make("p", "act-key", words.key));
    paint();
  }

  function activity(act, said, words) {
    var box = figureOf("activity", words.title);
    if (!act) {
      box.appendChild(make("p", "act-note", words.none));
      return box;
    }
    box.classList.add("size-S");
    activityA(act, said, words, box);
    var list = make("ul", "sr");
    list.setAttribute("aria-label", words.list);
    if (said) said.forEach(function (day) { list.appendChild(make("li", "", day)); });
    list.hidden = !said;
    box.appendChild(list);
    return box;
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

    {# What it is, its candles, how it works, and its activity, down the left; the domains and labels of its summary
       and its facts, each a term and its value, and a loss's class, in a column on the right (#487). #}
    var left = make("div", "lt"), side = make("div", "side");
    opened.appendChild(left);
    opened.appendChild(side);
    if (summary) left.appendChild(card(summary));
    if (entry.stars) left.appendChild(candles(entry.stars, data.spans, entry.month, entry.best));
    if (summary) left.appendChild(how(summary));
    if (data.activity && "act" in entry) left.appendChild(activity(entry.act, entry.act_said, data.activity));
    if (summary && summary.groups && summary.groups.length) side.appendChild(domains(summary.groups));
    var facts = make("dl", "fa");
    side.appendChild(facts);
    entry.facts.forEach(function (fact) {
      var pair = make("div");
      pair.appendChild(make("dt", "", fact[0]));
      pair.appendChild(make("dd", fact[2], fact[1]));
      facts.appendChild(pair);
    });

    {# The running 30 board days, oldest first: a day a board listed it carries its rank that day and links to that
       board; the others are quiet. The table under it says the same in words, so the strip is hidden from readers.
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
    list.appendChild(make("caption", "part-title", "The boards it was on, of the last " + days.length));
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
    opened.appendChild(wrap);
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
        draw(row, data, opened, summary);
        {# The candles are drawn once the row is open, at the width their plot is shown at. #}
        details.open = true;
        Array.prototype.forEach.call(opened.querySelectorAll(".candles-plot"), function (plot) { plot.paint(); });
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
