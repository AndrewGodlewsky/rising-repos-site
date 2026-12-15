{# A shared address pre-fills the form. Only Preview cards and a subsequent change of rank request pictures
   (#333). Treat the replies as images, never as markup on this page (P5, P6). #}
document.addEventListener("DOMContentLoaded", function () {
  var form = document.getElementById("builder");
  var input = document.getElementById("card-repo");
  var status = document.getElementById("card-status");
  var choices = document.getElementById("choices");
  var snippet = document.getElementById("snippet");
  var manual = document.getElementById("manual-copy");
  var copied = document.getElementById("copy-status");
  var hint = copied.textContent;
  var initial = status.textContent;
  var site = form.dataset.site;
  var designs = Array.from(form.elements.design);
  var repo = "";
  var revision = 0;

  function nameOf(value) {
    var name = value.trim().replace(/^https:\/\/github\.com\//i, "").replace(/\/$/, "");
    return /^[a-z0-9-]{1,39}\/(?!\.{1,2}$)[a-z0-9._-]{1,100}$/i.test(name) ? name : "";
  }

  function imagePath(style) {
    return "/api/badge/" + repo + "?style=" + style + "&rank=" + form.elements.rank.value;
  }

  function links() {
    var image = site + imagePath(form.elements.design.value);
    return {
      image: image,
      markdown: "[![Ranked on Rising Repos](" + image + ")](" + site + "/api/go/" + repo + ")",
      chooser: site + form.dataset.path + "?repo=" + repo
    };
  }

  function selectDesign() {
    manual.hidden = true;
    copied.textContent = hint;
    snippet.value = links().markdown;
  }

  function reset() {
    ++revision;
    repo = "";
    choices.hidden = true;
    status.textContent = initial;
  }

  async function preview() {
    reset();
    repo = nameOf(input.value);
    if (!repo) {
      status.textContent = "Enter owner/repository or the repository's full https://github.com/ address.";
      input.focus();
      return;
    }
    var current = revision;
    status.textContent = "Loading cards for " + repo + "\u2026";
    try {
      var pictures = await Promise.all(designs.map(async function (design) {
        var response = await fetch(imagePath(design.value));
        if (!response.ok) throw new Error(response.status);
        if (!(response.headers.get("Content-Type") || "").startsWith("image/svg+xml")) throw new Error();
        var svg = await response.text();
        var image = new Image();
        image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
        await image.decode();
        {# A screen reader hears the common rank and day once, in the status, from the service's own title. #}
        var title = /<title>([^<]+)<\/title>/.exec(svg);
        return { src: image.src, title: title ? title[1] : "" };
      }));
      {# An earlier response must never label a later repository's Markdown (#333). #}
      if (current !== revision) return;
      choices.querySelectorAll("img").forEach(function (img, i) { img.src = pictures[i].src; });
      selectDesign();
      choices.hidden = false;
      status.textContent = "Cards for " + repo + ". " + pictures[0].title;
    } catch (error) {
      if (current !== revision) return;
      status.textContent = error.message === "404"
        ? "No board lists that repository. Check its current GitHub name."
        : "The cards could not be loaded. Try Preview cards again.";
    }
  }

  input.value = nameOf(new URLSearchParams(location.search).get("repo") || "");
  input.addEventListener("input", reset);
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    preview();
  });
  form.addEventListener("change", function (event) {
    if (event.target.name === "rank" && repo) preview();
    if (event.target.name === "design") selectDesign();
  });
  form.querySelectorAll("[data-copy]").forEach(function (button) {
    button.addEventListener("click", async function () {
      var kind = button.dataset.copy;
      var value = links()[kind];
      var current = revision;
      manual.hidden = true;
      try {
        await navigator.clipboard.writeText(value);
        if (current !== revision || value !== links()[kind]) return;
        copied.textContent = { markdown: "Markdown copied.", image: "Image URL copied.", chooser: "Chooser link copied." }[kind];
      } catch (error) {
        if (current !== revision || value !== links()[kind]) return;
        var field = kind === "markdown" ? snippet : manual;
        field.value = value;
        field.hidden = false;
        field.focus();
        field.select();
        copied.textContent = "Copy the selected text using your browser's Copy command.";
      }
    });
  });
});
