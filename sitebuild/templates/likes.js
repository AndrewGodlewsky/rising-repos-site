{# The likes of an invited tester on a board (#661, #662, #663; docs/adr/0014). A browser that signed in to the pilot
   keeps one mark, "pilot", which names nobody and gives no access. Without it this part asks the pilot for nothing,
   and draws nothing. With it, the root is marked before the board is parsed, so that the room for the hearts is there
   from the first frame (P11), and once the page has loaded one request brings the tester's likes and the GitHub ID of
   each repository on the board. Only then does each row get its heart: a checkbox, so that a keyboard and a screen
   reader have it as one. A row whose likes are not known has none, and never an empty one.

   A press is saved at once, and the presses made meanwhile go together in the next save. Each save names the revision
   of the likes it was made at and the one it makes, and the pilot refuses one made at a revision that is gone. So a
   request that arrives twice, or late, never undoes a later choice, and a tester who leaves the page can have what is
   still waiting sent after the save on its way. After a save that fails the likes are read again, the hearts show what
   the pilot holds, and the line above the rows offers the change again. The likes are held in this page's memory
   alone. They are dropped when the tester signs out, and asked for again when the tester comes back to the tab, since
   the sign-in may have ended (#664). #}
(function () {
  var root = document.documentElement;
  function marked() {
    try { return localStorage.getItem("pilot") === "1"; } catch (error) { return false; }
  }
  if (marked()) root.setAttribute("data-likes", "");
  document.addEventListener("DOMContentLoaded", function () {
    var table = document.querySelector("table.chart");
    var line = document.getElementById("likes");
    if (!table || !line) return;
    var said = line.querySelector("span");
    {# The line's controls are made the first time it has something to say, so that only a tester's browser has them. #}
    var again, mine;
    function link(words, address) {
      line.appendChild(document.createTextNode(" "));
      var made = line.appendChild(document.createElement("a"));
      made.textContent = words;
      made.href = address;
      return made;
    }
    function furnish() {
      again = line.appendChild(document.createElement("button"));
      again.type = "button";
      again.textContent = "Try again";
      {# The button hides once it is pressed, so the keyboard goes on to My likes, the link beside it. #}
      again.addEventListener("click", function () {
        mine.focus();
        if (!state) return load();
        failed.forEach(function (choice, id) { wanted.set(id, choice); });
        failed.clear();
        tell("Saving…", false);
        show();
        save();
      });
      mine = link("My likes", "/pilot/likes");
      link("Sign out", "/pilot/sign-out");
      link("Sign in again", "/testers/").className = "tester-sign-in";
    }
    var body = table.tBodies[0];
    var day = table.getAttribute("data-history").split("/")[2];
    {# `state` is what the pilot last confirmed, or null while it is not known. `wanted` holds each choice not yet
       confirmed, by its repository's ID, and `failed` the ones a save failed for. `sending` is the save on its way:
       its choices and the revision it makes. #}
    var state = null, wanted = new Map(), failed = new Map(), sending = null, visit = 0;

    {# Where to come back to after signing in: this board with its filters, kept for this tab alone, so that no search
       and no filter goes to whoever runs the sign-in. #}
    document.addEventListener("click", function (event) {
      if (!event.target.closest(".tester-sign-in")) return;
      try { sessionStorage.setItem("pilot-return", location.pathname + location.search); } catch (error) {}
    });

    function ask(query, sent) {
      var options = {
        method: sent ? "POST" : "GET",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        credentials: "same-origin",
        cache: "no-store",
        redirect: "manual",
        signal: AbortSignal.timeout(10000)
      };
      if (sent) {
        options.headers["Content-Type"] = "application/json";
        {# A save already sent goes through when the tester leaves the page. #}
        options.keepalive = true;
        options.body = JSON.stringify(sent);
      }
      return fetch("/pilot/api/likes" + query, options).then(function (answer) {
        {# A sign-in that ended is answered 401, or sent on to sign in again, and a person who is no tester 403. #}
        if (answer.type === "opaqueredirect" || answer.status === 401 || answer.status === 403) return null;
        if (answer.status !== 200 && answer.status !== 409) throw new Error(answer.status);
        return answer.json().then(function (likes) {
          return { revision: likes.revision, liked: new Set(likes.liked), ids: likes.repositories || state.ids };
        });
      });
    }

    function tell(words, retry) {
      if (!again) furnish();
      said.textContent = words;
      again.hidden = !retry;
    }
    function total() {
      var count = state.liked.size;
      return count === 0 ? "Press a heart to like a repository." : count === 1 ? "1 like." : count + " likes.";
    }

    {# Take every like off the page, for a tester who signed out or whose sign-in ended. #}
    function clear(words) {
      visit++;
      state = null;
      sending = null;
      wanted.clear();
      failed.clear();
      table.querySelectorAll(".lk").forEach(function (cell) { cell.remove(); });
      if (words) root.setAttribute("data-likes", "ended"); else root.removeAttribute("data-likes");
      if (words || again) tell(words || "", false);
    }
    function ended() {
      try { localStorage.removeItem("pilot"); } catch (error) {}
      clear("You are signed out of the pilot.");
    }

    function heart(row) {
      var name = row.querySelector(".re a").textContent.trim();
      var id = Object.prototype.hasOwnProperty.call(state.ids, name) ? state.ids[name] : 0;
      var cell = document.createElement("td");
      cell.className = "lk";
      cell.setAttribute("role", "cell");
      if (id) {
        var box = cell.appendChild(document.createElement("input"));
        box.type = "checkbox";
        box.autocomplete = "off";
        box.setAttribute("aria-label", "Like " + name);
        box.dataset.id = id;
        var svg = cell.appendChild(document.createElementNS("http://www.w3.org/2000/svg", "svg"));
        svg.setAttribute("viewBox", "0 0 20 20");
        svg.setAttribute("aria-hidden", "true");
        svg.appendChild(document.createElementNS("http://www.w3.org/2000/svg", "path"))
          .setAttribute("d", "M10 17S2.5 12.6 2.5 7.4A3.9 3.9 0 0 1 10 5.8a3.9 3.9 0 0 1 7.5 1.6C17.5 12.6 10 17 10 17Z");
      }
      row.appendChild(cell);
    }
    function show() {
      if (!state) return;
      var head = table.tHead.rows[0];
      if (!head.querySelector(".lk")) {
        var th = head.appendChild(document.createElement("th"));
        th.className = "lk";
        th.scope = "col";
        th.setAttribute("role", "columnheader");
        th.textContent = "Like";
      }
      [].forEach.call(body.rows, function (row) {
        if (!row.querySelector(":scope > .lk")) heart(row);
        var box = row.querySelector(":scope > .lk input");
        if (!box) return;
        var id = Number(box.dataset.id);
        box.checked = wanted.has(id) ? wanted.get(id) : state.liked.has(id);
        box.parentNode.classList.toggle("saving", wanted.has(id));
      });
    }

    function load() {
      var now = ++visit;
      root.setAttribute("data-likes", "");
      tell("Loading your likes…", false);
      ask("?day=" + day).then(function (answer) {
        if (now !== visit) return;
        if (!answer) return ended();
        state = answer;
        tell(total(), false);
        show();
      }, function () {
        if (now === visit) tell("Likes are unavailable.", true);
      });
    }

    function post(from, choices) {
      var to = crypto.randomUUID();
      return { to: to, choices: choices, answer: ask("", { day: day, from: from, to: to, choices: choices }) };
    }
    function isSo(each) { return state.liked.has(each[0]) === each[1]; }
    function save() {
      if (sending || !state || !wanted.size) return;
      var now = visit, tries = 0, unread = false, choices = Array.from(wanted).slice(0, 50);
      function send() {
        sending = post([state.revision], choices);
        return sending.answer.then(function (answer) {
          if (now !== visit) return;
          if (!answer) return ended();
          state = answer;
          {# Another tab or device made a choice since. Its likes are taken, and these presses are saved at them. #}
          if (!choices.every(isSo)) {
            if (++tries < 4) return send();
            throw new Error("moved on");
          }
        });
      }
      send().catch(function () {
        if (now !== visit) return;
        {# The save may have reached the pilot with its answer lost, so what the pilot holds is read again. #}
        return ask("?day=" + day).then(function (answer) {
          if (now !== visit) return;
          if (!answer) return ended();
          state = answer;
        }, function () { unread = true; });
      }).then(function () {
        if (now !== visit) return;
        sending = null;
        choices.forEach(function (each) {
          if (wanted.get(each[0]) !== each[1]) return;
          wanted.delete(each[0]);
          if (!isSo(each)) failed.set(each[0], each[1]);
        });
        show();
        if (failed.size) {
          tell((failed.size === 1 ? "Your last change " : failed.size + " changes ") +
            (unread ? "may not have been saved." : failed.size === 1 ? "was not saved." : "were not saved."), true);
        } else {
          tell(wanted.size ? "Saving…" : total(), false);
        }
        save();
      });
    }

    body.addEventListener("change", function (event) {
      var box = event.target;
      if (!state || !box.matches(".lk input")) return;
      var id = Number(box.dataset.id);
      failed.delete(id);
      wanted.set(id, box.checked);
      tell("Saving…", false);
      show();
      save();
    });
    {# The later rows of a long board, which come once the reader moves. #}
    new MutationObserver(function (changes) {
      if (changes.some(function (change) { return change.addedNodes.length; })) show();
    }).observe(body, { childList: true });
    window.addEventListener("storage", function (event) {
      if (event.key !== "pilot" && event.key !== null) return;
      if (marked()) load(); else clear();
    });
    {# A page the browser kept for Back may be a signed-out tester's, so its likes are dropped and asked for again. #}
    window.addEventListener("pageshow", function (event) {
      if (!event.persisted) return;
      clear();
      if (marked()) load();
    });
    {# A tester who leaves the page, or puts the browser away, may leave presses waiting for the save on its way. They
       go in one more save, made at the revision there is or at the one that save makes, whichever the pilot is at. #}
    function flush() {
      if (!state || !wanted.size) return;
      var waiting = Array.from(wanted).filter(function (each) {
        return !sending || !sending.choices.some(function (sent) { return sent[0] === each[0] && sent[1] === each[1]; });
      });
      if (!waiting.length) return;
      post(sending ? [state.revision, sending.to] : [state.revision], Array.from(wanted).slice(0, 50)).answer.catch(function () {});
    }
    window.addEventListener("pagehide", flush);
    document.addEventListener("visibilitychange", function () {
      if (document.hidden) return flush();
      if (!state) return;
      if (!marked()) return clear();
      if (sending || wanted.size) return;
      var now = visit, was = state;
      ask("?day=" + day).then(function (answer) {
        {# A save made meanwhile has newer likes than this answer. #}
        if (now !== visit || was !== state || sending || wanted.size) return;
        if (!answer) return ended();
        state = answer;
        show();
        if (!failed.size) tell(total(), false);
      }, function () {});
    });
    if (marked()) load();
  });
})();
