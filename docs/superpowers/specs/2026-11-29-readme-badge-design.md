# A README card of a repository's best rank

Design, 29 November 2026, approved by the owner the same day. The owner settled
what the card says, where its link goes for now, and its look in conversation on
this date; the calls marked "the designer's call" are proposals the owner can
overturn.

Built and live the same evening: the query service's part in
AndrewGodlewsky/rising-repos-api#5, and the site's in #342. What was found while
building, or decided after the approval, is marked so where it stands, and "What
the builder chose" closes the design.

## Why

An owner whose repository has been on a Rising Repos board has nothing to show
for it where their readers look: the repository's README. A card in the README
that says how high the repository climbed gives the owner a trophy they will
want to show, and puts the site's name, and a link to it, on the repository's
own front page. Every README that shows the card is a reader who may come to the
site.

## What the card says

- **The best rank the repository has reached on any board, and the board day it
  first reached it.** Nothing else: not its rank today, not how many boards it
  was on, not its stars.
- The card changes only on the board day the repository beats its own best. A
  repository that leaves the board keeps its card as it was. A repository that
  ties its best on a later day keeps the first day, since the card says when it
  got there. (The designer's call, on the tie.)
- A rank is the row's place on its board, one ranking across every star band
  (GLOSSARY.md, "Rank"). On the board of 28 November 2026 the ranks ran from 1
  to 301.
- Every board in the list the query service reads counts, held boards included:
  a hold leaves a star band off a board, and the rows that remain are ranked as
  on any other. None of the 122 board days to 28 November 2026 is provisional.
  The list does not mark a provisional board, so if RisingRepos ever publishes
  one, whether it counts is decided then, and leaving it out would change the
  list's format. (The designer's call.)
- The card holds no text an owner wrote: not the repository's name, not its
  description. It holds the rank, the date, and the site's own words.

Of the 11,258 repositories on a board by 28 November 2026, 98 have a best rank
of 1, 806 of 10 or better, and 5,479 of worse than 100. Every one gets a card;
whether to show it is its owner's choice.

## Goals

- One fixed address per repository for its card, which an owner pastes once and
  never has to change.
- The card is right within a day of the board day that changed it.
- A click on the card takes the reader to the board day where the repository
  reached its best rank, at the repository's row.
- The link in the card's snippet is an address the site owns, so where it leads
  can change later with nothing for owners to do.
- The card looks like the site: its faces, its colours, and its icon.

## Non-goals

- A page for each repository. It is the better place for the link to lead, and
  it is a project of its own (see "Later"). This design keeps the way to it open
  and builds none of it.
- A card that follows the reader's light or dark theme on GitHub. The card is
  one light card, which reads on both of GitHub's themes. (The designer's call:
  the owner chose the light card, and a dark variant can come later behind a
  query parameter without changing any pasted address.)
