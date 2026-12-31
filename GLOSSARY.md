# The Rising Repos site

The pages of risingrepos.com: one board a day of the GitHub repositories that
are gaining stars faster than their own pace predicts. RisingRepos, a separate
project, works out each board. This repository shows it.

These are the words this repository uses, in its pages, its code, its tests,
and its documents. Write an issue, a plan, a comment, or a name in them.
`tests/test_context.py` holds each term to a use somewhere in those files.

## Language

### What a board says

**Rising**:
Gaining stars faster than the repository's usual pace predicts: under formula
3, at three times it or more over its last two or three days, with at least
20 new stars, each of its two steps bringing a fifth of its gain, and a fork
gained; under formula 2, over the last one or two days.
_Avoid_: trending (GitHub's own list), hot, spiking

**Board**:
One ranked list of the rising repositories for one board day. A board has
rows and holds nothing, or is empty, or is held, whether or not it still lists
rows of the other star bands.
_Avoid_: leaderboard, feed

**Board day**:
The day a board is for: the day whose star counts it ranks.
_Avoid_: date on its own (a board can be published days after its board day)

**Newest board**:
The board of the latest board day published, which the root shows. It can be
days old.
_Avoid_: today's board, current board

**Earlier board**:
Any board that is not the newest.
_Avoid_: old board (said of the newest once it has aged), archived board

**Old**:
Said of the newest board from 26 hours after its publish time.
_Avoid_: outdated, expired

**Row**:
One repository's line on a board.
_Avoid_: entry, item, card (a row as the cards draw it, which is still a row)

**Rank**:
A row's place on its board, counted from 1 at the top. The data file gives
the order.
_Avoid_: score, position

**Score**:
The number RisingRepos's formula gives a repository for a board day: its
recent pace as a multiple of its usual pace. A repository needs 3 or more to
be on a board. Under formula 3 a board is ordered by pace for size; under
formula 2 the usual pace was the baseline or the floor, and a board was
ranked by the score, highest first. The site works out none.
_Avoid_: rank, rating

**Baseline**:
A repository's own pace before its recent days, in stars a day. Under formula
2 it was its usual pace; under formula 3 its usual pace blends it with the pace
expected of a repository of its size. It is also the name of the page that
charts each repository on the newest board by its usual pace.
_Avoid_: average, trend line

**Usual pace**:
What a repository's recent pace is divided by to give its score, which the
file names `divided_by`: under formula 3 its baseline, weighed by the days it
covers, averaged with the pace expected of a repository of its size, weighed
as 7 days; under formula 2 its baseline, or the floor under it. A page words
it as "its usual pace" and "its own trend".
_Avoid_: prior, expected pace

**Recent pace**:
The stars a day a repository gained over its recent days, which end on the
board day. Under formula 3 they are its new stars over its last two days, or
three when it has no count on one of the two days before the board day; under
formula 2, its stars over the last two, or one of them when the loss rule left
the other out.
_Avoid_: momentum, velocity

**New stars**:
Under formula 3, a repository's stars on the board day above its highest count
in the 14 days before its recent days, so that stars that come back after a
loss do not count as gained again. Not the New mark, which is said of a
repository.
_Avoid_: gain (every star gained, counted from the day before)

**Pace for size**:
Formula 3's order of a board: a repository's recent pace over its stars when
its recent days begin, to the power 0.75, so that a small repository's gain
counts for more than the same gain of a large one. A board lists the highest
first.
_Avoid_: rank (the place it gives), normalised pace

**Floor**:
Under formula 2, the least a baseline counted as when a score divided by it: 1
star a day. Formula 3 has none.
_Avoid_: minimum, clamp, star floor (the fewest stars a repository needs to
be followed at all, where the lowest star band starts)

**Excess**:
The stars a repository gained over its recent days above what its usual pace
would have brought, under formula 3 counting new stars alone. A page words it
as "above its own trend".
_Avoid_: surplus, gain (every star gained, not only those above the baseline)

**Gain**:
The stars a repository gained over a run of days that ends on the board day.
A row carries its gain over 1, 7, and 30 days. It is 0 when it gained none,
below 0 for a loss, and not known when the day it is measured from has no
count. An opened row gives a repository created after that day its stars as
its gain since it was created (#672).
_Avoid_: delta, change

**Loss**:
A gain below 0.
_Avoid_: drop, decline

**Loss rule**:
Formula 2's rule that took a day on which a repository lost too many stars to
be believed as bad data, and left that day out of both paces. No gain was ever
left out. Formula 3 has none: it counts new stars instead.
_Avoid_: filter, outlier rule

**Star band**:
One of the ranges of star counts that group repositories of like size. Each
board day's file states them, and the site keeps no limits of its own.
_Avoid_: bucket, tier, size class

**Hold**:
Leaving a star band off a board because the board day's own snapshot missed
star counts in it, and saying so on the board. A board with a hold is held.
_Avoid_: hide, suppress, skip

**Exclusion**:
Leaving a rising repository off a board because it is of a kind the site never
lists, such as adult or sexual content, malware, or piracy. RisingRepos keeps
its score, and the rows below it close up, as they do under a hold. A
repository so left off is excluded. How it works draws it as the check after
the hold (AndrewGodlewsky/RisingRepos#417).
_Avoid_: "Left off" as its name (the hold's way off is named so), not listed,
filtered, banned

**Section**:
One of the two lists the day bar opens beside a board, Climbing steadily and
Just launched. Each lists repositories the board does not rank, for a reason
of its own. A section has no rank and no score,
and a repository in one is not a row of that day's board
(AndrewGodlewsky/RisingRepos#505, #619). A search of the board that finds one
shows it apart from the rows, under "Also featured on this day" (#797).
_Avoid_: sidebar, row (said of a board's own lines alone)

**Climbing steadily**:
The section of established repositories gaining many stars day after day,
which the board leaves off because they keep to their own usual pace.
_Avoid_: trending, steady risers

**Just launched**:
The section of repositories newly created, when RisingRepos read them, that
already have many stars, too new for the board to judge.
_Avoid_: new (a row's mark), fresh

**Unranked**:
Said of a repository that could not be ranked for a board day, because a day
its score needs is partial or missing. The file gives how many there were, and
not which. It is not a hold.
_Avoid_: held, dropped

**Snapshot**:
What RisingRepos recorded on one day: the star count of each repository it
follows.
_Avoid_: reading, sample

**Partial day**:
A day whose snapshot holds only part of the repositories RisingRepos follows.
_Avoid_: short day, degraded day

**Missing day**:
A day with no snapshot at all.
_Avoid_: hole

**Star history**:
A repository's star counts day by day, up to the board day. A day with no
count is a gap, never 0.
_Avoid_: trend, sparkline

**Activity**:
A repository's work on GitHub on each of the 30 UTC days before its board
day: its commits to its default branch, its pull requests merged into it, and
its issues opened and closed, as RisingRepos read them
(AndrewGodlewsky/RisingRepos#405). A measure GitHub gave no counts for, such
as the issues of a repository with issues turned off, is said to have none,
never drawn as days of 0. An opened row draws it as its activity calendar, a
week to a line; History's month calendars are another thing.
_Avoid_: contributions, commits (for the four together), calendar (alone)

**Level**:
A day's activity on one scale for every repository, 0 to 4, which RisingRepos
works out from its four counts and an opened row's activity calendar shades
the day by. The site works out no level of its own.
_Avoid_: heat, intensity

**Formula version**:
The number of the formula that ranked a board: a whole number that goes up by
one when the formula changes.
_Avoid_: algorithm version, model

**Provisional ranking**:
A board's ranking while its data file says the score is provisional.
_Avoid_: beta, draft

**New**:
Said of a repository whose name was on none of the boards before this one. It
cannot be told on a board that follows one with a hold or with no rows. On a
month's page, one that was on none of the boards before that month, followed
by its GitHub id, so that one renamed since is not new there (#636).
_Avoid_: first-time, fresh, debut

**Age**:
How long before a board day a repository was created, in whole days, from the
data file's `created_at`. A board's Age menu narrows it to the repositories
under 3 months old, under a year old, or 5 years old or more (#387).
_Avoid_: freshness, maturity, launch date

**Stage**:
How far along a repository is, by its README: not fully released,
experimental, beta, stable, unmaintained, or moved elsewhere. An opened row
gives it among its facts where the summary's `maturity` does, and says it was
read by AI. It is a model's reading of the README, which may be wrong, and no
judgement of the site's. An old board shows the reading of today's summary,
not of that board day (#659).
_Avoid_: status, health, maturity (the field, and the search's filter)

**Move**:
How a row's rank changed since the board day before, which its opened row
says: up or down so many places, kept its place, or back after a gap. A New
row has none, and so has a row missing from a board before that held a band
back or listed nothing, which may have been kept off. A climb, a fall, or a
kept place is told only between two boards that ranked every band.
_Avoid_: movement badge, delta, change

### Getting a board onto the site

**Publish**:
RisingRepos making a board day visible on the site, by committing its data
file here.
_Avoid_: deploy (the upload of the pages), export, release

**Deploy**:
Uploading the built pages to risingrepos.com, which every push to `main`
causes. A publish ends in a deploy, and a deploy of a change to the pages
publishes no board day.
_Avoid_: publish, release

**Publish time**:
When a board day was first published. Publishing it again keeps it, so it says
how old the board is.
_Avoid_: build time, updated at

**Data contract**:
The files that carry board days from RisingRepos to the site, their schemas,
and the rule for changing them. RisingRepos owns it.
_Avoid_: API, feed, export format

**Established repository**:
A repository with at least the stars the data contract's list of established
repositories starts at, 10,000 when it began, whether or not it was ever on a
board (#612). Being on that list says nothing of its pace: it is not rising.
_Avoid_: popular, top, staple

**Daily job**:
RisingRepos's daily run, which ends in a publish. A page calls it "the day's
update".
_Avoid_: cron, pipeline

**Preview**:
The address that showed this site before it went live. Nothing is uploaded
there now.
_Avoid_: staging, beta

### Parts of a page

**Root**:
The page at `/`, which shows the newest board. It alone carries the data
contract's two tags, which state its board day and its publish time.
_Avoid_: home page, index, landing page

**History**:
The page that lists every board day, as month calendars.
_Avoid_: archive, calendar

**Languages**:
The page that draws how many repositories of each language were on each
board of the last 30 days, with each one's count on the newest board and its
change from the board a week before (#310). It shows ten until a reader asks
for them all (#652), or for those on the newest board (#770).
_Avoid_: trends, language chart

**How it works**:
The page that shows how a board is ranked, as one flow diagram of the checks
a repository goes through on a board day.
_Avoid_: about, FAQ, methodology

**Site's bar**:
The bar at the top of every page: the mark and the name, the links to History,
Baseline, Languages, Search, How it works, and For agents, and the theme switch.
_Avoid_: header, navbar

**Day bar**:
The bar under the site's bar that stays in view: the board day before, the
board's date, the board day after, the buttons for any sections beside the
board and, from 768 px up, the board's search (#213, #619).
_Avoid_: pager, date picker

**Notes above the rows**:
What changes how a board reads, said in words above its rows: an earlier
board, a provisional ranking, a hold, and unranked repositories.
_Avoid_: banner, alert, warning

**Filter**:
The controls over the rows, which show only once the script runs: All or New,
the age, the star bands, the language, the order, and a search.
_Avoid_: toolbar, facets

**Layout**:
How a board lays out its rows: the list, one row to a line under the column
headings, which is the first view and the board with scripts off, or the
cards. A reader chooses it with the switch at the end of the filter's row,
or on a phone of All and New's line, "List" and "Cards", and the choice of
the cards is kept in the address, as
`view=cards`, and in this browser (#227).
_Avoid_: view (the filters and the order chosen, which the address also
holds), mode, display

**Cards**:
The layout that draws each row of a board as a box in a grid, as many to a
line as fit. A card is a row: its rank, its figures, and what it opens are
the row's own.
_Avoid_: tiles, grid view, gallery

**Opened row**:
A row opened, with the script, on what lies behind its line: what its
summary says it is, its stars over the last 30 days as candles, how it works,
its activity, its domains and labels, its facts, and the boards it was on
(#487). With scripts off a row does not open.
_Avoid_: expanded row, detail panel, drawer, modal

**Reason**:
The line a row opens on, which says in figures why the repository is on the
board.
_Avoid_: explanation, tooltip

**Sum**:
The sentence in an opened row that shows the arithmetic behind its score.
_Avoid_: formula (the rule that ranks every row), breakdown

**About this board**:
A board's plain facts, under its rows: its count, its publish time, the day's
update, what New means on it, and the formula that ranked it.
_Avoid_: footer, metadata

**Topic map**:
The choices beside the results on Search. Each subject is a domain of the
README summaries. A topic is a group within one. Narrow adds a choice to the
search and Re-centre starts from that choice, keeping the language and board
window (#600).
_Avoid_: network, graph (the query service's word for the data)

**Search trail**:
The searches a reader has run in this tab, in order. Each search, choice
of topic or order, turn of a page, use of Related and Start over is a step.
The reader can go back to a step and try a different route (#601, #602).
_Avoid_: browser history (which also holds visits to other pages)

**Agent copy**:
A board day's board as text and JSON, written for visiting agents beside its
page.
_Avoid_: API, feed

**Agent route**:
What a visiting agent can reach instead of a page: each board's agent copy,
`/llms.txt`, and the query service.
_Avoid_: API, bot endpoint

**Query service**:
The program in its own repository that answers a visiting agent's search across
every repository that has been on a board, from the list the site publishes,
and draws each repository's README card. It is another program at another
address, and no page depends on it.
_Avoid_: API, backend, search engine

**README card**:
The picture an owner can put in a repository's README to show it made a
board. The owner chooses Summit, Switchback or Plain and whether to show the
best rank. The first two include the board day it first reached that rank.
The query service draws the picture, light or dark, and leads its link to that
board day. The Markdown shows each reader the one for their GitHub theme (#502).
The owner can copy the Markdown from the builder an opened row links to
and keep it when the repository reaches a new best (#333).
_Avoid_: badge (the word its address uses), shield, card on its own (a card is
a row in the Cards layout)

**Colophon**:
The line at the foot of every page that says what the site is, and that it is
not affiliated with GitHub.
_Avoid_: footer, disclaimer

**Notice of an old board**:
What a page shows, by the reader's own clock, once the newest board is old.
_Avoid_: stale banner, warning

**Design note**:
The record of the site's one look, and of what each part of a page is, kept in
README.md.
_Avoid_: design system, style guide (the guide to what a new part reaches
for)

**Style guide**:
The guide to what a new part of a page reaches for first: the parts to start
from and the values in use, kept in STYLE.md. It guides, and does not bind.
_Avoid_: design note (the record of what each part is), design system, rules

### How a feature is made

**Idea**:
A change proposed for the site, as an issue here labelled `site-idea`. The
owner approves one, and only then is it built.
_Avoid_: ticket, task, request

**Feature workflow**:
The stages that take an approved idea from its issue to a feature live on
the site, with nobody driving each step: docs/workflow/README.md.
_Avoid_: pipeline, workflow on its own (a workflow is one of GitHub's, in
.github/workflows/)

**Run**:
One agent's pass through the feature workflow for one idea, from picking the
issue up to the look back.
_Avoid_: job (a job belongs to a workflow of GitHub's), session

**Maker**:
The fresh agent a run starts to shape an idea, build it on its branch, and
check it, up to its pull request. The run reviews, ships, and confirms it
(#287).
_Avoid_: Shape agent

**Owner's tests**:
The plain sentences about what a reader can do on the site and what the site
promises, each held by a test that drives the built site in a browser. A
feature may add to them and takes nothing from them.
_Avoid_: acceptance tests, end-to-end tests

**Agents' tests**:
Every other test: the ones that hold a page's exact markup and how each part
is built. An agent changes them as a feature needs.
_Avoid_: unit tests

**Check**:
The one command that runs everything a change has to pass: the lint, the
format, the guarded paths, and both kinds of tests.
_Avoid_: CI, pipeline

**Mend**:
A try a run makes at fitting a live feature under a number of the eval that
the keeper weighs: a pull request of the same idea after the feature's own.
A run makes one before it asks the keeper, and one for each way the keeper
names. Any other failure on the live site is put back, and a fresh run
retries the change with its fix (#297).
_Avoid_: hotfix, patch

**Guarded path**:
A file that judges a feature, and that a feature therefore leaves alone: a
workflow, a limit, the standards, the owner's tests, the feature workflow's
own scripts.
_Avoid_: protected file, locked file

**Keeper**:
The agent that guards the site's limits for its readers. A run whose change
cannot fit a number of `limits.json` asks it for room on the issue's thread,
and a fresh one answers each round. It decides the size and speed numbers
itself, and the owner is told after. The feedback loop asks it too, before
it changes the keeper's own brief and scripts.
_Avoid_: guardian, gatekeeper, approver

**Grant**:
The keeper's answer that moves a number of `limits.json`: the number's key
and its new value, which the run copies into the file, and which the merge
holds the change to. A grant of a change to the keeper's own files moves no
number, and is of the one commit the keeper read.
_Avoid_: exception, waiver, approval

**Ruling**:
One move of a number of `limits.json`, written in that number's rulings with
its date, its issue, the old value and the new, who made it, and why. A
ruling of the keeper's is told to the owner in an issue labelled
`keeper ruling`.
_Avoid_: decision (a decision is a record in docs/adr/), override

**Stop**:
A run handing its issue to the owner with a question, for one of the named
reasons, and going on to the next issue.
_Avoid_: block, failure, escalation

**Look back**:
The last stage of a run: a script digests the run's record, and a fresh
agent files what went wrong in the workflow and how the run could have cost
less.
_Avoid_: retrospective, post-mortem

**Workflow feedback**:
An issue here, labelled `workflow feedback`, that holds one thing a run
taught about the feature workflow itself: a fault it had, or a way it could
cost less. It is never built as an idea is.
_Avoid_: lesson, retro item

### People

**Reader**:
Someone reading the site.
_Avoid_: user, customer

**Visiting agent**:
A program, usually driven by a language model, that reads the site on a
person's behalf.
_Avoid_: bot, AI user

**Repository's owner**:
Whoever controls a repository on a board, and wrote its name, its description,
its language, and its licence. On GitHub it is an organisation or an
individual, and an opened row says which, where the board day's file gives it
(AndrewGodlewsky/RisingRepos#426). A board's Ownership menu narrows it to the
repositories that organisations own, or to those that individuals do (#637,
#792).
_Avoid_: author, maintainer; person or people for an individual

**Contributors**:
How many people committed to a repository's default branch over all its
history, as GitHub counted them on the board day, those it links to no account
among them. Because the count covers the whole history, a fork counts the
authors of the repository it came from too. An opened row gives the count, as
"14 people", with a note under its Repository facts that says what it covers
(AndrewGodlewsky/RisingRepos#432), or says "Not counted", and never gives 0 in
place of a count (AndrewGodlewsky/RisingRepos#426).
_Avoid_: committers, maintainers, team

**AI-signed commit**:
A commit that an AI coding agent put its name to, as the commit's author or as
a co-author named in its message, as RisingRepos read the repository's last
commits on the board day (AndrewGodlewsky/RisingRepos#427). RisingRepos knows
each agent by the address or the GitHub account it signs with, from a list it
keeps, never by a name anyone could type. An opened row gives how many of the
commits read an agent signed, as "37 of last 100", and which agents. A commit
no agent put its name to is not counted, and plenty of AI tools leave no mark,
so a repository with none signed may still have been written with AI; a note
under the facts says so.
_Avoid_: AI-written, AI-generated, AI share

**Owner-written text**:
What a repository's owner wrote, which the site does not trust: it is shown as
text, and never made a link.
_Avoid_: user content, untrusted input

### The testers' pilot

**Tester**:
A person the owner invited to the pilot, who signs in with a code sent to
their email address.
_Avoid_: user, member, account

**Like**:
A tester's mark that they like a repository. It follows the repository from
board to board, only that tester and the owner see it, and it changes no rank.
_Avoid_: vote, star, favourite

**Admin area**:
The site owner's own pages in the pilot: People, who have joined; Invites, for
those who have not; and Repositories, which they like.
_Avoid_: dashboard, back office

**Pilot**:
The service at `/pilot/` that keeps the likes, and the weeks for which it runs.
_Avoid_: beta, trial

### Watching the site

**Crawler**:
A program that fetches the site's pages to build a search index, or to gather
text that an AI model trains on or answers from.
_Avoid_: spider, scraper

**Stale check**:
The check GitHub runs on a schedule that asks for one run a day, which reads
the root and raises an alarm when the newest board is old, the page cannot be
fetched, or the page states no usable board day.
_Avoid_: health check, monitor, watchdog

**Alarm**:
The message the stale check posts to Discord.
_Avoid_: alert, notification

**Site eval**:
The measurement of the live root after each deploy: six numbers on a phone
profile and on a desktop one, each held to a limit.
_Avoid_: benchmark, performance test, audit
