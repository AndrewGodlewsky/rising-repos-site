  {# Boards and the chooser share the exact embed and image policy (#536). The chooser's address keeps a hidden
     rank, so that it opens as it was left, at the address the build gives it in `chooser` (#500). #}
  function cardLinks(site, repo, style, rank, chooser) {
    var path = "/api/badge/" + repo + "?style=" + style + "&rank=" + rank;
    var image = site + path;
    return {
      path: path,
      image: image,
      markdown: "[![Ranked on Rising Repos](" + image + ")](" + site + "/api/go/" + repo + ")",
      chooser: chooser + "?repo=" + repo + (rank === "hide" ? "&rank=hide" : "")
    };
  }

  async function cardPicture(path) {
    var response = await fetch(path, { mode: "same-origin" });
    if (!response.ok) throw new Error(response.status);
    if (!(response.headers.get("Content-Type") || "").startsWith("image/svg+xml")) throw new Error();
    var svg = await response.text();
    var image = new Image();
    image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    await image.decode();
    var title = /<title>([^<]+)<\/title>/.exec(svg);
    return { src: image.src, title: title ? title[1] : "" };
  }
