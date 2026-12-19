  {# A single request for the current choice, made only when the row opens or the choice changes (#536). #}
  function readmePreview(repo) {
    var designs = table.dataset.designs.split(" ");
    var box = role(make("div", "readme-preview"), "group");
    box.setAttribute("aria-label", "README card for " + repo);
    var head = box.appendChild(make("div", "readme-head"));
    head.appendChild(make("strong", "part-title", "README card")).prepend(headingIcon("M3 5h18v14H3z M3 10h18 M7 14h4"));
    var chooser = head.appendChild(make("a", "readme-link", "Full chooser"));
    chooser.setAttribute("aria-label", "Get README card · Full chooser");
    var picture = box.appendChild(make("div", "readme-art"));
    var img = picture.appendChild(make("img"));
    var notice = picture.appendChild(make("span"));
    var carousel = box.appendChild(make("div", "readme-design"));
    var index = 0, revision = 0;
    function arrow(step, label) {
      var button = carousel.appendChild(make("button"));
      button.type = "button";
      button.setAttribute("aria-label", label);
      button.addEventListener("click", function () {
        index = (index + step + designs.length) % designs.length;
        showCard();
      });
    }
    arrow(-1, "Previous design");
    var current = carousel.appendChild(role(make("span"), "status"));
    arrow(1, "Next design");
    var bar = box.appendChild(make("div", "readme-actions"));
    var label = bar.appendChild(make("label"));
    var rank = label.appendChild(make("input"));
    rank.type = "checkbox";
    rank.checked = true;
    label.appendChild(document.createTextNode("Show rank"));
    rank.addEventListener("change", showCard);
    var copy = bar.appendChild(make("button", "", "Copy Markdown"));
    copy.type = "button";
    var status = box.appendChild(role(make("span", "readme-status"), "status"));
    var manual = box.appendChild(make("textarea"));
    manual.readOnly = true;
    manual.setAttribute("aria-label", "README Markdown");
    copy.addEventListener("click", async function () {
      if (!manual.value) {
        showCard();
        return;
      }
      var request = revision;
      try {
        await navigator.clipboard.writeText(manual.value);
        if (request === revision) status.textContent = "Markdown copied.";
      } catch (error) {
        if (request !== revision) return;
        status.textContent = "Copy the selected Markdown below.";
        manual.hidden = false;
        manual.focus();
        manual.select();
      }
    });
    async function showCard() {
      var request = ++revision;
      var design = designs[index];
      current.textContent = design + " ";
      current.appendChild(make("span", "", (index + 1) + " / " + designs.length));
      var links = cardLinks(table.dataset.site, repo, design.toLowerCase(), rank.checked ? "show" : "hide",
        table.dataset.chooser);
      chooser.href = links.chooser;
      copy.hidden = true;
      manual.hidden = img.hidden = true;
      manual.value = status.textContent = "";
      notice.textContent = "Loading preview…";
      try {
        var card = await cardPicture(links.path);
        if (request !== revision) return;
        notice.textContent = "";
        img.src = card.src;
        img.alt = design + " · " + card.title;
        img.hidden = false;
        manual.value = links.markdown;
        copy.textContent = "Copy Markdown";
        copy.hidden = false;
      } catch (error) {
        if (request !== revision) return;
        notice.textContent = "Preview unavailable";
        copy.textContent = "Retry preview";
        copy.hidden = false;
      }
    }
    showCard();
    return box;
  }
