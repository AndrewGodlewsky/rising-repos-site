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
     (sitebuild/__init__.py's history_file): the script places them, and keeps numbers only for the lines it draws. #}
  {# A path through `points`, each [x, y] or null, broken where a point is null, so that a missing day is a gap. #}
  function trace(points) {
    var d = "", pen = false;
    points.forEach(function (point) {
      if (!point) { pen = false; return; }
      d += (pen ? "L" : "M") + point[0] + " " + point[1];
      pen = true;
    });
    return d;
  }
  function make(tag, className, text) {
    var element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }
  function role(element, name) { element.setAttribute("role", name); return element; }
  var SVG = "http://www.w3.org/2000/svg";
  {# A row's name as owner/name and nothing else, which the data contract already holds it to: only such a name is
     put into an address, of the query service's or of a README's card (P5, #242, #333). #}
  var NAME = /^[A-Za-z0-9._-]+\/[A-Za-z0-9._-]+$/;
  {# Plain-text summary and canonical taxonomy groups for a repository, fetched from /summaries/<bucket>.json
     (AndrewGodlewsky/RisingRepos#374, #387). Every field is untrusted text derived from a repository's README and is
     placed through make()/textContent alone with no links created (P5, P6). Multi-paragraph `how` text splits on
     blank lines into separate paragraphs. #}
  function brief(s) {
    var box = make("div", "brief");
    [["part-title", "Summary"], ["brief-head", s.headline], ["", s.what_it_is], ["part-title", "How it works"]].forEach(function (r) {
      box.appendChild(make("p", r[0], r[1]));
    });
    s.how.split(/\n{2,}/).forEach(function (p) { box.appendChild(make("p", "", p)); });
    if (s.groups && s.groups.length) {
      var ul = make("ul", "brief-tags");
      ul.setAttribute("aria-label", "Groups");
      s.groups.forEach(function (g) { ul.appendChild(make("li", "", g)); });
      box.appendChild(ul);
    }
    return box;
  }
  {# The part that offers the repository's owner a card for their README: the snippet to paste, which names the card
     the query service draws and the link it leads to the board day of the best rank. The page shows no picture of
     the card, since a page takes images from data: alone, and no link to it: a board's links lead to each row's
     repository on GitHub or to a page the build wrote, and only the live site answers the card's address (#333). #}
  function readmeCard(name) {
    var part = make("div", "readme");
    part.appendChild(make("p", "part-title", "A card for its README"));
    part.appendChild(make("p", "drawing-note", "Its best rank on any board, for its owner to show."));
    var snippet = "[![Rising Repos: best rank on the board](https://risingrepos.com/api/badge/" + name +
      ")](https://risingrepos.com/api/go/" + name + ")";
    part.appendChild(make("pre", "snippet", snippet));
    var copy = make("button", "copy", "Copy");
    copy.type = "button";
    copy.addEventListener("click", function () {
      function refused() { copy.textContent = "Select the text to copy"; }
      if (!navigator.clipboard) { refused(); return; }
      navigator.clipboard.writeText(snippet).then(function () { copy.textContent = "Copied"; }, refused);
    });
    part.appendChild(copy);
    return part;
  }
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

  {# Its own pace against what it gained, as How it works draws its worked example, from the row's own numbers over
     the ranking's 14 days. Where the file gives the row's daily star counts, the line of what it gained is its real
     count day by day, broken where a day has none, and the dashed line of its own pace runs through its count before
     the recent days. Where it does not, the file gives two averages, not a count for each day, so each run is
     straight: the dashed line of its own pace over the 12 days before and on through the recent days, and the line
     of what it gained over those. Either way the part between the two over the recent days is shaded, its edge
     through the very points of the line of what it gained and back along the dashed line, so that the shading and
     the line never part where the recent days were uneven (#89). The tag that names it stands above the highest of
     the line and of the dashed line's end, so that it covers no part of the line nor the tag under the dashed line.
     Where that is near the height of the dashed line's start, at the top of a row that had been losing stars, the
     tag of its usual pace stands there too, so the drawing leaves more room at its top and the tag of the gain
     stands above the other: both are placed as the drawing is made, so nothing moves once it is drawn.
     `pace` is what its lines are drawn from, and `said` its three labels and its sentence for a screen reader; `real`
     is the 15 counts from 14 days before the board day to the board day. Where the ranking set aside the day before
     the board day and kept the board day, `said` adds the clause the note adds, and the comparison starts at `at`,
     the day before the board day: the day set aside is drawn flat at the count before it, the line and the dashed
     line alike, since the loss rule leaves it out of both paces, so the kept gain rises from the dashed line as the
     score counts it (#267). It is formula 2's drawing, which goes with sitebuild/formula_2.py (#428). #}
  function drawing(pace, said, counts) {
    var baseline = pace[0], gained = pace[1], days = pace[2], aside = said[4];
    var at = aside ? 13 : 12, end = at + days;
    var real = counts ? counts.slice(16) : null;
    if (aside) real.splice(13, 2, real[12], real[12] + gained);
    if (real && (real[12] === null || real[end] === null)) real = null;
    var start, own, got, values;
    if (real) {
      start = real[12];
      own = start + days * baseline;
      got = real[end];
      values = real.filter(function (n) { return n !== null; }).concat([start - 12 * baseline, own]);
    } else {
      start = 12 * baseline;
      own = start + days * baseline;
      got = start + gained;
      values = [0, start, own, got];
    }
    var low = Math.min.apply(null, values), high = Math.max.apply(null, values), room = 8;
    function y(value) { return high === low ? 50 : 94 - (value - low) / (high - low) * (94 - room); }
    var from = real ? start - 12 * baseline : 0;
    var top = Math.max.apply(null, (real ? real.filter(function (n) { return n !== null; }) : [start, got]).concat([own]));
    var stacked = Math.abs(y(from) - y(top)) < 12;
    if (stacked) room = 24;
    function x(day) { return day / 14 * 100; }
    var box = figureOf("drawing", "Its own pace against what it gained");
    var plot = make("div", "drawing-plot");
    var svg = shape("svg", { viewBox: "0 0 100 100", preserveAspectRatio: "none", "aria-hidden": "true" });
    if (!real) svg.appendChild(shape("path", { "class": "floor", d: "M0 " + y(0) + "H100" }));
    svg.appendChild(shape("path", { "class": "mark-days", d: "M" + x(at) + " 0V100" }));
    var recent = real
      ? real.slice(at, end + 1).map(function (n, i) { return n === null ? null : [x(at + i), y(n)]; }).filter(Boolean)
      : [[x(12), y(start)], [x(end), y(got)]];
    svg.appendChild(shape("path", { "class": "above", d: trace(recent) + "V" + y(own) + "Z" }));
    svg.appendChild(shape("path", { "class": "own", d: "M0 " + y(from) + (real && !aside ? "" : "L" + x(12) + " " + y(start)) + (aside ? "H" + x(at) : "") + "L" + x(end) + " " + y(own) }));
    svg.appendChild(shape("path", { "class": "gained", d: real
      ? trace(real.map(function (n, day) { return n === null ? null : [x(day), y(n)]; }))
      : "M" + x(12) + " " + y(start) + "L" + x(end) + " " + y(got) }));
    svg.appendChild(shape("path", { "class": "ends", d: "M" + x(end) + " " + y(got) + "h0" }));
    plot.appendChild(svg);
    function label(className, text, left, top) {
      var tag = make("span", className, text);
      tag.style.left = left + "%";
      tag.style.top = top + "%";
      tag.setAttribute("aria-hidden", "true");
      plot.appendChild(tag);
    }
    label(stacked ? "tag got over" : "tag got", said[0], x(end), stacked ? Math.min(y(from), y(top)) : y(top));
    label("tag own", said[1], x(end), y(own));
    label("tag usual", said[2], 0, y(from));
    box.appendChild(plot);
    var axis = make("div", "drawing-axis");
    axis.setAttribute("aria-hidden", "true");
    axis.appendChild(make("span", "", "14 days before"));
    axis.appendChild(make("span", "", days === 1 ? "The day kept" : "The last 2 days"));
    box.appendChild(axis);
    box.appendChild(make("p", "drawing-note", real
      ? "Its stars, day by day, where a gap is a day with no count. The dashed line is its usual pace, carried on from its count before the recent days." + (aside ? " " + aside : "")
      : "Stars gained, added up. The file gives each window's average a day, not each day's count, so each run is a straight line."));
    box.appendChild(make("p", "sr", said[3]));
    return box;
  }

  {# Formula 3's drawing of the same (#428), from the row's own numbers and its daily counts, over the 14 days before
     its recent days and its two or three recent days: the line of what it gained is its real count day by day, broken
     where a day has none, against the dashed line of its usual pace, what its score divides by. `pace` is [that pace,
     its stars above its own trend, its recent days], and `said` its three labels, its sentence for a screen reader,
     the note under the drawing, and its axis's two ends, all of them the build's words. Every formula 3 row carries
     its counts, with one on the first of its recent days and one on the board day, so `real`, its counts from 14 days
     before its recent days to the board day, holds both ends of the recent run. The dashed line ends as far under the
     board day's count as the row's stars above its own trend, so that it starts from its count where its recent days
     start, or from its higher count before them, above which alone its stars are new; and the shading keeps above
     it, since only what the row gained above that line is its excess. Its tags are placed as formula 2's are. #}
  function drawing3(pace, said, counts) {
    var baseline = pace[0], gained = pace[1], days = pace[2], at = 14, end = at + days;
    var real = counts.slice(16 - days);
    var got = real[end], start = got - gained - days * baseline, own = start + days * baseline;
    var from = start - 14 * baseline;
    var values = real.filter(function (n) { return n !== null; }).concat([from, own]);
    var low = Math.min.apply(null, values), high = Math.max.apply(null, values), room = 8;
    function y(value) { return high === low ? 50 : 94 - (value - low) / (high - low) * (94 - room); }
    var top = Math.max.apply(null, real.filter(function (n) { return n !== null; }).concat([own]));
    var stacked = Math.abs(y(from) - y(top)) < 12;
    if (stacked) room = 24;
    function x(day) { return day / end * 100; }
    var box = figureOf("drawing", "Its own pace against what it gained");
    var plot = make("div", "drawing-plot");
    var svg = shape("svg", { viewBox: "0 0 100 100", preserveAspectRatio: "none", "aria-hidden": "true" });
    svg.appendChild(shape("path", { "class": "mark-days", d: "M" + x(at) + " 0V100" }));
    var recent = real.slice(at, end + 1).map(function (n, i) { return n === null ? null : [x(at + i), y(Math.max(n, start + i * baseline))]; }).filter(Boolean);
    svg.appendChild(shape("path", { "class": "above", d: trace(recent) + "V" + y(own) + "L" + x(at) + " " + y(start) + "Z" }));
    svg.appendChild(shape("path", { "class": "own", d: "M0 " + y(from) + "L" + x(end) + " " + y(own) }));
    svg.appendChild(shape("path", { "class": "gained", d: trace(real.map(function (n, day) { return n === null ? null : [x(day), y(n)]; })) }));
    svg.appendChild(shape("path", { "class": "ends", d: "M" + x(end) + " " + y(got) + "h0" }));
    plot.appendChild(svg);
    function label(className, text, left, top) {
      var tag = make("span", className, text);
      tag.style.left = left + "%";
      tag.style.top = top + "%";
      tag.setAttribute("aria-hidden", "true");
      plot.appendChild(tag);
    }
    label(stacked ? "tag got over" : "tag got", said[0], x(end), stacked ? Math.min(y(from), y(top)) : y(top));
    label("tag own", said[1], x(end), y(own));
    label("tag usual", said[2], 0, y(from));
    box.appendChild(plot);
    var axis = make("div", "drawing-axis");
    axis.setAttribute("aria-hidden", "true");
    axis.appendChild(make("span", "", said[5]));
    axis.appendChild(make("span", "", said[6]));
    box.appendChild(axis);
    box.appendChild(make("p", "drawing-note", said[4]));
    box.appendChild(make("p", "sr", said[3]));
    return box;
  }

  {# Its total stars over the 31 days the file gives, as a line broken where a day has no count, with `words`, the
     first and last counts at its ends and its sentence for a screen reader. The file gives `words` only where two
     days or more have a count. Where it gives `best`, the day the line gained the most (#419): [its place among the
     counts, its label, the sentence under the line, and, where the sentence does not name the day and its gain, what a
     screen reader hears in its place after the line's own words], a dot stands on the line at that day's count. Its label stands in a strip of its own above the line, which the
     line never enters, since a line can rise above its biggest day before it and fall below it after, so that no
     side of the dot is clear on every line. The label starts at the dot's place and runs right, or, where the dot is
     in the right half, ends there and runs left, wrapping where that side is too narrow for it, and a rule runs down
     from its edge to the dot. #}
  function month(counts, words, best) {
    var known = counts.filter(function (n) { return n !== null; });
    var low = Math.min.apply(null, known), high = Math.max.apply(null, known);
    function y(value) { return high === low ? 50 : 92 - (value - low) / (high - low) * 84; }
    function x(day) { return day / 30 * 100; }
    var box = figureOf("month-line", "Its stars over the last 30 days");
    var plot = make("div", "month-plot");
    var svg = shape("svg", { viewBox: "0 0 100 100", preserveAspectRatio: "none", "aria-hidden": "true" });
    if (best) svg.appendChild(shape("path", { "class": "rule", d: "M" + x(best[0]) + " 0V" + y(counts[best[0]]) }));
    svg.appendChild(shape("path", { "class": "stars", d: trace(counts.map(function (n, i) { return n === null ? null : [x(i), y(n)]; })) }));
    if (best) {
      svg.appendChild(shape("path", { "class": "best", d: "M" + x(best[0]) + " " + y(counts[best[0]]) + "h0" }));
      var left = x(best[0]) > 50;
      var mark = make("p", left ? "month-mark left" : "month-mark");
      mark.style[left ? "paddingRight" : "paddingLeft"] = (left ? 100 - x(best[0]) : x(best[0])) + "%";
      mark.setAttribute("aria-hidden", "true");
      mark.appendChild(make("span", "", best[1]));
      box.appendChild(mark);
    }
    plot.appendChild(svg);
    box.appendChild(plot);
    var axis = make("div", "run-axis");
    axis.setAttribute("aria-hidden", "true");
    axis.appendChild(make("span", "", words[0]));
    axis.appendChild(make("span", "", words[1]));
    box.appendChild(axis);
    if (best) {
      var note = make("p", "drawing-note", best[2]);
      note.setAttribute("aria-hidden", "true");
      box.appendChild(note);
    }
    box.appendChild(make("p", "sr", best ? words[2] + " " + (best[3] || best[2]) : words[2]));
    return box;
  }

  {# Its activity on GitHub over the 30 UTC days before the board day, as a calendar of small boxes, a week to a line,
     Monday first, from the board's history.json (AndrewGodlewsky/RisingRepos#405). `act` gives the day's combined level
     and the four counts, each 30 numbers or null; `words` gives every word, once for the board. With no button
     pressed each day is shaded by its level, on one scale for every repository; a button shades its measure alone,
     each day against the row's own busiest day of it, and pressing the pressed button again goes back. A view with no
     counts, a row not read and a measure GitHub has none of, draws no days and says why, so that it is never read as
     days with none. A screen reader hears each day's counts in a list, in the words a box's title gives on hover:
     a list and not a table, so that the opened row's one table stays the boards it was on. #}
  function activity(act, words) {
    var box = figureOf("activity", words.title);
    if (!act) {
      box.appendChild(make("p", "act-note", words.none));
      return box;
    }
    var views = role(make("div", "segments act-views"), "group");
    views.setAttribute("aria-label", words.pick);
    var grid = make("div", "act-days");
    grid.setAttribute("aria-hidden", "true");
    words.weekdays.forEach(function (name) { grid.appendChild(make("span", "wd", name)); });
    for (var blank = 0; blank < words.first; blank++) grid.appendChild(make("span", "blank"));
    var list = make("ul", "sr");
    list.setAttribute("aria-label", words.list);
    var cells = words.days.map(function (day, n) {
      var said = [];
      for (var view = 1; view < act.length; view++) {
        var count = act[view] && act[view][n];
        if (count === null || count === undefined) continue;
        said.push(count + " " + words.views[view][count === 1 ? 1 : 2]);
      }
      var cell = make("span", "act");
      cell.title = day + ": " + said.join(", ");
      grid.appendChild(cell);
      list.appendChild(make("li", "", cell.title));
      return cell;
    });
    var note = make("p", "act-note");
    var key = make("p", "act-key");
    var buttons = [];
    var shown = 0;
    function show(view) {
      shown = view;
      buttons.forEach(function (button, n) { button.setAttribute("aria-pressed", String(n + 1 === view)); });
      var counts = act[view];
      var none = counts === null || counts[0] === null;
      var high = none || !view ? 4 : Math.max.apply(null, counts);
      grid.hidden = key.hidden = none;
      note.hidden = !none && high > 0;
      note.textContent = none ? words.views[view][4] : words.quiet;
      key.textContent = words.views[view][3] + " " + words.key;
      if (none) return;
      cells.forEach(function (cell, n) {
        var count = counts[n];
        cell.className = "act a-" + (!view ? count : count ? Math.ceil(4 * count / high) : 0);
      });
    }
    words.views.slice(1).forEach(function (view, n) {
      var button = make("button", "", view[0]);
      button.type = "button";
      button.addEventListener("click", function () { show(shown === n + 1 ? 0 : n + 1); });
      buttons.push(button);
      views.appendChild(button);
    });
    {# Its level has no days when GitHub gave no count of any measure, so the list would name 30 days and no counts. #}
    list.hidden = act[0] === null || act[0][0] === null;
    [views, grid, note, key, list].forEach(function (part) { box.appendChild(part); });
    show(0);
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

    {# The sum behind its reason, under the reason line, and its facts, each a term and its value, and a loss's class. #}
    opened.querySelector(".rs").appendChild(make("p", "su", entry.sum));
    var facts = make("dl", "fa");
    opened.appendChild(facts);
    entry.facts.forEach(function (fact) {
      var pair = make("div");
      pair.appendChild(make("dt", "", fact[0]));
      pair.appendChild(make("dd", fact[2], fact[1]));
      facts.appendChild(pair);
    });

    {# Each row is drawn as the formula that ranked its board draws it, which the file names (#428). #}
    if (entry.pace) opened.insertBefore((data.formula === 3 ? drawing3 : drawing)(entry.pace, entry.said, entry.stars), facts);
    if (entry.month) {
      opened.classList.add("m");
      opened.appendChild(month(entry.stars, entry.month, entry.best));
    }
    if (data.activity && "act" in entry) opened.appendChild(activity(entry.act, data.activity));
    if (summary) opened.appendChild(brief(summary));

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
    if (NAME.test(row.name)) opened.appendChild(readmeCard(row.name));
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
