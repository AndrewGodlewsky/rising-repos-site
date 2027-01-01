{# The first page of the archive travels with Search. A shared search or an explicit choice can ask the
   same site for another page (#828). Render owner-written fields only through textContent (P5). #}
{# The repository an address names for Related, by its GitHub id. Only a whole number above zero gets as far as a
   request, and nothing else in an address is read as one (P22, #725). The mark shows that view from the first
   frame, so that the topic map is not drawn and then taken away (P11). #}
function relatedIn(address) {
  var id = new URLSearchParams(address).get("related");
  return /^[1-9][0-9]*$/.test(id) && Number.isSafeInteger(Number(id)) ? Number(id) : undefined;
}
{# Reserve the controls of a shared search before the first frame (#828). #}
(function (root, asked) {
  var related = !!relatedIn(location.search);
  var filters = ["since", "band", "license", "age", "best", "appearances"].some(function (key) { return asked.get(key); });
  var searches = !!(asked.get("q") || "").trim() || !!asked.get("topic") || !!asked.get("lang")
    || filters || !!asked.get("order") || Number(asked.get("page")) > 1;
  root.toggleAttribute("data-related", related);
  root.toggleAttribute("data-search", related || searches);
  root.toggleAttribute("data-trail", related || searches || !!history.state?.position);
  root.toggleAttribute("data-filters", history.state?.filters ?? (filters || related));
  root.toggleAttribute("data-waiting", searches);
  root.toggleAttribute("data-topics", history.state?.expanded === true);
  root.toggleAttribute("data-chosen", !!asked.get("topic"));
  root.toggleAttribute("data-list", history.state?.list ?? matchMedia("(max-width: 767.98px)").matches);
})(document.documentElement, new URLSearchParams(location.search));
document.addEventListener("DOMContentLoaded", function () {
  var form = document.getElementById("archive-search");
  var q = document.getElementById("archive-q");
  var order = document.getElementById("archive-order");
  var guide = document.getElementById("archive-guide");
  var status = document.getElementById("archive-status");
  var results = document.getElementById("archive-results");
  var pager = document.getElementById("archive-pager");
  if (!form || !q || !status || !results || !pager) return;
  {# Keep a task's language even when no board lists it. Only the example links can add a choice, so a shared
     address and Back can use the same menu as the task itself (#604). #}
  var language = document.getElementById("archive-lang");
  var tasks = Array.from(document.querySelectorAll("#task-examples a"), function (link) {
    var params = new URL(link.href).searchParams;
    var lang = params.get("lang");
    if (lang && !Array.from(language.options).some(function (option) { return option.value === lang; })) {
      language.add(new Option(lang, lang));
    }
    var task = { name: link.textContent, params: params };
    {# Run the example here. The browser keeps a click with a held key, as for a new tab, and a middle click never
       sends this event. On a phone the links lie well below the form, and the first search adds the filters above
       the map, so bring the status line into view to show that the search ran (#605, #722). #}
    link.addEventListener("click", function (event) {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      runTask(task);
      status.scrollIntoView({ block: "nearest" });
    });
    return task;
  });
  var filters = document.getElementById("archive-filters");
  var filterToggle = document.getElementById("filters-toggle");
  var clean = document.getElementById("search-clear");
  var chips = document.getElementById("active-filters");
  var menus = Array.from(form.querySelectorAll("select:not(#archive-order)"), function (menu) {
    if (filters.contains(menu)) menu.after(make("span", "trail-unavailable", "Unavailable"));
    return [menu.id.slice("archive-".length), menu];
  });
  var options = new Map(Array.from(form.querySelectorAll("option"), function (option) {
    return [option, option.textContent];
  }));

  {# The service counts replacements before paging. An absent choice means zero only within a group it counted.
     A cached catalogue may lack age and band. Keep a choice from a shared address in reach to clear it (#603). #}
  function showCounts(groups, pending) {
    for (var [key, menu] of menus) {
      var counts = groups?.[key];
      if (filters.contains(menu) && key !== "since") {
        menu.hidden = guide.hidden && !counts && !menu.value && !pending;
        menu.disabled = !!pending && !menu.value;
      }
      for (var option of menu.options) {
        var count = counts && (Object.hasOwn(counts, option.value) ? counts[option.value] : 0);
        var suffix = Number.isSafeInteger(count) && count >= 0 ? " (" + count.toLocaleString("en-US") + ")" : "";
        option.textContent = options.get(option) + suffix;
      }
    }
    filters.querySelector("button").disabled = !!pending;
    updateChips();
    root.toggleAttribute("data-search", guide.hidden);
    arrange();
  }

  {# A phone draws the matches before the map. Move the map itself, so that the keyboard and a screen reader keep
     to the order drawn. Results stays in the page, since its status line may not be spoken when it is put back.
     The chosen topics stand with the matches there, as the map is out of sight below them (#723). #}
  function arrange() {
    var held = document.activeElement;
    var after = phone.matches && root.hasAttribute("data-search") && !root.hasAttribute("data-topics");
    if (phone.matches !== matches.contains(selection)) {
      if (phone.matches) matchesHeading.parentElement.after(selection);
      else topicOptions.before(selection);
    }
    if (after !== (search.lastElementChild === map)) search.insertBefore(map, after ? null : matches);
    if (held !== document.activeElement) held.focus({ preventScroll: true });
  }

  function firstHeading() {
    return search.lastElementChild === map || map.classList.contains("no-choices") ? matchesHeading : heading;
  }

  {# On a phone a choice of topic adds the filters and puts the matches above the map, so go to whichever part
     now comes first (#723). #}
  function land() {
    var target = firstHeading();
    target.focus({ preventScroll: true });
    target.scrollIntoView();
  }
  var REPO_NAME = /^[A-Za-z0-9._-]+\/[A-Za-z0-9._-]+$/;
  {# A board day as the query service names it: the text of a day the calendar has, so that it can be worded and
     put into an address. A browser may read 30 February as 2 March, so the day is written back and compared. #}
  function isDay(value) {
    var read = new Date(value);
    return !isNaN(read) && read.toISOString().slice(0, 10) === value;
  }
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
  {# Cloudflare lets one address send only so many requests in 10 seconds, and then refuses it for 10 more
     (RUNBOOK.md). Others may share the address, so the words do not say that this reader sent them all (#727). #}
  var TOO_MANY = "Too many requests came from your connection at once. Wait ten seconds, then ";
  var UNCOUNTED = "The topics of this search could not be counted.";
  var initialPage = JSON.parse(document.getElementById("opening-rows").content.textContent);

  function make(tag, className, text) {
    var element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  {# The first subjects are a list even with scripts off. The checked taxonomy maps the query service's paths
     to stable ids. Only a key from this page can enter a shared selection (P21, P22, #601). #}
  var topicOptions = document.getElementById("topic-options");
  var toggle = document.getElementById("trail-toggle");
  var field = document.getElementById("trail-field");
  var centre = field.querySelector(".trail-centre");
  var choices = document.getElementById("archive-topics");
  var heading = document.getElementById("topic-map");
  var hint = document.getElementById("trail-hint");
  var chosen = document.getElementById("trail-chosen");
  var clearTopics = document.getElementById("trail-clear");
  var surprise = document.getElementById("trail-surprise");
  var since = document.getElementById("archive-since");
  var noPair = document.getElementById("surprise-note");
  var anyDay = document.getElementById("surprise-any");
  var back = document.getElementById("trail-back");
  var forward = document.getElementById("trail-forward");
  var reset = document.getElementById("trail-reset");
  var steps = document.getElementById("trail-steps");
  var search = results.closest(".trail-split");
  var matches = results.closest(".trail-results");
  var matchesHeading = document.getElementById("matches");
  var map = field.closest(".trail-map");
  var selection = chosen.parentElement;
  var root = document.documentElement;
  var phone = matchMedia("(max-width: 767.98px)");
  phone.addEventListener("change", arrange);
  var related = document.getElementById("related");
  var relatedHeading = document.getElementById("related-heading");
  var source = document.getElementById("related-source");
  var explanation = document.getElementById("related-status");
  var neighbours = document.getElementById("related-results");
  var relatedId;
  {# The search that the first of these Related steps was opened from. Their own address holds only the
     repository, so that it can be shared, and this keeps the form as it was on Forward and after a refresh (#725). #}
  var from;
  var UNNAMED = "Related repositories";
  var heldStep;
  var parentView;
  var departures = new Map();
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
  var gameLink = document.querySelector(".game-links a");
  if (gameLink && !starting.some(function (node) { return node.topic === "Game Development"; })) {
    starting.unshift({ topic: "Game Development", count: Number(gameLink.lastElementChild.textContent.replace(/,/g, "")) });
  }
  var paths = new Map();
  var ids = new Map();
  var directory = [];
  var missing = "Uncategorised";
  if (initialPage.uncategorised) starting.push({ topic: missing, count: initialPage.uncategorised });
  {# Decode each checked path once for suggestions, the directory and shared addresses (#601, #840). #}
  function indexTopics() {
    if (paths.size) return;
    var total = 0;
    Object.entries(JSON.parse(choices.dataset.ids || "{}")).forEach(function ([id, [subject, groups, count, counts]]) {
      var children = [];
      paths.set(id, subject);
      groups.forEach(function (group, i) {
        var key = Array.isArray(group) ? group[0] : group;
        var name = Array.isArray(group) ? group[1] : key.split("-").map(function (word) {
          return word[0].toUpperCase() + word.slice(1);
        }).join(" ");
        var path = subject + " > " + name;
        paths.set(id + "/" + key, path);
        children.push({ topic: path, count: counts[i] });
      });
      total += children.length;
      directory.push({ topic: subject, count: count, children: children });
    });
    document.getElementById("directory-size").textContent = directory.length.toLocaleString("en-US")
      + (directory.length === 1 ? " subject" : " subjects") + " · " + total.toLocaleString("en-US")
      + (total === 1 ? " topic" : " topics");
    if (initialPage.uncategorised) paths.set("uncategorised", missing);
    paths.forEach(function (path, id) { ids.set(path, id); });
  }
  var topics = [];
  var pivot = false;
  {# Record only completed choices. Each history entry has the names known when it was last visited, so that a
     refresh can draw the trail again. A null marks a fragment jump, which takes a browser step but adds no
     search. In particular the first entry has no earlier destination in this document (#425, #601). #}
  var trail = history.state?.trail || [];
  var position = history.state?.position || 0;
  var offset = history.state?.offset || 0;
  var places = new Map();
  var focused;
  history.scrollRestoration = "manual";

  function stepName(page) {
    var name = topics.length ? label(topics[topics.length - 1]) : q.value.trim() || firstCentre;
    if (!topics.length && !q.value.trim() && !order.value && !hasFilter()) return firstCentre;
    if (trail.length && page === 1) {
      var old = new URLSearchParams(from ?? shown);
      if (q.value.trim() && q.value.trim() !== old.get("q")) return q.value.trim();
      if (topics.map(function (topic) { return ids.get(topic); }).join() === old.getAll("topic").join()) {
        for (var [key, menu] of menus.concat([["order", order]])) {
          if (menu.value !== (old.get(key) || "")) {
            var option = menu.selectedOptions[0];
            return options.get(option) || option.textContent;
          }
        }
      }
    }
    return page > 1 ? name + " · Page " + page : name;
  }

  function currentStep() {
    var index = position - offset;
    while (index > 0 && trail[index] === null) --index;
    return index;
  }

  function drawTrail() {
    clear(steps);
    var current = currentStep();
    var here = position - offset;
    var previous = -1;
    trail.slice(0, current + 1).forEach(function (name, index) {
      if (name === null) return;
      var item = make("li");
      var button = make("button", "", name);
      button.type = "button";
      button.title = name;
      if (index === current) {
        button.setAttribute("aria-current", "step");
        button.disabled = true;
      } else {
        previous = index;
        button.addEventListener("click", function () { history.go(index - here); });
      }
      item.appendChild(button);
      steps.appendChild(item);
    });
    back.disabled = centre.disabled = previous < 0;
    back.textContent = previous < 0 ? "Back" : "Back to " + trail[previous];
    back.title = back.textContent;
    back.setAttribute("aria-description", previous < 0 ? "First search" : "To " + trail[previous]);
    centre.title = previous < 0 ? "" : back.textContent;
    centre.setAttribute("aria-description", centre.title);
    var next = trail.findIndex(function (name, index) { return index > here && name !== null; });
    forward.disabled = next < 0;
    forward.title = next < 0 ? "" : "Forward to " + trail[next];
    back.onclick = centre.onclick = function () { history.go(previous - here); };
    forward.onclick = function () { history.go(next - here); };
    reset.disabled = !shown;
    clean.disabled = !shown && !q.value && !hasFilter();
    root.toggleAttribute("data-trail", !back.disabled || !forward.disabled || !!shown);
    steps.scrollLeft = steps.scrollWidth;
  }

  {# A click in the trail moves focus before its action runs. Keep the last place outside it instead. A result
     owns its controls, so opening an earlier result's board history cannot move the keyboard. Its extra links
     live only until the results are drawn again, when the history opens from its summary (#601). Only the
     view on show is looked through for the control to return to, since a topic can be in both (#725). #}
  var controls = "#archive-search :is(input,select,button),.game-links a,.trail-split:not([hidden]) :is(a,button,select,summary,[tabindex]):not(.search-history a),.foot .top";
  document.addEventListener("focusin", function (event) {
    var past = event.target.closest(".search-history");
    if (past) focused = past.querySelector("summary");
    else if (event.target.matches(controls)) focused = event.target;
  });

  {# A control's place in the page changes with the screen's width, the topics and the answer. So know it by its id,
     by a topic's full path, which is its title, or by its words. Within one result its number will do (#723). #}
  function keyOf(control) {
    return control.id || control.title || control.textContent;
  }

  {# The trail lies over what scrolls under it, so a control is in sight once its middle is clear of that (#723). #}
  function inSight(control) {
    var box = control.getBoundingClientRect(), middle = (box.top + box.bottom) / 2;
    return middle > steps.parentElement.getBoundingClientRect().bottom && middle < innerHeight;
  }

  function remember() {
    var result = focused?.closest(".search-item");
    places.set(position, {
      y: scrollY, repository: result?.querySelector(".search-name").textContent,
      expanded: result?.querySelector(".search-about")?.getAttribute("aria-expanded") === "true",
      focus: result ? Array.from(result.querySelectorAll(controls)).indexOf(focused) : focused && keyOf(focused),
      seen: !!focused && inSight(focused), list: root.hasAttribute("data-list"), pivot: pivot
    });
  }

  function snapshot() {
    return {
      trail: trail, position: position, offset: offset, place: places.get(position), from: from,
      subjects: added, list: root.hasAttribute("data-list"), expanded: root.hasAttribute("data-topics"), filters: root.hasAttribute("data-filters")
    };
  }

  function save() {
    history.replaceState(snapshot(), "");
  }

  {# Even a long trail offers only destinations the browser can still reach. Keep absolute positions in the
     entries so that dropping the earliest one does not change the meaning of those that remain (#601). #}
  function appendStep(name, url) {
    trail.length = position - offset + 1;
    trail.push(name);
    places.delete(++position);
    departures.delete(position);
    if (url) history.pushState(snapshot(), "", url);
    if (trail.length > history.length) {
      departures.delete(offset);
      places.delete(offset++);
      trail.shift();
      save();
    }
  }

  {# A refresh of a page that the reader had only scrolled leaves the keyboard alone, as the first visit did. After
     Back it goes to a heading, since the control pressed may be gone (#725). #}
  var opening = true;
  function restore(place) {
    if (!place) return;
    var rows = relatedId ? neighbours : results;
    var result = Array.from(rows.children).find(function (item) {
      return item.querySelector(".search-name").textContent === place.repository;
    });
    if (place.expanded) result?.querySelector('.search-about[aria-expanded="false"]')?.click();
    var target = place.repository === undefined
      ? Array.from(document.querySelectorAll(controls)).find(function (control) {
        return !control.closest(".search-item") && control.getClientRects().length && keyOf(control) === place.focus;
      })
      : result?.querySelectorAll(controls)[place.focus];
    {# A control that is disabled or not drawn takes no focus. #}
    target?.focus({ preventScroll: true });
    if ((!opening || place.focus !== undefined) && (!target || document.activeElement !== target)) {
      (relatedId ? relatedHeading : firstHeading()).focus({ preventScroll: true });
    }
    window.scrollTo(0, place.y);
    {# On a screen turned since, the same height down the page is another place. Bring back a control that was in
       sight, and leave alone a reader who had scrolled away from it (#723). #}
    if (place.seen && document.activeElement === target && !inSight(target)) target.scrollIntoView({ block: "nearest" });
  }

  function action(replace) {
    pivot = replace || topics.length === 6;
    narrow.disabled = topics.length === 6;
    narrow.setAttribute("aria-pressed", String(!pivot));
    recentre.setAttribute("aria-pressed", String(pivot));
    if (field.hasAttribute("aria-busy")) return;
    hint.textContent = pivot
      ? (narrow.disabled ? "Six topics selected. " : "") + "Start from one topic, keeping the filters."
      : topics.length || q.value.trim() || hasFilter() || order.value ? "Choose one topic to narrow the results. Counts show matching repositories." : firstHint;
  }

  {# The first frame, too, needs the reader's last choice, so each one is kept with the step (#723). #}
  function layout(asList) {
    root.toggleAttribute("data-list", asList);
    save();
    draw.setAttribute("aria-pressed", String(!asList));
    list.setAttribute("aria-pressed", String(asList));
  }

  function label(topic) {
    return topic.split(" > ").pop();
  }

  {# The map and a result's topics search alike. From Related, where neither the topics chosen before nor the
     switch is on show, a topic is opened by itself, keeping the filters (#725). #}
  function choose(topic, alone) {
    var next = alone || pivot || topic === missing || topics.includes(missing) ? [topic] : topics.concat(topic);
    if (alone || pivot) q.value = "";
    run(1, true, undefined, next);
  }

  {# A preset starts a trail with the language and board window already chosen. A new tab takes the link as
     written, across all board days (#823). #}
  document.querySelectorAll(".game-links a").forEach(function (link) {
    link.addEventListener("click", function (event) {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      indexTopics();
      choose(paths.get(new URL(link.href).searchParams.get("topic")), true);
    });
  });

  {# A search gives each topic as an object and Related as its path. Two subjects can each have a topic of one
     name, and then both show their paths. A topic the search already has, which the service refuses to be asked
     for twice, and one this page has no id for are words and no button (#725). #}
  function topicTags(name, given, alone) {
    indexTopics();
    var group = make("div", "search-topics");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", name);
    var known = (Array.isArray(given) ? given : []).map(function (topic) {
      return topic?.topic ?? topic;
    }).filter(function (path) { return typeof path === "string"; });
    var short = known.map(label);
    known.forEach(function (path, i) {
      var opens = ids.has(path) && (alone || !topics.includes(path));
      var alike = short.indexOf(short[i]) !== short.lastIndexOf(short[i]);
      var tag = make(opens ? "button" : "span", "search-topic", alike ? path : short[i]);
      tag.title = path;
      if (opens) {
        tag.type = "button";
        tag.addEventListener("click", function () { choose(path, alone); });
      }
      group.appendChild(tag);
    });
    return group;
  }

  var dialog = document.getElementById("topic-dialog");
  var find = document.getElementById("topic-words");
  var topicList = document.getElementById("topic-list");
  var quick = document.getElementById("quick-topics");
  var currentNodes = [];
  var currentRows = 0;
  var orders = document.querySelectorAll("#topic-order button");
  var mostFirst = false;

  function largestFirst(nodes) {
    return nodes.slice().sort(function (a, b) { return b.count - a.count || a.topic.localeCompare(b.topic, "en"); });
  }

  function inOrder(nodes) {
    return nodes.slice().sort(function (a, b) {
      return (mostFirst && b.count - a.count) || label(a.topic).localeCompare(label(b.topic), "en");
    });
  }

  function listTopics(opened) {
    clear(topicList);
    var needle = find.value.trim().toLowerCase();
    function option(node, text) {
      var button = make("button", "", text);
      button.type = "button";
      button.append(" ", make("span", "num", node.count.toLocaleString("en-US")));
      button.addEventListener("click", function () {
        dialog.close();
        choose(node.topic);
      });
      return button;
    }
    {# Uncategorised is no subject. It stands first from A to Z, and by its count among the largest (#840, #844). #}
    var entries = inOrder(directory);
    if (initialPage.uncategorised && !topics.includes(missing) && missing.toLowerCase().includes(needle)) {
      var place = mostFirst ? entries.findIndex(function (entry) { return entry.count < initialPage.uncategorised; }) : 0;
      entries.splice(place < 0 ? entries.length : place, 0, { topic: missing, count: initialPage.uncategorised });
    }
    entries.forEach(function (subject) {
      if (subject.topic === missing) {
        topicList.appendChild(option(subject, missing));
        return;
      }
      var whole = subject.topic.toLowerCase().includes(needle);
      var children = subject.children.filter(function (node) {
        return !topics.includes(node.topic) && node.topic.toLowerCase().includes(needle);
      });
      var include = whole && !topics.includes(subject.topic);
      if (!children.length && !include) return;
      var section = make("details");
      var title = make("summary", "", subject.topic);
      title.append(" ", make("span", "num", subject.count.toLocaleString("en-US")));
      section.appendChild(title);
      function populate() {
        if (include) section.appendChild(option(subject, "All " + subject.topic));
        inOrder(children).forEach(function (node) { section.appendChild(option(node, label(node.topic))); });
      }
      {# A single letter may match thousands of topics. Expand matches from the second letter (#840). #}
      if (opened ? opened.includes(subject.topic) : needle.length > 1) {
        section.open = true;
        populate();
      } else section.addEventListener("toggle", populate, { once: true });
      section.dataset.subject = subject.topic;
      topicList.appendChild(section);
    });
    if (!topicList.firstChild) topicList.textContent = "No matching subjects or topics.";
    topicList.scrollTop = 0;
  }

  function findTopic() {
    indexTopics();
    find.value = "";
    document.getElementById("directory-rule").textContent = topics.includes(missing)
      ? "Choosing a subject or topic replaces Uncategorised."
      : topics.length && initialPage.uncategorised ? "Uncategorised replaces your selected topics." : "";
    listTopics();
    dialog.showModal();
  }
  document.getElementById("find-topic").addEventListener("click", findTopic);
  document.getElementById("close-topics").addEventListener("click", function () { dialog.close(); });
  find.addEventListener("input", function () { listTopics(); });
  {# A new order keeps the words and whichever subjects the reader has open (#844). #}
  orders.forEach(function (button, i) {
    button.addEventListener("click", function () {
      mostFirst = i === 1;
      orders.forEach(function (other) { other.setAttribute("aria-pressed", String(other === button)); });
      listTopics(Array.from(topicList.querySelectorAll("details[open]"), function (section) { return section.dataset.subject; }));
    });
  });

  {# Counts on an edge mean two topics occur together. Only the catalogue path tells us which subject
     owns a topic. A choice adds just its own path, in either layout (#838). #}
  function topicButton(node) {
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
    button.append(title, make("span", "num", count));
    button.addEventListener("click", function () { choose(node.topic); });
    return button;
  }

  {# Ten more of the largest subjects at a time keep the map short enough to scan. The count stays with the step,
     so that Back and a refresh find the same rows. Uncategorised is no subject and stays last (#848). #}
  var subjectBar = document.getElementById("more-subjects");
  var moreSubjects = subjectBar.firstElementChild;
  var fewerSubjects = subjectBar.lastElementChild;
  var added = 0;

  function addSubjects() {
    var names = starting.map(function (node) { return node.topic; });
    var rest = largestFirst(directory.filter(function (subject) { return !names.includes(subject.topic); }));
    var last = names.includes(missing) ? choices.lastElementChild : null;
    added = Math.min(added, rest.length);
    var rows = rest.slice(choices.children.length - currentRows, added).map(function (subject) {
      return drawGroup(subject.topic, subject, largestFirst(subject.children).slice(0, 3), true);
    });
    rows.forEach(function (row) { choices.insertBefore(row, last); });
    moreSubjects.textContent = "Show more subjects (" + (rest.length - added) + " left)";
    moreSubjects.hidden = added === rest.length;
    fewerSubjects.hidden = !added;
    subjectBar.hidden = !rest.length;
    return rows[0];
  }

  {# The keyboard goes to the first new subject, as the rows come before the button that brought them. #}
  moreSubjects.addEventListener("click", function () {
    added += 10;
    var first = addSubjects();
    save();
    first.querySelector("button").focus();
  });
  fewerSubjects.addEventListener("click", function () {
    added = 0;
    save();
    drawSubjects(starting);
    moreSubjects.focus();
  });

  function drawGroup(subject, parent, children, whole) {
    var item = make("li");
    var group = make("div", "trail-group");
    group.appendChild(parent ? topicButton(parent) : make("h3", "", subject));
    if (children.length) {
      var leaves = make("div", "trail-leaves");
      children.forEach(function (node) { leaves.appendChild(topicButton(node)); });
      if (whole) {
        var seen = children.map(function (node) { return node.topic; });
        var extra = directory.find(function (entry) { return entry.topic === subject; }).children
          .filter(function (node) { return !seen.includes(node.topic); });
        if (extra.length) {
          var more = make("button", "trail-more");
          more.type = "button";
          function expand(open) {
            more.textContent = open ? "Show fewer" : "+" + extra.length + " more";
            more.setAttribute("aria-expanded", String(open));
            more.setAttribute("aria-label", more.textContent + " topics in " + subject);
            if (open) extra.forEach(function (node) { leaves.appendChild(topicButton(node)); });
            else while (more.nextSibling) more.nextSibling.remove();
          }
          expand(false);
          more.addEventListener("click", function () { expand(more.getAttribute("aria-expanded") !== "true"); });
          leaves.appendChild(more);
        }
      }
      group.appendChild(leaves);
    }
    item.appendChild(group);
    return item;
  }

  function drawSubjects(nodes) {
    var groups = new Map();
    var unique = new Map();
    function include(node) {
      if (unique.has(node.topic) || !ids.has(node.topic) || topics.includes(node.topic)) return;
      unique.set(node.topic, node);
      var subject = node.topic.split(" > ")[0];
      if (!groups.has(subject)) groups.set(subject, []);
      if (subject !== node.topic) groups.get(subject).push(node);
    }
    nodes.forEach(function (node) {
      include(node);
      if (nodes === starting) {
        for (var [path, count] of initialPage.children[node.topic] || []) include({ topic: path, count: count });
      }
    });
    clear(choices);
    groups.forEach(function (children, subject) {
      choices.appendChild(drawGroup(subject, unique.get(subject), children, nodes === starting));
    });
    currentNodes = Array.from(unique.values());
    currentRows = groups.size;
    if (nodes === starting) addSubjects();
    else subjectBar.hidden = true;
  }

  var showResults = document.getElementById("show-results");
  function showMap(nodes, matches, none) {
    drawSubjects(nodes);
    clear(quick);
    if (nodes !== starting) currentNodes.slice(0, 3).forEach(function (node) {
      var chip = make("button", "search-topic", label(node.topic));
      chip.type = "button";
      chip.title = node.topic;
      chip.setAttribute("aria-label", "Filter by " + node.topic);
      chip.appendChild(make("span", "num", " " + node.count.toLocaleString("en-US")));
      chip.addEventListener("click", function () { choose(node.topic); });
      quick.appendChild(chip);
    });
    var more = make("button", "search-quiet", "More topics");
    more.type = "button";
    more.addEventListener("click", findTopic);
    quick.appendChild(more);
    var total = nodes === starting ? archiveSize : matches.toLocaleString("en-US");
    showResults.textContent = total ? "Show " + total + (total === "1" ? " result" : " results") : "Show results";
    quick.inert = false;
    choices.inert = subjectBar.inert = false;
    field.removeAttribute("aria-busy");
    root.removeAttribute("data-waiting");
    var initial = nodes === starting;
    var name = topics.length ? label(topics[topics.length - 1]) : initial ? firstCentre : "Search";
    centre.firstElementChild.textContent = name;
    centre.lastElementChild.textContent = total;
    map.classList.toggle("no-choices", !currentNodes.length);
    if (topics.includes(missing) && matches) hint.textContent = "These repositories have no assigned topic. Choosing a subject replaces Uncategorised.";
    else if (!currentNodes.length) hint.textContent = none;
    else action(pivot);
  }

  narrow.addEventListener("click", function () { action(false); });
  recentre.addEventListener("click", function () { action(true); });
  draw.addEventListener("click", function () { layout(false); });
  list.addEventListener("click", function () { layout(true); });
  clean.addEventListener("click", function () { startOver(); });
  reset.addEventListener("click", startOver);
  function startOver() {
    form.reset();
    showFilters(false);
    order.selectedIndex = 0;
    run(1, true, undefined, []);
    layout(phone.matches);
    q.focus();
    q.scrollIntoView();
  }
  clearTopics.addEventListener("click", function () {
    run(1, true, undefined, []);
  });

  {# Pick locally before changing the form. An empty window leaves even an unsent search alone, and only
     a second, explicit choice widens the window. On a phone the first search adds the filters above the map,
     so bring what the choice found into view (#605). #}
  function surpriseMe(windowSize) {
    var pairs = JSON.parse(surprise.dataset.pairs);
    var candidates = pairs[windowSize];
    if (!candidates.length) {
      anyDay.hidden = !pairs[""].length;
      noPair.textContent = anyDay.hidden
        ? "No pair on any board day. Try a search instead." : "No pair in this board window.";
      noPair.parentElement.scrollIntoView({ block: "nearest" });
      return;
    }
    indexTopics();
    if (candidates.length > 1 && topics.length === 2) {
      candidates = candidates.filter(function (pair) {
        return pair.some(function (id) { return !topics.includes(paths.get(id)); });
      });
    }
    var pair = candidates[Math.floor(Math.random() * candidates.length)];
    form.reset();
    since.value = windowSize;
    order.selectedIndex = 0;
    run(1, true, undefined, pair.map(function (id) { return paths.get(id); }));
    chosen.parentElement.scrollIntoView({ block: "nearest" });
  }

  function clearSurpriseNote() {
    noPair.textContent = "";
    anyDay.hidden = true;
  }

  since.addEventListener("change", clearSurpriseNote);
  surprise.addEventListener("click", function () { surpriseMe(since.value); });
  anyDay.addEventListener("click", function () {
    surprise.focus({ preventScroll: true });
    surpriseMe("");
  });
  function showFilters(expanded) {
    root.toggleAttribute("data-filters", expanded);
    filterToggle.setAttribute("aria-expanded", String(expanded));
  }

  function closePanels() {
    showTopics(false);
    showFilters(false);
    arrange();
    save();
  }

  filterToggle.addEventListener("click", function () {
    showFilters(!root.hasAttribute("data-filters"));
    showTopics(false);
    arrange();
    save();
  });
  showResults.addEventListener("click", function () {
    closePanels();
    matchesHeading.focus();
    matchesHeading.scrollIntoView({ block: "nearest" });
  });
  document.addEventListener("keydown", function (event) {
    if (dialog.open || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "/" && !event.target.matches("input, select, textarea")) {
      event.preventDefault();
      q.focus();
    }
    if (event.key === "Escape" && event.target !== q) {
      var target = root.hasAttribute("data-topics") ? toggle : root.hasAttribute("data-filters") ? filterToggle : null;
      if (target) {
        closePanels();
        target.focus();
      }
    }
  });
  form.addEventListener("input", function () { clean.disabled = !shown && !q.value && !hasFilter(); });
  function updateChips() {
    clear(chips);
    function add(text, remove) {
      var button = make("button", "search-topic", text + " ×");
      button.type = "button";
      button.setAttribute("aria-label", "Remove " + text);
      button.addEventListener("click", remove);
      chips.appendChild(button);
    }
    topics.forEach(function (topic) {
      add(label(topic), function () {
        run(1, true, undefined, topics.filter(function (path) { return path !== topic; }));
      });
    });
    menus.forEach(function ([key, menu]) {
      if (key === "lang" || !menu.value) return;
      add(menu.parentElement.firstChild.textContent.trim() + " " + options.get(menu.selectedOptions[0]), function () {
        menu.selectedIndex = 0;
        filterToggle.focus();
        run(1, true);
      });
    });
  }

  function showTopics(expanded) {
    root.toggleAttribute("data-topics", expanded);
    toggle.setAttribute("aria-expanded", String(expanded));
    if (expanded) showFilters(false);
  }
  toggle.addEventListener("click", function () {
    showTopics(!root.hasAttribute("data-topics"));
    arrange();
    save();
  });
  document.querySelectorAll(".trail-jump").forEach(function (link) {
    link.addEventListener("click", function (event) {
      event.preventDefault();
      var target = document.getElementById(link.hash.slice(1));
      target.focus();
      target.scrollIntoView();
    });
  });

  function hasFilter() {
    return menus.some(function ([key, menu]) { return menu.value; });
  }

  function currentParams(page) {
    var params = new URLSearchParams();
    var words = q.value.trim();
    if (words) params.set("q", words);
    for (var [key, menu] of menus) {
      if (menu.value) params.set(key, menu.value);
    }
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

  {# A repository keeps its identity through moves, so each day opens the name that board used (#533). An id is
     looked up only among those the page holds (P22). #}
  function nameOn(day, repo, fullName) {
    var earlier = Object.hasOwn(names, repo.github_id) ? names[repo.github_id] : [];
    return Object.fromEntries(earlier)[day] || fullName;
  }

  {# The two disclosures in a result share even an unfinished request. A failure leaves the next press free
     to try again. Only the result holds the profile, so a new search can release it (#828). #}
  function profileFor(id) {
    var pending;
    return function (retry) {
      if (!pending || retry) {
        pending = fetch("/api/profile/" + id + "?format=json").then(function (response) {
          if (!response.ok) throw new Error(response.status);
          return response.json();
        }).catch(function (error) {
          pending = undefined;
          throw error;
        });
      }
      return pending;
    };
  }

  function addDetails(meta, desc, fullName, repo, actions, load) {
    var button = make("button", "search-about");
    button.type = "button";
    button.appendChild(make("span", "sr", "Details for " + fullName));
    button.setAttribute("aria-expanded", "false");
    var panel = make("div", "search-profile");
    panel.hidden = true;
    panel.setAttribute("aria-live", "polite");
    meta.before(button);
    button.title = "Details for " + fullName;
    desc.parentElement.addEventListener("click", function (event) {
      if (event.target.closest("a, button, details, .search-profile, .search-topics, .search-actions")) return;
      if (!window.getSelection().isCollapsed) return;
      button.click();
    });
    desc.after(panel);
    var copy = make("div", "search-copy");
    var links = make("div", "search-links");
    var licence = make("span");
    var row = desc.parentElement;
    var github = row.querySelector("a.search-name");
    if (github) {
      var project = make("a", "search-page search-github", "GitHub");
      project.href = github.href;
      project.target = "_blank";
      project.rel = "noopener";
      links.appendChild(project);
    }
    var seen = meta.querySelector(".search-seen");
    if (seen) {
      var board = boardLink(repo.last_board_day, fullName);
      board.className = "search-page";
      board.textContent = "Last board";
      board.title = seen.textContent;
      board.target = "_blank";
      board.rel = "noopener";
      links.appendChild(board);
    }
    links.appendChild(licence);
    if (seen) {
      links.appendChild(seen.querySelector("time").cloneNode(true));
      if (!relatedId) seen.remove();
    }
    panel.append(copy, links);
    if (!relatedId) {
      for (var part of row.querySelectorAll(".search-topics, .search-why")) panel.appendChild(part);
    }
    var past = actions.querySelector(".search-history");
    var days = past && make("span", "search-days", past.firstChild.textContent);

    function describe(profile) {
      clear(copy);
      function section(title, words) {
        if (typeof words !== "string" || !words.trim()) return;
        var block = make("div");
        var text = make("p", "", words);
        text.dir = "auto";
        block.append(make("h3", "", title), text);
        copy.appendChild(block);
      }
      section("What it is", profile.generated_summary || profile.owner_description);
      section("How it works", profile.generated_how);
      licence.textContent = profile.license || "";
      if (!copy.firstChild) copy.textContent = "No further details available.";
    }

    {# Search already has both passages. Related supplies only a short profile, so its first opening
       can still share the history request. Keep the links usable even while that request runs (#836). #}
    var ready = false;
    var compact = !!relatedId;
    button.addEventListener("click", function () {
      panel.hidden = !panel.hidden;
      button.setAttribute("aria-expanded", String(!panel.hidden));
      if (past) {
        if (panel.hidden) {
          past.firstChild.textContent = days.textContent;
          days.replaceWith(past);
        } else {
          past.replaceWith(days);
          past.firstChild.textContent = "Board history · " + repo.board_count +
            (repo.board_count === 1 ? " appearance" : " appearances");
          panel.appendChild(past);
        }
      }
      if (panel.hidden || ready) return;
      ready = true;
      if (!compact) {
        describe(repo);
        return;
      }
      copy.textContent = "Loading details…";
      load().then(describe).catch(function () {
        copy.textContent = "Details are unavailable. Close and reopen to try again.";
        ready = false;
      });
    });
  }

  function historyFor(repo, fullName, load) {
    var box = make("details", "search-history");
    var list = make("p");
    var count = repo.board_count;
    box.appendChild(make("summary", "", count + (count === 1 ? " board day" : " board days")));
    box.appendChild(list);
    list.setAttribute("aria-live", "polite");
    var requested = false;
    var retry = false;
    box.addEventListener("toggle", function () {
      if (!box.open || requested) return;
      requested = true;
      list.textContent = "Loading board history…";
      load(retry).then(function (profile) {
        clear(list);
        profile.history.slice().reverse().forEach(function (entry) {
          if (!isDay(entry.day) || !Number.isInteger(entry.rank)) return;
          var link = boardLink(entry.day, nameOn(entry.day, repo, fullName));
          link.appendChild(document.createTextNode(" · #" + entry.rank));
          list.appendChild(link);
        });
        if (!list.firstChild) throw new Error("Missing history");
      }).catch(function () {
        retry = true;
        list.textContent = "Board history is unavailable. Close and reopen to try again.";
        requested = false;
      });
    });
    return box;
  }

  {# The trail skips fragment jumps. Keep the button's place and any unsent draft against the step the
     reader can return to, separately from the browser's place before a jump to the top (#602). #}
  function explore(repo) {
    remember();
    save();
    var step = currentStep() + offset;
    departures.set(step, { place: places.get(position), words: q.value, filters: currentParams() });
    if (relatedId) {
      parentView = {
        step: step, rows: Array.from(neighbours.children), source: Array.from(source.childNodes),
        note: explanation.textContent
      };
    } else {
      heldStep = step;
      parentView = undefined;
    }
    relatedId = repo.github_id;
    from = from ?? shown;
    appendStep("Related to " + repo.repository, location.pathname + "?related=" + relatedId);
    shown = location.search;
    showRelated();
  }

  function departure(place) {
    var saved = departures.get(currentStep() + offset);
    if (!saved) return place;
    q.value = saved.words;
    setFilters(saved.filters);
    return saved.place;
  }

  {# The view holds a screen's height until its answer is in, so that nothing moves the foot in sight. A short answer
     then needs only what is left of this screen, and the foot comes up to its edge unseen (P11, #725). #}
  function settle() {
    var left = innerHeight - related.getBoundingClientRect().top;
    related.style.minHeight = "min(100vh, " + left + "px)";
  }

  {# The keyboard goes to the heading after a press on Related, and not when an address has just been opened,
     where the reader has pressed nothing (#725). #}
  function showRelated(place, opened) {
    var request = ++token;
    search.hidden = true;
    related.hidden = false;
    clear(neighbours);
    clear(source);
    explanation.textContent = "Looking for shared topics…";
    related.style.minHeight = "";
    drawTrail();
    place = departure(place);
    {# Hold just the preceding list of neighbours with its opened histories, however long the trail grows (#602). #}
    if (parentView?.step === currentStep() + offset) {
      source.append(...parentView.source);
      explanation.textContent = parentView.note;
      neighbours.append(...parentView.rows);
      restore(place);
      return;
    }
    if (!opened) {
      relatedHeading.focus();
      relatedHeading.scrollIntoView();
    }
    fetch("/api/related/" + relatedId).then(function (response) {
      if (!response.ok) throw response;
      return response.json();
    }).then(function (data) {
      if (request !== token) return;
      if (data.github_id !== relatedId || typeof data.repository !== "string"
          || !Array.isArray(data.topics) || !Array.isArray(data.results)) throw new Error("Invalid related results");
      source.append(nameOf(data.repository));
      if (data.topics.length) source.append(topicTags("Topics", data.topics, true));
      {# A shared address gives no name, so the step takes it from the answer (#725). #}
      if (trail[currentStep()] === UNNAMED) {
        trail[currentStep()] = "Related to " + data.repository;
        drawTrail();
        save();
      }
      var items = data.results.filter(function (item) {
        return item.profile.github_id !== relatedId;
      }).slice(0, 10);
      if (!data.topics.length) explanation.textContent = "This repository has no assigned topics.";
      else if (!items.length) explanation.textContent = "No other repository shares a topic with this one.";
      else {
        neighbours.appendChild(resultList(items));
        explanation.textContent = "Up to ten repositories, most shared topics first. Ties go by newest board day, then board rank.";
      }
      restore(place);
      settle();
    }).catch(function (error) {
      if (request !== token) return;
      explanation.textContent = error.status === 404
        ? "The archive has no repository with the number in this address. Search for it by name above."
        : error.status === 429 ? TOO_MANY + "reload the page."
        : "Related repositories are unavailable right now. Reload the page to try again.";
      restore(place);
      settle();
    });
  }

  function turn(name, to, pressed) {
    var button = make("button", "search-page", name);
    button.type = "button";
    button.addEventListener("click", function () { run(to, true, pressed); });
    pager.appendChild(button);
    pager.hidden = false;
    return button;
  }

  {# The service answers a search it does not take with 400, or 414 when the whole address is too long, and gives no
     reason. It takes 100 characters, each counted once however it is written, and a page up to 1,000,000. Say which
     of these the search broke, so that the reader knows what to change. Any other status is a failure, which the
     reader cannot mend (#727). #}
  function explain(answered, words, page) {
    var length = Array.from(words).length;
    if (answered === 429) {
      status.textContent = TOO_MANY + "search again.";
    } else if (answered !== 400 && answered !== 414) {
      status.textContent = "The search service could not be reached right now. Every board day is still in History.";
    } else if (length > 100) {
      status.textContent = "A search takes up to 100 characters, and this one has " + length.toLocaleString("en-US")
        + ". Shorten it and search again.";
    } else if (page > 1000000) {
      status.textContent = "Page " + page + " is further than any search goes.";
      turn("Go to page 1", 1, "prev");
    } else {
      status.textContent = "The search service does not take this search. Try fewer words, topics or filters.";
    }
  }

  function render(data, page, params) {
    clear(results);
    clear(pager);
    pager.hidden = true;
    var items = data.results;
    var matches = typeof data.total === "number" ? data.total : items.length;
    var totalPages = Math.ceil(matches / data.page_size);
    var shownPage = typeof data.page === "number" ? data.page : page;
    if (!items.length) {
      {# Fewer repositories may match by the day a shared address is opened, so that its page is past the last. The
         menus and the map still count those that match, so say how many there are and lead to them (#724). #}
      if (matches > 0 && shownPage > totalPages) {
        status.textContent = "Page " + shownPage + " is past the end of "
          + (matches === 1 ? "this 1 match" : "these " + matches.toLocaleString("en-US") + " matches")
          + " (" + totalPages + (totalPages === 1 ? " page)." : " pages).");
        turn("Go to page 1", 1, "prev");
        if (totalPages > 1) turn("Go to last page (" + totalPages + ")", totalPages, "next");
      } else if (["age", "band"].some(function (key) { return params.has(key) && !data.facets?.[key]; })) {
        status.textContent = "Age or star band is unavailable. Clear that filter or try again after the archive refreshes.";
      } else if (matches > 0 || data.total !== 0 && shownPage > 1) {
        {# With no total, or with matches that this page leaves out, an empty page is not an empty archive (#727). #}
        status.textContent = "The search service listed nothing on page " + shownPage + ".";
        if (shownPage > 1) turn("Go to page 1", 1, "prev");
      } else {
        status.textContent = "No repository in the archive matches that search.";
      }
      return;
    }
    status.textContent = matches === 1
      ? "1 repository matched."
      : matches.toLocaleString("en-US") + " repositories matched (page " + shownPage + " of " + totalPages + ").";
    if (Number.isInteger(data.name_matches)) {
      status.textContent += " " + data.name_matches + (data.name_matches === 1 ? " name match." : " name matches.");
    }
    results.toggleAttribute("data-initial", data === initialPage);
    results.appendChild(resultList(items));
    if (totalPages > 1) {
      var prev = turn("Previous", shownPage - 1, "prev");
      prev.disabled = shownPage <= 1;
      pager.appendChild(make("span", "search-page-info", "Page " + shownPage + " of " + totalPages));
      var next = turn("Next", shownPage + 1, "next");
      next.disabled = shownPage >= totalPages;
      pressable = { prev: prev, next: next };
    }
  }

  {# A name held to owner/name is drawn as a board's row draws it, from the same rules: the owner and its slash
     muted, the name underlined, and the mark after it that it opens on GitHub in a new tab (#383). #}
  function nameOf(fullName) {
    if (!REPO_NAME.test(fullName)) return make("span", "search-name", fullName);
    var slash = fullName.indexOf("/") + 1;
    var link = make("a", "search-name");
    link.appendChild(make("span", "ow", fullName.slice(0, slash)));
    link.appendChild(make("span", "nm", fullName.slice(slash)));
    link.href = "https://github.com/" + fullName;
    link.referrerPolicy = "strict-origin";
    link.target = "_blank";
    link.title = "Opens on GitHub";
    return link;
  }

  function resultList(items) {
    var fragment = document.createDocumentFragment();
    items.forEach(function (item) {
      var repo = relatedId ? item.profile : item;
      var li = make("li", "search-item");
      var top = make("div", "search-item-head");
      var fullName = typeof repo.repository === "string" ? repo.repository : "";
      top.appendChild(nameOf(fullName));
      var meta = make("div", "search-meta");
      if (typeof repo.language === "string" && repo.language) {
        meta.appendChild(make("span", "search-lang", repo.language));
      }
      if (typeof repo.stars === "number") {
        var stars = make("span", "num search-stars", repo.stars.toLocaleString("en-US"));
        stars.appendChild(make("span", "search-caption", " stars"));
        meta.appendChild(stars);
      }
      {# The board day the repository was last on, as "28 Nov 2026" in a <time> that holds the day itself, linked to
         that board day with the repository's row opened by ?open=, as a shared address opens it. Only a name held
         to owner/name is put into the address; a board that does not list it opens no row (P5, P22, #308). #}
      if (isDay(repo.last_board_day)) {
        var day = repo.last_board_day;
        var seen = make("span", "search-seen", "Last on ");
        seen.appendChild(boardLink(day, fullName));
        if (typeof repo.last_rank === "number") {
          seen.appendChild(document.createTextNode(", rank " + repo.last_rank));
        }
        meta.appendChild(seen);
      }
      {# The number leads to the first board day at that rank, and a screen reader hears the day after it, as on a
         month's page (#599). The day and the name are held to their forms before they reach the address (P5). #}
      if (Number.isInteger(repo.best_rank)) {
        var best = make("strong", "search-best");
        best.appendChild(make("span", "search-caption", "Best rank "));
        var peak = "#" + repo.best_rank;
        if (isDay(repo.first_best_day)) {
          var first = boardLink(repo.first_best_day, nameOn(repo.first_best_day, repo, fullName));
          var said = make("span", "sr", " on ");
          said.append(...first.childNodes);
          first.append(peak, said);
          best.append(first);
        } else {
          best.append(peak);
        }
        meta.appendChild(best);
      }
      top.appendChild(meta);
      li.appendChild(top);
      var descText = repo.generated_headline || repo.owner_description || "";
      var desc = make("p", descText ? "search-desc" : "search-desc none", descText || "No description");
      if (descText) desc.dir = "auto";
      li.appendChild(desc);
      if (relatedId) {
        var shared = topicTags("Shared topics", item.shared_topics, true);
        shared.prepend("Shared topics:");
        li.appendChild(shared);
      } else {
        if (Array.isArray(repo.matched) && repo.matched.length) {
          var why = "Matched " + repo.matched.join(", ") + ".";
          if (Array.isArray(repo.omitted) && repo.omitted.length) why += " Missing words: " + repo.omitted.join(", ") + ".";
          li.appendChild(make("p", "search-why", why));
        }
        if (repo.topics?.length) li.appendChild(topicTags("Topics", repo.topics.slice(0, 3)));
      }
      if (Number.isSafeInteger(repo.github_id) && repo.github_id > 0) {
        var load = profileFor(repo.github_id);
        var actions = make("div", "search-actions");
        if (repo.board_count > 0) actions.appendChild(historyFor(repo, fullName, load));
        var button = make("button", "search-page search-related", "Related");
        button.type = "button";
        button.setAttribute("aria-description", "Repositories sharing topics with " + fullName);
        button.addEventListener("click", function () { explore(repo); });
        actions.appendChild(button);
        li.appendChild(actions);
        addDetails(meta, desc, fullName, repo, actions, load);
      }
      fragment.appendChild(li);
    });
    return fragment;
  }

  {# The address keeps ids and the discovery request takes paths. A fresh choice after going back cuts off
     the forward steps, just as the browser does. A late reply can restore neither results nor focus (#601). #}
  function run(page, updateUrl, pressed, selected) {
    dismiss();
    clearSurpriseNote();
    var params = currentParams(page);
    if (selected) topics = selected;
    indexTopics();
    var place;
    if (updateUrl) {
      var address = new URLSearchParams(params);
      topics.forEach(function (topic) { address.append("topic", ids.get(topic)); });
      var nextSearch = address.size ? "?" + address.toString() : "";
      if (relatedId || nextSearch !== location.search) {
        remember();
        save();
        var name = stepName(page);
        relatedId = from = undefined;
        appendStep(name, location.pathname + nextSearch);
      }
    } else {
      if (!trail.length) trail.push(stepName(page));
      place = places.get(position) || history.state?.place;
      if (place) places.set(position, place);
      added = history.state?.subjects || 0;
      showFilters(history.state?.filters ?? menus.some(function ([key, menu]) { return key !== "lang" && !!menu.value; }));
      showTopics(history.state?.expanded === true);
      layout(place?.list ?? history.state?.list ?? phone.matches);
    }
    heldStep = undefined;
    parentView = undefined;
    departures.clear();
    related.hidden = true;
    search.hidden = false;
    {# A topic chosen on Related leaves a view that is now hidden, so the map's heading can take the keyboard
       only from here on (#725). A phone goes to the matches once they are put first, below (#723). #}
    if (selected && (!phone.matches || root.hasAttribute("data-topics"))) {
      heading.focus({ preventScroll: true });
    }
    shown = location.search;
    drawTrail();
    clearTopics.hidden = !topics.length;
    chosen.textContent = topics.join(" · ");
    root.removeAttribute("data-chosen");
    action(!!place?.pivot);
    guide.hidden = !!params.get("q") || !!topics.length || hasFilter() || !!order.value || page > 1;
    var browsing = !params.has("q") && !topics.length && !order.value;
    order.options[0].textContent = browsing ? "Most stars" : "Best match";
    order.querySelector('[value="stars"]').hidden = browsing;
    if (!guide.hidden) {
      ++token;
      clear(results);
      clear(pager);
      pager.hidden = true;
      results.inert = false;
      render(initialPage, 1, params);
      showMap(starting, 0, "No subjects on these boards.");
      showCounts();
      if (selected && phone.matches && !root.hasAttribute("data-topics")) land();
      status.textContent = firstStatus;
      if (pressed !== undefined) keep(pressed);
      restore(place);
      return;
    }
    var apiParams = new URLSearchParams(params.toString());
    if (!params.has("q") && !topics.length && !order.value) apiParams.set("order", "stars");
    apiParams.set("format", "json");
    apiParams.set("graph", "topics");
    apiParams.set("facets", "1");
    {# The starting subjects and every filter refer to repositories on boards. The service also knows
       established repositories that have no board day, so keep them out of the counts and matches (#603). #}
    apiParams.set("scope", "rising");
    apiParams.set("detail", "full");
    topics.forEach(function (topic) { apiParams.append("topic", topic); });
    var id = ++token;
    showCounts(null, true);
    if (selected && root.hasAttribute("data-topics") && !inSight(heading)) heading.scrollIntoView({ block: "nearest" });
    if (results.hasAttribute("data-initial")) {
      clear(results);
      clear(pager);
      pager.hidden = true;
      results.removeAttribute("data-initial");
    }
    root.toggleAttribute("data-waiting", !results.firstChild);
    if (selected && phone.matches && !root.hasAttribute("data-topics")) land();
    status.textContent = "Searching the archive\u2026";
    quick.inert = true;
    choices.inert = subjectBar.inert = true;
    field.setAttribute("aria-busy", "true");
    hint.textContent = "Updating topics…";
    showResults.textContent = "Show results";
    results.inert = true;
    fetch("/api/discover?" + apiParams.toString(), { credentials: "same-origin" })
      .then(function (response) {
        if (!response.ok) throw response;
        return response.json();
      })
      .then(function (data) {
        if (id !== token) return;
        results.inert = false;
        if (!data || !Array.isArray(data.results) || !(data.page_size > 0)) throw new Error("Invalid search results");
        showCounts(data.facets);
        render(data, page, params);
        if (data.results.length && topics.length === 2
            && topics.every(function (topic) { return topic.includes(" > "); })) {
          chosen.append(". Each match has both topics.");
        }
        var nodes = data.graph?.nodes;
        var next = (Array.isArray(nodes) ? nodes : []).filter(function (node) {
          return ids.has(node?.topic) && !topics.includes(node.topic)
            && Number.isSafeInteger(node.count) && node.count > 0;
        }).slice(0, 10);
        showMap(next, data.total ?? data.results.length,
          Array.isArray(nodes) ? "No connected topics for this search." : UNCOUNTED);
        restore(place);
        if (pressed !== undefined) keep(pressed);
      }).catch(function (error) {
        if (id !== token) return;
        clear(results);
        clear(pager);
        pager.hidden = true;
        showCounts();
        showMap([], "", UNCOUNTED);
        explain(error.status, params.get("q") || "", page);
        restore(place);
        if (pressed !== undefined) keep(pressed);
      });
  }

  {# A draft stays in the box. Offer tasks from the same links that work without scripts, the map's own
     paths and a few names to hand. Only a committed choice reaches run and the trail (#604). #}
  var suggestions = document.getElementById("suggestions");
  var recent = JSON.parse(document.getElementById("suggest-repos").content.textContent);
  var active;

  function dismiss() {
    active = null;
    q.removeAttribute("aria-activedescendant");
    suggestions.hidden = true;
    clear(suggestions);
  }

  function offer(kind, name, choose) {
    var item = make("li");
    item.id = "suggestion-" + suggestions.childElementCount;
    item.setAttribute("role", "option");
    item.setAttribute("aria-selected", "false");
    item.append(make("strong", "", kind), make("span", "", name));
    item.addEventListener("click", choose);
    suggestions.appendChild(item);
  }

  function runTask(task) {
    q.value = task.params.get("q");
    setFilters(task.params);
    order.value = "";
    run(1, true, undefined, []);
  }

  {# "Table" begins a word of Table Extraction, and lies inside one of Printable Furniture. The menu has few places,
     so the first kind takes them before the second. The second is still offered, as "base" is to find Databases (#726). #}
  function startsAWord(path, words) {
    for (var at = path.indexOf(words); at >= 0; at = path.indexOf(words, at + 1)) {
      if (!at || !/[\p{L}\p{N}]/u.test(path[at - 1])) return true;
    }
    return false;
  }

  function suggest() {
    dismiss();
    var words = q.value.trim();
    var match = words.toLowerCase();
    if (words) offer("Text search", words, function () { form.requestSubmit(); });
    for (let task of tasks) {
      if (!task.name.toLowerCase().includes(match)) continue;
      offer("Task", task.name, function () { runTask(task); });
    }
    if (words) {
      indexTopics();
      var subjects = 0, groups = 0;
      var first = [], inside = [];
      for (var entry of paths) {
        var text = entry[1].toLowerCase();
        if (text.includes(match)) (startsAWord(text, match) ? first : inside).push(entry);
      }
      for (let [id, path] of first.concat(inside)) {
        var group = id.includes("/");
        if (group ? groups++ >= 3 : subjects++ >= 2) continue;
        offer(group ? "Topic" : "Subject", path, function () {
          q.value = "";
          run(1, true, undefined, [path]);
        });
      }
      var rows = relatedId ? neighbours : results;
      var listed = Array.from(rows.querySelectorAll("a.search-name"), function (link) {
        return link.pathname.slice(1);
      });
      var count = 0;
      for (let name of new Set(listed.concat(recent))) {
        if (!name.toLowerCase().includes(match)) continue;
        offer("Repository", name, function () {
          form.reset();
          q.value = name;
          order.value = "name";
          run(1, true, undefined, []);
        });
        if (++count === 3) break;
      }
    }
    suggestions.hidden = false;
    suggestions.scrollTop = 0;
  }

  q.addEventListener("input", suggest);
  q.addEventListener("click", suggest);
  q.addEventListener("blur", dismiss);
  suggestions.addEventListener("mousedown", function (event) { event.preventDefault(); });
  q.addEventListener("keydown", function (event) {
    if (event.isComposing) return;
    if (event.key === "Escape" && !suggestions.hidden) {
      event.preventDefault();
      dismiss();
    } else if (event.key === "Enter" && active) {
      event.preventDefault();
      active.click();
    } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (suggestions.hidden) suggest();
      if (active) active.setAttribute("aria-selected", "false");
      active = event.key === "ArrowDown"
        ? active?.nextElementSibling || suggestions.firstElementChild
        : active?.previousElementSibling || suggestions.lastElementChild;
      active.setAttribute("aria-selected", "true");
      q.setAttribute("aria-activedescendant", active.id);
      active.scrollIntoView({ block: "nearest" });
    }
  });

  order.addEventListener("change", function () { run(1, true); });
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    if (event.submitter?.closest("#archive-filters")) {
      showFilters(false);
      filterToggle.focus();
    }
    run(1, true);
  });

  {# Only the menus' own values can be chosen from a shared address. A language also accepts another case,
     as it did before the other filters arrived (P22, #425, #603). #}
  function setFilters(params) {
    for (var [key, menu] of menus) {
      var value = params.get(key) || "";
      menu.value = value;
      if (key === "lang" && menu.selectedIndex < 0) {
        for (var option of menu.options) {
          if (option.value.toLowerCase() === value.toLowerCase()) menu.value = option.value;
        }
      }
      if (menu.selectedIndex < 0) menu.selectedIndex = 0;
    }
  }

  function fromAddress(address) {
    var initial = new URLSearchParams(address ?? location.search);
    if (initial.has("topic")) indexTopics();
    topics = Array.from(new Set(initial.getAll("topic").filter(function (id) {
      return paths.has(id);
    }))).slice(0, 6).map(function (id) { return paths.get(id); });
    q.value = initial.get("q") || "";
    order.value = initial.get("order") || "";
    if (order.selectedIndex < 0) order.selectedIndex = 0;
    setFilters(initial);
    var page = Number(initial.get("page"));
    return Number.isSafeInteger(page) && page > 0 ? page : 1;
  }

  {# An address that names a repository opens Related and runs no search, whatever stands beside it. The words,
     filters and topics beside it only wait in the form, as those of the search that led to Related do (#725).
     Each return saves the trail as it now stands. Its later steps may be others than when the entry was made,
     and a refresh reads them from the entry. #}
  function resume(opened) {
    relatedId = relatedIn(location.search);
    from = history.state?.from;
    var place = places.get(position) || history.state?.place;
    if (place) places.set(position, place);
    if (relatedId) {
      fromAddress(from);
      showFilters(history.state?.filters ?? true);
      shown = location.search;
      if (!trail.length) trail.push(UNNAMED);
      save();
      showRelated(place, opened);
    } else if (heldStep === currentStep() + offset) {
      ++token;
      shown = location.search;
      related.hidden = true;
      search.hidden = false;
      drawTrail();
      save();
      restore(departure(place));
    } else {
      run(fromAddress(), false);
    }
  }

  resume(true);
  document.documentElement.removeAttribute("data-related");
  function leave() {
    remember();
    save();
  }
  window.addEventListener("pagehide", leave);
  {# Chrome has read the entry by the time it tells the page of a refresh, and drops what is saved then. So save the
     place as well once the reader has kept still for a moment, which also keeps the saves few (#725). #}
  var still;
  ["scroll", "focusin"].forEach(function (move) {
    document.addEventListener(move, function () {
      clearTimeout(still);
      still = setTimeout(leave, 300);
    });
  });
  {# The browser can already be at the top by the time popstate runs. Keep the foot's position before the
     jump and restore it on the return, without replacing the reader's draft or making another request (#601). #}
  document.querySelector(".foot .top").addEventListener("click", leave);
  window.addEventListener("popstate", function (event) {
    opening = false;
    dismiss();
    if (!event.state) {
      appendStep(null);
      save();
      drawTrail();
      return;
    }
    remember();
    var previous = currentStep() + offset;
    position = event.state.position;
    if (location.search === shown && previous === currentStep() + offset) {
      var place = places.get(position) || event.state.place;
      if (place) places.set(position, place);
      save();
      drawTrail();
      restore(place);
      return;
    }
    resume();
  });
});
