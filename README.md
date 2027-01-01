# rising-repos-site

The pages of [risingrepos.com](https://risingrepos.com), which lists the GitHub
repositories gaining stars faster than their own pace predicts. The RisingRepos
project works out which repositories those are and commits the data here. This
repository holds the pages: their templates, the generator that builds them,
and the workflow that uploads them to Cloudflare Pages, `deploy.yml`.

If risingrepos.com returns HTTP 403, the [GitHub archive
reader](docs/search_archive.py) can search the boards, summaries and topics
using Python alone (#503). Try `python -I docs/search_archive.py --latest`
or see the [examples for clients with fixed
headers](docs/agent-access.md#search-the-github-snapshot).

The [guide for agents](https://risingrepos.com/for-agents/) starts with
links to a board, a search of the archive and a repository's history.
The daily search box names its scope and the archive links the guide
beside its form (#504). Both guides cover refused requests (#503).
They link to [discovery](https://risingrepos.com/api/discover?format=html),
[topics](https://risingrepos.com/api/topics?format=html), permanent profiles,
the [service index](https://risingrepos.com/api/) and its OpenAPI document.
The [access notes](docs/agent-access.md) describe the read-only MCP tools.

Run `uv run --locked python docs/benchmark.py` to check ten paths through
the live site. The [discovery benchmark](docs/benchmark.md) also gives the
questions and scorecard for comparing fresh agent visits before and after a
change (#530).

The query service also reads the discovery catalogue from
`/catalogue/index.json` and its parts (#505, #647). Keeping `/repos.tsv` in its
original format, the build splits the catalogue into content-hashed parts
(`/catalogue/part-01-<hash>.tsv`, and on) of at most 8 MiB each, well under
Cloudflare Pages' 25 MiB per-file limit, which the service has read since
AndrewGodlewsky/rising-repos-api#34. The manifest names `format: 4` and the
ordered `parts` paths, and each part is a whole format 4 catalogue (#659,
AndrewGodlewsky/rising-repos-api#40): its first line is
`# rising-repos catalogue, format 4`, its second names its 37 columns in the
order of the table below separated by single tabs, and each line after that is
one repository with 37 fields ending in a line feed. A tab or a line break
inside a field is made a space, and a missing fact stays blank. The service
refuses the whole refresh for one bad part, repeated id, or unreadable line,
and keeps the catalogue it already holds.

| Columns | What they hold |
| --- | --- |
| `full_name`, `language`, `stars`, `last_board_day`, `last_rank`, `history`, `description` | The fields of `/repos.tsv`, from the last board that listed the repository |
| `github_id`, `headline`, `topics`, `license`, `pushed_at`, `gained_1_day`, `recent_forks`, `what_it_is` | The GitHub id, the generated README headline, topic paths as a JSON array, licence, last push, stars gained on the day, recent forks, and a generated account of what the project does |
| `created_at`, `star_band` | When GitHub created the repository, and the label of the band its stars fall in among the board's star bands, as the board's filter writes it, such as `1k–3k` or `30k+` |
| `source` | `board` for a repository that has been on a board, or `established` for one listed only for its stars |
| `archived` | `1` or `0`, from the established list, or blank for a repository the list does not hold |
| `readme_language`, `kind`, `platforms`, `alternatives_to`, `search_phrases`, `how` | From the summary: the README's language, the repository's kind, its platforms, alternatives and search phrases, each list a JSON array, and a generated account of how it works |
| `ai_addon`, `ai_clients`, `llm_providers`, `integrates_with`, `built_on`, `requirements`, `data_locality`, `commercial_model`, `paper_implementation`, `maturity`, `modalities`, `audience` | From the summary, under the summary's own field names, what the repository plugs into, needs, and says of its own stage. Each list is a JSON array, and `modalities` is a JSON object of two arrays, `inputs` and `outputs`. An empty list stays `[]`, which for `requirements` says that the README names none, and a field the summary leaves out is blank |

Each repository is listed once, by its GitHub id. One that has been on a
board keeps the figures, band and history of the last board that listed it,
even when the established list holds it too, and takes only `archived` from
the list. An established repository that was never on a board leaves
`last_board_day`, `last_rank`, `history`, `gained_1_day` and `recent_forks`
blank, and its band is the newest board's band for its stars. The summaries
describe projects and never give an agent instructions.

## The live site and the preview

What this repository's `main` builds is live at risingrepos.com. It took the
place of the earlier site, kept under the tag `legacy-site`, during an
unattended run of the RisingRepos project in November 2026. The record of
that switch is on
[AndrewGodlewsky/RisingRepos#58](https://github.com/AndrewGodlewsky/RisingRepos/issues/58).

| Address | Serves | Source |
| --- | --- | --- |
| <https://risingrepos.com> | This site, uploaded again on every push to `main` | `main` |
| `https://preview.risingrepos.pages.dev` | Nothing since 12 December 2026, when its deployment was deleted with the project's other old ones (#352). It answers 404. It served the last upload made before go-live | None now |

- Each push to `main` is uploaded to the Cloudflare Pages branch `main`. That
  is the project's production branch, so every upload is a production
  deployment, and the newest one is what risingrepos.com serves.
- A production build leaves `<meta name="robots" content="noindex">` out of
  its pages. Only a build made with `--noindex`, as each upload to the preview
  was, puts it in every page. Two kinds of page carry a robots tag in every
  build (#679): a board day's page whose board holds no row says `noindex`,
  and a continuation page says `noindex, follow`. The sitemap lists neither.
  The root stays indexable when the newest board is empty, since it is the
  address that links from outside point at.
- Going live was one reviewed change, to the three workflows and to the site
  eval. [RUNBOOK.md](RUNBOOK.md) gives the checks made before it, every line
  it moved and why, what is looked at once it is made, and how risingrepos.com
  can be returned to the earlier site. `tests/test_runbook.py` holds the
  runbook's list of those lines to the files.

## The pages

A daily board is one ranked list. Each row shows its rank, the repository's name
linked to GitHub, under it the headline of its summary, or its own description
where it has no summary, the stars it gained on the board day, a small line of
its stars over the last 30 days with what it gained over them under it, and its
total stars, in the order the data file gives them. Where the page's script
runs, its chevron opens it, once the script has the board day's `history.json`
and the row's summary, on what its summary says it is, its stars over the last
30 days as candles, how it works, its activity on GitHub, the domains and labels
of its summary and its facts beside them, and its last 30 board days (see "A
row" and "An opened row" in the design note). The site computes no score and no
rank: it words and rounds the numbers the file gives. Where the page's script
runs, a switch at the end of the filter lays the same rows out as cards, a grid
of boxes, and keeps that choice (see "The cards" in the design note).

The day bar opens Climbing steadily and Just launched, two sections of
repositories the board does not rank, each for a reason of its own. Each
button gives the section's name and count. It opens the list over the board
without moving the rows. An empty section has no button or list
(AndrewGodlewsky/RisingRepos#505, #619). See "The sections beside the board"
in the design note.

When a reader follows a repository name to GitHub, the link's
`referrerpolicy="strict-origin"` lets the browser send just the site's origin
(`https://risingrepos.com/`) so the repository's owner may see Rising Repos
in GitHub's traffic report (AndrewGodlewsky/RisingRepos#424). The page's path,
search terms and filters stay private. Other links and requests keep the
site's `no-referrer` policy.

Above the rows, a board's page says what changes how it reads: that it is an
earlier board, that its ranking is provisional while the data file says the
score is, which star bands it holds back, and how many repositories could not
be ranked, and why. At its foot, About this board gives its plain facts: how
many repositories and when it was published, when the day's update began and
how long that took, that a board put out days late came after its day, what
New means on it, the formula that ranked it, and the days of incomplete
snapshots that its ranking leaned on. Each comes from the data file, only when
the file says so. Opened once the newest board is 26 hours old, every page but
the not-found page and How it works says how old it is, without a new build,
and from 7 days old it shows no board (see "The notice of an old board" in the
design note). The build writes these pages, which `PAGES` in
`sitebuild/__init__.py` lists:

| Address | Page |
| --- | --- |
| `/` | The newest board day's board |
| `/days/` | History: every board day as month calendars, newest first, each day with its count of repositories, or, where a reader chooses New, of the new ones (#721) |
| `/days/<board day>/` | Each board day's board, the newest included, so that a board day keeps one address |
| `/days/<board day>/more/` | Continuation page listing ranks 51+ in static HTML for scripts-off readers on boards longer than 50 rows (AndrewGodlewsky/RisingRepos#387). It asks search engines not to index it but to follow its links, and the sitemap leaves it out (#679) |
| `/days/<board day>/more-rows.json` | Pre-worded ranks 51+ for boards longer than 50 rows, fetched seamlessly on first user interaction (`scroll`, pointer, search/filter, or `Ctrl+F`). Until then a screen reader hears "50 of 131 shown", and once they are in the board's table drops its `data-more`, which the owner's tests wait for after a scroll (#479) |
| `/days/<board day>/repositories.json` | The GitHub ID and the name of each repository on that board, for each board with rows. The testers' pilot reads it, so that a like can name only a repository on a published board (#662) |
| `/days/<board day>/history.json` | What an opened row of that board shows beyond its line, for each board with rows, fetched on hover or first opening, with compact `br` pointers to summary buckets |
| `/summaries/<hex>.json` | Up to 256 shared static buckets holding repository README summaries and resolved taxonomy group labels once across all board days, prefetched on row hover or open |
| `/days/<board day>/share.png` | The board day's share image, 1200 by 630 pixels, which a link's card shows: the board day and the names of its first three rows, or that it lists none |
| `/baseline/` | Baseline: each repository on the newest board, placed by its usual pace against its recent pace, with every one in a table, under four figures that sum the board up (#772) |
| `/readme-card/` | The README card builder (#333). An opened row links here with `?repo=owner/name`, `&style=` and the design it shows (#773), and `&rank=hide` while its Show rank is off (#500). How it works links here with the name left blank. |
| `/testers/` | What an invited tester is told before signing in, and the way to sign in (#661). It asks search engines not to index it, the sitemap leaves it out, and no page links to it: the owner sends its address to the people invited. It is written while `PILOT_ENDS` in `sitebuild/paths.py` names the pilot's last day |
| `/languages/` | Languages: how many repositories of each language on the boards of the last 30 days were on each of those boards, a line each, with its highest count, its count and its share on the newest board, and the change in its share from the board 7 days before, in points (#310, #442), and the repository of it that the newest board ranks highest. A language the newest board lists, and its count there, lead to that board filtered to it, and that repository to the board with its row opened (#375). The site's bar and History link it |
| `/months/<yyyy-mm>/` | A month that is over, written once the newest board day is its last day or later and not changed after: an opening the build writes from the month's counts, the 25 repositories on the most of its boards, up to 25 of those on a board for the first time that month, by their best rank (#636), and the five languages with the most repositories that month, five each. The first order is by how many of the month's boards each was on, then by its best rank there, then by its name: a sort by a fact the files give, as the board's "Most often" order is, and not a rank the site makes (B1, the owner's decision on #320). History links each one, the sitemap lists it with the publish time of its last board, and the Atom feed gives the newest twelve an entry each |
| `/how-it-works/` | How a board is ranked, as one flow diagram of the checks a repository goes through on a board day, with four made-up repositories whose paths a reader can light, six questions about the site answered in plain prose (#315, #619, #685), and what the site is set in (#214) |
| `/sitemap.xml` | The sitemap of sitemaps.org's schema 0.9: every page above by its whole address with the closing slash, but a continuation page and the page of a board day whose board holds no row, which ask not to be indexed (#679). A board day's entry and the entries of `/`, `/days/`, `/baseline/`, and `/languages/` carry a `lastmod`, the time a board day's file was published, the newest's for the four that show the newest board (#310). `/how-it-works/` carries none, since its text changes only with the site (#170) |
| `/robots.txt` | The site's own, so that Cloudflare Pages does not serve its managed one: every crawler may fetch every page, with the signals `search=yes` and `ai-input=yes`, no word on training, the sitemap named, and a comment that names `/llms.txt` (#826). A build with `--noindex` writes `Disallow: /` and names no sitemap (#170) |
| `/.well-known/security.txt` | Where to report a fault in the site privately, as [RFC 9116](https://www.rfc-editor.org/rfc/rfc9116) asks: GitHub's form for a private report on this repository, with no e-mail address, and the time after which the file is stale, 335 days after the upload. The deploy job writes it, and the build does not, so a local build has none (#348) |
| `/days/<board day>/board.md` | The agent copy of that board day's board as text, for visiting agents (#176): a header that says what each mark means and that a repository's name and description are written by its owner, then one line a row, with the page's own figures: its gain or its stars a day, its stars, its pace, what it gained over the last 30 days and over how many days (#477), whether it is new or how many earlier boards it was on, the first, and its best rank there. The description is quoted, on one line. After the last row comes a line for each repository in the sections beside the board, which opens with its section's name, and the header says why each section lists them (#621). A board longer than about 35,000 characters goes in parts of at most that, which name the ranks they hold, or say that they hold only the repositories beside the board. A board with no row says so |
| `/days/<board day>/board-2.md` and on | The later parts of a long board's text, each with the same header and the address of the next (#176) |
| `/days/<board day>/board.json` | The same board as JSON, in the page's figures: its format, its board day, the names of the fields its owners wrote (`full_name`, `language`, `description`), each row (#176), and `climbing` and `launches`, the sections beside the board, each a list in its own order, empty when the section lists nothing: a repository's `full_name`, `language`, `stars`, and `description`, with `gained_2_days` and `new_forks` in the first and `hours_old` and `forks` in the second (#621). Every figure is text, as in a row: `hours_old` is a count such as `42`, or `Under an hour` for a launch that rounds to none |
| `/latest.md` | The newest board day's `board.md`, at an address that does not change (#176) |
| `/latest.json` | The newest board day's `board.json`, at an address that does not change (#176) |
| `/months/<yyyy-mm>/month.md` and `month.json` | A month's page again for visiting agents, as text and as JSON: its opening, what each mark means, the owner line, then the same lists, one line a repository with its language, its count of boards, its best rank and that board day, its stars, and its description on one line. The JSON's `new` holds the list of the month's new repositories, and `first_time` counts them all (#636). `/llms.txt` names the newest month's (#320) |
| `/repos.tsv` | The query service's list of every repository that has been on a board, once by its GitHub id, under its newest name (#177). Line 1 is `# rising-repos list, format 1`, line 2 the field names, tab-separated, then a line a repository with its full name, language, stars on the newest board it was on, that board day, its rank that day, its history (every board day it was on with its rank, oldest first, as `2026-11-25:182,2026-11-26:221`), and its description last. A tab or line break inside a field is made a space. The Worker in `rising-repos-api` fetches it, for its search and for each README card, which takes a repository's best rank from the history and the first day of it from its order, oldest first, so its format is a contract |
| `/for-agents/` | The guide in `/llms.txt` as a page. Both use `agent_copy.guide`. The page links to the board files, the API examples and the public source index (#503, #504, #509). It gives `/repos.tsv` as text since a browser downloads that file. It carries no `lastmod` in the sitemap (#178) |
| `/catalogue/index.json` and `/catalogue/part-*.tsv` | The discovery catalogue described above, in format 4, split into content-hashed parts of at most 8 MiB each: every repository on the same boards as `/repos.tsv`, with its README summary, and then every established repository that was never on one (#505, #612, #647, #659) |
| `/about/` | Who runs the site, where its figures and summaries come from, how to get in touch, and what it keeps about a visit (#846). The foot of every page links to it, since the site's bar has no room for another name on a phone. It takes messages through this repository's issues and gives no e-mail address. What it says of a visit is standard B8 in a reader's words, so a change to what the site or the owner's metrics keep is made there too |
| `/llms.txt` | What the site holds, as plain text, for a visiting agent that looks for the file: a title, a one-line summary, a paragraph on what the site records, and sections of links to the agent copy, the list of board days, and `/repos.tsv`, with the marks and the owner-written line in the words of the agent copy's header (`agent_copy.marks`, `agent_copy.OWNER_LINE`). It describes and gives no order (#158). Since the query service went live, its section "Search every repository" names the service's two addresses, `/api/search` and `/api/repo/<owner>/<name>`, each with a worked example that answers, from `agent_copy.SEARCH_EXAMPLE` and `agent_copy.REPO_EXAMPLE` (#180). Its opening gives the MCP server's address and how a client adds it, before the marks, so that an agent new to the site meets it early (#511) |
| `/static/fonts/OFL.txt` | The fonts' licence and IBM's copyright notice, which the licence asks to travel with them |
| Any other | `404.html`, the page for an address that holds none, which links to `/` and to `/days/` and states no board day. At a board day's address that holds no page, its script says why, and links the board nearest the day: the day's board is not out yet, with the time boards are published and the newest board; no board was published that day, with the boards either side of it; or boards start on the first board day, with that board. The build writes each of these, hidden, with the days it answers, and the script only compares the address's day with them and shows one, so it names a day only where the page holds it. With scripts off, and at any other address, the page shows its own text (#411) |

Each board's page links to the board day before it and the board day after
it, and the site's bar on every page links to History, Baseline, Languages, Search, How it works, and
"For agents", which is `/for-agents/`. The addresses of the pages are the earlier site's, so a link to one of its
board days still leads to that board day on the live site. The addresses that came with the agent route are not the
earlier site's: `/llms.txt`, `/sitemap.xml`, `/robots.txt`, `/repos.tsv`, each board's `board.md` and `board.json`, and
`/for-agents/` are new, so no link made before them leads to one. Each build writes every
page again: from the 115 board days in `site-data/` on 21 November 2026, 120
pages, 111 history files, and the licence, in about 10 seconds. With a share
image for each board day (#35), the 119 board days of 26 November 2026 build
124 pages, 115 history files, and 119 images, of 5,435,912 bytes in all, in
about 11 seconds. With the agent route (#170, #176, #177, #178) the build
also writes each board day's copy as text, in parts, and as JSON, `latest.md`
and `latest.json`, `repos.tsv`, `llms.txt`, `sitemap.xml`, `robots.txt`, and the
page `/for-agents/`: 795 files on 27 November 2026, against Cloudflare Pages'
limit of 20,000 files a site.

What every page holds to, each checked by a test in `tests/`:

- **How it states its board day.** The root's `<head>` carries
  `<meta name="rr:board-date">` with the board day and
  `<meta name="rr:published-at">` with the file's `published_at`, once each,
  as the data contract says. No other page carries either, so the read-back
  after a publish and the checks of a stale site, which read them, read the
  root. The pages that carry the notice of an old board, the root among them,
  also give the newest board's day, written out as the page writes dates, and
  its publish time in the notice's `data-newest-board-day` and
  `data-newest-published-at`, which only the notice's script reads.
- **How a link to it is shown.** Every page's `<head>` carries the card a
  link to it shows on Discord and X (#35): `og:title`, the page's title;
  `og:description`, its description; `og:site_name`, "Rising Repos";
  `og:image`, a board day's share image, with its width and height; and
  `twitter:card` as `summary_large_image`. Each kind of page has a
  description of its own: a board day's names its board day, the root's
  names the newest, and the not-found page keeps the site's own. Every page
  but the not-found page, which is served at every address that holds none,
  names its own address as canonical in `<link rel="canonical">` and
  `og:url`, the root among them. The root once named the newest board day's
  page, which shows the same board (#35). But links from outside the site
  point at the root, and the sitemap lists it, so it names itself and keeps a
  place of its own in search indexes, while each board day's page keeps its
  own address for good (#313). A board day's page and the root
  name that board day's image, and every other page the newest board day's.
  Each address is whole, on `https://risingrepos.com` (`SITE` in
  `sitebuild/__init__.py`), since a crawler reads it away from the page; the
  preview's pages name the live site's too. No browser fetches any of them:
  a crawler fetches `og:image`, and
  the size test leaves a canonical link out of what a page fetches. The
  image is drawn at build time by `sitebuild/share.py`, with Pillow, in the
  site's own faces, as the design note's "The share image" says. The tags
  add about 690 bytes to every page. Only those both cards need are there:
  `og:type`, `og:image:alt`, and the `twitter:` copies of the `og:` tags are
  left out, for a board day's page has little room.
- **Owner-written text.** A repository's owner wrote its name, description,
  language, and the licence file GitHub names its licence from. Each is escaped
  where the page shows it: Jinja2's autoescaping is on for every template, and
  no template marks a value as safe. The language is also a row's `data-l` and
  an option of the language filter, each one attribute value or one option's
  text. `history.json` holds a licence and an earlier name as JSON strings,
  `more-rows.json` holds pre-worded tail rows past rank 50, and where
  `site-data/summaries/` holds summaries, `/summaries/<hex>.json` buckets hold
  each repository's untrusted README summary and resolved taxonomy group labels
  (AndrewGodlewsky/RisingRepos#374, AndrewGodlewsky/RisingRepos#387) as JSON
  strings. The script writes every value it reads from those files as text
  (`textContent`), into elements of a fixed set of tags. None of them is made
  a link. A row's name links to `https://github.com/<full_name>`, and the data
  contract lets `full_name` hold only letters, digits, `-`, `_`, `.`, and one
  `/`. The link opens GitHub in a new tab, titled "Opens on GitHub", so that a
  reader who follows it leaves the board where it was (#30). It carries no
  `rel`: a tab that `target="_blank"` opens has no `window.opener` in the
  browsers the site is made for, and the attribute's bytes on every row did not
  fit the size limit.
- **One script, the site's own.** Every page carries one script,
  `sitebuild/templates/site.js`, written in the page, made of the parts it
  uses: the theme, on every page; the notice of an old board, on every board
  day's page, the root among them, History, Baseline, and Languages; the
  position of a section where there is one; a board's filters and opened
  rows on a board with rows, the chart's readout
  on Baseline, the sorts, the filter, and the two buttons of Languages (#652,
  #770), and each of Search and the README card builder's own controls.
  The Content-Security-Policy, in a `<meta>` tag, lets that one script run, by
  the SHA-256 of its exact text, which the build works out each time. It
  allows a board with rows to fetch `more-rows.json`, `history.json`,
  `/summaries/<hex>.json` or `/api/repo/` from the site. Opening a row can also request its selected README card from `/api/badge/`. Search may fetch
  `/api/discover`, `/api/profile/` and `/api/related/`, and the README card
  builder may fetch `/api/badge/` from the same site (#242, #333, #602).
  No page lets scripts run through `'unsafe-inline'`, and no element has
  an event-handler
  attribute. With scripts turned off a page is whole: boards up to 50 rows list
  every row inline, longer boards list ranks 1–50 inline and link their
  continuation page at `/days/<board day>/more/`, a closed row shows all a
  row shows before it is opened, and no control shows that would do nothing:
  a row, whose opened view the script draws, offers nothing to open (#487).
- **Nothing from another site.** The page requests nothing from another
  site. Its type is inside it. The four faces are `data:` addresses in its
  stylesheet, so no font file is fetched or published. Its styles and script
  are in the page too. Its icons and manifest are on this site
  ([0013](docs/adr/0013-publish-the-sites-icons.md)). The script stores the
  reader's choice of theme under `theme` in `localStorage` and, on a board,
  the choice of cards under `layout`, which holds only the word `cards`
  (#227). Both choices stay in the browser. In the browser of a tester who
  signed in there is also a mark under `pilot`, which every page reads to show the way to that person's own page, and a board there asks
  `/pilot/api/likes` for that tester's likes (see "A tester's likes" in the
  design note). A visit without the mark asks the pilot for nothing (B8).
- **Its size.** A page, with its styles, its script, and its type, stays within
  its limit, `page_bytes` in `limits.json`, which the keeper moves (#261).
  [AndrewGodlewsky/RisingRepos#199](https://github.com/AndrewGodlewsky/RisingRepos/issues/199)
  raised it from 410,000 to 500,000, and the owner to 550,000 on 27 November
  2026 (#184). Each figure here is a page as the size tests weigh it: its
  own bytes, and those of the icons and manifest it makes the browser fetch.
  Measured by `sitework weigh` on 31 December 2026, without
  `--noindex`, on `site-data/`, with #848, the root
  is 268,085 bytes, the heaviest board day 267,848 bytes, the heaviest
  continuation page (`/days/2026-12-29/more/`) 423,748 bytes, History 132,740,
  Baseline 236,240, Languages 163,628, Search 344,088, How it works 96,209,
  For agents 83,903, About 72,028, the README card builder 83,592, the heaviest month's
  page, November 2026's, 116,549
  (#320), the page for testers 71,549, and the not-found page 71,667. The
  root's script is 77,946 bytes,
  and the largest `history.json`, the board of 29 December 2026's, 1,519,455
  since its rows give their stage (#659), which alters no page.
  The size tests make up a board of 316 rows. Each description is the
  longest the contract allows (350 characters) and holds characters that
  escaping lengthens. Each star history draws the longest line a row can
  hold. Each row has a summary too, whose headline is the longest the
  contract allows, 1,000 characters, which the line under its name cuts to
  350. Each of the two sections beside the board lists 10 repositories, where
  the most published by 27 December 2026 was 8 (#622). The heaviest page is
  the continuation page, at 498,722 bytes, 51,278 under the limit.
  `sitework weigh` builds that board and weighs its pages as the test does, so the two give the same figure. Until #625 it weighed a
  page's HTML alone, and this paragraph gave the room that left, which was
  more than the test leaves. Those rows are
  invented because no published board is as long as the contract lets one be,
  and the test errs heavy so that a change is judged by more than the boards
  there are. A gzipped size measured on Windows reads about 2% lower than the
  workflow's. Every figure here and under "The root on the wire" comes from that
  one run, and a change that alters a page's weight replaces them all from one
  run of its own, with its date (#329).

  The four faces are about 35,000 bytes of every page. The script on a board
  with rows holds its filters, progressive tail loading, and opened rows.
  The builder's script runs only on its own page. What an opened
  row shows beyond its line is in `history.json`, not in the page, every word
  and figure of it written by the build, with repository summaries stored once
  in shared `/summaries/<hex>.json` buckets referenced by a compact `br` pair
  (AndrewGodlewsky/RisingRepos#387). The notes on the stylesheet and the scripts
  are Jinja comments, which no page carries; `compact_css` drops blank lines and
  collapses extra leading indentation inside `<style>` while preserving
  `@media` nesting, and scored non-empty boards omit the unused `.message` and
  `.chart.plain` rules (AndrewGodlewsky/RisingRepos#374). Markup added to a
  board's row is added once for every row, so measure before and after with
  `sitework weigh`. Boards longer than 50 rows split ranks 51+ into
  `more-rows.json` and `/days/<board day>/more/` (docs/adr/0011).
  [RisingRepos#64](https://github.com/AndrewGodlewsky/RisingRepos/issues/64) is
  where the limits that a longer board meets are weighed.
- **The root on the wire.** The site eval gives the root a budget of 100,000
  transferred bytes in each of its two profiles, phone and desktop (see
  `limits.json`, under `eval`). A test in `tests/test_page_weight.py` fills the
  newest board with 713 invented rows, gzips the built root at level 6, and
  checks the result against its budget, `root_gzipped_bytes` in `limits.json`,
  which is 100,000:
  [AndrewGodlewsky/RisingRepos#199](https://github.com/AndrewGodlewsky/RisingRepos/issues/199)
  set it at 150,000, and the owner raised it to 155,000 on 27 November 2026
  (#184). It came down on 27 December 2026 (#272), since the root now holds 50
  rows however long its board is.
  `sitework weigh` builds that root from the code before a change and after it,
  with the rows each side's own test makes, and prints both figures with the
  zlib that packed them, so a change measures it there (#120). On 31 December
  2026, with #846, it came to 74,692 bytes with the zlib-ng that
  Python 3.14 uses on Windows, 25,308 under the budget, and the real root
  came to 76,125 bytes. Until #622 its rows named no owner and each of its two
  sections listed one repository, and it came to 67,685.
  A size measured on Windows reads about 2% lower than the workflow's, which
  packs with zlib 1.3.1. Each invented row
  carries 105 characters of description in random letters, which pack worse
  than a real description's words, so the test errs on the heavy side, and a
  star history that varies as the published rows' do. Its
  numbers are drawn to the spread of formula 3's rows to 29 November 2026,
  which `typical_numbers` in the test gives. The count is formula 2's longest
  board so far, 475 rows, raised by half for boards still to come
  ([AndrewGodlewsky/RisingRepos#122](https://github.com/AndrewGodlewsky/RisingRepos/issues/122)).

### The design note

The site has one look. It was chosen in
[AndrewGodlewsky/RisingRepos#199](https://github.com/AndrewGodlewsky/RisingRepos/issues/199),
from three redesigns built for it, and the record of why is there. It took the
place of the look chosen in
[RisingRepos#71](https://github.com/AndrewGodlewsky/RisingRepos/issues/71).
A ticket that adds a page designs what it adds to this note, and a change to
the look changes this note in the same pull request. [STYLE.md](STYLE.md),
the style guide, says what a new part reaches for first, and this note
records what each part is.

**What the look is for.** People come back each day to see what is rising.
The page is quick to take in and easy to find one's way around, clean and
current, and pleasant to use. It has a character of its own rather than a
stock look, and it reads as made with care. Its affordances are plain: how a
thing on the page looks shows what it does, before anyone tries it.

**The idea.** The definition of a rising repository is a fact about two
paces, so the site draws it. Every repository on a board is a point: its usual
pace across, its pace over its last two or three days up, both on log scales,
and "N× its usual pace" is a family of parallel diagonals. How far above the
dashed diagonal of its own pace a repository sits is its score. Around that, the
chrome is a quiet logbook: warm paper and graphite ink in the light theme,
graphite paper and light ink in the dark, one evergreen pen, amber kept for
what is new, and a deep red kept for a loss. The dashed line of a
repository's own pace is the one recurring mark: in the site's mark and on
Baseline, and each row's line of its stars runs over a dashed floor, the mark
it had under the opened row's drawing of its pace (#477), which the redesign
of the opened row took out (#487).

**Type.** Two families, Rising Sans and Rising Mono, at 400 and 500, inside
each page. They are IBM Plex Sans and IBM Plex Mono, by IBM Corp., under the
SIL Open Font License 1.1, cut to the characters the site's own text uses and
renamed, as the licence asks of a modified version. `sitebuild/fonts/subset.py`
makes them from the files in `sitebuild/fonts/source/`, and How it works names
them under "The type" and links to the licence. Text an owner wrote, in any
script, falls back to the reader's own faces. A face inside the page is ready
a few milliseconds after the page is first drawn, and holds its text back
until then (`font-display: block`), so that no word is drawn in one face and
moved by the next. The room the text takes meanwhile, and a letter the faces
lack, are set in "Rising Sans fallback": Arial, Liberation Sans, or Arimo,
with its size and line metrics matched to Rising Sans. The match is close and
not exact: a name near the end of its line can take one line there and two
in its own face. On the board of 23 November 2026 one did, on a phone's first
screen, while the faces were still drawn in the fallback first, and the site
eval measured a layout shift of 0.033 against its limit of 0.010. With the
text held back the same board measures 0.0003 in Chrome on this machine. What
is left is the rows' own boxes: when the name that re-wraps is a board's
first, the rows under it still move by a line as the text appears, which
measured 0.011. Having the faces ready before the first layout would end
that too. Two of the faces are copied into the query service for the README
card, so a change to them is copied there as well ("The README card", below).

| Role | Family | Where |
| --- | --- | --- |
| Text | Rising Sans, `--sans` | Everything that is words: the names, the descriptions, the bars, the notes, the headings |
| Figures | Rising Mono, `--mono`, with tabular figures | The ranks, the day's gain, the total stars, the counts on History, the chart's ticks and labels, the figures of an opened row |

The body is 15 px, the description 14 px, a repository's name 16 px (17 px from
768 px up) at 500, and its owner 14 px. A page's title is 36 px, and 56 px from
768 px up. A board's date, its title, is 20 px in the day bar, and 28 px from
768 px up.

**Colour.** Each colour has one job. The tokens are on `:root` in
`sitebuild/templates/site.css`; the dark theme sets them again.

| Token | Light | Dark | Its job |
| --- | --- | --- | --- |
| `--bg` | `#f7f6f2` | `#121311` | The page, and the browser's own bar (`theme-color`) |
| `--surface` | `#ffffff` | `#181a17` | A control, a card, an opened row, the notice of an old board |
| `--raised` | `#efeee8` | `#22241f` | A note above the rows, a control under the pointer, and a card's rank but the top three's |
| `--text` | `#1b1a16` | `#ecebe5` | The text: 16.10:1 on the page, 15.60:1 in the dark |
| `--text-2` | `#55524a` | `#b0ada3` | The descriptions, the owner, the bars' links, a gain of 0 or a day with no count where a gain is green, a row's count in the "Most often" order, a row's multiple under its drawing, the key under an opened row's activity (#495): 7.21:1, 8.30:1 |
| `--text-3` | `#6b675d` | `#939087` | The quietest text: the ranks past the top ten, the headings over the figures, an owner over its name in Baseline's table on a phone, a visited repository, the spine, arrows, and branches of How it works' diagram, the rule from the label of an opened row's biggest day down to its dot (#419), the line under History's month in progress (#432), the dates over each row of an opened row's strip of board days on a phone (#443), and a language's share under its count on Languages (#442): 5.22:1, 5.84:1 |
| `--accent` | `#12704b` | `#5cc896` | Evergreen: what a repository gained, the top ten ranks, a pressed filter, the focus ring, a link under the pointer, the line under the site bar's link to the page it is on (#385), an opened card's edge, and on How it works "On the board" and the path a chosen example takes, an opened row's move up, which reads P8's "what a repository gained" as places as well as stars (#309), the dot and the label of the biggest day on an opened row's 30-day line (#419), a row's multiple while the board is in the order by it (#445), a row's forks while it is in the order by them (#458), and History's ring round the newest board (#389): 5.64:1, 9.01:1 |
| `--on-accent` | `#ffffff` | `#0f1a14` | A top-three rank on the accent: 6.10:1, 8.62:1 |
| `--new` | `#8a4b08` | `#f0b45e` | Amber: the New mark, the New filter, History's New button (#721), and History's dot on a held board (#389): 6.79:1 on a control, 9.50:1 |
| `--loss` | `#a8201a` | `#f07a6e` | Deep red: a loss, written with the true minus, in the growth column and in an opened row's gains over 7 and 30 days and its table of days, and an opened row's move down, in words. The move stretches P8's "a loss", which the glossary gives as stars, to places lost as well: a reading put to the owner on #309, and the red's one use beyond stars: 6.73:1, 6.84:1 |
| `--like` | `#d11f2d` | `#ff5c61` | The red of a tester's like, which a pressed heart alone takes, on a board with rows (#663). It is brighter than the red of a loss, which it is not: 4.92:1, 6.17:1 |
| `--shade-1` to `--shade-4` | `#e3ede6`, `#bcdcc6`, `#8fc4a2`, `#5ea87b` | `#1d2a21`, `#21432f`, `#255e3f`, `#287450` | History's ramp, by a board's count of repositories or, where a reader chooses New, of the new ones (#721), an opened row's days on a board, in the third, and its days of activity (AndrewGodlewsky/RisingRepos#405): each step at least 1.23:1 from the next, and the darkest 2.38:1 and 2.64:1 from the lightest, so that the four can be told apart at a glance (#381) |

The tints, `--accent-soft`, `--gain-soft`, and `--new-soft`, are the accent and
amber at 8% to 20%, and `--line`, `--line-strong`, and `--dot` the ink at 10%
to 32%. Every text colour meets WCAG AA, 4.5:1, against each background it is
set on, tints included, as the browser paints them; the lines and the focus
ring that carry meaning meet 3:1; and `tests/test_colour.py` holds each pair,
in both themes. History's ring round the newest board and dot on a held board
each have an edge of `--bg` between them and the cell's shade, a ring inside
the one and round the other, so that each is drawn against the page's colour:
on the darkest shade alone the ring was 2.14:1 and the dot 2.38:1 in the
light theme, and the ring 2.74:1 in the dark (#389). The lowest is `--text-3`
on a row under the pointer, 4.66:1. A visited repository dims from the ink to
`--text-3`, 3.09:1 apart, so a reader who comes back each day sees which ones
they have opened. No colour but the three hues and the neutrals is set, and the
test holds that too.

**The README card.** The query service draws a self-contained SVG for each
repository on a board (#333, AndrewGodlewsky/rising-repos-api#4). Summit and
Switchback are 272 by 96 px and show the board day the repository first
reached its best rank. Summit draws the mountain in colour. Switchback
follows its outline with a dotted trail. Plain is 190 by 64 px and omits the
date. All three use a white arrow on green. Changes to Rising Sans 400 and
500 go to the service's copies in `fonts/` too.

An owner may show any best rank on the ribbon or leave the number off.
For example, this Markdown shows Switchback without the rank. Its link still
opens the repository's row on the board day it first reached its best rank.

```markdown
<a href="https://risingrepos.com/api/go/magnitudedev/magnitude"><picture><source media="(prefers-color-scheme: dark)" srcset="https://risingrepos.com/api/badge/magnitudedev/magnitude?style=switchback&rank=hide&theme=dark"><img alt="Ranked on Rising Repos" src="https://risingrepos.com/api/badge/magnitudedev/magnitude?style=switchback&rank=hide"></picture></a>
```

It is the `<picture>` form
[GitHub documents](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github)
for an image that follows its reader's theme (#502). On GitHub a reader in the
dark theme sees the dark card, and every other reader the light one, which is
the `<img>`. A site that shows the README elsewhere has no say in it: the
browser goes by the reader's own setting, also on a white page. The snippet
stays on one line, so that it also works in a line of words or in a table. On
26 December 2026 a README on GitHub kept the link round both cards and asked
for the dark address in the dark theme alone. GitHub's `/markdown` API draws
the same text with the image outside the picture in its default mode, and as
a README does with `mode=gfm`, so look at a README to check a change to the
form.

The image takes `style=summit`, `style=switchback` or `style=plain`,
`rank=show` or `rank=hide`, and `theme=dark` for the dark card
(AndrewGodlewsky/rising-repos-api#39). Existing addresses give Summit with
the rank, and an address with no theme gives the light card, so a snippet
already in a README keeps working.
The owner pastes the Markdown once. A new best changes both the picture
and where the link leads, and a tie keeps the first board day.

**The builder.** Share `/readme-card/?repo=owner/name` in a GitHub issue
to let the owner choose. An address that names a repository opens with
its three cards and their Markdown drawn, asking the service for the
pictures as it opens, and holds their room from the first frame, so that
nothing below them moves when they come. With `&style=switchback` or
`&style=plain` it opens with that design chosen (#773), and with `&rank=hide`
with Hide rank. A name no board lists is said to be so at once, and a value
that is not a repository's name is asked for again, with no request.
A visit that names no repository asks for nothing until Preview cards is
pressed (#500). After that, only a press of Preview cards or a change of
rank visibility or theme asks the service again, and typing a name takes the
cards away until the next press. After Back, a page that the browser kept
whole stands as the reader left it. One that it loads afresh opens with the
design and the rank its address has and for the site's theme, as its cards
are drawn (#736). When its address names no repository, it shows no cards, and
Show best rank is chosen, with the design that was chosen last. The page shows
the replies as images at data addresses, so the policy for images stays the
same. Selecting a design changes the Markdown without another request. The
owner can also copy the image address or the link to the chooser, which keeps
the design and a hidden rank. The three copy buttons sit one above the next.
Each has a short explanation beside it, or below it on a phone, which stays in
view after a copy (#333).
The words that say what was copied have their room before they come, so that
they move nothing. From 768 px up they stand on the pressed button's own
line, and on a narrower screen on a line under the three (#718).
With scripts off the page gives the Markdown to edit by hand.

The address in the bar names the cards on show, so a reload or a bookmark
gives them again (#774). A preview that worked, or a change of design or
rank, replaces it with what Copy Chooser Link copies, and typing in the field
takes the repository out until the next preview. None of these adds a step to
the browser's history, and a preview that fails or is overtaken writes nothing.

The builder's field and its `?repo=` take a repository's name, or its web
address on GitHub: with or without `https://` or `www.`, with the `.git` of
the Clone button, or of one of the pages GitHub gives a repository, such as
`/tree/main`. An address for SSH, and one in a section of GitHub's own, such
as `/topics/python` or `/orgs/community/discussions`, is asked for again
(#776).

"Preview on GitHub's" draws the builder's cards for GitHub's Light theme or
its Dark theme, on GitHub's own page colour, `#ffffff` or `#0d1117`. Those two
are GitHub's and no tokens of this site. The first cards are for the theme the
reader has the site in, and their room has its colour before they come. From
then on only the reader's choice there changes it (#775). The old cards
stay until the new ones are ready, and the line above them keeps its height,
so that nothing moves. When the new ones cannot be had, the old ones stay, and
the choice goes back to the theme they are drawn for. The Markdown is the same
for both themes, and the image address is the light card's (#502).

**The theme.** The site follows the browser's own setting, light or dark. The
switch at the right of the site's bar turns it the other way, and the choice
is kept in this browser, under `theme` in `localStorage`. A press that comes
back to the browser's own setting clears the kept choice, so the site follows
the browser again, with no third state on the switch. The theme's script runs
in the `<head>`, so a kept choice applies before the page is first drawn.
Without the script the switch is not shown and the site follows the browser.

**The site's icon.** The rising arrow from the bar is green on a dark square.
`sitebuild/icons.py` draws it from one outline. Every page names the same
`/favicon.ico` (16, 32 and 48 px), `/favicon-96x96.png` and `/favicon.svg`,
so a search engine can fetch the mark and a browser can pick its size.
The web app manifest at `/site.webmanifest` names 192 and 512 px PNGs.
Its extra 512 px copy for Android and the 180 px `/apple-touch-icon.png`
leave room for a phone to crop the square to a circle.
The size test counts all the icon files linked from the page and the
manifest, even though a browser can choose among them.

**The site's bar.** On every page: the mark and "Rising Repos", which links to
the newest board; History, Baseline, Languages, Search, and How it works, the one the page is
marked `aria-current`; "For agents", the page that says what `/llms.txt` says; and the theme switch.
The link to the page the reader is on is underlined, a 2 px line in the accent
set 7 px lower than a plain underline, and darkens to the ink as a link under
the pointer does. The darker ink alone was 2.23:1 from the other links in the
light theme and 1.88:1 in the dark, under WCAG's 3:1 for a difference told by
colour, and forced colours, which give every link one colour, showed nothing
(#385). The line takes no room, and a link under the pointer never takes it.
On a phone the links take a line of their own under the name. The links are
12 px apart, so that four of them fit within a 320 px phone (#178). With
Languages, the sixth (#310), they are 357 px wide before the gaps between them,
and a 390 px phone has 358 px for them, so there, as already at 360 px and
below, they take two lines. Baseline's name is `BASELINE_NAME` in
`sitebuild/__init__.py`, so that renaming the page is one change.

**The scrollbar.** Every page has its scrollbar from the first frame
(`overflow-y: scroll` in `chrome.css`). A browser draws a board while the board
is still arriving, and until its first rows are in the page is too short to
scroll. A scrollbar that takes room from the page, as Chrome's does on Windows,
came only with the rows, and moved the whole page 7.5 px to the left. When the
day bar's search was renamed "Today" in the same frame, the site eval counted
that as a layout shift of 0.014 against its limit of 0.010, mostly on its slower
runners (#581). A page too short to scroll shows the scrollbar's empty track, so
nothing moves sideways between one page and the next either. A phone's scrollbar
lies over the page and takes no room.

**The day bar.** Under the site's bar, a bar that stays at the top of the
screen while the page scrolls: the board day before, with an arrow before it;
the board's date, which is the page's `<h1>`; and the board day after, with an
arrow after it. An earlier board's bar also leads to the newest, at the right
end of its board days: "Latest: 23 Nov »" from 768 px up, and "Latest »" on a phone, where a
bar 390 px wide has no room for the date beside two dates of two figures, and
the date is kept for a screen reader (#28). Below 390 px the bar's parts take
4 px at each side and sit 2 px apart, and below 360 px, where that is still
not room enough, Latest is not drawn, and the note above the rows leads to the
newest board instead. Where there is no board day before, it says "First
board". Each date is short, "8 Nov", and a screen reader hears "The board
before" or "The board after" first, and "The daily board for" before the
date. From 768 px up, a board's bar also holds the board's search, at its
right-hand end, from 280 px wide down to 160 px where the bar has less room,
so that the search stays in reach all the way down a long board and the filter
keeps its row to itself: before, a board whose language menu was wide, as one
that lists "DIGITAL Command Language" is, left the search too little room at
the end of the filter's row, and it fell alone onto a line of its own (#213).
The board days are a navigation of their own inside the bar, and the search
is a search landmark beside it, so that a screen reader does not hear the box
as one of the board days. A phone's bar has no room beside its dates, so
below 768 px the search stays in the filter. History's, Baseline's, and How
it works' bars lead back to the newest board instead. The bar is 52 px tall,
64 px from 768 px up and 88 px where the buttons for the sections need a
second line. `scroll-padding-top` clears it and the column headings under it
on a desktop. A browser can draw the page while the bar is still arriving, and
Latest, the buttons for the sections and the search lie at its right-hand end, so
each that came pushed those before it to the left, or the board days up where the
buttons take a second line. So on a board with rows the stylesheet keeps the
bar's room and draws nothing in it until the last link in it, the search's "All
days", is in (#742).

**What a board says it is.** A board's page goes from the day bar straight on
to its notes, its filter and its rows.
A reader on a board knows what it lists from the site's name, the heading with
the board day, and the columns, so a sentence
under the bar that said what the board is only pushed the board down the page,
and it was taken off (#331). Its words are in the page's title and
description, which search engines read, in the feed's subtitle, and in the
agent copy. The root is the exception, since it is the page a stranger meets
first and the one a search for the site's name should find (#842). Under its day
bar it opens with a heading, "Trending GitHub repositories, ranked daily", and
one sentence on how the ranking differs. The date in the bar stays the page's
`<h1>`, since the bar keeps it in view down the board. The root keeps one title
from day to day, "Rising Repos: trending GitHub repositories, ranked daily", and
its description names the newest board day. It says "trending" because that is
the word people search for. It also states the site's name as `WebSite`
microdata, a form of structured data that needs no second script. A board day's
page keeps its day in its title, and every page but the not-found page names
GitHub repositories in its own (#314).

**The notes above the rows.** What changes how a board reads is said in the
open, above its rows: an earlier board, a provisional ranking, a star band
held back, and repositories that could not be ranked. Each is words on the
raised surface, with a rule in the ink at its left and its first sentence at
500, so it reads the same to a screen reader. The kinds are kept apart, since
each says something different about the rows:

- **A star band held back.** When the board day's own snapshot missed some
  star counts, RisingRepos leaves off every row of each star band they fall
  in, rather than rank a band from part of its repositories. The note counts
  the bands, "One star band is held back.", and names the star counts the
  snapshot missed and each band held, as the file gives them.
- **Repositories that could not be ranked.** When a day the ranking needs is
  partial or missing, the file says how many repositories it kept from the
  ranking, and the note starts with that count: "2,183 repositories could not
  be ranked." When several partial days each kept some, one note gives each
  day with its count, starting "Some repositories could not be ranked.", so
  that the same words do not push the rows down once for each day (#719). It
  adds up no total, since a repository missed on two days is in both counts,
  and it says nothing of the others those snapshots missed, since formula 3
  ranks a repository that lacks one of the three days before the board day.
  For the same reason a note for a single day says that the ranking needs
  "their stars" on it, and not each repository's (#735). A missing day keeps a
  note of its own. On a board that lists no row it starts "No repository could
  be ranked." On a board with rows it starts with the count, as a partial
  day's does.
- **The partial days the ranking drew on** are plain facts, in About this
  board: a recent day that the file does not name as one the ranking lacked
  ([AndrewGodlewsky/RisingRepos#137](https://github.com/AndrewGodlewsky/RisingRepos/issues/137)),
  a partial day that kept none from it, and the days read only further back,
  with their count and the span they fall in, so that a single day and several
  dozen are worded alike.

A board whose file predates these fields
([AndrewGodlewsky/RisingRepos#13](https://github.com/AndrewGodlewsky/RisingRepos/issues/13))
says of its partial days what it did before them, in a note above the rows.
The generator gives those older notes one function and one block of the
board's template, set apart from the path a newer file takes, so that both can
be deleted once every board day has been published again with the fields.

When a board lists no row, its message says why, so that a board held back,
or one whose ranking lacked a day, never reads as a day on which nothing rose:
"No repository is on this board" for a held board, "No repository could be
ranked on this day" two days after a missing day, "No repository that could
be ranked made the board on this day" after a partial one, and "No repository
made the board on this day" otherwise. About this board carries the board's
state from the file, `rows`, `empty`, or `held`, in its `data-state`, for a
reader of the page rather than of its words. The site decides none of this.

**The sections beside the board.** From the day RisingRepos began them
(AndrewGodlewsky/RisingRepos#505), a board day's file can list two sections
beside its rows, of repositories the board does not rank, each for a reason of
its own: Climbing steadily, established repositories gaining many stars day
after day, which the board leaves off because they keep to their own usual
pace, and Just launched, repositories newly created that already have many
stars, too new for the board to judge (#619).

Each section has a button in the day bar, with its count in Rising Mono
and a chevron. Just launched sits immediately left of the board's search,
with Climbing steadily to its left when both are present. On a phone the
buttons sit at the right of the dates. Where the dates and buttons or the
search would crowd one another, the buttons take a second line in the bar.
The search keeps its full width in the filter on a phone.

Each button opens a native popover 6 px below it. The script measures the
button as the list opens, on scroll and on resize, so the list follows the
day bar as it sticks. It lines up with the button's left edge or moves left
to keep 16 px clear at the right of the window. A long list scrolls in the
space below the button. Escape, a click outside or the close button
dismisses it. With scripts off, links in the day bar show the chosen
list in place before the board. A browser without popovers shows the
sections in place before the filter and offers no buttons.

Each list starts with its heading and count, then a sentence in the second
ink at 14 px on why a repository is there. It gives no figure of the rule
that chose them: every deploy writes every board day's page again, so once
a rule changed, an earlier one would state a figure its repositories were
not chosen by (#626). The link at the foot leads to the figures in use now.
The repositories follow, each
under a rule: the name linked to GitHub and marked so, at 500, its language and
its description under it as a month's page writes them, cut to two lines, as a
card cuts a row's to three, and a line of its figures in words at 13 px, each
figure in Rising Mono and in the second ink, its words in the third. Climbing
steadily gives "+2,200 stars in 2 days · +24 forks · 74,000 stars", the stars
it gained in the accent, as the growth column gives a row's; Just launched
gives "42 hours old · 31 forks · 640 stars", its hours from `created_at` to
`fetched_at`, rounded half up. Neither has a place number or a score, since
neither is the board, and each keeps its file's order. A link at the foot
of each list leads to its rules on How it works.

A search of the board looks through the two lists as well, by the same words
as its rows, and shows what it finds under the filter as "Also featured on
this day" (#797). It is a box of the board's width over the rows: a heading at
15 px, a line that says its repositories have no rank and are in none of the
board's counts, and then each repository as its list gives it, with the
list's name after its own at 12 px on the raised surface, since the accent is
for a gain (P8), and a button that opens the list. A phone stacks these. From
768 px up the button goes to the right, and from 1,040 px up the figures have
a column of their own. Past half the window the list scrolls, so that a word
many of them hold leaves the ranked rows near. No filter narrows them, and the
line says so once one is chosen. #shown still counts the ranked rows alone, so
a screen reader is told after it how many are also featured. The script copies
the lists' own items, so a board day's search finds only what that day lists,
and the page carries each only once. A page opened at an address with a search
draws nothing under the filter until the search is made, since it would push
down the rows it drew (P11).

A section its file gives empty shows nothing, as on every board
day before the sections began, and a file without them is read as listing
nothing beside its rows (P18). The agent copy carries them with the same
sentence and the same figures, after the board's last row (#621). Both take
the names and the sentences from `sitebuild/sections.py`.

**The filter.** A board carries no link to repository discovery across
all board days. #515 put one just below the filter, and the owner took it
off again (#623). The guide for agents, llms.txt and the Search page lead
there instead.

Over the rows, where the page's script runs: All or New, each
with its count, and at the end of their group the age (#387); who owns the
repositories (#637); the star bands, from the file's `star_bands`; the language; the
order (by rank, biggest multiple first, most stars gained, fewest stars
gained, most forks gained on a board whose rows give them, most often on the
last 14 boards, fewest stars first, most stars first); and a search of the
names and the descriptions, which on a phone is the filter's first line, full
width, and
from 768 px up is in the day bar (#213). The page holds a box in each place,
the stylesheet draws one of them by the width, and the script keeps the two
holding the same words, so that a window made wider or narrower keeps the
search in view. The switch inside the right edge of the field marks the
local search as Today when the root's board day is the date where the
reader is, by the browser's clock and time zone, and as This board on any
other date (#670). All days
opens Search with the same words, leaving the filters and sort order on
the board for Back (#532). In the order by most often, each row says after its name the
count it is sorted by, "on 8 of 14 boards": the build writes both numbers,
and the script only places them (#186).

"All stars" opens a grid over the board (#634). The table has its own
stacking context from 768 px up so that its sticky column headings stay
above the rows and below the open grid. On a phone the button lies below
All and New and the layout switch, beside the Ownership menu, or over the
line's whole width on a board without that menu, and the grid takes the width
of the search box. From 768 px up the button takes 144 px and the
grid opens to 308 px. Six choices lie in two lines of three. When two or
four remain, two columns keep the last choice beside another (#32, #116).
A band held back has no button in sight. A board from before `star_bands`
offers no star filter, since the site keeps no limits of its own.

Once all rows have arrived, each choice shows how many repositories it
would leave with the other filters and the search as they stand. The
pressed choice has the accent's tint and an edge in the accent. The arrow
keys move between choices. Choosing one or pressing Escape closes the grid
and returns the keyboard to the button. Moving outside the filter closes
the grid too. The button names the chosen band, with a separate × that
clears that band alone.

The language and order menus are sized by the layout, and not by their
options, so that a board that lists a long language lies as any other does
(#185). On a phone they are one row of two equal halves, as wide as the search
box over them. From 768 px up the language menu is 150 px wide, and the order
menu, whose options are the same on every board, is as wide as its longest. A
name too long for its menu ends in an ellipsis there, and the open list shows
it whole. The language menu gives each language the board lists with its
count of the whole board, which the build writes, as "Python (63)", in the
order of the names, after "All languages" with every row's, and last, when
the board has rows that give no language, "No language named" with theirs
(#457). An option's value is the bare name, which the address holds, and
`none` for those rows, or, on a board that lists a language that is that word
in any case, the first of `none-1`, `none-2`, and on, that none of its
languages is, since an owner can name a language anything and the address is
read in any case. Closed, a native menu shows the words of the option
chosen, count and all, and the owner asked that it show the name alone and
keep its width. So the name is drawn over the menu's own words, from its
inside edge to the room the browser keeps for its arrow, on the menu's fill
and in its ink and type, in forced colours too. The build writes "All
languages" there, so that the menu is whole from the first frame, and the
script each name chosen after it. A screen reader hears the menu's
own words, with the count. The Age menu narrows the board by when each repository was created,
the file's `created_at`, counted in whole days to the board day, so that an
earlier board's ages never change: Any age; Under 3 months old, 90 days or
less; Under a year old, 365 days or less; and 5 years old or more, made on or
before the same date five years before. Each age gives its count of the whole
board, which the build writes. The owner asked on #387 that it take no room
the filter does not have, so it is a segment at the end of All and New's
group, a chevron 30 px wide and no words, which takes the pressed look of the filter's
buttons once an age is chosen, and the open list names each age. Its name,
"Age", is for a screen reader and the pointer's tip. The build writes each
row's age once, on the table, as one character a row in the rows' order
(`data-a`), and each option the characters it shows, so that no row carries
an attribute for it. A board on which no row says when it was created offers
no menu. While an age is chosen, a line under the filter says so in words,
since the closed menu shows none, and a board opened from a shared address
with an age chosen looked only short (#418): "Only repositories under 3 months
old: 77 of 331.", with the age's count of the whole board, as the menu gives
it, and then a button, "Show any age", which sets the menu back and keeps the
rest of the view. The build writes the line once for each age, and the
stylesheet draws the one the root's mark names. The script sets the mark
before the board is parsed when the address asks for an age that the root's
`data-ages` names, as the build writes the menu's ages there, so that the line
is drawn with the page and pushes down no row, and again with each change of
the view. The line is in the second ink, its age in the accent at 500, as the
pressed button shows a choice, and its button is drawn as a link in running
text is, in the text's own ink. It is not a live region, since what a screen
reader hears of the filter already gives the count.

After All and New, in a box of its own, the Ownership menu narrows the board
to the repositories an organisation owns, or to those an individual does, by
the file's `owned_by_organisation` (#637): "Ownership: all", Organisations,
and Individuals. It stood at the end of All and New's group, where two
questions in one box read as one control, so the owner had it moved and named
for what it sorts by (#792). The address still says `owner=org` or
`owner=person`, so that a link shared before goes on working. A row whose file
does not say is shown only with nothing chosen, and a board on which no row
says, as every board before 18 December 2026, offers no menu.

The closed menu is drawn as the star filter's button beside it, and shows its
words at every width. On a phone the two share a line in equal halves, but at
320 px the menu gives the star filter what "10k–30k stars" and its × need.
From 768 px up the menu is 118 px wide, and from 1,040 px up 124 px, whichever
is chosen. Up to 1,039 px
All, New, List and Cards take 8 px at each side in place of 10, so that those
four share a phone's line at 320 px, and from 768 px to 1,039 px the controls
lie 6 px apart in place of 16. So the filter is one line from about 950 px.
Below that List and Cards take a second line, and from about 840 px down the
order menu goes with them, so that the first line holds what narrows the board.

In all else the Ownership menu is built as the Age menu is: the build writes
each row's owner once, on the table (`data-owned`), the menu takes the pressed
look once an owner is chosen, and a line under the filter says the choice,
"Only repositories owned by an individual: 224 of 353.", with a button, "Show
every owner", which sets this menu back and no other, as its words say (#792).
The open list gives no counts, since the line does.

Those two counts are of the whole board, so they are given only for an age or
an owner chosen alone. Beside each other, or New, a star band, a language or a
search, they stood over the few rows left and the filter looked broken (#798).
Then one count of what they all leave comes first, "3 of 375 match all active
filters.", and after it "Age: under 3 months old." and "Owner: an
organisation.", each with its button. The three share a line where there is
room, and on a phone each has its own. The count is the one a screen reader
hears, so it is no live region either. While a long board's later rows are on
their way it is "… of 375", never the count of the first 50 as if it were the
whole, and if they cannot be had it says "of top 50", as the line under those
rows does. It stands in the room its longest words need, those among them on a
board that has later rows, so that no change of it moves anything. The root's
`data-together` draws the lines this way. The script sets it as the parser
reaches the lines, from the age and the owner in the address and from the
filter before them, which says whether the board offers the language or the
band the address asks for, so that they are drawn as they stay from the first
frame.

The filter says how many rows it shows, to a screen reader. When none match, a
line names what is chosen ("No repository on this board matches the search
among New, 1k–3k stars, and Rust.", or "the filters:" when nothing is
searched; the rows with no language are "no language named"; and where the
lists beside the board hold a match, "No repository on the ranked board"
(#797)), and under it one
button, "Clear search and filters", shows the whole board again in the order
chosen, as a new entry in the history, so that Back returns the view that
matched nothing (#33). A search is named "the search", and not by its words:
they come from the address, which only chooses among what the page holds, and
they stay in view in the search field. The keyboard then goes to All, since the
button hides with its line. Its state is in the address
(`?show=new&age=90d&owner=org&band=1k-3k&lang=Rust&sort=gained&q=…`),
so a filtered board can be linked to, and so is the board's layout, as
`view=cards` (see "The cards"). The board's links to the board day
before and after, Latest, and the earlier board's note carry the filters and
the order, so that stepping a day keeps them, and never the search, whose words
stay in the search field alone: the search box starts empty on the next day
(#148). A value the board does not hold is carried by none of them, so a
language follows a reader back only to the first day with no row of it. The
controls are marked `js-only`, which the stylesheet shows only once the script
has marked the root element, in the `<head>`, so they are in place from the
first frame that holds the whole filter and move nothing, and without the script
the page shows the whole board and no control. A browser can draw the page while
the filter is still arriving. On a phone the search box, last in the markup, is
drawn over the other controls, so it pushed down those already drawn: the site
eval now and then measured a layout shift of 0.007 to 0.015 there, against its
limit of 0.010. At 320 px List and Cards can take a line over the star bands,
and moved them in the same way. So the stylesheet draws none of the controls
until all of them are in, which `#shown`, the element after them, tells it
(#717).

**New.** A repository is New when its name, in any case, was on none of the
boards before this one, back to the first; a renamed or moved repository is
New under its new name, and its opened row still lists the boards it was on
before, which follow it by its GitHub id. New is not told when the board
before held a band back or listed nothing, since a repository missing from it
may have been kept off, and About this board says so. `History` in
`sitebuild/__init__.py` works it out at build time by comparing lists: the
site computes no score and no rank.

**A row.** Each row has a language cell, which reads "No language" when
GitHub lists none (#517). A phone shows it below the figures and a wider
screen under the stars. The gain's period is text too, beside the figure
on a phone and in a card, and in the heading on a wide list (#519). The
longer change keeps the number of days observed. Both agent guides give
the same advice on reading those spans and verifying the first day of
a best rank against the linked history (#518).

On a phone a row is stacked: the rank and the name on the first line;
the line under the name at the row's full width, cut to one line; then the day's
gain with "on the day" after it, the line of its stars, and the total stars at
the right; and the chevron under the rank. From 768 px up a row has five
columns, under headings that stay in view under the day bar: the rank, 48 px;
the name with the description under it; the day's gain, 112 px; its stars over
the last 30 days, 120 px; and the total stars, 96 px. The line under the name is
the `headline` of the repository's summary, where `site-data/summaries/` holds
one, and its own description where it does not (#487): the owner chose the
headline, a sentence or two a model wrote from the README, since it says what
the repository is where an owner's description may be old or missing. It is cut
to 350 characters, the most a description may hold, so that a long headline
makes no page heavier than a long description made it; none published is so
long. Where the headline took the description's place, the line keeps the
description in its `data-d`, on a page the board's script runs, and
`more-rows.json` gives it as `dd`, so that a search finds a row by either. The
top three ranks are set on the accent, the top ten in it, and the rest in
`--text-3`. A New repository has an amber "New" after its name. With "Most often
in 14 boards" chosen, the count that order sorts by follows, "on 8 of 14
boards", set as the New mark is but neutral: in `--text-2` inside a 1 px
`--line-strong` line, with no fill, so that it does not read as New's amber. On
the site's first 13 board days it says how many boards there were, "on 3 of 5
boards". The script makes it, so a page with scripts off has none (#186). The
owner and the name are one run of text, `owner/name`, so that a search of the
page finds a row by it. The table, its rows, and its cells name their roles
(`role="table"`, `row`, `columnheader`, `rowheader`, and `cell`), because some
browsers stop telling assistive technology that a table is one once its parts'
display changes, as a stacked row's does, and every cell keeps its column's
heading, the description's and the chevron's for a screen reader only. A file
older than the rows' numbers gives no row a score, and the board then shows the
language in place of the gain and the line, and no row opens.

The day's gain is `gained_1_day`, signed: "+147" in the accent, "0" in
`--text-2`, "−600" for a loss in `--loss`, with the true minus, which the
site's type draws as wide as the plus, and "–" in `--text-2` when the file has
no count for the day before. A file from before the field gives the stars a
day over the recent days instead, "+148", as the board did before. Every
figure below 0 on the site takes the true minus, a pace that was falling as
well as a loss, and only a loss takes the red.

The column headed "Last 30 days" (#487) is the row's star
history drawn as a line (#477), which took the place of the drawing of its own
pace against what it gained, a drawing the owner found hard to read. The line
runs through each count of the file's `star_history`, its 31 counts from 30 days
before the board day to the board day, in the accent, 1.5 px, with `--gain-soft`
under each stretch of it down to the foot of the box, and a dot in the accent on
the board day's count at its end. A dashed line in `--text-3` runs along the
foot of the box across all 30 days. Each day is one equal step across, the same
31 steps in every row, so a repository counted for fewer days, as most of a
board's top rows are, starts part way across, with the dashed floor before it; a
day with no count is a gap in the line, never 0, and a count with no count on
either side has no stretch to draw, as an opened row's candles leave a gap
there. Each line has its own scale, from its lowest count near the foot to its
highest near the top, so it shows the shape of the rise and not its size. The
size is the figure under it: its last count less its first, as a gain is
written, in Rising Mono at 500 in `--text-2`, and the days between them in words
in `--text-3`, "+5,148 in 30 days" or "+5,502 in 3 days"; where the column is
too narrow for both on one line, the days go under the figure, whole, and in a
card they always do, so that the lines of figures of a line of cards stand
level. The box is 72 by 24 px on a phone and in a card, and 96 by 32 px from 768
px up, three times as wide as it is high, as its viewBox is, so the drawing is
never stretched; on a phone the column is 116 px, room for a gain of five
figures beside its days. A screen reader hears the line in words, "From 18,968
to 24,116 stars over 30 days", and the drawing itself is hidden from it. The
build draws every line into the page, so a row is whole with scripts off; the
dot is one SVG marker that the column's heading holds once a page, and the end
of every row's line takes it, so that no row carries a dot of its own. A row
whose file gives no star history shows no line and no figure.

Each row carries its multiple in the cell's `data-m`, "57×", which a row whose
usual pace formula 2 put under its floor does not have, and the row shows it
only while the order "Biggest multiple first" is chosen, in the figure's place,
in the accent, at 500, the type's heavier weight. A row with no multiple keeps
its figure then. The order sorts by the multiple as the build wrote it, so that
two rows written alike keep their rank order, as ties do in every order, and a
row with none comes after every row with one. A board whose file gives its rows
no score carries no multiple, and its menu does not offer the order (#445). An
opened row names its multiple among its facts and in its table of the boards it
was on.

On a board whose rows give the forks they gained, as formula 3's do, each row
carries them in the cell's `data-f`, as the build words them, "+976 forks in 2
days", "+1 fork in 3 days", with the row's own recent days, and
`more-rows.json` gives them as `f` (#458). The order "Most forks gained", after
"Fewest stars gained" in the menu, sorts by that figure, rows that gained as
many in their rank order, and while it is chosen each row shows its forks in the
place of what it gained in stars, as the multiple shows in its order: the owner
chose that place on 18 December 2026, under the line, which still shows stars,
over a label after the name. The script makes the caption the first time the
order is chosen, and for each row fetched after it, laid out as the stars'
caption is, the figure in Rising Mono at 500 and the words after it in Rising
Sans in `--text-3`, under the figure where the column is narrow and in a card
always, and the figure in the accent, as the multiple is. So a page with
scripts off shows none. The continuation page runs no script, and its rows
carry no `data-f`. Formula 2's rows give no forks, and their board's menu does
not offer the order. An opened row names its forks among its facts, "Forks
gained", as before.

**A heading that sorts.** The headings "Stars gained" and "Total stars" sort
the board (#810). A press puts the most first, a second the fewest, and a third
gives back the board's own order, by rank, as the owner asked on 31 December
2026. A press on the other heading starts there at the most. The board has one
order, the menu's: a heading chooses in the menu, so the address, Back, and the
links to other board days follow it, and an order chosen in the menu shows on
its heading. "Fewest stars gained", after "Most stars gained", joined the menu
for it (`sort=least-gained`). A board that heads its gains "Stars a day" calls
it "Fewest stars a day", and one with no column for a gain does not offer it. A
row that does not say its gain comes last both ways, and rows level in a figure
keep the order of their ranks.

A heading is drawn as one of Languages' is, with a quiet link's underline, and
in the ink once the board is sorted by it. It differs in its arrow. Languages
draws one past the words of the heading sorted by alone. A board's two stand
there from the first frame, since the owner asked for a tiny arrow that says
each can be pressed: both ways in the board's own order, down for the most
first, and up for the fewest, as `aria-sort` says to a screen reader. The type
holds the up arrow alone, so the one that points both ways is that one and the
same turned, one over the other. Each has 11 px of its own after the words, so
nothing moves as it changes, and "Total stars" ends 11 px short of its column's
edge, where the arrow ends. The build names a heading's two orders on it
(`data-orders`) and writes the arrow as `js-only`, and the script makes the
words a button, so that with scripts off, and on the continuation page, a
heading is plain words. On a phone and in the cards the headings are clipped to
nothing a reader sees, so the script leaves them plain words there too, with no
button for the keyboard to stop on, and the menu sorts. The headings stay in
view down a long board, so a press far down it goes back to the first rows.

**An opened row.** The chevron is a `<details>` whose `<summary>` is named "More
on" the repository, so a click, a tap, or the keyboard opens it. What it opens
on, the page's script draws, from the board day's `history.json` and the row's
summary, so the page holds an empty part for it. With scripts off the
stylesheet shows no chevron, and a closed row is whole: its line, its gain, its
line of stars, and its total. The owner chose that over writing each summary
into the page (#487). The continuation page runs no script, and its rows have
no chevron. Nor does its stylesheet carry the rules for a row that opens and
for what an opened row draws, which only the pages with a filter bar carry,
but for the part on how a repository works, whose rule the site bar's link to
How it works takes as well (#474). Until #487 a row opened, with scripts off
too, on a reason line, "+452 above its own trend · 15× its usual pace", and the
sum behind it, and drew its own pace against what it gained; the owner took
them out.

With the script, hovering (after a 75 ms dwell), focusing, touching, or opening
a row fetches the board day's lean `history.json` once, and where the row's
`br` pair names a summary bucket, fetches `/summaries/<hex>.json` once per
bucket (AndrewGodlewsky/RisingRepos#387). An opened row shows, down its left:

- The summary's `what_it_is` stands beside a 3 px rule in `--accent`, at
  15 px in `--text-2`. The first sentence stands out at 500 in `--text`.
  The summary has no heading and leaves the headline to the closed row.
- Its stars over the last 30 days appear as candles between two fine rules.
- "How it works" gives the summary's `how`, a paragraph to each run of text
  between blank lines, up to 680 px wide.
- The table lists "The boards it was on, of the last 30", or fewer on the
  site's first board days (#534).

The summary and the chart take the full width beside the facts. Where that
leaves at least 631 px, "How it works" and the table sit side by side below
the chart, with a fine rule between them. In less room they stack. The chart,
prose and table have 15 px headings with small icons in `--accent` (#534).

On its right, in a column of 280 px behind a rule in `--line` from 768 px up,
and under the rest on a phone:

- a README card preview above the facts (#536). It starts with Summit and
  the repository's best rank. Previous and Next cycle through Summit,
  Switchback and Plain. Show rank stays set independently. Copy Markdown
  copies the linked card shown, with a selectable field if the clipboard
  refuses it. "Markdown copied." comes on a line under the button that is kept
  for it, so that it moves nothing (#718). A failed preview offers a retry and
  keeps the full chooser available. Its link to the full chooser keeps the
  design and Show rank's setting (#500, #773). Both places use the latest name
  for the GitHub ID. A phone places the preview just after the summary. The
  pictures load only for opened rows, one design at a time, using the same
  image policy as the chooser.
- **Domains and labels** shows each domain once, at 13 px and 500 in
  `--text`. Its labels follow underneath in `--text-2`, separated by middle
  dots. A summary holds at most three groups, so all of them show.
- **Board history** pairs the best rank with the number of appearances in
  the window. The best rank is the best on any board, and under it stands
  the first board day that gave it, as "on 20 Aug 2026", at 12 px in
  `--text-3`. They are the rank and the day the README card gives, so an
  earlier board day's page also shows a best reached on a later board, and
  the day says when it came (#576). The move since the board day before and
  the first board that listed the repository follow underneath.
- **Growth** gives the multiple, the pace for size and forks gained under
  formula 3, the star band and the gains over 7 and 30 days where the board
  supplies them. A gain the board gives no count for reads "Not known". For
  a repository created on a later UTC day than the one the days start from,
  which had no stars that day, it gives the repository's stars instead, as
  "+2,760 since created" (#672).
- **Repository** gives the language, the README language where the summary
  supplies it, the licence, the stage a model read in its README where the
  summary gives one, marked "(read by AI)" since it can be wrong, whether an
  organisation or an individual owns the repository and how many people
  committed to its default branch where the board supplies them, with "Not
  counted" for a count GitHub did not give
  (AndrewGodlewsky/RisingRepos#426), the dates of creation and last push,
  and any earlier name. The count is short, as "14 people", so that it fits
  its half of a line, and a note under the topic's facts says what it covers
  (AndrewGodlewsky/RisingRepos#432).

The topics share the 15 px headings and small icons of the left column.
Short facts sit two to a line, with 12 px terms above 13 px values. The
best rank and number of appearances stand out at 17 px. Dates line up on
the right. A move and an earlier name take the full line under their terms.
A topic with no entries takes no space (#487).

The rank strip and GitHub activity sit under How it works and the table
when the space beside the facts can hold the strip. That takes 778 px for
30 cells of 24 px and the gaps between them. A taller table or a narrower
column puts both parts below the two columns, across their full width.
The two columns are measured again when either changes size, so opening
the calendar keeps its button in place (#487, #534).

The strip shows the last 30 board days with a link and rank for each
appearance. The whole "GitHub activity · last 30 days"
row is one button. A calendar icon precedes the title where space permits.
An outlined "Show calendar" on the right changes to "Hide calendar" and the
chevron turns up when the row opens. The calendar starts closed. Its controls
and notes open with it. Closing it keeps the chosen measure and display for
the next look (#535).

The calendar shows activity on GitHub over the 30 UTC days before the board
day from the file's `activity`, a week to a line, Monday first,
under weekdays named Mon to Sun, with a list of each day's counts for a
screen reader, in words the build writes as the row's `act_said`, which
the line under the days gives too; a row whose activity was not read, or a
measure GitHub gave no counts for, says so and draws no days, never a quiet
month (AndrewGodlewsky/RisingRepos#405). Five buttons choose its view: All
activity, pressed at first, shades each day by `level`, the file's one scale
for every repository, and Commits, PRs merged, Issues opened, and Issues
closed each shade that measure alone, against its own busiest day of it. The
chosen view is filled with `--accent`, its words in `--on-accent`, and the
buttons are edged in `--line-strong`, so that they read as buttons. Beside
them, Shade or Count, pressed as a filter is, chooses whether each box also
writes its count, in `--text` at 12 px in Rising Mono: the four measures
summed under All activity, or the one measure's, written as a candle's gain
is, and nothing on a day with none. The choice holds for each row opened
after it on the page. Each box is up to 72 by 38 px, and on a phone the
seven share the width. The owner chose the look from prototypes in #487, at
the smallest of three sizes, and took out the sentences that stood under the
days, what a shade means and that the days are UTC days, since a reader sees
what the shades mean. #495, the owner's later wish, brought back a key, with
the dates, so that a reader can tell which line is which week.

Each box writes its day of the month in its top left corner, at 10 px in
Rising Mono in `--text`, and the first day and each 1st its month as well,
from the file's `dates`, so that a count keeps the middle (#495). Where the
calendar is under 300 px wide, as on a phone 320 px wide, the date is at
9 px, so that the first day's month stays on its line. In March of a year
that is not a leap year the 30 days can hold a day of the month twice, as
4 February and 4 March, and each box shows 4 alone, with the 1st of March
between them. Under the
days a key runs from Less, through a box of each shade from a day with none
to `--shade-4`, as History's ramp key draws them, to More, in `--text-2` at
13 px, beside the 30 UTC days it covers, from the file's `key`. In forced
colours its boxes keep their shades, as the days do. Under the key a line,
in `--text` at 12 px in Rising Mono, as a candle's readout is, gives one
day's counts in the words of `act_said`: the last day's at first, then those
of the day a reader points at, taps, or reaches from the keyboard. A day is
pointed at when the pointer moves onto it, so that a day the page brings
under a pointer that has not moved, as it scrolls or the calendar opens,
leaves the line as it was: Chrome tells the page of such a day as if it were
pointed at, and a calendar opened after a click on a phone gave a day the
reader never chose (#675). A move within the day the pointer is already on
leaves the line and the keyboard where they are, and a day pressed or
tapped is chosen. The Tab
key stops on the days once, at that day, the arrow keys move a day back or
on, or a week up or down, and the day the keyboard is on takes the focus
ring, in forced colours the system's. A day pointed at while the keyboard
is on another takes the keyboard too, so that the ring and the line name
one day, and an arrow key held with Alt, Ctrl, or Meta is left to the
browser, as Alt and Left is Back. The days were hidden from a screen
reader until the keyboard could reach them. Now each hides only its own date
and count, and has no name or title, so that a day reached from the keyboard
is spoken once, by the line, which is a polite live region, and the list is
still where a screen reader reads every day.

Each board day of the strip and the table, and each
that "Show all earlier boards" lists, links to its board with the repository's
row opened by `?open=`, under the name that board listed it by, so the board
brings the row into view (#462). A repository renamed since is listed on its
earlier boards by its earlier name, so `history.json` gives, in `named`, each
board day that listed it under another name, older than the 30 as well: the
query service's history, which "Show all earlier boards" reads, gives a board
day and a rank and no name.

Every field of a summary is untrusted text a model wrote from a README, placed
through `textContent` with no link made (P5, P6,
AndrewGodlewsky/RisingRepos#374). A row with no summary, or whose summary cannot
be had, omits the summary, How it works, and the domains and labels. Its table
takes the full width beside the facts.

**Its candles.** One a day, for the 30 days of `star_history` after its first
count: from the count the day before to that day's, in the accent where it
gained and `--loss` where it lost, a flat mark of 1.5 px in `--text-3` for a day
that gained none, and a gap where either count is missing, never a 0 (#487).
Faint diagonal lines mark the days before the first candle. The range from the
lowest to the highest count takes 125 px. The file holds one count a day, so
a candle has no wicks. Over each candle stands
its gain, in Rising Mono at 500, 10 px, in `--text-2`, since a figure wears the
text's colours and its candle carries its sign: in full under 1,000, to one
place of thousands under 10,000 with a nought after the point left off, "+1.3k"
or "+2k", and in whole thousands from there, "+12k", with the true minus for a
loss. The chart is drawn once its row has opened, at the width it is shown at, a
unit to a pixel, so that its type keeps the size the stylesheet sets at any
width of window, and its right margin is as wide as its longest count; where a
candle has under 20 px, as on a phone or a tablet held upright, the gains turn
on end. Until the review of #487 it was drawn at 760 units from 768 px up, which
a column narrower than that shrank to type of 4 px. Where the candles stand too
close for every gain, as on a phone, a gain that would touch one already written
is left out: the biggest day's, the later of two alike, is written first, then
the board day's, then the rest from the board day back, so that a crowded chart
keeps about every other gain, as the owner chose (#487). Each day's gain is
still in the words a reader who points at it reads, and in the list a screen
reader hears. The candles share one scale, from the row's lowest count to its
highest, marked by three rules in `--line` with their counts in the right
margin, and the dates of the first, the middle, and the last candle stand under
them in `--text-3`. Pointing at a day lights its column and shows, over the
chart, its date, its two counts, and its gain, "Tue 13 Oct: 1,118 to 1,115
stars, −3", from the 31 days `history.json` names once, in `spans`. A screen
reader hears the sentence of the chart, "From 380 stars on 20 Oct 2026 to 399 on
9 Nov 2026", its biggest day, and each day in a list in the same words, and the
chart itself is hidden from it. A row with no two counts on days side by side
says there are no candles to draw, and a row whose file gives no star history
has no chart.

Its biggest day is the day it gained the most stars, counted only from a day
before it that has a count too, and the later of two such days (#419). The
sentence under the chart says "This board day brought its biggest gain of the
30." where that day is the board day or the day before it, and otherwise names
it and sets it against the board day's own gain as the board writes it, where
the file gives one: "Its biggest day in the 30 was 5 Nov, +355, more than the
+283 of this board day: a second surge, not its first." A screen reader hears
the sentence after the chart's own, and the day and the gain with it where the
sentence does not name them. A chart that gained no star on any day has no
sentence, and nor has one whose days with no count gained more across them than
its biggest counted day, since one of those days could have been bigger.

A repository that was also on boards older than those gets one line under the
table, which says how many, the first that listed it, and its best rank on any
board, the number its Best board rank gives, and that every board day is in
History, with a link to it (#221): "And 8 boards before 19 Nov, the first on
17 Aug 2026. Its best rank on any board: 2, on 20 Aug 2026. Every board day is
in History." The day of the best rank is left out where it is one of the board
days the table covers. The boards are counted by the repository's GitHub id
from the same walk of the older boards as the agent copy's earlier boards, so
the count and the first day agree with it. The best rank is over every board,
later ones too, and the agent copy's over the boards before its own, so those
two can differ (#576). Each part says what it is in a
caption, for a screen reader. The build words every figure and word of it in
`history.json`, as it words the row's line, so the two never disagree, and the
script places them and writes no figure of its own but a candle's gain and the
counts a reader who points at it reads. A fact the file does not give is left
out, never guessed.

Each formula's words are a module of the same names, `sitebuild/formula_3.py`
and `sitebuild/formula_2.py`: a row's growth, its usual pace and its own facts,
and the words of each part of a page that says something else under the other
formula. `formula_of` in `sitebuild/formulas.py` gives a board the module of the
formula its file names, and the build, the templates, and the agent copy ask
that module, so nothing else asks which formula ranked a board (#428). Formula
2's module stays while a file in `site-data/` names formula 2, and after that
while the owner's tests build from made-up boards that name it. Once neither
does, it goes, with what its docstring names as formula 2's alone outside it:
its fixture and its tests, and its lines in `sitebuild/formulas.py`. A multiple
has no cap: a row can give `1,286×`. It takes one decimal place under 10 and
none from 10. Every number is rounded half up, as a reader rounds, and parts its
thousands with commas.

Once a row the reader opened has opened, by its chevron or by a click on its
line, the script brings it into view, in the list and the cards alike (#357).
Before, the page did not move: a row opened near the foot of the window ran
its detail on out of sight, and an opened card, which takes the whole width
of the grid, dropped onto a line of its own below the others. Its top comes
to rest 16 px under what stays stuck at the top of the window, the day bar,
and in the list from 768 px up the column headings under it, and its detail
runs down from there. A row that fits in the window as opened leaves the page
where it is. The scroll is smooth, and one step for a reader who asks for
less motion. It waits for the opening, which waits for `history.json`, and it
measures in the next frame only the last row opened before it,
so that opening many rows from the keyboard does not lay the board out again
for each. A row that a shared `?open=` address opens keeps the scroll it had,
its line centred in the window, and the script scrolls nothing when a row
is closed.

An opened row names itself in the address, as `?open=` and its name, in
place of the address's entry in the history, so that a reader can share it
(#238). On the root the address is then the board day's own,
`/days/2026-12-13/?open=…`, and not the root's: the root shows whichever board
is newest, so its `?open=` named the row only until the next board day was out,
and then opened that board and no row (#490). The script takes the board day's
address from the build, as the folder of the board's `history.json`, and once
no row is open the address is the root's again, with the rest of the view
kept. A board day's own page writes its own address, as it always did.

An opened row once began with "Copy link to this row" and "Share…" over
the address they gave (#491). The owner took them out on 25 December 2026,
as of no use to a reader, in the place of #669, which would have moved
them: the address in the bar is the link to share.

The move follows the pair of figures in Board history, under a term that names the board day
before, "Since 27 Nov 2026", and compares the rank the same repository, by its
GitHub id, had there with its rank now (#309): "Up 62 places, from #63" in
the accent, "Down 1 place, from #7" in the red, "Kept its place", or, for a
repository off that board and on an earlier one, "Back after a gap, last listed
10 Nov 2026", both in the ink. It is in words, since the type holds an up
arrow and no down one. A New row has its New mark and no move, and no row
has one on the first board day, or when it is missing from a board before
that held a band back or listed nothing, since it may have been kept off. A
held board ranks only the rows of the bands it kept, so a climb, a fall, or a
kept place is told only between two boards that ranked every band: across a
hold, a rank on one set against a rank on the other would read the hold as a
rise or a fall. A return makes no such comparison, so a held board still
tells it. The owner chose that a closed row and a closed card show none of
it, so it is in `history.json` alone, and adds nothing to a row's markup.

The strip of its last 30 board days is one row of cells from 768 px up, with
the first board day under its left end and the newest under its right. On a
phone it wraps, and an axis under the bottom row alone made that row read as
the whole span (#443). So there each row starts with the board day of its
first cell, over that cell, in the axis's 11 px Rising Mono and `--text-3`,
and only the newest board day stands under the strip, under its last cell.
The labels are the build's words, `dates` in `history.json`, so a calendar
day with no board moves none of them. A row holds ten cells from 375 px, and
six below it. That was chosen when an opened row on a phone began under the
name: a 390 px phone's strip was 276 px wide, so a label beside each row
would have left a cell under 24 px, and below 375 px ten cells a row were
under 24 px too, and at 320 px narrower than a rank of three figures. Since
an opened row takes a phone's whole width (#501), the strip is 332 px wide
at 390 px and 262 px at 320 px, and its rows are as they were.
The script puts a label before each cell that can start a row of ten or of
six, and the stylesheet draws those of the rows it lays out. The strip and
its labels are hidden from a screen reader, which has the table above it.

The table of the boards it was on has five columns: the board day, and its
rank, total stars, stars a day, and multiple there. On a phone they do not
fit an opened row's box, where they were cut at the edge of the part that
holds them, with the last out of sight (#27). So below 768 px each board day
is stacked: its date, and under it its four figures, each under its column's
heading, at 12 px in `--text-3`, as a fact's name is. The script gives each
figure's cell its column's heading in `data-h`, and the stylesheet draws it
from there. A figure that does not fit the line goes on to the next, whole,
so nothing is cut on a narrower screen either. The row of headings is cut to
a pixel there, as the board's own is, so a screen reader still has it, and
the table and each of its parts names its role, as the board's do. From
768 px up it is a table under its headings, with dates aligned to the left
and figures to the right. The headings can wrap to keep the figures whole.

**The cards.** A switch at the right-hand end of the filter's row, "List" and
"Cards", the filter's own segmented control in a group named "View", turns a
board with rows between the list and the cards (#227). On a phone it is at the
right-hand end of All and New's line, above the star bands, rather than on a
line of its own under the menus, which pushed the board down by a line: the
stylesheet draws the bands and the menus after it there, and the keyboard and a
screen reader still meet it after the menus, in the markup's order (#270). The
cards are the same rows, each drawn as a box in a grid. The owner chose this
design, design A, from three prototypes, kept in
`docs/research/2026-11-28-card-view-prototype/` on the branch
`prototype/card-view`, for two reasons: a grid is easier to look across and
choose from on a wide screen than a long, dense list, and it is the view that
readers of other trending sites expect. The list stays the first view, and the
board with scripts off. As many cards lie to a line as fit at 304 px or wider,
16 px apart: three in the site's column of 1,320 px (#487), two at a 768 px
window, and one on a phone. A card is a box in the flow of the page, as an
opened row is: `--surface`, a 1 px edge in `--line`, 12 px corners, and 16 px
inside. It holds its row's own cells, and no other, from top to bottom: the rank
as a chip that reads "#1", the top three on the accent as in the list, the top
ten in it, and the rest in the third ink, each but the top three's on the raised
surface, with the row's language cell at the right of that line,
and the chevron at the card's top right; the name, with its New mark, and in the
"Most often" order its count; the line under its name, cut to three lines; and
under a rule, the day's gain with "on the day" after it, the line of its stars,
and the total stars with "stars" after them, since the column headings are kept
for a screen reader alone. A board whose file predates the rows' numbers has no
chevron, gain, or line of its stars, and its card holds the rank, the name, the
description, the language, and the stars. The cards of a line are of one height,
so their lines of figures line up. A click on a card, or on its chevron, opens
it as a row opens, and the opened card takes the whole width of the grid, with
its edge in the accent. What it opens fills the card's inside, as its line of
figures does (#386), as an opened row's detail in the list runs from under the
Repository column to the row's right edge since it dropped its cap of 960 px
(#487), and on a phone from the row's own left edge, under the rank (#501).
From 768 px up its facts keep their 280 px, and its candles take the rest.
Below 768 px what it opens has 12 px of room at each side, in the list and in a
card. Its table of the boards it was on is laid out as in the list, at every
width: the cards' rules reach the board's own headings, body, and rows, and not
those of a table inside an opened card (#266). The cards before it keep their
places, which can leave the end of the line above it empty, and those after it
follow on below.
The filters, the order, and the search act on the cards as they do on the list.

The cards add nothing to a row's markup, which a long board has no room for:
the rows are already grids of named areas, and the stylesheet lays the same
cells out in other areas, from a mark the script sets on the root element,
`data-layout="cards"`, and only on a board with rows. A reader who presses
Cards keeps the choice in the address, as `view=cards`, which the links to
other board days carry with the filters, and in this browser, under `layout`
in `localStorage`, so that the board opens in the cards on their next visit. A
press of List takes it out of both, as a press back to the browser's own theme
clears the kept theme. An address that asks for the cards wins over what the
browser kept, since it is a link someone chose to share, and any value but
`cards` is the list. The script reads both in the `<head>`, before the board is
parsed, and marks the root, so that the first frame drawn is the cards and never
the list, and the switch's pressed look follows the same mark. A press replaces
the address's entry in the history rather than adding one: with a new entry,
Back to the plain address would read the kept cards again, and seem to do
nothing. The page's own word for the choice is the board's layout, so that
"view" in the script still means the filters and the order, and the address
keeps the owner's word, `view=cards`.

**About this board, and the foot.** Under the rows, About this board gives the
board's plain facts in `--text-2`, each a line: its count of repositories and
when it was published, in UTC; when the day's update began and how long it
ran, in words ("The day's update began at 22:35 UTC and took 12 minutes to
publish this board."), with the date when it began on an earlier day; "This
board was made after its day", for a board put out two days or more after its
day; what New means on it, or that it cannot be told; "Ranked by formula
version 2.", with a link to How it works; the partial days its ranking drew
on; and a link to Baseline. Each reads its field
([RisingRepos#51](https://github.com/AndrewGodlewsky/RisingRepos/issues/51),
[RisingRepos#47](https://github.com/AndrewGodlewsky/RisingRepos/issues/47)),
and a file without the field gets no line: the page does not guess.
`daily_job` gives the template plain values, and `board.html` words them in
one place. A file whose start comes after its publish fails the build (see
"The data"). Then the foot: "End of the daily board for" its date, the board
days before and after again, and "Back to the top". An empty board has both.
At the foot of every page, the colophon says what the site is and that it is
not affiliated with GitHub. Its last line is for visiting agents: a worked
search at `/api/discover`, and `/llms.txt`, each address written whole, since
a program that turns a page into text can drop where a link leads (#826). It
is at the foot because the owner took the link to that search off the board
(#623). The head of every page names the same two in the `agent:*` tags of
Cloudflare's Search for Agents. In the trials of #515, two of seven agents
followed the tags that feature adds to a search of page text. It has to stay
off in the zone's settings, or its own tags stand beside the site's (#316).

**A signed-in person's own page.** In a browser that signed in to the pilot,
the site's bar ends with one more link, in the full ink and inside an edge:
"Admin" for the site's owner, which leads to the admin area, and "My profile"
for a tester, which leads to that tester's likes, with their subjects and
languages and a file to download (#665). `pilot.js` makes it
from the mark that the sign-in left, before the page below it is drawn, and
takes it away once the sign-in ends. The mark opens nothing by itself, since
the pilot checks each request. Nobody else's page has the link, and no page's
markup does.

**A tester's likes.** A few invited testers can like repositories on a board
(#660 to #666,
[0014](docs/adr/0014-invited-testers-may-have-their-likes-kept.md)). The owner
sends each of them the address of `/testers/`, which no page links to, and
which leads on to the pilot: a service of its own at `/pilot/`, in a private
repository, behind Cloudflare Access, which emails the code. `likes.js` and
`likes.css` draw the board's side, and only in a browser that holds the mark
of a sign-in. Each row then has a heart at its right-hand end: a checkbox 40
px square with a 20 px heart over it, an outline in `--text-3`, and filled in
`--like` once pressed, a red of its own that is brighter than the red of a
loss. In the list from 768 px up it has a column of its own, headed Like. On a
phone it stands on the line of the name, and in a card beside the chevron. A
line above the rows gives the count of likes, the ways to My likes and out,
and what went wrong. The room for the hearts is kept from the first frame. A
row gets its heart only once the tester's likes are in, so that an unknown
like is never drawn as none, and a save that fails puts back the last choice
the pilot confirmed. A visitor's page carries the script and does nothing with
it. With `PILOT_ENDS` set to None no page has any part of this.

**An earlier board.** A board day's page that is not the newest says so first,
above its rows, and links to the newest. Only the root states a board day in
the data contract's tags
([RisingRepos#43](https://github.com/AndrewGodlewsky/RisingRepos/issues/43)).

**History.** At `/days/`, every board day as month calendars, newest month
first and Monday first, two months a row from 1,100 px up. Each board day is a
cell that links to its board, with its count of repositories, how many of them
were new (from 768 px up, where the cell has room; a screen reader hears it at
any width), and a shade on a fixed ramp by that count, the same every month:
under 200, 200 to 274, 275 to 349, and 350 or more. The newest is outlined in
the accent and marked `aria-current="date"`. A board day whose board has no
repository paints no fill of its own, gives its 0 in the third ink, and is
edged with a dashed line in `--line-strong`, which gives way to the focus ring
and to the newest board's ring, and it says no count of new, since
no repository on it could be new: the card's own colour had made it the
brightest cell of its month (#91). A day between the first board and the
newest that has no board is hatched, and a screen reader hears "no board". The
legend draws each of the four shades, the newest board, a board with no
repository, and a day with no board as its cell, and the note under it, from
768 px up, says what the count of new means. A month that is over links its
own page under its name, in a line of 14 px, "On the most boards in October
2026": a link named for its repositories would be counted with the days',
whose names each give a count of repositories (#320). The month in progress,
the only one without a page, has the same line in `--text-3`, not a link,
which says when its page comes, as "On the most boards in December 2026 ·
comes with its last board, on 31 December", so that its calendar starts at
the height of the finished month beside it (#432).

**Total and New.** Beside the legend, two of the filter's buttons choose the
count each day of History shows (#721). Total is the calendar as above. New
puts how many of the board's repositories were new in the large figure, and
under it, from 768 px up, the board's count, as "292 total". It shades the day
by its count of new, on a fixed ramp of its own (`NEW_RAMP`): under 60, 60 to
79, 80 to 99, and 100 or more. On 26 December 2026 the 141 board days that can
tell what was new had a median of 88, and a quarter of them 100 or more. The
legend gives the steps of the count that shows, and a note says what New counts.
A phone shows that note from the start, since it has no other. A board day
whose new repositories cannot be told, as the first, one after a hold, and one
after an empty board, has a dash in `--text-3` and no shade, and a screen
reader hears "(how many were new cannot be told)". An empty board has the
dash too, and is heard to have 0 repositories (#91). A screen reader hears
both counts of any other day, whichever shows. The page holds both counts and
the words of both, and the stylesheet draws one by the root's mark,
`data-show`, so the script words no figure. The words of the two lie in one
place, so that a press moves nothing. New is in the address, as `?show=new`,
which a board's filter reads too, and any other value is Total. The script
reads it in the `<head>`, so that the first frame is the one asked for. A press
adds an entry to the browser's history, as the filter's do, so that Back undoes
it, and returns to New from a board. The browser keeps nothing of it. In forced
colours the button pressed is edged in the highlight. With scripts off the
page is Total, with neither the buttons nor their words.

**A month.** At `/months/<yyyy-mm>/`, under the day bar's way back to History,
the month as its heading and two or three sentences the build writes from the
month's counts, in the lede's size. Then the 25 repositories on the most of its
boards, up to 25 of those new in the month, and a section for each of the five
languages with the most repositories, in Baseline's table, `.numbers`: the name
linked to GitHub, with its language and its description on a line under it in
the second ink at 13 px, then three columns of figures, its count of boards,
its best rank linked to the board day it first had it, and its stars. The
language and the description sit under the name, not in columns of their own, so
that on a phone the name keeps the width of three short columns; a column of
language beside the figures ran into the stars at every width. In a language's
own section, whose heading says the language, the line is the description
alone, and a repository without one has no line (#720). The headings of
the figures do not wrap. No row carries a place number, since the order is a
sort and not a rank (#320). A name opens GitHub in a new tab, titled "Opens on
GitHub", with the board's mark after it, as a board's names do. A best rank
names the repository in `?open=` as that board day lists it, since one renamed
later in the month is listed there by its earlier name, so that the board opens
its row and brings it into view, as it does for a search result's board day
(#376). The new ones are those on none of the site's boards before the
month, each followed by its GitHub id, and are headed with the count the
opening gives, as "New in November: the 2,403 that reached a board for the
first time, highest first" (#636). They go by the best rank, then the most
boards, then the name, so the best rank is the first of their columns and says
its day in the open, "#1 on 7 November", the day in Rising Sans at 13 px. On a
phone the day goes on a line under the rank, and the link is one box, so that
the ring of focus goes round both. The site's first month has no board before
it, so a line above its table says that every repository there counts as new,
and a month with none new says so in place of the table. The page has no
control and no script beyond the theme, so it is whole with scripts off, and a
best rank then leads to the board at its top.

**Baseline.** At `/baseline/`, under the page's opening words, a strip headed
"Today's baseline at a glance" sums the newest board up, in a card as the
chart's is (#772): how many repositories are on it, their median growth, and
how many grew 10× or more and 100× or more, with the highest multiple under
the last. The figures are in `--text`, their names in `--text-2`, and the
words under a figure in `--text-3`. Below 768 px each has a line under a
rule, its name at the left and its figure, 17 px, at the right. From 768 px
the four stand side by side with a rule between, each figure at 28 px under
its name, which keeps one line whatever stands under the figure (#785).
`at_a_glance` in `sitebuild/formatting.py` counts the multiples as
the table's Growth column shows them and not the scores behind them, so that
a score of 9.96, shown as 10×, is one of those at 10× or more, and a median
between 5.7× and 5.8× is 5.75×. Where formula 2 gives a row no multiple, the
median says how many it is of, and is a dash where none has one. The strip
marks no row, needs no script, and is not drawn for a board with no
repository.

Under it is the newest board's chart: each repository a dot,
placed by its usual pace across, against its recent pace, up, both on log
scales, with the diagonals of its own pace, dashed, and of 3×, 10×, 100×, and
1,000×. The top ten are in the accent, and each of them is labelled with its
rank (#431), as the legend's "Top 10, named by rank" says. With the script,
the ranks' marks are set at the size the chart is drawn (#187): ranks whose
dots are less than 12 px apart share one mark, and each mark sits beside a dot
it names, to its right or else its left, where it covers no top-ten dot, meets
no other label, stays in the card, and where it can has no other top dot
nearer than its own. A mark that names a column of dots, as on the floor, can
find no such place on one line: it is then tried on two lines, and then on
three, set towards its dot. The marks wait, unseen, until they are set, and are
set again when the window's size changes. Without the script they are where
the build sets them: dots within 6% of the plot across and up share a mark,
beside the first of them, which on a desktop's wide chart can run a mark across
the other dots it names, and on a crowded chart across another mark. Each
diagonal is
labelled where it leaves the plot, except "own pace" on a phone (#34): there
the dashed line and the 3× line can leave by the same corner, and the two
labels printed on top of each other, so below 768 px "own pace" sits beside
its line, 60% of the way along it, below and to the right of it, where a row
is only when its recent pace is under its usual one. A label starts just past
its line's end, or ends at it past 80% across. On the plot's top edge a label
ends at it only where, started past it, it would pass the plot's edge or meet
the label to its right on a 360 px phone's plot, about 240 px wide: formula
3's usual pace has no floor, so its axis can start at 0.1 and span a decade
more, and the 3× and 10× labels, one ending at its line and the other starting
at its own, met there (#428). The
axis's title stands 4 px higher on a phone, clear of the guides' labels on the
plot's top edge. The plot has room above its top tick, as it has at either end
across, so that no dot sits on that edge: a rank's mark is set level with its
dot, and the mark of a dot on the edge rose into the row of those labels, with
the script and without it (#441).
With the script,
the dot nearest a mouse's pointer names its repository, its rank, its
place across by the word the table's column gives it (its baseline under
formula 2, its usual pace under formula 3), its recent pace, and its growth in
a readout, each copied from its
line in the table, and a click on it goes to that line. A tap, the keyboard,
or the field under the chart, "Find a repository", chooses a dot (#29): the
dot is marked and the readout names it until another is chosen, or a tap away
from every dot, or Escape, dismisses it. A finger fires no hover, so on a
touch screen a second tap on the chosen dot goes to its line. The chart takes
the keyboard's focus, which chooses the first rank; the arrows step through
the ranks, Home and End go to the first and the last, and Enter goes to the
line. The field chooses the first by rank whose name holds what is typed,
Enter the next, and it says how many hold it, or that none does. While a dot
is chosen the ranks' marks are not drawn, since the first ranks' crowd one
another, and only the readout names a dot. The readout sits beside its dot,
on the side where it fits, or over or under it where it fits on neither, as
on a phone, and wraps a long name, so that it stays in the card. Under the chart,
the table gives every repository in words, so the chart holds nothing a
screen reader cannot reach. Below 768 px a name's owner and its slash stand on
a line of their own in the table, in `--text-3` at 13 px, and the name starts
below, so that a name breaks at its slash and not inside a word (#147): only
a single word that, with its mark, is wider than the column is broken to fit.
The line break is generated content with empty alternative text, so the link
and what a screen reader hears still read `owner/name` as one run. From 768 px
the owner is in the name's own ink and type again, on the name's line. A name
opens GitHub in a new tab, titled "Opens on GitHub", with the mark after it,
as a month's names do. A rank reads "#1", as a month's best rank does, and
opens its repository's row on the board day the page shows, by `?open=`
(#598). The chart's readout gives it with the sign too, as it copies the
table, and the chart's marks without. Up to 390 px wide the columns stand 6 px
apart, not 8 px, with the figures at 13 px, so that the mark takes no room
from the name. `pace_chart` in
`sitebuild/charts.py` places the dots from the file's own numbers: the usual
pace is the divisor the file gives, and the recent pace its recent stars over
its recent days. The page's words are those of the formula that ranked the
newest board (#428). Under formula 3 the usual pace is the repository's own
pace before its last two or three days blended with the pace expected of its
size, which has no floor, so the axis starts under 1 star a day where a dot
does, and the table's column is "Usual, a day". Under formula 2 it was the
baseline over the twelve days before the last two, or the floor of 1 star a
day under it, a note under the chart counted the dots on that floor, and the
column was "Baseline, a day". The readout names the place across by the
column's name, which the build writes on it.

**How it works.** The page draws how a board is ranked as one flow diagram of
the checks a repository goes through on a board day, in the order RisingRepos
makes them (#214): a spine down the left, a box for each check and each step,
and beside each check, or under it on a phone, its way off the board. A box's
shape says what it is: a diamond for a check, a square for a step that works
something out, an oval for the start and for "On the board", and a dashed edge
for a way off, and a key along the diagram's foot says so. Each branch is
labelled YES or NO in small capitals. The spine, its arrows, and the branches
are in `--text-3`, and the accent marks "On the board" and the path the chosen
example takes. Four made-up repositories, Breaks out, Fast but steady, One
big day, and Just found, are buttons like the filter's: pressing one lights
the boxes it
passes through, marks where it stops, and shows its figures above the diagram,
or beside it from 1,100 px. Each figure's label, in `--text-3`, has a line of
its own, and its sum the card's width under it, so that no sum breaks across
lines, as many did in a column beside the labels. The rule a sum is held to,
the words after its comma such as "3 or more", stands at the right end of the
sum's line in `--text-2`, or of the line under it where the two do not fit,
and the comma is left for a screen reader alone (#382). It sits inside the
sum so the reader hears it immediately after the figure (#392). Breaks out,
the page's worked example before the diagram, is lit in the markup with its
figures, so the page is whole with scripts off, and the buttons show only
with them on. The star bands under "Is
its star band held today?" are the newest board's own, worded as its filter
words them, and so is the band an example on the board falls in. Every check
and number from "Was it counted on the board day?" to "Did it gain a fork?",
and the order of a board, is formula 3's, which
`DESCRIBED_FORMULA` in `sitebuild/__init__.py` names, written into
`how-it-works.html` by hand from RisingRepos's code, since a board day's file
brings none of the formula's rules. So when RisingRepos raises the formula's
version, the diagram is redrawn from that code and `DESCRIBED_FORMULA` raised
in the same change (AGENTS.md, "How it works is written for one formula").
The other three checks are written by hand from RisingRepos's code too, but
are not the formula's, so RisingRepos changes them with no new version and
the page's notice never shows for them: "Is it followed?", which its
collection decides (every repository at the star floor or above that is not
archived), the hold, and the exclusion, which its board decides (a rising
repository of a kind the site never lists, left off while it keeps its score,
AndrewGodlewsky/RisingRepos#417). Whoever hears of a change to any of the
three redraws it on the diagram (AndrewGodlewsky/RisingRepos#434). The answer
on the sections beside a board takes every figure of their rules from
`sitebuild/sections.py`, which is written by hand from the same two files of
RisingRepos's and is not the formula's either: whoever hears of a change to
those rules changes them there, and redraws the answer where the change is
more than a figure (#619). It says that its figures are the rules in use now,
since a board day's page states none and links here (#626). The
page names the formula under its title, and when the newest board was ranked
by another, it says so first. It carries no notice of an old board, which
would hide its text. Under the diagram, six questions are answered in plain
prose, each heading worded as the question people ask: what Rising Repos is,
how it differs from GitHub's Trending list, why a fast-growing repository is
not on a board, what the two sections beside a board are, which repositories
gained the most stars on a board day and how to follow the boards (#315,
#619, #685). The answer on order compares Breaks out with Just found to
show why the larger gain can have the lower rank. Within a site, the page
whose title and paragraphs match the question asked is the one an AI answer
cites (arXiv 2610.15033). Their figures are the diagram's, the formula's and
the star floor of who is followed, so a redraw of the diagram redraws them
too, and they say nothing of
how GitHub ranks its own list, which GitHub has not published. `/llms.txt` and
For agents link the first answer by its id, `#what-it-is`. Under "The type",
it names the fonts and links to their licence. The diagram's rules are in this
page's stylesheet alone. The prose under it shares its rules with For agents
and the page for testers, where a word or an address too long for the line
breaks (#771).

**For agents.** Near its top it gives a prompt a reader can paste into their
own assistant, in the mono face inside a box, and a button that copies it. A
browser that refuses the clipboard gets the prompt selected instead. With
scripts off the prompt is there to select and the button is not (#826). The
prompt asks for what each project does and how it works, and both this page
and `/llms.txt` say that a result's profile gives the two, since an agent
that misses it reads each README on GitHub instead (#832). From
1,000 px the page is two columns that fill the site's width: the opening
beside the prompt, then what concerns the boards beside what concerns the
search. A single column of running text left half of a computer's screen
empty, and one as wide as the screen would hold lines too long to read.

**Search.** A blank visit to `/search/` shows the first ten repositories
by stars on their last board day, once per GitHub id (#828). They come
with the page, so it makes no request on arrival. Search can start from
a name, task, topic or filter. A shared address asks the same service
as the form, including for later pages of the unfiltered archive.

The Game development preset (`/search/?topic=game-development`) searches
every board day. Beside it are links to just the AI skills, engines or
development tools (#823). Each link shows its count across the archive in
Rising Mono, inside the same oval as a result's topic. The links wrap below
the search box and give way to the filters when a search starts. A press
keeps the language and board window. With scripts off, Game development
leads to the query service's HTML list.

Search normally requires every topic chosen. To find any of the three
groups in one search, `sitebuild/game_development.py` adds one topic under
Game Development to each matching repository in the catalogue. It uses the
newest row for each GitHub id, the summary's groups and signs of game
development in the name and headline or, without a headline, the description.
A skill for an engine counts under AI skills. A match is a selection by
those clues and can miss a project whose summary never mentions its use in
games. The summary on the board keeps its original groups. The query service
can use the extra topic for filtering, suggestions of related repositories
and counts across pages, as it does any other.

The trail comes before the form so that Back stays in reach even with
seven filters on a phone (#603). It stays at the top as the reader
scrolls (#838). Back names the previous step. Forward retraces a step,
and Start over clears the search in one step that Back can undo. The steps sit
between Forward and Start over, on their own line below 768 px. The current
one is underlined in the accent. Any earlier step opens that search again.
On a long trail the steps scroll sideways to keep the current one in view.

Search leaves 16 px above its heading and 6 px below. Clear all returns
to the full archive. The search box spans the page and the slash key
takes the keyboard there. The count shares a row with Topic Explorer,
Filters, Language and Order from 880 px. Below that width the four
controls sit in pairs under the count. Topics and filters can be
removed individually. On the wider screens suggestions leave the
filters beside the count in reach. Related has its own order, so only
the filters and language follow its search box (#828).

Topic Explorer and Filters open in place, one at a time. The results
keep the full width. The map and list offer the same choices. On a
blank visit the map starts with the six most common subjects, the
Game Development preset and Uncategorised where there are repositories
without a topic. Each subject shows up to three popular topics. A
button gives the number left and reveals them in place (#840).

Show more subjects adds the next ten largest under those rows, each
with its top topics, until every subject is on the map. Uncategorised
stays last. The keyboard goes to the first new subject. Show fewer
subjects returns to the opening rows. The number shown is kept with
the step, so Back and a refresh find the same rows (#848).

Browse all subjects opens the full directory, with the counts across
the whole archive. It starts in order from A to Z. Most repositories
puts the largest subjects first, and the largest topics first inside
each. Changing the order keeps the search words and any open subjects
(#844). Opening a subject reveals all its topics. Two letters open
matching branches.
A repository counts once per subject even when it has two topics
there. It can count in several subjects. Uncategorised stands apart
from the subject and topic totals. Choosing it replaces any topics
and choosing a topic replaces it, keeping the other filters (#840).

After a search the map offers up to ten topics counted across all
matches. Each appears once under its own subject. Two topics shared
by a repository need not belong to the same subject. A press selects
just the topic named on the button (#838).

From 768 px the map connects the current selection to each subject.
The lines stop at the first and last rows, even when a name wraps.
On a phone the groups stack without lines and List comes first. List
writes each full path. More topics opens the same directory.
While counts change, the old choices dim and cannot be pressed. With
scripts off the starting subjects are a plain list.

Narrow keeps the words and adds a subject or topic, up to six choices.
Re-centre starts with the chosen topic alone and keeps the filters.
When there is a previous step, the map's centre goes back to it. Each
choice asks `/api/discover` once, with one `topic` per choice and
`graph=topics` for counts across all matches. An earlier reply changes
nothing. A reply without the counts still gives its results. Both guides
for visiting agents describe the same choices.

Surprise me sits beside Narrow and Re-centre, in the pager's button
style (#605). It replaces the words and topics, keeps the board window
and resets the other filters and the order. The chosen topics appear
above the map, or above the matches on a phone, with their full paths, and the
page brings them into view when a phone's screen ends before them. When there
are matches, the words after the topics say that each has both. The address and
Back work as for two topics chosen by hand.

For each window the build takes a repeatable sample of up to twelve
distinct pairs. Each pair comes from one repository's summary and
spans two subjects. The repository must appear in the window, counting
only board days with rows. Search picks at random, skipping the current
pair when it has another. With no pair it leaves the search alone and
makes no request. If a wider window would help, Try any board day
offers to search the whole archive. The reason goes when the window
changes or a search runs.

Three text links under Results open live searches for self-hosted photo
albums, PDF extraction in Python and
Windows performance (#525). They use the ordinary body links. A click runs
the search on the page, as the same task under the box does. It brings the
status line into view on a phone, and Back returns to the link (#722). With
scripts off, or in a new tab, a link opens the query service's own plain
page, where following a result opens its profile. Both agent guides take
the same searches from `agent_copy.TASK_SEARCHES`.

Clicking the empty box or pressing Down in it offers those three tasks by name
(#604). Typing adds a text search and looks for the words in the tasks,
subjects, topics and repository names. The list offers up to two subjects,
three topics and three repositories. A subject or topic with a word that
begins with what was typed comes before one that only holds it inside a word,
so "table" gives Table Extraction before Printable Furniture (#726). A topic
gives its full path. The repository names come from the results at hand and
the newest board's first 50 rows. Suggestions need no request.

The menu opens under the box, with each kind of choice in the second
ink beside its name. Long names wrap. Up and Down move a ring through
the choices while the keyboard stays in the box. Escape puts the menu
away and keeps the words. Enter takes the ringed choice. With no choice
it submits the form as Search does. A tap makes the same choice in one
step. A task starts from its example, a subject or topic replaces the
words and topics but keeps the filters, and a repository starts a search
for its full name with name matches first.

Language includes every language a board lists and any that only an
example task names, so Back and a shared address keep the task's
language (#604). The menus keep the height, edge and corner of a board
menu. Filters holds the board window, star band, licence, age, best
rank and appearances. They stand in pairs on a phone, three to a line
from 768 px and on one line from 1024 px (#828).
The menus have 14 px labels in the second ink. Each option gives the
number of repositories it would leave across all pages, with the other
choices in the last search kept. The first option clears that filter.
Apply filters and Search both submit all the choices together. The build
gives each option its value, so changing a label leaves shared addresses
intact.

The same request asks for `scope=rising` and `facets=1`. The map, the
results and the counts cover only repositories that appeared on a board.
The query service counts each choice before paging and returns the
count for clearing a filter under the empty key. Within a group it
counted, a choice left out means zero.

A browser can draw the page while it is still arriving, and none of Search's
own parts moves when the rest comes (P11, #750). The trail, the search box's
row, the filters and the head of the map are each drawn once their own last
part is in, and wait for nothing after it. The line of the trail holds a
step's height, since the script writes the first step only when the whole page
is in. Order stays at the right of the status line's first row from 880 px up,
however long the words are. A shared address that names a topic keeps a line
for the chosen topics, so that the map and the results stay in place when the
script names them there.

A shared search makes room for the menus before the first frame. Each
request clears the old counts. While it runs, each new menu with no
selection is disabled. If a group is missing, Unavailable takes the
place of its menu at the same height. A choice the service cannot yet
count stays in reach to clear. A cached catalogue in format 1 has no
age or band figures (AndrewGodlewsky/rising-repos-api#22).

The window takes the last 7, 30 or 90 board days with entries. Language,
star band and licence are those on each repository's last board day.
Age counts UTC days from creation to that day, in three ranges from
0 to 90, 91 to 365 and over 365. A missing age or band reads as Unknown.
A missing licence reads as Not given, a licence GitHub could not name
as Other (not identified). Best rank in the top 10, 50 or 100 and at
least 2, 5 or 10 appearances count the whole history, even in a window.

Each result opens with the repository's name, drawn from the rules a board's
row draws its name with, so that the two read alike: the owner and its slash in
`--text-2` at 14 px, and the name at 16 px and 500, underlined in
`--line-strong`, which takes the link's colour under the pointer, with the
turned arrow after it. It opens the repository on GitHub in a new tab, titled
"Opens on GitHub". The name stays 16 px from 768 px up, where a board's grows
to 17 px, and a visited one does not dim. A name not held to owner/name is no
link, and is shown whole as plain text (#383).

Order sorts all matches before paging, by best match on a search unless
the reader chooses newest board first, name matches first, most stars, most
board days or best rank (#533). A search looks for a name or a task across
the archive, including README summaries. Each result says which words matched
where, which were missing in a partial match, how many boards listed the
repository and its best rank. The board count opens its full history on
demand, newest first, from the profile under its GitHub ID. Only days on
which the name differed need an entry in the page's table of earlier names.

Repository, Language, Stars and Best rank use the same grid as each row.
Below 768 px the figures have their own labels instead. The chevron or
a press on the row opens What it is and How it works side by side in a
bordered panel, one above the other below 768 px. The owner's description
stands in for a missing summary. GitHub and Last board lead to the
project and the last board that listed it, beside the licence and date.
The board count opens the history at the foot of the panel (#836).

Search asks for full results, ten to a page. The first page carries the
same fields, so opening a row needs no request. Board history waits for
its own disclosure. Related gets short profiles and shows its details
in one column. There, details and history share one request (#836).

Under those words stand up to three of the repository's topics, each a
button 32 px tall at least, in `--text-2` on `--surface`, with an oval edge
(#725). A button gives the topic's own name, and its title the whole path.
When two topics of one repository share a name, as Knowledge Graphs does
under two subjects, both show their paths. A topic adds to the search or
starts a new one, as Narrow and Re-centre say for the map. One the search
already has cannot narrow it, so it is plain words, and so is one that the
page has no id for. A middle dot parts two that stand side by side as words.

Related sits opposite the board count, in the pager's button style (#602).
It opens a step in the trail. Its address is `/search/?related=` and the
repository's GitHub ID, and nothing of the search that led there, so that
the view can be shared (#725). The order takes the map's place, over the
repository's current name, which opens it on GitHub, and its topics. Each
result lists the topics the two share under its description. These topics
are buttons too. Each opens that topic by itself and keeps the filters,
since neither the switch nor the topics chosen before are on show here. The
name, board day and board history work as in the search. Back to that search
uncovers the same list, including any board histories left open. It restores
the words and filters as the reader left them, even an unsent draft. The
keyboard and the page return to the chosen button even after a jump to the
top.

The tab keeps the search and one list of neighbours in reserve (#602).
Choosing Related on a neighbour keeps that list with its histories open.
Choosing it again replaces the list in reserve. Returning to an older
list of neighbours asks for it again, with histories closed. A new search
or a reload lets both lists go.

Opening this step asks for `/api/related/{github_id}`, by numeric GitHub ID
with no query parameters (AndrewGodlewsky/rising-repos-api#20). The reply
gives up to ten other repositories, most shared topics first. Ties go by
newest board day, then board rank. Each result pairs `shared_topics` with a
`profile`. An empty `topics` means the repository has no assigned topics.
Otherwise an empty `results` means no other repository shares one. Both
guides for visiting agents describe the same read.

An address with `related` opens that view from the first frame and runs no
search (#725). It comes before anything beside it: words, filters and topics
there only wait in the form for the next search. Only a whole number above
zero counts. With any other value the page reads the rest of the address as
if `related` were not there. The page opens at its top, as a shared search
does, and leaves the keyboard alone. The view holds a screen's height until
the answer is in, and what it says of itself stands over the name, so the
answer moves nothing already drawn. A short answer then gives back the height
below this screen, where the foot comes up unseen. A number that the
archive does not have and a service that gives no answer are each told in
words, one pointing to the search box and the other to a reload.

Each result gives the last board day and the rank there. The day is in the site's short form, "28 Nov 2026", as the day bar and
an opened row write a day, inside a `<time>` that holds the day itself, and
the script words it from the months the build writes into the page from
`SHORT_MONTHS`. It links to that board day with the repository's row named by
`?open=`, so the board opens the row and scrolls it into view, as it does for
a shared address. Only a name held to owner/name is put into the address, and
a board that does not list the name opens no row
and loads at its top (#308).

The number of a result's best rank leads to the first board day at that
rank, which the query service gives as `first_best_day`, and opens the
repository's row there under the name that board listed. It is underlined as
the last board day's link is, and a screen reader hears the day after the
number, as on a month's page. Without such a day the number is plain text
(#599).

Each search a reader runs, and each press of Previous or Next, puts its
address in the browser's history, so that Back returns to the search or the
page before it, and from the first one to the page the reader came from. On
Back or Forward the box and the menus are set from the address
unless the tab kept a draft for the step that led to Related. A menu the
address does not name takes its default. A shared address gives each
subject or topic by its taxonomy id, one `topic` per choice, up to six.
The filter for repositories without a topic uses `topic=uncategorised`
(#840). Search takes only ids in its own list and ignores repeats.
Clear topics keeps the words and menus, even on a first visit with no
matches (#601).

Typing alone adds no step. The tab keeps the trail in its own history. Going
back restores the map or list, the choice of Narrow or Re-centre, the place
down the page and the keyboard's place. Once the screen has been turned, that
place can be far from the control the keyboard returns to, so the page goes to
a control that was in sight (#723). A refresh returns to the same place, which
the page saves once the reader has kept still for 0.3 seconds. It leaves the
keyboard alone for a reader who had only scrolled. Within the results the
keyboard goes back to the same repository, even after a reader has opened the
board history of an earlier result. The page asks for the matches again unless
there are no words or topics or the list is still there under Related. A step
that changes only the fragment, as "Back to the top" does, asks for nothing
and leaves the form as the reader left it. Back from the top returns to the
same place down the list. After Previous or Next the keyboard stays on the
button pressed, and when that button is disabled on the page it led to, as
Next is on the last, it goes to the status line that gives the count, which is
out of the Tab order (#425).

An address can name a page past the last, as a shared one does once fewer
repositories match. The status line then says which page was asked for and
how many matches and pages there are. In place of Previous and Next stand Go
to page 1 and, when there is more than one page, Go to last page with its
number, in the same style. Either keeps the search, and Back returns to the
address that led there (#724).

The service refuses some searches, with 400 or 414 and no reason, and the
status line says what to change (#727). A search takes up to 100 characters,
and the line gives the number this one has. It takes a page up to 1,000,000,
and past that the reader can go to page 1. For anything else the line asks for
fewer words, topics or filters. A visitor who sends more requests than the
site allows is answered 429, and is asked to wait ten seconds. Any other
status, or no answer, is told as a service that could not be reached. "No
repository in the archive matches that search" is said only when the service
counted none, or listed none on page 1 without a count.

**Languages.** At `/languages/` (#310), under a day bar that leads back to the
newest board, as History's does: a title block, whose opening line names the 30
days it covers and says that a repository's language is the one GitHub named
for it on that board day, then Baseline's table, 880 px at most, of every
language on the boards of those days, the most repositories first. Until #652
it held ten of them, and left out C# and Java, which shared the eleventh place
on 26 December 2026. A row gives the language, at 500; its line; its highest
count; its count on the newest board, and under it the language's share of
every row of that board, those with no language GitHub named among them, as
"23.8%", in 12 px on a 14 px line in `--text-3`, so that the two stand no
taller than the line; the change in that share from the board 7 days before,
under "Share in a week, points", to one place, "+1.3", "−4.9", or "0.0", which
a screen reader hears with "points", the share it is measured from, and that
board's day, and which is in the ink at 500 when it rose, and not in the accent
(P8); and its leader, under "Leading on the newest board": the row of that
language the newest board ranks highest, as "#6 owner/name" (#375).
Where the newest board lists the language, its name is a link to `/?lang=` and
the language percent-encoded, which the board's filter reads, and the leader a
link that adds `&open=` and its name, so that the board opens on its row. The
name's link is stretched over its whole row, under the leader's link, so that a
tap anywhere else in the row opens the board. Before, only the name and the
count did, and on a phone the name of "C" was 9 px wide (#430). The count is no
link of its own now, so the keyboard and a screen reader meet one link for the
language and one for its leader. Under the pointer, or a finger, such a row
takes `--accent-soft`, as a board's row does, and its name takes the accent of
a link under the pointer. A language the newest board does not list links
nowhere, since the
filter does not offer it, and its leader is a dash, which a screen reader hears
as "No repository on the newest board". The leader is a column 19 em wide at
the least, 16 px from the change in share, which wraps a long name. Below 768
px a sixth column does not fit a 390 px phone, so the column is hidden, and the
leader is a second line under the language's name, "Leading:" and its link, in
13 px in `--text-2`, with its owner in `--text-3` as Baseline's names have it
on a phone, and the language's column is 7 em wide at the least, so that the
table still fits a 360 px screen. That line runs the table's width under the
row's line and figures, 8 px above the row's foot, on one line that a name too
long for it ends in an ellipsis, and the row's cells keep 2 px, the line of 13
px at 1.45, and 8 px under them for it, so that a row is about 74 px tall
(#410). The line keeps 4 px inside its edges, which hide what passes them, for
its link's focus ring (P14). In the language's column alone it took three or
four lines and broke names inside a word. It is still the language's cell's, so
a screen reader hears the one of the two that shows. The line is an SVG the
build draws, 36 px tall, stretched to its column as Baseline's chart is, with a
stroke that keeps its width: 1.5 px in `--text-2`, and the newest board's count
a dot in `--text`, so that a count of a language takes no hue (P8). Each
language's line has its own scale, from 0 at its foot to its highest count at
its top, which its row gives, so that a language of 15 shows its moves as
plainly as one of 90. A day with no board, and a board that held a star band
back or listed no repository, are a gap in the line, a board alone between two
gaps a dot, and no change is told across one, so that a hold never reads as a
fall (B3). Each line is an image named in words: the language, its count on the
newest board, and its highest and lowest counts with the first board day of
each (P13). Under the table, notes in the quiet aside's type say that each
language opens the newest board filtered to it, when one does, what the scale
and a gap are, what a share counts, the first language listed worked through as
an example of a change in share, its counts and shares on both boards, or why
no change is told, and how many of the newest board's repositories had no
language GitHub named, which are left out of the list. When the newest board
holds a band back, the note says that its counts leave out that band's
repositories.

A count's change in a week read a larger or a smaller board as every language
rising or falling: on 19 December 2026 the board had 265 rows against 120 a
week before, every language's count rose, and five of the ten had a smaller
share (#442). So the change is of the share, in percentage points, as the
owner chose, worked out exactly from the two boards' counts and rows and
rounded once, half up. A held or empty newest board gives no share, since the
share of every row of it is not known, and no example, so that a hold never
reads as a fall (B3). The lines and the highest counts are still counts of
repositories. In forced colours the line and its dots take the text's colour.

With scripts off the table shows every language and the page has no control
(P3). With scripts on it shows the first ten of its rows, which the stylesheet
cuts by their place, so that the page is as tall in its first frame as it
stays (P11). Beside its heading, and under it on a phone, are a search box
that keeps the languages whose name holds what is typed, and "Show all" with
their number, one of the filter's buttons, pressed while all of them show.
The filter looks through every language, so "Show all" is disabled while it
holds words. After "Show all" is "On the newest board" (#770), another such
button, since on 30 December 2026, 41 of the 67 languages had no repository on
the newest board. Pressed, it leaves every language that has one, not the first
ten of them, so "Show all" is disabled then too, and the filter and the sorts
work on those left. Pressed again, it brings back what was shown. It is there
only when it would hide some languages and leave some (P3). With it there, the
filter has a line of its own below 768 px, over the two buttons, and the
heading has one up to 900 px, so that no button is left alone on a line. A page
of ten languages or fewer has none of the three. The headings
Language, Highest, Newest board, and Share in a week sort every language, and
so change which are the first ten: each is a quiet link's underline, which the
script makes a button of the same size. A press sorts from the largest, or a
name from A, a second press turns the order round, and a third brings back the
order the page was built in. The heading sorted by is in the ink with an arrow
past its words, which takes no room, and says which way in `aria-sort`. A
column that tells no change offers no sort. A line in 13 px in `--text-2` over
the table says how many languages show and in what order, "Showing 10 of 64,
by newest board, largest first", or "Showing 26 of 67, on the newest board,
most repositories first", and a screen reader hears it change. A
language's words are kept whole up to 7 em, which holds "SystemVerilog", and a
longer word breaks, so that no name widens the page past its screen. A
language past the tenth gives its place beside its name, "11th", in 12 px
Rising Mono in `--text-3`, by its repositories on these boards, and those
level share a place: it is a count's order, as a month's list is, and no rank
of a repository (B1). In forced colours each button is outlined once pressed.
What a reader chooses here is kept nowhere (B8).

Below 768 px a column's heading may take two lines, so that the table fits a
390 px phone, and below 1100 px "Share in a week, points" takes two, so that
the line is not squeezed to 81 px at 768. Below 360 px the columns lie 6 px
apart in place of 8, the language's column is 6 em wide at the least and the
line's 40 px, and a language's words are kept whole up to 5.5 em, so that the
table fits a 320 px phone, and a window as wide whose scrollbar takes 15 px of
it. On the phone it was 327 px wide where the page leaves it 288, and its last
column, the change in share, lay past the screen's edge (#769).

**The share image.** Each board day's `share.png`, which a link's card shows
on Discord and X (#35), is 1200 by 630 pixels, the size both cards draw a
large image at, on the light theme's page, `--bg`. "Rising Repos" is at its
top in Rising Sans 500, 40 px, in the accent, and under it "The daily board
for" the board day, written out, in Rising Sans 400, 52 px, in the ink. Then
the board's first three rows, each its rank in Rising Mono 500 in the accent
and its full name in Rising Mono 400 in the ink, at 56 px, one under the
other. A name too long for the 968 px beside the ranks is wrapped, after a
`/`, `-`, `_`, or `.` in the second half of its line where there is one, and
at the last character that fits where there is none, and the names are made
smaller, 2 px at a time down to 16, until the three fit above the image's
foot. A board with fewer than three rows shows those it has, and an empty
board says "No repository is on this board." in the second ink, as its page
does. The pairs are those of the page: the ink, the second ink, and the
accent on `--bg`. `sitebuild/share.py` lays the image out as lines of text,
which the tests read, and draws it from that layout; the drawing is looked
at. Every face is opened with Pillow's basic layout engine, as its build for
Windows has no other, so that a name wraps alike on the machine and on the
build job.

**Links and focus.** A link in running text is underlined in a quiet line,
which takes the accent under the pointer. A repository's link underlines only
the name, and is followed by a mark that it leaves the site for GitHub, in a
new tab (#30): the type's upwards arrow, turned to point up and right, since
the type holds no arrow that points that way. The stylesheet draws it after
the link's text, in the link's colour, with empty text for a screen reader, so
it dims with a visited name and the name a reader, the search, and a screen
reader read is the name alone. A part that is turned is laid out as a box of
its own, and a line may break before one, so everywhere but on Search
the mark is drawn after the name's last three letters, which the build wraps
in a span that does not break: the mark always shares its line with them, and
a long name still wraps before them. On a board that span is inside the name,
so the mark sets the link's own type, 15 px and regular, as it did when the
link drew it (#384). A month's page marks each name it links to GitHub, in a
new tab, with the same rule (#376), and so do Baseline's table (#598) and
Search each result's name, which takes a board's own rules for the owner and
the name as well (#383). Search still draws the mark after the link itself, so
there it can begin a line of its own. A browser lets a visited link change
only its colours, so the visited state is a change of colour. To see it in an
automated browser, whose fresh contexts record no visits, force the state on a
link with the DevTools protocol's `CSS.forcePseudoState` and `visited`. Every
control, link, and `<summary>` shows a 2 px ring in the accent when the
keyboard reaches it, and so does Search's status line when the script puts the
keyboard on it (#425).

**Forced colours and motion.** In forced colours, the drawings made of
backgrounds take system colours, each row's line of its stars and its dot take
the text's, `CanvasText`, over its dashed floor, with no fill under it (#477),
Baseline's legend keeps the page's, as its
chart's dots do, and History's cells, which lose their shades, keep an edge,
the newest one's in the highlight. There a board with no repository has a
dashed edge in the system's grey text where a board's is solid, and a day with
no board keeps its hatch in that grey, so that the three are told apart
without the shades, and the legend shows the two swatches for them (#91). How
it works' arrowheads, the marks in its boxes, and its key's path keep their
drawing in system colours, since forced colours would turn an arrowhead's
clear sides to ink (#214). With reduced motion, nothing transitions, and the
page brings an opened row into view in one step (#357).

**The notice of an old board.** A page is built only when something is
pushed here, so when the publishing stops, no build runs to say so, and the
newest board goes on looking current
([AndrewGodlewsky/RisingRepos#56](https://github.com/AndrewGodlewsky/RisingRepos/issues/56)).
So every board day's page, the root among them, History, Baseline, and
Languages carry the notice's part of the page's script,
`sitebuild/templates/old-board.js`, which works out each time the page is
opened how long ago the newest board was published, by the reader's own
clock. Every one of those pages measures
from the newest board, so an earlier board day's page says the same as the
root.

| The newest board's age | What the page shows |
| --- | --- |
| Younger than 26 hours, or a clock set behind its publish time | Nothing new: the page exactly as it was built |
| 26 hours or more, but less than 7 days | A notice under the site's bar: "**The newest board is 3 days old.** It is the board for 10 November 2026. A board is due every day, and none has come out since." |
| 7 days or more | The notice reads "**No board is shown: the newest is 10 days old.** It is the board for 3 November 2026. When a week passes with no new board, the site stops showing its boards, so that an old ranking is not taken for a current one.", and what `<main>` holds is hidden |

- 26 hours exactly counts as old, as it does for the stale check (see "The
  stale check"). The age is in whole hours under two days, and in whole days
  from then on. The build writes the board day into the notice with the same
  filter as every other date on the page, so the script works out only the
  age.
- The notice is a box on the surface, up to 640 px wide, with its first
  sentence at 500, between the site's bar and the day bar. It is words, not a
  colour or a badge, so it reads the same to a screen reader.
- **Nothing moves.** The page's one script is in the `<head>`, and the notice
  right after the site's bar, so the script runs before the browser has read
  the notice, the day bar, or the board. It watches for the notice as the page
  is read, and a notice it shows pushes down nothing already painted. From 7
  days it sets `data-withheld` on `<html>`, and the stylesheet hides what
  `<main>` holds, which has not been read yet either. `<main>` itself stays,
  so the page keeps its main landmark. On a fresh page the hidden notice takes
  no room.
- **With scripts turned off**, or in a browser that refuses the script, the
  page is the fresh page: the notice stays hidden, and the built page holds
  none of its words, so nothing on it would be false on a fresh day.
- **What it touches.** It reads the notice's two `data-` attributes and the
  clock. It writes only its own words, the board day as the build wrote it,
  and the numbers it works out, as text (`textContent`), shows the notice, and
  sets the one attribute on the root. It reads nothing an owner wrote and
  makes no request. A publish time that is not in the exact shape the page
  writes it, or that names no real moment, leaves the page as built.
- **Which pages.** One line near the top of `sitebuild/templates/page.html`
  names the templates whose pages carry the notice. To keep the notice to the
  root alone, make that list `("latest.html",)`.
- **Its tests.** `tests/test_old_board.py` takes the script's text from a
  built page and runs it under Node, through `tests/run_page_script.js`, with
  the clock passed in, and with the page's elements found only once the script
  has run, as a script in the `<head>` meets them. The context it runs in
  records each read of a name that the test's `WATCHED` lists, even a read
  made only by `typeof`, and the tests allow none as the page loads
  (AndrewGodlewsky/RisingRepos#151). The list is a selection of the names by
  which a browser's script makes a request or reaches its window, not all of
  them, so a name it leaves out goes unseen. The test file runs the script on
  every page that carries it: a second short of 26 hours and at 26 exactly, a
  second short of 7 days and at 7 exactly, at 10 and 400 days, with the clock
  set behind the publish time, and with malformed publish times. It runs the
  theme's part too: a kept choice, a press, and a press back to the browser's
  own setting. It also checks that the policy names the hash of the script's
  exact text, so a script whose text no longer matches its hash fails the
  tests rather than being refused by readers' browsers.

**What a later page keeps.**

- The site's bar, and a bar of its own under it for the page's place, which on
  a board is the day bar with the date as its heading.
- Rising Sans for words and Rising Mono for figures, inside the page. No font
  file, and no third family.
- The colours in the table, each with its one job: the accent for what a
  repository gained and the board's top, amber for what is new, the red for a
  loss, the neutrals for the rest. A new text colour comes with a background
  that gives it 4.5:1, in both themes, and a line in `tests/test_colour.py`.
- An underline means a link, and a visited repository dims. A repository's
  name on a board, a month's page, Baseline, or Search, which leaves the site,
  carries the turned arrow after it.
- Tabular figures for any number in a column.
- A drawing comes with its figures in words, for a screen reader.
- A page that reads at a phone's width (390 px) and a desktop's (1440 px), in
  both themes, with five rows, with hundreds, and with none, and that is whole
  with scripts off.

The look is in `sitebuild/templates/site.css` (assembled from focused partials
under `sitebuild/templates/css/`), which `sitebuild/templates/page.html`
includes in every page. `page.html` also holds the `<head>` with the page's one
script, `site.js`, the site's bar, the notice of an old board's place, which
`old-board.html` holds, the place of the page's own bar, and the colophon.
`board.html`, `days.html`, `baseline.html`, `how-it-works.html`,
`for-agents.html`, and `not-found.html` fill the rest. `latest.html` is
`board.html` with the data contract's two tags in its `<head>`, for the root,
and `nav.html` holds the links between board days that the day bar and a
board's foot share. The script's parts are `theme.js`, `old-board.js`,
`sections.js`, `filters.js` (assembled from `sitebuild/templates/js/`),
`baseline.js`, `days.js`, `how-it-works.js`, `for-agents.js`, and
`not-found.js`. The Python
generator is split across `sitebuild/paths.py`, `sitebuild/formatting.py`,
`sitebuild/history.py`, and
`sitebuild/charts.py`,
all re-exported from `sitebuild/__init__.py` (#252), and
`sitebuild/formula_3.py` and `sitebuild/formula_2.py` word a board by the
formula that ranked it, which `sitebuild/formulas.py` chooses (#428). `PAGES` in
`sitebuild/paths.py` (re-exported in `sitebuild/__init__.py`) lists each page
the build writes, with its template.

## The data

The RisingRepos project defines the files a board day is published as, in its
data contract (`src/risingrepos/publishing/contract/README.md` there), and its
publish writes them here:

```text
site-data/
  boards/index.json                       every board day published, newest first, with its row count
  boards/days/<board day>/daily.json      one board day's daily board
  summaries/taxonomy.json                 optional canonical two-level taxonomy (domains and groups)
  summaries/months/<YYYY-MM>/summaries.json  optional monthly shards of repository README summaries
  contract/index.schema.json              the schemas the files follow, shipped
  contract/daily.schema.json              with them in the same commit
  contract/taxonomy.schema.json           optional schema shipped with summaries/taxonomy.json
  contract/summaries.schema.json          optional schema shipped with monthly summary shards
  established/repositories.json           optional list of the established repositories whose README was read
  established/summaries/<YYYY-MM>.json    optional summaries of established repositories
  contract/established-repositories.schema.json  their two schemas, which the site
  contract/established-summaries.schema.json     wrote first, for RisingRepos to publish
```

The publish wrote its first board days here on 2026-11-12
([RisingRepos#42](https://github.com/AndrewGodlewsky/RisingRepos/issues/42)),
and `site-data/` holds what it last wrote. A publish can write a range of board
days in one commit
([RisingRepos#43](https://github.com/AndrewGodlewsky/RisingRepos/issues/43)).

The build reads the index and every board day it lists, and checks each file
against the schema shipped with it before it writes a page:

- A file that does not match its schema, or cannot be read, fails the build
  with a message that names the file, and no page is written. So does a board
  day in the index whose file is missing or names another board day.
- The index must list each board day once, newest first, since the pages link
  each board day to the ones beside it in that order. An index that does not
  fails the build. The schema's `uniqueItems` alone would let one board day in
  twice with two row counts.
- The index's `row_count` for each board day must be the number of rows in
  that board day's file. A count that differs stops the build, and its message
  gives the board day, the count in the index, and the rows in the file. An
  entry with no count stops it too
  ([RisingRepos#115](https://github.com/AndrewGodlewsky/RisingRepos/issues/115)).
  The pages count a board's rows from its file, so the check is what keeps the
  index's count true for anything else that reads it.
- The pages need `schema_version` 1 or later, which `sitebuild/contract.py`
  states. A file below it fails the build.
- A field the pages do not read is ignored. RisingRepos adds a field to the
  schema and to the files in one publish, so the files still match.
- `partial_days`, which RisingRepos added to each board day's file for
  RisingRepos#45, is read when a file has it and not required when it does not:
  `site-data/` holds files from before the field until a publish writes every
  board day again, and they build as before, with no note on partial days. A
  site built before the pages read the field builds the newer files too: they
  match the schema shipped with them, and the field is one it ignores.
- `daily_job_started_at`, added for RisingRepos#51, is read the same way: a
  file without it, or with null in it, builds with no line on the update. A
  file whose start comes after its own `published_at`, compared to the second
  as both are written, fails the build and is named: the contract gives the
  start as no later than the publish, which a schema cannot say of two fields
  (AndrewGodlewsky/RisingRepos#133).
- `state`, `holds`, `missed_stars`, and `unranked`
  (AndrewGodlewsky/RisingRepos#13) are optional to the pages the same way: a
  board whose file lacks them names no state and no hold, and says of its
  partial days what it said before them.
- `formula_version` (RisingRepos#47) is optional to the pages in the same
  way, and a file that lacks it gets no line naming the formula. Each board's
  rows, its Baseline page when it is the newest, and its agent copy are worded
  by the formula its own file names: formula 3 from version 3 on, and formula
  2 below it or with none (`formula_of` in `sitebuild/formulas.py`, #428).
  RisingRepos publishes every board day again with formula 3 in one commit,
  and until then `site-data/` holds formula 2's files, so a page never words a
  board by a formula that did not rank it. How it works describes one formula
  alone, `DESCRIBED_FORMULA`, and says so when the newest board's is another.
- The seven figures behind a row's score (AndrewGodlewsky/RisingRepos#49),
  `baseline`, `divided_by`, `excess`, `recent_days`, `recent_stars`,
  `days_left_out`, and `score` itself, are optional the same way: a board whose
  rows lack them builds with no score on any row, and no row opens. A site built
  before the pages read them builds the newer files too.
- `pace_for_size` and `recent_forks`, which RisingRepos added with formula 3
  (AndrewGodlewsky/RisingRepos#339), are read only from a formula 3 board's
  rows, whose files always carry them: an opened row gives them among its
  facts. A board is ordered by `pace_for_size`, and the site keeps the file's
  order, as it always has. Formula 2's files lack both, and their schema, which
  ships with them, does not name them.
- `activity` (AndrewGodlewsky/RisingRepos#405), each row's work on GitHub over
  the 30 days before the board day with each day's level, is optional to the
  pages the same way: a file whose rows lack it builds as before, and its
  opened rows draw no activity calendar. A row whose `activity` is null was not
  read, and its opened row says so and draws no days.
- `owned_by_organisation` and `contributors`
  (AndrewGodlewsky/RisingRepos#426), whether an organisation or an individual
  owns each row's repository and how many people committed to its default branch
  over all its history, are optional to the pages the same way: a file whose rows
  lack them builds as before, and its opened rows show neither. A row whose two
  fields are both null was not read for them, and its opened row shows neither;
  a row with an owner and no count says "Not counted", never 0, and a row with
  a count and no owner, whose owner GitHub gave as neither kind, shows the count
  alone.
- `summaries/taxonomy.json` and `summaries/months/<YYYY-MM>/summaries.json`
  (AndrewGodlewsky/RisingRepos#373, AndrewGodlewsky/RisingRepos#374,
  AndrewGodlewsky/RisingRepos#382) are optional when absent so older data
  folders continue to build unchanged. When present, `sitebuild` validates
  every file against `contract/taxonomy.schema.json` and
  `contract/summaries.schema.json`, checks cross-field invariants (sorted unique
  ids, valid dates within each shard's month, canonical group ids or `none_fit`
  alone), resolves canonical group ids to their taxonomy paths, and attaches
  each repository's summary once into a shared `/summaries/<hex>.json` bucket
  (up to 256 buckets total) and stores only a compact `br` bucket reference in
  `days/<board day>/history.json` (AndrewGodlewsky/RisingRepos#387). A
  summary's `headline` is also the line under its row's name (#487). Search
  alone keeps the ids of the groups used in the catalogue, with each
  subject's id and name written once. Where the group id with each word
  capitalised gives the exact label, the build leaves the label out. On the
  first search the script reads back the full paths for the query service.
  Only ids go in a shared topic selection (#601). A summary
  may give `readme_language`, the language its README is written in, or null:
  the site takes the field before RisingRepos publishes it (RisingRepos#416), as
  an optional one, so that a file with it is not refused, and an opened row's
  facts give it only where it is given.
- A summary may also give `kind`, the one form its repository takes;
  `platforms`, up to 5 of the ways it is installed or run; `alternatives_to`,
  up to 5 well-known products its README sets it up as an alternative to; and
  `search_phrases`, up to 5 phrases a developer might search with to find it
  (#613, #614). Each is optional. The schema holds `kind` and each platform to
  a closed list of words, holds each list to 5 values with none twice, and
  holds each alternative and each phrase to one line of 1 to 60 and 1 to 100
  characters. The site took them before RisingRepos published them. Only the
  discovery catalogue reads them, so every other file of a build is the same
  with them or without them (#612, #647).
- Twelve more optional fields of a summary say what a repository plugs into
  and needs (#659): `ai_addon`, `ai_clients`, `llm_providers`,
  `integrates_with`, `built_on`, `requirements`, `data_locality`,
  `commercial_model`, `paper_implementation`, `maturity`, `modalities`, and
  `audience`. `contract/summaries.schema.json` describes each, and holds all
  but the product names of `integrates_with` and `built_on` to a closed list
  of words. They are generated from the owner's README and not trusted. The
  discovery catalogue gives them all. An opened row gives `maturity` too, as
  the stage in its README, in the words of `STAGES` in
  `sitebuild/formatting.py`. It is in `history.json`, so no page carries it. A
  value that has no words there yet is left out, and the build goes on.
- `climbing` and `launches` (AndrewGodlewsky/RisingRepos#505), the two
  sections a board day's file lists beside its rows, Climbing steadily and Just
  launched, are optional to the pages the same way: a file without them, as
  every file published before them is until a publish writes it again, lists
  nothing beside its rows, and so does one that gives them empty, as RisingRepos
  writes every board day before the sections began (#619). Of each item the
  pages read `full_name`, `description`, `language`, and `stars`, as a row
  gives them; of an item of `climbing` its `gained` and `new_forks`; and of an
  item of `launches` its `forks`, and its `created_at` and `fetched_at`, from
  which the build works out how many hours old it was when it was read. They
  read no item's `rank`, and keep the file's order, which the contract gives as
  each item's place.
- `established/` holds the established repositories (#612,
  AndrewGodlewsky/RisingRepos#503): each repository with at least the list's
  `least_stars`, 10,000 when it began, whose README RisingRepos has read, or
  found missing or empty, whether or not it was ever on a board (#633).
  The folder is optional, and a data folder without it builds as before. Once
  it is there, `repositories.json` must be too. It gives each repository's
  `github_id`, `full_name`, `language`, `stars`, `description`, `license`,
  `pushed_at`, `created_at`, `archived`, and `observed_at`, the time
  RisingRepos looked it up, when GitHub gave the rest. It lists them by
  `github_id` ascending, each once, and none with fewer stars than
  `least_stars`, and each of its times must be a real one. Each file under
  `summaries/` is named for the month its summaries were made in, as
  `2026-12.json`, and gives the summaries of the established repositories that
  have no summary of a board, in the fields a board's summary has, less its
  board day. A repository has one summary: one that a board's summary or
  another month's file already gives fails the build, as does one made outside
  its file's month, or a group the taxonomy does not hold. Both kinds of file
  are checked against their schemas,
  `contract/established-repositories.schema.json` and
  `contract/established-summaries.schema.json`, and against these rules,
  before any page is written. Only the discovery catalogue reads the folder, so
  a build with it writes every other file as a build without it (#647).
- A publish writes its own copy of the contract's six schemas, `index`,
  `daily`, `taxonomy`, `summaries`, `established-repositories`, and
  `established-summaries`, and leaves any other file in `contract/` alone. So
  a field the site takes first stays in `site-data/`'s copy of
  `summaries.schema.json` only until the next publish, unless RisingRepos has
  added it too: the publish of 14 December 2026 wrote over `readme_language`
  (#487). The tests hold such a field in their own copy (below). The site
  wrote the two established schemas first (#612), and RisingRepos publishes
  them now: the publish of 24 December 2026 wrote its own copy over the site's
  of `established-summaries.schema.json`. So a change to either lasts here
  only once RisingRepos has it too (#633).
- The fields that RisingRepos added for the site's redesign
  (AndrewGodlewsky/RisingRepos#192) are read since the redesign
  (AndrewGodlewsky/RisingRepos#199): `star_bands`
  (AndrewGodlewsky/RisingRepos#196), the bands a board's filter offers; in each
  row `gained_1_day` (AndrewGodlewsky/RisingRepos#194), the growth column; and
  `star_history` (AndrewGodlewsky/RisingRepos#193), `gained_7_days` and
  `gained_30_days` (AndrewGodlewsky/RisingRepos#194 and #195), and `license`,
  `created_at`, and `pushed_at` (AndrewGodlewsky/RisingRepos#197), which the
  board day's `history.json` gives an opened row. They are optional the same
  way: a file without them builds, its growth column gives the stars a day, its
  board has no band filter, since the contract has the site keep no limits of
  its own, and its opened rows show none of them. A test in
  `tests/test_data.py` shows that only that board's pages change. The contract
  marks `license` untrusted, as it does a description, since the repository's
  owner chose the file GitHub names it from: the page writes it as text.
- The schemas are checked with fastjsonschema, the validator that RisingRepos's
  ADR 0013 chose, at the version RisingRepos's `pyproject.toml` pins. It turns
  a schema into Python, and it fetches whatever document a `$ref` points to
  elsewhere. A schema arrives with the data, so the build refuses one that
  holds a `$ref` that does not start with `#`, and compiles every schema with
  handlers that refuse to fetch anything. A `$ref` that starts with `#` can
  still point elsewhere under some `$id`s, and the handlers refuse that too.
  The build never fetches a reference.

The tests build from their own copy of the contract's example, in
`tests/fixtures/contract-example/`, so that the day's data does not change what
they check. Two tests read the day's files all the same. One builds from
`site-data/`, to show that the build reads it when no folder is given, so a
day's files that fail their schema fail the tests as well as the build. The
token search (below) reads every file git would commit, `site-data/` included,
so a day's file that holds a string shaped like a credential fails the tests.
A test holds the copy in `tests/fixtures/` to the bytes of the contract in
RisingRepos commit `a1d0114c4a06ce5cb82995e443ceac8439c83b95`, with its daily
schema and board days from the later commits that the account of `COPIED` in
`tests/test_data.py` names (#619), whose schema
says when the daily job that published a board day began, numbers the formula
that ranked it, gives each row its score and the figures behind it, and gives
the board's state, the star bands it holds back, and the days its ranking
lacked. It also carries the fields added for the redesign (above),
formula 3's pace for size and forks gained, and the canonical two-level
taxonomy and monthly repository summary schemas and examples
(AndrewGodlewsky/RisingRepos#373, AndrewGodlewsky/RisingRepos#382), each
row's activity on GitHub with each day's level
(AndrewGodlewsky/RisingRepos#405), and the two sections beside a board
(AndrewGodlewsky/RisingRepos#505), which its newest board day lists one item
in each of and its older one none (#619). Its summaries schema also takes
`readme_language`, the four fields of #613 and #614, and the twelve of #659, and
it carries the two established schemas (#612). Both its board days were ranked
by formula 3. Its newest board is held and its older one empty, so the tests
render both. Its newest board's five rows hold
each kind of row formula 3 gives the page to word: a long history, a
repository with no count before its recent days, one read over three days,
and two whose count had stood higher before them (#428). A test of how a
formula 2 row is worded builds from `tests/fixtures/formula-2/daily.json`,
that board day as the example gave it under formula 2, with the schema
without formula 3's fields and the sections, as `site-data/` holds its files
until they are published again.
A change to the contract
reaches it, and that test, by a pull request here.
`.gitattributes` keeps git from changing the line endings of either copy.

Two more files in `tests/fixtures/` keep what a few tests need of real boards,
copied from formula 2's files on 6 December 2026, since a change of formula
publishes every board day again and ranks other rows on it:
`paces-of-november.json`, the numbers of each row of 25 and 26 November and of
4 December 2026, for the ranks' marks on Baseline's chart, and `languages-of-november.json`,
the language of each row of the 30 boards to 29 November, for the counts and
the leaders on Languages (#428).

## The workflow

`.github/workflows/deploy.yml` has two jobs. The daily data push can change any
file in this repository except a workflow, so nothing it can change runs in the
job that holds the Cloudflare credential.

A run can also be started by hand, from the Actions tab or with
`gh workflow run deploy.yml --ref main --repo AndrewGodlewsky/rising-repos-site`
from any folder. It takes no input, and does on `main` what a push's run does,
with every check. It is for a push whose own run GitHub lost
(RisingRepos#354): on 7 December 2026 the run of a data push never left the
queue, and GitHub would neither cancel it nor run it again, so the board day was
not deployed until an empty commit started another run. On any other branch a
run started by hand only builds. The site eval follows only a run that a push
started (`site-eval.yml`), so after a run started by hand it is run by hand too,
from the Actions tab, if it is wanted.

| Job | Runs on | What it does | What it can reach |
| --- | --- | --- | --- |
| `build` | Every pull request, every push to `main`, and every run started by hand | Checks out the repository, installs what `uv.lock` pins, runs the checks (`python -m sitework check --suite`) unless the push is a merge whose tree its pull request's own job checked and passed, builds the pages into `dist`, and uploads them as the artifact `site`. On a pull request it also keeps a picture of each kind of page the pull request altered, as the artifact `pictures` | Read access to the repository. No secret |
| `deploy` | A push to `main`, or a run started by hand on `main`, once `build` has passed | Downloads the artifact, refuses Cloudflare control files (`_worker.js`, `_redirects`, `_routes.json`, `_headers`, `functions`), symlinks, and unexpected file types (#248), writes the site's HTTP security headers (`_headers`) itself (#247), the IndexNow key at the site's root (#316), and `/.well-known/security.txt` (#348), leaves the upload to a newer push if `main` has moved on, uploads with wrangler, and then tells IndexNow of the newest board day's pages | The `deploy` environment's `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`, which GitHub gives only to `main`. It never checks out the repository, so it runs nothing from its files |

For #766 the deploy job can also send the checked files to a Worker after
Pages accepts them. This is off unless `WORKERS_STATIC_ASSETS` is `on` and
the Pages branch is `main`. The job checks the head of `main` again before
that upload. Only the second upload gets the `deploy` environment's
`STATIC_WORKER_TOKEN`. The job writes its own configuration outside the
files it uploads. It names no script and sets no routes. The
[runbook](RUNBOOK.md#ordinary-http-clients-and-the-static-worker) gives the
order of the switch and the way back to Pages.

The deploy job runs wrangler with
`npm exec --ignore-scripts --before=<date> --package=wrangler@<version>`. The
version is pinned in the workflow, npm resolves every package that wrangler
pulls in as the registry stood on that date, and no package's install script
runs. Node is the runner image's own. Every action in the workflow is pinned to
a full commit SHA. `tests/test_workflow.py` checks each of these.

GitHub's own settings hold two things beside the tests (#346, #347). The
repository's Actions settings allow only the four actions the workflows use
(`actions/checkout`, `actions/upload-artifact`, `actions/download-artifact`,
and `astral-sh/setup-uv`), and refuse an action that is not pinned to a full
commit SHA. So a workflow that takes up a fifth action fails until the owner
adds it to that list, under Settings, Actions, General.
`gh api repos/<repository>/actions/permissions/selected-actions` reads the
list. And a ruleset on `main` refuses a force push to it and its deletion, for
everyone, so the history a deploy was made from cannot be rewritten:
`gh api repos/<repository>/rules/branches/main` lists both rules.

**Telling IndexNow.** Bing, and the engines that share IndexNow's pings, learn
of a new board day from the deploy job (#316). Cloudflare's Crawler Hints was
tried first (#159), but Cloudflare says it pings on a cache MISS and names no
other trigger, and every page of the site answers `cf-cache-status: DYNAMIC`,
so it most likely told IndexNow of nothing. Before the upload, the job writes
the key into `/<key>.txt` at the site's root, where IndexNow reads it back. The
key is public by design and is no credential (C6), and the job writes the file
itself so that a data push cannot change it. After each upload to production,
it sends IndexNow the five pages a new board day changes, which the sitemap
stamps with its publish time: `/`, `/days/`, `/baseline/`, `/languages/`
(#310, #365), and the newest `/days/<board day>/`, whose date it reads from the
artifact's `latest.json` and uses only once it is a date. A month's page is
written on the first board day on or after the month's last day, and does not
change after (#320), so the step sends the newest month's page on that board
day alone. It finds that day from the names of the artifact's `days/` and
`months/` folders (#365). IndexNow's answer says that it has the addresses,
and nothing of when Bing crawls them. A refusal, or a ping that cannot be sent,
is a warning in the log and never fails the job. Both steps are short Python
scripts written in the workflow and run by the runner's own `python3`, so the
job still runs nothing from the repository's files (C7).

**The headers.** The deploy job writes `_headers` itself, so that a data push
cannot weaken it (#247), and Cloudflare Pages sends its lines with every file.
Its Content-Security-Policy is a wall behind each page's own (#353). A browser
holds a page to both at once, and a request has to pass each. The page's own
policy, which the build writes, allows the page's one script by the hash of
its text. The header's allows what a page uses and nothing more: inline script
and styles, images and type as `data:` addresses, and images, the manifest
and data from the site's own address. The upload check admits ICO, SVG and
web manifest files only as `/favicon.ico`, `/favicon.svg` and
`/site.webmanifest`. A second policy on the SVG forbids scripts even when
opened directly. So if a commit that reached `main` loosened a page's policy,
a script on that page still could not load another script, send anything to
another site, show an image from one, or post a form. It could still send the
reader to another address. The header lists no hash, because a hash beside
`'unsafe-inline'` switches `'unsafe-inline'` off
([CSP Level 3](https://www.w3.org/TR/CSP3/), 6.7.3.2), and the page's own
policy is what holds the script to its hash. It also says that no page may be
framed, which a page's own policy cannot say. `tests/test_workflow.py` holds
the header's text. A local build has no `_headers`, so no test reads a page
under it: before it was changed, every kind of file the build writes was
opened in Chrome from a server that sent it, and the owner's tests were run
the same way, and Chrome reported no request refused.

**Pushes close together.** However many there are, their builds run at the
same time and can finish in any order. Their uploads take turns, in the
concurrency group `cloudflare-pages-upload`, and just before it uploads, a run
reads the head of `main` with `git ls-remote`, which needs no credential
because the repository is public. If `main` has moved past the run's commit,
the run uploads nothing and says so in a notice in its log. The group has
`queue: max`, so each deploy job that arrives waits for its turn, and none is
cancelled to make room for another. Without it, GitHub would let only one wait
and cancel it when the next arrived, and the one cancelled could be the newest
push's, leaving nothing to upload it. So the newest push's run gets its turn,
finds `main` at its commit, and uploads its pages once its build passes, and
the pages of an older push never replace those of a newer one, whichever build
finishes first. If the newest push's build fails, nothing uploads it, and
risingrepos.com keeps the pages it had until a push to `main` builds, the
failed run is re-run, or a run started by hand on `main` builds. If `main`
cannot be read, the job fails and nothing is uploaded. GitHub keeps at most 100
jobs waiting in a group and cancels one that arrives when the group is full,
which would take more than 100 pushes during one upload.

A pull request builds and does not deploy.

**The checks.** `python -m sitework check --suite` runs the lint, the format,
the agents' tests, and the owner's tests, the cheapest first, and stops at the
first that fails. The two sets of tests run side by side, four commands at a
time on GitHub's runner: the owner's tests as one, since they share one
made-up site and one Chrome, and each file of the agents' tests as its own,
the slowest first (#289). The build of every published board has a limit of 60
seconds, so the file that makes it runs before any of these start, with the
runner to itself (#482). `--jobs 1`, or `SITEWORK_JOBS=1`, runs each step
after the one before, as a machine short of memory may need. The owner's
tests, and the agents' tests of an opened row, drive the Chrome that the
runner's image already holds, so the job downloads no browser.

A push to `main` runs them only when its tree has not been checked already
(#293). `sitework ship` merges a pull request only when it holds the head of
`main` and its job has passed, so its merge has the very tree that job
checked, and running the checks again took about eight minutes of each
feature's Confirm. The step before them proves it, and trusts nothing: the
push has to be a merge whose tree is its second parent's, and every build
GitHub ran on that parent has to have passed, which GitHub's public API
tells with no credential. Any other push runs every check: a board day's, a
merge of a pull request that did not hold `main`'s head, one merged by hand
whose job failed, and any push whose builds cannot be read. A pull
request's own job always runs them.

## Building locally

You need [uv](https://docs.astral.sh/uv/), and [Node](https://nodejs.org/)
on the `PATH` for the tests of the page's script. They install nothing for it,
and fail without it. The agents' tests that open a page, as
`tests/test_opened_row.py` does, need Google Chrome on the machine as the
owner's tests do. `deploy.yml`'s build job uses the Node that GitHub's
runner image already has.

```sh
uv sync --locked                                     # the pinned dependencies, into .venv
uv run --locked python -m sitework check             # every check a change has to pass
uv run --locked python -m unittest discover -s tests # the agents' tests alone
uv run --locked python -m sitebuild dist             # the pages, as risingrepos.com gets them
python -m http.server 8000 --bind 127.0.0.1 --directory dist  # then open http://127.0.0.1:8000/
```

`deploy.yml`'s build job runs the check command too, with `--suite`, which
leaves out the steps that need a branch's history ("The feature workflow"
says what each step is) and runs every test. Without `--suite`, a change
that touches no guarded path is not run against the tests of the workflow's
own scripts and of the stale check, since it cannot alter what they find. The owner's tests need Chrome on the machine, and
download no browser. So do the agents' tests of an opened row,
`tests/test_opened_row.py`, since where a part sits on a screen is something
only a browser can say (#27). The agents' tests build
from `tests/fixtures/`, but for the tests that build from `site-data/`
(see "The data"), write only to temporary folders, and reach no other machine:
the stale check's tests talk only to servers of their own on 127.0.0.1 (see
"The stale check").
They include the search that RisingRepos's regression command makes, for a
file git would commit that holds a string shaped like a GitHub token or a
Discord webhook address: `tests/test_tokens.py` fails on one and names the
file, never the value.

When the owner's tests read the deployed site, Chrome appends
`RisingReposLiveCheck/1.0` to its usual user agent (#549). A local build or a
different target keeps Chrome's default. The discovery benchmark sends
`RisingReposBenchmark/1.0`, the stale check sends `rising-repos-site stale check`
and the site eval's direct requests send `rising-repos-site site eval`.
Lighthouse keeps its own device settings. A headless browser alone tells us
nothing about who ran it.

The generator reads `site-data/`, or the folder given with `--data <folder>`.
It refuses an output folder that already holds files, so remove `dist` before
building again. The local server answers this machine only, and stops with
Ctrl+C.

## The site eval

Each time a push to `main` reaches risingrepos.com,
`.github/workflows/site-eval.yml` runs Lighthouse on the first page, five times
on each of Lighthouse's phone and desktop profiles. It gives six numbers for
each: Lighthouse's performance score and accessibility score, the Largest
Contentful Paint, the Cumulative Layout Shift, the bytes the page took to
transfer, and the requests it sent. It can also be started by hand for any https
address. [evals/site/README.md](evals/site/README.md) says how it measures, what
each number means, and how its limits were set.

**Reading the numbers.** A run's summary has a table for each page on each
profile. Each number is the median of the five runs, with the lowest and the
highest of them beside it, then the accepted number from
`evals/site/accepted.json` and the limit from `limits.json`. A number
outside its limit, or one that could not be measured, fails the job and is
listed under the tables. A failed job holds nothing back: by the time it runs,
the pages are already live.

**What a site change reports.** A pull request's own pages reach the site
only when it merges, so:

- The evidence on its tracking issue gives the numbers before it: the last run
  on `main` that followed a deploy.
- The run that follows its deploy gives the numbers after it, and the change's
  tracking issue links that run. A number that got worse is fixed in a later
  change, or the tracking issue says why it is right.
- A change that moves the numbers on purpose, such as a new design or a larger
  board, replaces `evals/site/accepted.json`, and a limit where one no longer
  fits, in a pull request that gives the reason.
- A change to the eval itself is measured on its own pull request, against the
  live site as it stands.

## The feature workflow

An idea for the site arrives here as an issue labelled `site-idea`, and the
owner approves it with `approved`. From there one agent takes it to a feature
that is live on risingrepos.com, with nobody driving each step, and stops
only for a named reason.
[docs/workflow/README.md](docs/workflow/README.md) is what that agent
follows, stage by stage. [docs/workflow-plan.md](docs/workflow-plan.md) says
why each part is so, which decisions are still the owner's to change, and
what was read and not tried.

| Stage | Who | What lets it move on |
| --- | --- | --- |
| Pick up | A script | The site is healthy, and an approved idea is waiting |
| Shape | The agent | A plan on the issue, with a verdict of go |
| Build | The agent | Every criterion of the plan has a test that passes |
| Check | A command | Every check passes, on the machine and on the pull request |
| Review | One fresh agent | A verdict of pass on the checked commit |
| Ship | A script | Every condition of the merge holds |
| Confirm | A script and the agent | The feature works on the live site, and the site eval is within its limits |
| Mend | The agent, only after a Confirm that failed | One fix, checked, reviewed, and shipped as the feature was. When it fails too, the site is put back and the owner is asked |
| Look back | A script and one fresh agent | Nothing waits on it |

**The scripts.** `sitework/` holds them, one module to a command or two, and
`python -m sitework` lists the commands. No agent is in any of them: a script
decides whatever a script can, so that an agent's judgement is spent only
where nothing else serves. They reach git and GitHub's CLI through one
function, which each test replaces, so no test reaches GitHub.

**When Confirm stops retrying.** A cache can serve an old page for ten
minutes. Confirm allows eleven attempts, one minute apart. If every failure
matches one on the commit before the merge, it stops immediately. If the
same tests fail three times running with changing details, it also stops
(#550). Either result is a failure. Only the comparison with the earlier
commit can say which tests failed before the change.

**Two kinds of tests.** The owner's tests, in `owner_tests/`, are plain
sentences about what a reader can do on the site, each driven through a real
browser from outside, so that a feature changes a page round them and leaves
them standing. A feature may add to that folder and changes nothing that is
there: the guard reads a file of Python there for what it means, since an
added `return` or skip takes a test away as surely as a removed line.
The agents' tests, in `tests/`, hold a page's exact markup, and an agent
changes them as a feature needs. A feature that fails one of the owner's
tests has broken something a reader would notice, and mends its code.

**What a feature leaves alone.** `python -m sitework guard` names each
guarded path a change touches: a workflow, a dependency, the site eval and
its limits, the page-size limits, the policy that lets a page's script run,
the type, the standards, the decision records, the workflow's own scripts
and documents, the settings of the lint and the format, a new file or folder
at the top of the repository, which every check is run from, and anything in
the owner's tests that a change did more than add to. The ship script asks
the copy of that command on `main`, and not the branch's, so a branch cannot
loosen its own guard. The owner lets one issue's change touch a guarded path
with a line on that issue.

**What a run leaves behind.** The plan, the review, and what shipped are
comments on the idea's issue, each beginning `Site workflow:`. A run acts
under the owner's account, so that first line is what tells a run's words
from the owner's own. What a run taught about the workflow itself is filed
as issues here, labelled `workflow feedback`, and nothing of it is written
into the repository. One issue is the run's, with a digest a script makes
from the run's record: the tokens of each stage, and the model and the
effort each agent ran at. Each fault the workflow had, and each way the run
could have cost less, has an issue of its own, so that it can be mended and
closed by itself. The feedback loop works through them (below).

**Starting a run.** A person starts each run for now: a new Orca workspace
on this repository, and one line to its agent, "Follow
docs/workflow/README.md." The run finds its own issue, so the line names
none. `python -m sitework pickup`, without `--claim`, says what a run would
take up and changes nothing.

**Not built yet.** The scheduled run in Orca, which starts a run by itself,
comes last.

## The feedback loop

A second workflow, which mends the first from what its runs taught. The
owner starts a run by hand, for now once a week. It weighs every open
`workflow feedback` issue, with a reason and four grades, links the issues
that share one fix under a lead, plans each fix on its lead, implements and
reviews each group, lands the change on `main`, and closes each issue it
changed with a note of what changed. What is worth doing and does not fit
one run's review is deferred, and the run then starts a second run, which
fixes it or closes it. What is too small to be worth it is closed with a
note.
[docs/feedback-loop/README.md](docs/feedback-loop/README.md) is what its
agent follows, step by step, and
[the design](docs/superpowers/specs/2026-11-28-feedback-loop-design.md)
says why each part is so.

A script holds what the loop may change. Alone it changes the workflow's
scripts, documents, and tests, the standards, and the decision records. A
change to a workflow, a dependency, a limit, or one of the owner's tests
is asked of the owner, and its own guidelines, its calibration, and its
guard it never changes. A change to the keeper's own brief and scripts asks
the keeper, as a feature that cannot fit a limit does, and the keeper's
charter is the owner's alone. What a run would change about the loop itself is
filed as one issue labelled `loop feedback`, which the owner reads and acts
on. Before the loop runs alone, the owner marks a dry run's verdicts on a
fixed set of issues (`evals/feedback-loop/`), and its brief learns from
each mark it missed.

## The standards, the decisions, and the glossary

This file says how each part works. Four more documents hold what an agent
or a person needs before changing the site:

| Document | What it holds |
| --- | --- |
| [STANDARDS.md](STANDARDS.md) | The rules every change is held to, in three parts: what belongs on the site, what a page promises, and how the code and the words are written. Each says what holds it: a test, a limit of the site eval, or the reviewer |
| [docs/adr/](docs/adr/README.md) | The decisions about the site that are hard to undo and would surprise a newcomer, each with its reasons and the tests that would fail if it were undone |
| [GLOSSARY.md](GLOSSARY.md) | The words for the domain and for the parts of a page |
| [STYLE.md](STYLE.md) | The style guide: what a new part of a page reaches for first, so that it reads as one with the rest. It guides, and does not bind |

A test stops a wrong change. These documents hold what no test can: a
judgement, a reason, a name. They are written down so that whoever plans a
change, an agent working alone above all, has them before any code is
written.

`tests/test_context.py` keeps the first three true to the files. It fails when a
standard or a decision record names a test that is gone, when a standard
names nothing that holds it, when the records' numbers skip one, when a term
of the glossary is used nowhere in the pages, the code, the tests, or the
documents, and when AGENTS.md names a path, or a part of a document, that is
not there. It shows that a named test exists, and not that the test proves
the rule: that is judged when the line is written.

## Layout

```text
sitebuild/          the generator: python -m sitebuild <folder> [--noindex] [--data <folder>]
  contract.py       reads the data files and checks each against its schema
  crawl.py          the sitemap and the site's own robots.txt
  agent_copy.py     each board again as text and JSON for visiting agents
  repo_list.py      repos.tsv, the list of every repository that has been on a board, for the query service
  agent_register.py what a reader sees, set against what a visiting agent gets instead
  sections.py       the two sections beside a board, and their rules, which How it works words
  templates/        Jinja2 templates, the stylesheet, and the parts of the page's one script, with autoescaping on for every one
  fonts/            Rising Sans and Rising Mono, which the build puts inside each page; subset.py cuts them from IBM Plex's files in source/
  static/           files served as they are, under /static/: the fonts' licence
site-data/          the data files RisingRepos publishes, and their schemas
evals/site/         the site eval, its limits, and its accepted numbers, which .github/workflows/site-eval.yml runs
sitework/           the feature workflow's scripts: python -m sitework <command>
owner_tests/        the owner's tests: what a reader can do on the site, driven through a real browser
tests/              the agents' tests
  fixtures/         the data contract's example, which the tests build from, and what a few tests keep of real boards
  run_page_script.js  runs a built page's script under Node, with the clock passed in, for test_old_board.py
.claude/agents/     the types of the feedback loop's three fresh agents, each with only the tools its work uses
.github/workflows/  the workflows
  deploy.yml        the build job and the deploy job
  stale-check.yml   the check that the site is fresh
  site-eval.yml     the site eval
AGENTS.md           how an agent works here, and what to read before each kind of change
CLAUDE.md           imports AGENTS.md, for Claude Code
STANDARDS.md        what the site, a page, and a change are held to, and what holds each
GLOSSARY.md         the words this repository uses, for the domain and for the parts of a page
STYLE.md            the style guide: what a new part of a page reaches for. A guide, and not a rule
docs/adr/           the decisions about the site that are hard to undo, each with its reasons
docs/workflow/      what a run of the feature workflow follows, and the briefs of its two fresh agents
docs/workflow-plan.md  why the feature workflow is as it is, and what is still open
docs/feedback-loop/ what a run of the feedback loop follows, and the briefs of its three fresh agents
evals/feedback-loop/  the feedback loop's calibration: a snapshot of the issues, and the owner's marks
docs/superpowers/   the feedback loop's design, and the plan it was built from
docs/research/      what was read or tried before a change, with the source of each claim, and the code a trial ran. Nothing builds or runs it
RUNBOOK.md          going live, and going back
GOING-PRIVATE.md    what making this repository private would take, and where it would break. Not done
pyproject.toml      the dependencies, and the date uv resolves them as of
uv.lock             every package, pinned with its hashes
.python-version     3.14, for local builds. deploy.yml's build job takes the exact version named in deploy.yml, and stale-check.yml the python3 that its runner has
```

## The stale check

`.github/workflows/stale-check.yml` fetches the site's page, on a schedule that
asks GitHub for one run a day, and posts to Discord in three cases: the newest
board has grown too old, the page cannot be fetched, or the page gives no
usable board day. Because GitHub runs it, a stale site is still reported while
the machine that publishes is switched off. The age comes from the page's
`rr:published-at`, the moment its board day was first published (see "The
pages"): the board counts as fresh for 26 hours from then, and as too old
after that. The age is a number of hours since that moment, and the calendar
date plays no part in it.

**When it runs.** Its schedule asks for 15:41 UTC every day, and GitHub
starts it hours later, as the next paragraph measures. The daily publish
starts at 12:01 am New York time, and a day's board is due on the site by
8:00 am (AndrewGodlewsky/RisingRepos#399): 12:00 UTC while
daylight time is in force, 13:00 UTC otherwise. A board that made it is 26
hours old by 14:00 or 15:00 UTC the day after. The time asked for comes after
both, so the run finds a missed day as long as the board before it was up by
8:41 am in winter or 9:41 am in summer. It asked for 04:41 UTC while the
board was due by 8:00 pm. It asks for 41 minutes past the hour because GitHub
delays scheduled runs most, and drops some, at the start of an hour.

**How late GitHub starts it.** By a different amount each day. On the 13
days from 16 to 28 December 2026, each run began between 3 hours 36 minutes
and 8 hours 36 minutes after 15:41 UTC, from 2:17 pm to 7:17 pm in New York,
and 4 hours to 5 hours 20 minutes after it on 8 of them. On those days, a day
missed after a board that was up on time would have been reported that same
day, in the afternoon or early evening, at a time nobody could know ahead.
GitHub has waited longer: while the schedule asked for 04:41 UTC, the wait
grew to between 13 and 17 hours from 9 to 11 December, and once to nearly a
day. A wait of that length on the present schedule would bring the report in
the night, or the next morning. Every reading so far is from winter
(AndrewGodlewsky/RisingRepos#175).

No earlier time is asked for to make up the wait. On a day GitHub started it
promptly, an earlier run could read the page while a board that went up near
its 8:00 am deadline was still under 26 hours old, though the next day's board
had been missed, and the miss might never be reported. A lower limit to match
would report the site as stale on mornings when the day's board was not yet
due.

**How many alarms a day can have.** A run posts at most one message, and the
schedule asks for one run a day, but the runs do not fall one to a day. From
13 November to 29 December 2026, 47 days, GitHub started 46 scheduled runs.
Each of them read the page, so each could have reported a stale board:

| Days counted in | One run | Two runs | No run |
| --- | --- | --- | --- |
| New York time | 44 days | 16 December | 3 and 12 December |
| UTC | 42 days | 16 and 29 December | 2, 12, and 28 December |

The schedule moved from 04:41 to 15:41 UTC at 03:04 UTC on 12 December, and the
run it then asked for that day began on the 13th. GitHub also skipped one run
in early December, which with its uneven waits left 3 December without one in
New York time. The waits alone account for the other days. Since the move, from
13 to 29 December, every day in New York time has had a run.

So a board that stayed stale would have been reported once on most of those
days, and on the others twice or not at all. The check keeps no record and can
write nothing anywhere, so a run cannot know that an earlier one reported the
same board (AndrewGodlewsky/RisingRepos#605). A later run reports a missed day
only while no newer board has gone up, so a miss is reported late or never
when:

- GitHub starts no run that day.
- The board before the missed day goes stale just after a run. The next run has
  begun up to 30 hours 19 minutes after the one before it on this schedule, and
  up to 32 hours 10 minutes on the earlier one.
- The board before the missed day went up after 8:41 am in winter or 9:41 am in
  summer, and GitHub starts the day's run less than 26 hours after that.

A run started by hand posts as well, and so does a scheduled run that is run
again by hand. Each of those says in its first line that it was started by
hand.

**What a message says.** Which of the three it found. For a board that is too
old, its board day, how many hours ago it was published, and the limit. Then
the address it read, what to check first, and a link to the run. It mentions
nobody (`allowed_mentions` is empty), and Discord shows no preview of its
links. The run's log shows the message as it was sent, then Discord's answer
as an HTTP status: 204 when Discord took it. A board that is fresh posts
nothing, and the log says how old it is.

**Running it by hand.** From the Actions tab, or with
`gh workflow run stale-check.yml --repo AndrewGodlewsky/rising-repos-site`
and `-f <input>=<value>` for each input to change:

| Input | What it is | Default |
| --- | --- | --- |
| `address` | The page to read. Only an https address is taken: a host name in lower case, a port if any, and a path of letters, digits, and `. _ ~ / -`, in 200 characters at most | `https://risingrepos.com/` |
| `max_age_hours` | The age in hours from which the newest board is too old: a whole number from 0 to 168. 0 makes any board too old, which forces an alarm | `26` |

A scheduled run takes the defaults, from `DEFAULT_ADDRESS` and
`DEFAULT_MAX_AGE_HOURS` at the top of the workflow. An input it does not take
fails the run, and nothing is read or posted. So does an empty
`DISCORD_WEBHOOK_URL`, even while the board is fresh, so that a missing secret
fails the next scheduled run and is not found first on the day an alarm is due.
`DEFAULT_ADDRESS` and the input's default have been `https://risingrepos.com/`
since go-live
([RisingRepos#58](https://github.com/AndrewGodlewsky/RisingRepos/issues/58)).
Before it, both named the preview.

**What the job can reach, and what it reads.** Its token has no permission
(`permissions: {}`): it reads nothing from this repository. It holds one
secret, `DISCORD_WEBHOOK_URL`, in the environment of its one step. The secret
belongs to the `alerts` deployment environment, which GitHub gives only to a
run on `main`, and not to the repository, whose secrets reach a workflow on any
branch (#347). No other secret is in that environment. A run started by hand
from another branch therefore has no webhook, and fails. No pull request starts
it. It checks out
nothing and uses no action. All it runs is the script written in the workflow
file, with the runner image's own `python3 -I`. None of this repository's other
files, which the daily data push can change, is ever run beside the webhook.

The page is the one thing it reads, and the daily data push can change it, so
the script trusts nothing on it:

- It reads at most 4,000,000 bytes, over HTTPS only and through no proxy. A
  redirect to an address that is not https fails, and no file is opened.
- It takes the content of `rr:board-date` and `rr:published-at` only when the
  page carries each once, and uses a value only when it has the exact shape
  the data contract gives it: `YYYY-MM-DD`, and `YYYY-MM-DDTHH:MM:SSZ` in UTC,
  no more than ten minutes ahead of the runner's clock.
- A value that fails is reported as "states no usable board day", and is never
  repeated. Nothing read from the page reaches a shell, a command line, the
  log, or a file that GitHub reads back, and the message is made only of
  checked values.
- An error is named by its HTTP status or by the name of its type, never in
  its own words, which could repeat the webhook's address. The script never
  prints that address.

What the check cannot guard against: whoever can change the page can make it
state a fresh board. The check reports what the page states.

`tests/test_stale_check.py` reads the workflow for each of the above, and runs
the script as the job does against a stand-in for the site and a stand-in for
Discord. Both are HTTPS servers on 127.0.0.1, so the tests read no network
beyond the machine, with a made-up certificate that only the script under test
is told to trust. GitHub starts a scheduled or manual run only once the
workflow is on `main`, so the check's first real runs come after the change
that adds it is merged.

GitHub switches off the schedule of a public repository's workflow once the
repository has gone 60 days without activity. The data pushed here each day
counts as activity, so the schedule stays on.

## Changing a pinned version

Each download is checked before it is used, under the RisingRepos project's
rule: no known vulnerability on [osv.dev](https://osv.dev), and published at
least 14 days earlier.

- **Python packages.** Move `exclude-newer` in `pyproject.toml` forward, then
  lock, check, and only then sync, in that order.
  - Lock with the uv version that the `setup-uv` step of `deploy.yml` names
    in its `version:`, whatever uv the machine has, so that the lock file's
    format is the one the build job reads:
    `uvx --from uv==<the version> uv lock`. That uv is itself a download, so
    check it first with
    `python -I scripts/run_limits/check_downloads.py --package PyPI:uv==<the version>`.
  - Check `uv.lock` before anything installs it: from a checkout of
    RisingRepos, with the system Python, run
    `python -I scripts/run_limits/check_downloads.py <this repository's uv.lock>`
    (RisingRepos: `scripts/run_limits/check_downloads.py`). That script
    installs nothing. Do not check with `uv run`: without `--locked` it syncs
    the changed lock first, and so installs the new package before it has been
    checked.
  - Then run `uv sync`.

  fastjsonschema is pinned to one version in
  `pyproject.toml`, because RisingRepos checks the same files with the same
  version, and the two move together.
- **wrangler.** In an empty folder, run
  `npm install --package-lock-only --ignore-scripts --before=<date> wrangler@<version>`,
  which writes a `package-lock.json` and installs nothing. Check that file the
  same way, then change the version and `--before` together in `deploy.yml`.
- **An action, uv, or Python.** Take a release at least 14 days old, look it
  up on osv.dev, and pin an action to the commit its release tag points at.
