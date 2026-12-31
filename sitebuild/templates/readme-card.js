{# An address that names a repository opens with its cards drawn, and with the design and Hide rank chosen when it
   says so. Else only Preview cards and a later change of rank or of theme request pictures, and a visit naming none
   requests nothing (#333, #500, #773). Treat the replies as images, never as markup on this page (P5, P6). #}
document.addEventListener("DOMContentLoaded", function () {
  var form = document.getElementById("builder");
  var input = document.getElementById("card-repo");
  var status = document.getElementById("card-status");
  var choices = document.getElementById("choices");
  var snippet = document.getElementById("snippet");
  var manual = document.getElementById("manual-copy");
  var copied = document.getElementById("copy-status");
  var initial = status.textContent;
  var site = form.dataset.site;
  var designs = Array.from(form.elements.design);
  var repo = "";
  var revision = 0;
  var drawn = false;

  {# A repository's name, from the name itself or from GitHub's web address of it, or of one of the pages GitHub links
     from a repository's own. GitHub sends the address of a name ending in .git to the name without it, so no
     repository's name ends so. SECTION is the first part of an address in a section of GitHub's own, such as
     /topics/python: words GitHub's API gave no account for on 30 or 31 December 2026, and that github.com or its docs
     have addresses under. Nothing under one is a repository's (#776, #804). #}
  var ADDRESS = /^(?:https?:\/\/)?(?:www\.)?github\.com\/([^\/?#]+\/[^\/?#]+)(?:\/(?:(?:actions|activity|archive|attestations|blame|blob|branches|commits?|community|compare|contribute|contributors|custom-properties|deployments|discussions|edit|find|forks|graphs|insights|issues|labels|milestones?|network|packages|pkgs|projects|pulls?|pulse|raw|releases|search|security|settings|stargazers|tags|tree|watchers|wiki)(?:\/.*)?)?)?(?:[?#].*)?$/i;
  var SECTION = /^(?:about|account|advisories|apps|codespaces|collections|contact|copilot|discussions|edu|education|enterprises?|features|git-guides|github-copilot|login|marketplace|new|notifications|open-source|organizations|orgs|partners|pulls|readme|resources|search|security|settings|site|solutions|sponsors|stars|topics|trending|users)\//i;
  function nameOf(value) {
    var name = value.trim();
    var address = ADDRESS.exec(name);
    name = (address ? address[1] : name.replace(/\/$/, "")).replace(/\.git$/, "");
    return !SECTION.test(name) && /^[a-z0-9-]{1,39}\/(?!\.{1,2}$)[a-z0-9._-]{1,100}$/i.test(name) ? name : "";
  }

{% include "js/card-tools.js" %}
  function links(style) {
    var result = cardLinks(site, repo, style || form.elements.design.value, form.elements.rank.value,
      form.dataset.path);
    result.chooser = site + result.chooser;
    return result;
  }

  {# The address in the bar names the cards on show, so that a reload, a bookmark or a copy of it gives them again. It
     is replaced, so that no step is added to the history. `shown` is what it was last given, for a step Back over a
     link within the page, which brings the address of that step while the cards stay. The path is the build's: the
     site also serves the page under //readme-card/, which a browser would read as another site's address (#774). #}
  var shown = location.search;
  function nameCards(search) {
    shown = search;
    if (location.search !== search) history.replaceState(null, "", form.dataset.path + search + location.hash);
  }

  function selectDesign() {
    manual.hidden = true;
    copied.textContent = "";
    snippet.value = links().markdown;
    nameCards(new URL(links().chooser).search);
  }

  function reset() {
    ++revision;
    repo = "";
    choices.hidden = true;
    status.style.minHeight = "";
    status.textContent = initial;
  }

  {# `kept` is a change of theme, whose choice is among the cards: they stay, with the focus on it, until the new
     ones are ready, and the colour behind them changes with them. When the new ones cannot be had they stay for good,
     and the choice goes back to the theme they are drawn for (#502). #}
  async function preview(arriving, kept) {
    ++revision;
    repo = nameOf(input.value);
    if (!repo) {
      reset();
      status.textContent = "Enter owner/repository or the repository's full https://github.com/ address.";
      input.focus();
      return;
    }
    var current = revision;
    {# The first cards are drawn for the theme the reader has the site in, which its switch in the bar says, and their
       room has that theme's colour before they come. After that the theme is the reader's to choose (#775). #}
    if (!drawn) {
      choices.dataset.theme = form.elements.theme.value =
        document.getElementById("theme").getAttribute("aria-pressed") === "true" ? "dark" : "light";
    }
    {# The line above the cards says less while a theme loads, and on a phone takes fewer lines. It keeps the height it
       has, so that the choice just pressed does not move (P11, #502). #}
    status.style.minHeight = kept ? status.getBoundingClientRect().height + "px" : "";
    status.textContent = "Loading cards for " + repo + "\u2026";
    {# An arrival keeps the cards' room from the first frame, so that nothing below moves when they come (P11).
       Until the service has answered, nothing in it can be chosen or copied, so that no Markdown is offered for a
       repository no board lists (#500). #}
    choices.hidden = !arriving && !kept;
    choices.inert = !kept;
    var theme = form.elements.theme.value;
    try {
      var pictures = await Promise.all(designs.map(function (design) {
        return cardPicture(links(design.value)[theme === "dark" ? "dark" : "path"]);
      }));
      {# An earlier response must never label a later repository's Markdown (#333). #}
      if (current !== revision) return;
      drawn = true;
      choices.dataset.theme = theme;
      choices.querySelectorAll("img").forEach(function (img, i) { img.src = pictures[i].src; });
      selectDesign();
      choices.hidden = choices.inert = false;
      status.style.minHeight = "";
      status.textContent = "Cards for " + repo + ". " + pictures[0].title;
    } catch (error) {
      if (current !== revision) return;
      if (kept) {
        form.elements.theme.value = choices.dataset.theme;
        status.textContent = "The " + theme + " cards could not be loaded. Try again.";
        return;
      }
      choices.hidden = true;
      status.textContent = error.message === "404"
        ? "No board lists that repository. Check its current GitHub name."
        : "The cards could not be loaded. Try Preview cards again.";
    }
  }

  var query = new URLSearchParams(location.search);
  input.value = nameOf(query.get("repo") || "");
  if (query.get("rank") === "hide") form.elements.rank.value = "hide";
  {# This checks the design of that very value, and leaves Summit checked when there is none (P22, #773). #}
  form.elements.design.value = query.get("style");
  input.addEventListener("input", function () {
    reset();
    nameCards("");
  });
  window.addEventListener("popstate", function () { nameCards(shown); });
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    preview();
  });
  {# A name that is not a repository's is never written into the field, so preview() asks for one (P22). #}
  if (query.get("repo")) preview(true);
  form.addEventListener("change", function (event) {
    if (event.target.name === "rank" && repo) preview();
    if (event.target.name === "theme") preview(false, true);
    if (event.target.name === "design") selectDesign();
  });
  form.querySelectorAll("[data-copy]").forEach(function (button, i) {
    {# A wide screen gives the words on the pressed button's own line (#718). #}
    function say(words) {
      copied.style.setProperty("--line", i + 1);
      copied.textContent = words;
    }
    button.addEventListener("click", async function () {
      var kind = button.dataset.copy;
      var value = links()[kind];
      var current = revision;
      manual.hidden = true;
      try {
        await navigator.clipboard.writeText(value);
        if (current !== revision || value !== links()[kind]) return;
        say({ markdown: "Markdown copied.", image: "Image URL copied.", chooser: "Chooser link copied." }[kind]);
      } catch (error) {
        if (current !== revision || value !== links()[kind]) return;
        var field = kind === "markdown" ? snippet : manual;
        field.value = value;
        field.hidden = false;
        field.focus();
        field.select();
        say("Copy the selected text using your browser's Copy command.");
      }
    });
  });
});