- Counting clicks on the card. Every click passes through the redirect, which
  makes counting them possible later (#212 asks whether visits grow), and
  nothing is counted now.
- A card for a repository under a name it had before a rename. The list keeps
  each repository by its GitHub id under its newest name only, so an old name's
  card answers "not found" (see "Later").
- Telling owners about the card. Owners find it on the site. The site opens no
  issue or pull request in anyone's repository.

## Anti-goals

- A card that claims more than the board said: a rank the repository never had,
  or a "now" it is not.
- A card that can run a script or carry an owner's text into a page on the
  site's domain.
- Markup added to every row of every board. A board has little room left
  (AGENTS.md, "A page has little room left").
- A page on the site that reads nothing with scripts off, made the place the
  card leads crawlers.

## How it is built: the approaches

Three ways were weighed. The owner chose the first.

1. **The query service draws the card when it is asked (chosen).** The Rust
   Worker of `AndrewGodlewsky/rising-repos-api`, which answers
   `risingrepos.com/api/*`, already fetches the site's `/repos.tsv` every few
   minutes and finds a repository by its owner and name (`src/search.rs`). That
   list's `history` field holds every board day a repository was on with its
   rank there (`sitebuild/repo_list.py`, `FIELDS`), so the best rank and its
   first day are worked out from what the service already holds, with no change
   to the data, the data contract, or the list's format. A new board day reaches
   every card with no deploy of anything. It costs Rust work in a second
   repository.
2. **The daily build writes one card file per repository.** It stays in Python,
   but it writes 11,258 files today and about 90 more a day, on a host that caps
   the files in a deployment (unverified: Cloudflare Pages allows 20,000 on the
   Free plan), so it would meet the cap within months.
3. **shields.io draws it from a small JSON answer of ours.** The least code, but
   shields.io's look, not the site's, and another company between the reader and
   the site.

## The constraints

- **A README runs no script and embeds no live widget.** The card is an image at
  a fixed address, an SVG.
- **GitHub serves every README image through its own cache**,
  `camo.githubusercontent.com`, and marks every link in a README
  `rel="nofollow"` (both seen on a GitHub README page fetched on 29 November
  2026). So what the card shows reaches readers as fast as that cache lets it,
  and the link brings visitors rather than search ranking. Crawlers reading the
  README see the image's alt text, not the SVG.
- **An SVG shown as an image fetches nothing outside itself** (unverified, the
  browser's rule for an image), so the card carries its type inside it, or draws
  its text as shapes.
- **The site's decision records.** The pages stay static and whole with scripts
  off (0003). A page holds everything it needs and requests nothing from another
  site (0004). The query service answers visiting agents, and pages send no
  `/api/` request when they load (0010). This design adds two answers to the
  query service and changes no page's loading, so 0010 is amended to name the
  card and the redirect among what the service answers.
- **Values from the address are untrusted** (STANDARDS.md, P21 and P22). The
  owner and name in a card's address, and anything the board's script reads from
  its own address, are matched against what is known and never put into a page
  or an SVG as they came.
- **The two repositories deploy apart.** The service's addresses go live first.
  The site's snippet, which names them, ships after.

## The addresses

Both live under `/api/`, which the Worker already answers, so no route is added
to the Worker's deploy.

- **`GET /api/badge/<owner>/<name>`**: the card, as `image/svg+xml`. The owner
  and name are matched as `/api/repo/<owner>/<name>` matches them, ignoring
  case. A repository on no board answers 404, and GitHub shows a broken image,
  which is true: there is no card. Before the list has loaded, the answer is the
  service's own "not loaded" status. (The name of the address is the designer's
  call; it carries no `.svg` suffix, so a repository named with a dot needs no
  rule.)
- **`GET /api/go/<owner>/<name>`**: a temporary redirect (302) to the board
  day's page where the repository first reached its best rank, as `/days/<board
  day>/?open=<owner>/<name>`. The board's script already opens and brings into
  view the row that `?open=` names, matching it only against the rows' own names
  (#238, `sitebuild/templates/js/opened-row.js`), and the page names its
  canonical address, so the parameter adds no page to a search engine's index. A
  repository on no board is redirected to the site's root. It is temporary
  because its target will change when a page for each repository exists. While
  the service holds no list, since the site could not be read, the link leads to
  the site's root as well, with `Cache-Control: no-store` so that no browser
  keeps it, and not to the "not loaded" status, whose words are for an agent.
  (Decided by the owner after the approval, 29 November 2026.)

The card's response carries `X-Content-Type-Options: nosniff`, as the service's
answers already do, and a Content-Security-Policy that lets an SVG opened
directly at that address run nothing and fetch nothing. It carries a
`Cache-Control` that keeps a new best rank from waiting more than a day to show
in a README; how long, given what GitHub's image cache does with it, is the
builder's to measure and choose.

As built, the card and the link are kept for an hour, `public, max-age=3600`.
In a test README on 29 November 2026, GitHub's image cache served each card as
an SVG, kept that hour, and replaced the card's Content-Security-Policy with its
own, `default-src 'none'; img-src data:; style-src 'unsafe-inline'`, which names
no fonts. Chrome draws the card's faces through it all the same, alike to the
card fetched straight from the site; Firefox and Safari were not checked. (Found
while building, 29 November 2026.)

## The snippet an owner pastes

```markdown
[![Rising Repos: best rank on the board](https://risingrepos.com/api/badge/<owner>/<name>)](https://risingrepos.com/api/go/<owner>/<name>)
```

The alt text names the site, since it is what a crawler reading the README sees,
and holds no figure. A rank and day in it would have to come from what the
opened row knows, and a board's `history.json` covers only the 30 board days to
its own (`sitebuild/history.py`, `HISTORY_WINDOW`), so it cannot say the day of
a best rank older than that; and an alt text with figures, fixed when it is
pasted, would fall behind the card. (The designer's call.)

## The look: the small light card

The owner chose the small light card from four looks drawn in the site's faces
and colours (the flat badge, the paper badge, this card, and a large dark card).
It is 250 by 82 pixels, as `2026-11-29-readme-badge-card.png` beside this
document shows it:

```
┌──────────────────────────────────┐
│ ↗ RISING REPOS                   │
│ #3   Best rank                   │
│      28 Nov 2026                 │
└──────────────────────────────────┘
```

- The card: the site's paper, `#f7f6f2`, with a one-pixel border of `rgba(27,
  26, 22, 0.22)` and corners of 8 pixels.
- The heading: the site's icon (the graphite square with the evergreen arrow
  that each page carries as its icon) at 14 pixels, then "Rising Repos" in
  Rising Mono 500 at 10.5 pixels, in capitals, spaced 0.06em, in `#6b675d`.
- The rank: Rising Sans 500 at 36 pixels in the evergreen `#12704b`, its "#" at
  a little over half that size and raised.
- Beside it: "Best rank" in Rising Sans 500 at 13.5 pixels in `#1b1a16`, and the
  date under it in Rising Sans 400 at 12.5 pixels in `#55524a`, written as "28
  Nov 2026".
- Every colour is a pair from the site's light theme
  (`sitebuild/templates/css/tokens.css`), on the paper it sits on there.
- A rank of three figures, such as 142, fits the card as drawn. The longest
  board so far has 475 rows (12 August 2026), and the size tests plan for 713
  (`limits.json`), so four figures do not arise; the builder sees that the
  widest three-figure rank still fits.

Whether the card embeds the faces, cut to the few characters it uses, or draws
its text as shapes is the builder's choice: either keeps it whole as an image.
The site's faces are already cut to the site's characters, 5 to 8 KB a face
(`sitebuild/fonts/`).

## What the site does

- **An opened row offers the snippet.** When a reader opens a row on a board,
  the script adds a short part with the snippet to copy for that repository.
  The script builds it from the row's own repository name, so no markup is added
  to any row, and the part appears only with scripts on, as the rest of an
  opened row's detail does.
- **The row shows no picture of the card.** A page lets an image come only from
  `data:` (`img-src data:`, `sitebuild/templates/page.html`, held by
  `tests/test_old_board.py::ThePolicy`), so an image from `/api/badge/` would be
  refused. Letting it through would widen the policy and, for a reader who
  arrives by the card's link with the row opened as the page loads, send an
  `/api/` request on load, which 0010 rules out. Drawing the card a second time
  in the board's script would keep two drawings in step and spend the root's
  gzipped budget. (The designer's call.)
- **Nor does it link to the card.** The owner's tests hold every link on a board
  to a row's repository on GitHub or to a page the build wrote (sentences 10 and
  28), and the card's address, which only the live site's query service answers,
  is neither. The snippet shows the address as text. (Found while building, 29
  November 2026.)
- **The board already opens the row the card's link names**, through `?open=`
  (#238), so the redirect needs nothing new from the site.
- **Decision record 0010 is amended**, as #242 amended it, to say the query
  service also answers a README's card and its redirect.
- The README's "The pages" names the snippet in an opened row.
- On an old board day, a repository renamed since shows its old name, and the
  snippet built from it would answer "not found", since the list knows each
  repository by its newest name. Likewise the link leads a repository renamed
  since its best board day to that day under its newest name, which the board
  there does not show, so the day opens with no row opened. Both are accepted
  for now (see "Later"; the second found in the final review, 29 November 2026).

The page weight is measured before and after with `python -m sitework weigh`,
since the board's script grows.

## The order of work

1. **The query service**, on a branch of `rising-repos-api`: the best rank and
   its first day from a repository's history, the card, and the redirect, each
   tested there, then deployed. Nothing links to the addresses yet, so this goes
   live alone.
2. **The site**, on this repository's branch: the snippet in an opened row, and
   the amendment to 0010.

The work is directed by the owner and built by hand, as the query service was,
not by the feature workflow. Each repository's commits cite an issue of their
own, filed with the owner's agreement on 29 November 2026: #333 here, and
AndrewGodlewsky/rising-repos-api#4 for the query service. Neither carries
`site-idea` or `approved`, so no scheduled run takes them up.

## Later

- **A page for each repository, readable without scripts.** The query service
  fills in a page the build lays out, so the page is whole for a crawler as for
  a reader, and `/api/go/<owner>/<name>` then leads there. A page drawn only by
  its script would leave every crawler that follows a card's link on an empty
  page, which is worse for the site's search than the board day it would
  replace.
- Counting a day's clicks through the redirect, for #212.
- A dark card, and a card that follows GitHub's theme.
- Cards that answer under a repository's earlier names, which needs the list to
  carry them.
- **Telling a repository when it is new on a board**, in an issue in its own
  repository, with its card's snippet (#343). About 71 repositories a board day
  are new, so GitHub's rules on bulk activity and a cap come first.
- Looking at the card in Firefox and Safari, through GitHub's image cache.

## What the builder chose

- **The faces are inside the card**, as `data:` URIs of byte copies of the
  site's Rising Sans 400 and 500 and Rising Mono 500, and its colours are the
  light theme's tokens (README.md, "The design note", "The README card"). The
  card is 250 by 82, and the words beside the rank move right as the rank takes
  more figures, so that #475's date stays inside the border.
- **An hour's `Cache-Control`** for the card and its link (see "The
  addresses").
- **The part** comes last in an opened row, under the boards it was on: a title,
  a note, the snippet in Rising Mono, wrapping anywhere, and a Copy button,
  which says "Copied", or "Select the text to copy" when the browser refuses.
- **The tests.** The query service's own tests hold the best rank and its first
  day, the card, the two addresses, and where the link leads, with no list among
  them. Here, `tests/test_opened_row.py::TheReadmeCard` holds the snippet and
  the Copy button. A test that the snippet wraps on a phone was not kept: with
  its wrapping taken away, three phone tests already there fail.
