  {# Boards and the chooser share the exact embed and image policy (#536). The chooser's address keeps the
     design and a hidden rank, so that it opens as it was left, at the address the build gives it in `chooser`
     (#500, #773). The snippet is GitHub's `picture` form, on one line so that it also sits in a line of words or
     a table: the dark card for a reader whose GitHub is dark, and the light card for every other and wherever the
     form is not known (#502). A repository's name has no character that could leave an attribute. #}
  function cardLinks(site, repo, style, rank, chooser) {
    var path = "/api/badge/" + repo + "?style=" + style + "&rank=" + rank;
    var image = site + path;
    var dark = "&theme=dark";
    return {
      path: path,
      dark: path + dark,
      image: image,
      markdown: '<a href="' + site + "/api/go/" + repo +
        '"><picture><source media="(prefers-color-scheme: dark)" srcset="' + image + dark +
        '"><img alt="Ranked on Rising Repos" src="' + image + '"></picture></a>',
      chooser: chooser + "?repo=" + repo + "&style=" + style + (rank === "hide" ? "&rank=hide" : "")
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
