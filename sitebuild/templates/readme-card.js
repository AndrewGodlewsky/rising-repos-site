{# An address that names a repository opens with its cards drawn, and with Hide rank chosen when it says so. Else
   only Preview cards and a later change of rank request pictures, and a visit naming none requests nothing
   (#333, #500). Treat the replies as images, never as markup on this page (P5, P6). #}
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

  function nameOf(value) {
    var name = value.trim().replace(/^https:\/\/github\.com\//i, "").replace(/\/$/, "");
    return /^[a-z0-9-]{1,39}\/(?!\.{1,2}$)[a-z0-9._-]{1,100}$/i.test(name) ? name : "";
  }

{% include "js/card-tools.js" %}
  function links(style) {
    var result = cardLinks(site, repo, style || form.elements.design.value, form.elements.rank.value,
      form.dataset.path);
    result.chooser = site + result.chooser;
    return result;
  }

  function selectDesign() {
    manual.hidden = true;
    copied.textContent = "";
    snippet.value = links().markdown;
  }

  function reset() {
    ++revision;
    repo = "";
    choices.hidden = true;
    status.textContent = initial;
  }

  async function preview(arriving) {
    reset();
    repo = nameOf(input.value);
    if (!repo) {
      status.textContent = "Enter owner/repository or the repository's full https://github.com/ address.";
      input.focus();
      return;
    }
    var current = revision;
    status.textContent = "Loading cards for " + repo + "\u2026";
    {# An arrival keeps the cards' room from the first frame, so that nothing below moves when they come (P11).
       Until the service has answered, nothing in it can be chosen or copied, so that no Markdown is offered for a
       repository no board lists (#500). #}
    choices.hidden = !arriving;
    choices.inert = true;
    try {
      var pictures = await Promise.all(designs.map(function (design) {
        return cardPicture(links(design.value).path);
      }));
      {# An earlier response must never label a later repository's Markdown (#333). #}
      if (current !== revision) return;
      choices.querySelectorAll("img").forEach(function (img, i) { img.src = pictures[i].src; });
      selectDesign();
      choices.hidden = choices.inert = false;
      status.textContent = "Cards for " + repo + ". " + pictures[0].title;
    } catch (error) {
      if (current !== revision) return;
      choices.hidden = true;
      status.textContent = error.message === "404"
        ? "No board lists that repository. Check its current GitHub name."
        : "The cards could not be loaded. Try Preview cards again.";
    }
  }

  var query = new URLSearchParams(location.search);
  input.value = nameOf(query.get("repo") || "");
  if (query.get("rank") === "hide") form.elements.rank.value = "hide";
  input.addEventListener("input", reset);
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    preview();
  });
  {# A name that is not a repository's is never written into the field, so preview() asks for one (P22). #}
  if (query.get("repo")) preview(true);
  form.addEventListener("change", function (event) {
    if (event.target.name === "rank" && repo) preview();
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
