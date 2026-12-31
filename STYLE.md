# The style guide

What a new part of a page reaches for first, so that it reads as one with the
rest. Read it before a change that adds to a page or changes how one looks.

This is a guide, and not a rule. No change is stopped for departing from it.
A feature that needs a size, a colour, a shape, or a kind of control that is
not here takes it. It then says in its pull request what it added and why
what was here did not serve, and adds it to this guide in that pull request,
so that the next change finds it.

Two documents sit beside this one. The design note, in README.md under "The
design note", records what each part of a page is today, and why. Part 2 of
[STANDARDS.md](STANDARDS.md) holds what a page promises its reader. Those
promises hold for whatever a change adds, and this guide loosens none of
them. "What a part still has to do", below, names the ones a new part meets
first.

## What the look is for

A reader comes back each day to see what is rising. So a page is quick to
take in, quiet, and plain about what each thing on it does. The figures are
what the reader came for, and everything round them is a quiet logbook: paper
and ink, with colour kept for meaning. The dashed line of a repository's own
pace is the one mark that recurs, in an opened row and on Baseline, and as the
dashed floor under each row's line of its stars.

A new part earns its place the same way. It says what it has to say in words
and figures first, and takes a colour, a box, or a drawing only where that
makes the words quicker to read.

## Start from what is there

Before writing a new rule in `sitebuild/templates/site.css`, find the part of
a page that already does the nearest job, and build from it.

| A new part needs | Start from | In the stylesheet |
| --- | --- | --- |
| A page's title and its opening line | The title block of History, Baseline, and How it works | `.head`, `.kind`, `h1`, `.lede` |
| A heading within a page | 20 px at 500 | `.figures h2`, `.month h2` |
| Something said about a whole board | A note above the rows: words on the raised surface, a rule in the ink at its left, its first sentence at 500 | `.notes` |
| A box that holds a chart or a row's detail | The card that holds Baseline's chart, or an opened row | `.card`, `.op` |
| A flow of steps, each with a way out | How it works' diagram: a spine in the third ink, a diamond for a check, a square for a step, an oval for the start and the end, a dashed edge for a way off, and a key along its foot (#214) | `.flow`, `.spine`, `.step`, `.box`, `.way`, `.off`, `.finish`, `.key` |
| A choice among a few | The filter's buttons, each with `aria-pressed` | `.segments button` |
| A subject and its connections | Search's topic map, with up to six buttons around a centre, each giving a count. List puts the same choices in a column and shows each full path (#600). A phone starts with the list, and a search there puts the map after the results (#723) | `.trail-map`, `.trail-centre`, `#archive-topics` |
| A way back through several steps | Search's trail stays below the day bar. Back names the previous step and an underline marks the current one. On a phone the steps have a line to themselves (#601) | `.trail-nav`, `#trail-steps` |
| A choice of how to see the same things | The board's layout, List or Cards: the filter's buttons, at the right-hand end of its row, and on a phone of All and New's line (#270), whose pressed look also follows the root's mark, so that it is right from the first frame (#227) | `#layout` |
| A choice of which of two counts a drawing shows | History's Total and New, beside its legend: the filter's buttons, each at least 56 px wide so that the bolder one does not widen it. The words of the two lie in one place of the legend and only one is seen, so that a press moves nothing, and the two figures of a day change places at the sizes they had (#721) | `#counts`, `.swap` |
| One of many like things, side by side | A card: a row as a box in a grid, as many to a line as fit at 304 px or wider (#487), 16 px apart, of one height with the others of its line, its figures under a rule at its foot (#227) | `:root[data-layout=cards] .chart tbody tr` |
| A mark of where the reader is, among links | The site bar's link to the page it is on: a 2 px underline in the accent, set 7 px lower than a plain underline, unlike a link in running text, whose line is 1 px in `--line-strong`, and never taken by a link under the pointer, which only darkens (#385) | `.site nav a[aria-current]` |
| One action, such as undoing a view | The button under the line that says no row matches: the filter's size, with an edge | `.filtered-none button` |
| One action at the end of a sentence, which gives back what the sentence says is left out | Show any age, at the end of the line that names the age chosen, and Show every owner in the owner's (#637, #792), also where the two stand beside one count of what every filter leaves (#798): a link in running text's underline, in the text's ink, and no edge, so that the line holds no control's box (#418) | `.narrowed button` |
| A plain-text summary and its groups in an opened row | The summary has a 3 px `--accent` edge on its left. How it works takes up to 680 px. Both wrap long words. Each domain stands above its labels, separated by middle dots (AndrewGodlewsky/RisingRepos#374, #487) | `.brief`, `.how`, `.dm` |
| Facts by topic in a narrow column | A 15 px heading with a small icon starts each topic. Short facts sit side by side with a 12 px term above each value. Best rank and appearances stand out at 17 px, and the day of the best rank stands under it at 12 px in the third ink (#576). Dates line up on the right. A move or a former name gets the full width under its term (#487) | `.side .part-title`, `.fa`, `.fa .wide` |
| A thing a reader marks as theirs, on each of many rows | A tester's like: a checkbox 40 px square under a 20 px heart, an outline in the third ink that fills in `--like` once pressed, a red of its own and brighter than the red of a loss (#663) | `.lk` |
| A choice among many | The filter's list of languages. Chrome draws a `<select>` at `line-height: normal` whatever the rule's `font` sets, so a test of a menu's computed style does not hold its line height to the rule's value (#340) | `.toolbar select` |
| A choice among a few that has no room of its own | The Age menu: a segment at the end of All and New's group, a chevron 30 px wide and no words, whose open list names each choice, and which takes the pressed look once one is chosen (#387). Only a choice that belongs with the group goes there: one about something else has a box of its own, with its words (#792) | `.mini` |
| A choice among a few, about something of its own | The Ownership menu: a box beside the group with one menu in it, drawn as the star filter's button, whose words name what it sorts by while nothing is chosen, "Ownership: all", and then the choice, in the pressed look. It is as wide whichever is chosen (#792) | `.segments.mini.owner` |
| Words the reader types | The board's search, in the filter on a phone and in the day bar from 768 px up, and the field that finds a repository on Baseline's chart | `input[type="search"]` |
| A few topics that each lead on | A result's topics on Search: buttons 32 px tall at least with an oval edge, each giving the topic's own name with its whole path as the title. A long name wraps inside its button, and a topic that would lead nowhere is plain words in the same line (#725) | `.search-topics`, `.search-topic` |
| Suggestions as the reader types | Search's list under the box names the kind of each choice beside it. The keyboard stays in the box and an inset ring marks the choice that Enter takes (#604) | `#suggestions` |
| A figure | Rising Mono with figures of one width | `.num` |
| A few figures that sum a page up, over what they sum up | Baseline's strip: a card of four figures, each under its name, side by side from 768 px up with a rule between, and on a phone a line for each, its name at the left and its figure at the right (#772) | `.glance` |
| A table of figures | Baseline's table | `.numbers` |
| A table a reader can sort | Languages' headings: a quiet link's underline on each heading that sorts, the one sorted by in the ink with the type's up arrow past its words, turned for the largest first, `aria-sort` on its cell, and a line over the table that says the order in words (#652) | `thead button`, `.langs-shown` |
| A heading that sorts, where only some of a table's do and the headings stay in view | A board's "Stars gained" and "Total stars": Languages' heading, with an arrow that is always there after the words, in room of its own. It points both ways until the table is sorted by the heading, then down for the most first and up for the fewest (#810) | `thead button`, `.way` |
| A long list cut short until a reader asks for the rest | Languages' "Show all", one of the filter's buttons, with the number it would show and `aria-pressed`. The page holds the whole list, and the stylesheet cuts it only once the script has marked the root (#652) | `#languages-all` |
| The part of a long list that is on the newest board | Languages' "On the newest board", a second such button beside "Show all", which it disables while it is pressed, since it leaves every row it is about. The line over the table says how many it left. It is there only when it would hide some rows and leave some (#770) | `#languages-newest` |
| A row of a table that leads to one place, without the script | A language's row on Languages: the link of its name stretched over the whole row, under any other link the row holds, and the tint of a board's row under the pointer, so that a tap anywhere in the row opens the place its name does (#430) | `.langs tbody th > a::after` |
| A count over many days, beside its figures | A language's line on Languages: an SVG in a column of Baseline's table, 36 px tall, stretched to the column, a stroke of 1.5 px in `--text-2` that keeps its width, the newest point a dot in `--text`, its own scale from 0 to its highest, which a figure in its row gives, and a gap where a day has nothing to count (#310) | `.langs .line` |
| One day to point out on a line, with words that name it | The biggest day on an opened row's 30-day line: a dot on the line, its label in the accent in a strip of its own over the line, from the dot's place towards the side with room, and a rule down from the label's edge to the dot, so that the label covers no part of the line whatever the line does (#419) | `.month-mark`, `.month-line .best` |
| A run of days, oldest first, that wraps on a phone | An opened row's strip of its last 30 board days: one row from 768 px up, with a date under each end; below it rows of ten cells, or of six under 375 px, so that no cell is under 24 px, each row under the board day of its first cell in the axis's 11 px Rising Mono and `--text-3`, and only the newest board day under the strip, under its last cell (#443) | `.run-days`, `.run-days > .rd`, `.run-axis` |
| A table of figures with more columns than a phone has room for | An opened row's table of the boards it was on: below 768 px each of its rows is stacked, and each figure is under its column's heading | `.more-days` |
| A table of figures with one column more than a phone has room for, which names one thing for each row | Languages' leader: below 768 px its column is hidden, and the leader is a line in 13 px in `--text-2` under its row's figures, the table's width, on one line that ends in an ellipsis when a name is too long for it, with 4 px inside the edges that cut it for its link's focus ring (#410) | `.langs .folded` |
| Repositories listed apart from a board's rows, with no rank | A button in the day bar with the section's name, count in Rising Mono and chevron. Its popover gives the heading at 15 px, the reason for the list and each repository under a rule, with its name, language, description and figures. The link to How it works stays with the list (#619). | `.section-links`, `.beside` |
| What a search found outside the list it searches | "Also featured on this day", over a board's rows: a box on the surface with a heading at 15 px and a line on how these differ, then each repository under a rule, with the name of its list at 12 px on the raised surface and a button that opens the list. It scrolls past half the window (#797) | `.also` |
| A quiet aside | A note under a chart or a table | `.note` |
| Words for a screen reader alone | | `.sr` |
| Anything that works only with the page's script | Hidden until the script has marked the root element | `.js-only` |

## The values in use

Read from the stylesheet on 22 November 2026. Each list is what the site uses
today, with the job each value does, so that a new part can pick by the job.

### Colour

A colour is a token on `:root`, picked by its job. The design note's table
gives each token's job and its contrast.

- Three hues carry meaning: the accent for what a repository gained and for
  the board's top, amber for what is new, and the red for a loss. A tester's
  like has a brighter red of its own, `--like` (#663).
- The neutrals do the rest: `--text`, `--text-2`, and `--text-3` for three
  levels of text; `--bg`, `--surface`, and `--raised` for three levels of
  surface; `--line` and `--line-strong` for a rule or an edge.
- A link keeps the colour of the text round it, so that a colour always means
  one of the things above.
- A repository's name on a board, a month's page, Baseline, or Search, which
  leaves the site for GitHub, carries a mark after its text: the type's
  upwards arrow, turned 45 degrees to point up and right, in the link's own
  colour, drawn by the stylesheet with empty text for a screen reader, so that
  it is no part of the link's name. Those are the site's only links that do so
  (#376, #383, #598).
- Whatever a colour says is said in words or in a sign as well: a loss has
  its minus, and New is a word.

Each token is set three times: once for light, and twice for dark, by the
browser's setting and by the reader's choice. A new token goes in all three.
`tests/test_colour.py` measures each text colour against each background it
is set on, so a new colour, or a new pairing of two, gets a line there.

### Type

Words are in `--sans` and figures in `--mono`, with figures of one width in
any column. There are two weights. 500 marks a name, a heading, or the first
sentence of a note, and everything else is 400.

| Size | What takes it |
| --- | --- |
| 9 px | A day's date in its box of the activity calendar where the calendar is under 300 px wide, so that the first day's month stays on its line (#495), in Rising Mono |
| 10 px | The gain over each of an opened row's candles, at 500, where thirty share one chart (#487), and a day's date in the corner of its box of the activity calendar, at 400, beside its count (#495), in Rising Mono |
| 11 px | A chart's ticks and the labels along its edge, and the YES and NO on How it works' branches, in Rising Mono |
| 12 px | The smallest labels: the count in a filter's button, the New mark, the name of a fact in an opened row, a day's count in the activity calendar, a stage of How it works' diagram, and a language's share under its count on Languages, on a 14 px line, and its place beside its name, in Rising Mono |
| 13 px | The filter's buttons, a table's column headings, a quiet note, the colophon, the owner over a name in Baseline's table on a phone, its figures up to 390 px wide |
| 14 px | The second level of text: a description, the links of the two bars, the lines of About this board |
| 15 px | The body, and a small heading at 500 |
| 16 px | A repository's name, 17 px from 768 px up, and a check or a step of How it works' diagram |
| 18 px | A page's opening line, and "On the board" on How it works |
| 20 px | A heading within a page, and a board's date in the day bar, 28 px from 768 px up. The figures of Baseline's strip take 28 px there too, and 17 px on a phone |
| 36 px | A page's title, 56 px from 768 px up |

A label in capitals, such as a stage, a branch, the key's title, or a heading
over the examples on How it works, is in Rising Mono at 500 with
`letter-spacing: 0.08em`, so that its capitals stand apart (#223).

The site's own words keep to the characters the two faces hold, which
`CHARACTERS` in `sitebuild/fonts/characters.py` names. A new symbol in a heading
or a label is drawn in the fallback face until the faces are cut again, and
that file's docstring says how.

### Space

- Between and round the parts of a page: 4, 8, 12, 16, 20, 24, 32, 40, and
  48 px.
- Inside a row or a control, where 4 px is too coarse: 2, 6, and 10 px.
- Under a row of Languages on a phone, the room of the leader's line: 2 px,
  the line of 13 px at 1.45, and 8 px, worked out from the line's size and
  height, which the rule shares with the line, so that it follows them (#410).
- A page's content is at most 1,320 px wide (#487), with 16 px at each side, and
  32 px from 768 px up (`.wrap`).
- Running text keeps a measure: 640 px for an opening line, a notice, or a
  note; 680 px for How it works' note on the type, and 62 characters in a box
  of its diagram; 760 px for the notes above the rows and About this board.
  For agents, which is all running text, sets it in two columns from 1,000 px
  (#826).
  In a page's prose, a word or an address too long for the line breaks (#771).
- How it works' diagram sets its spine 31 px in from the column's edge, with
  every mark, arrowhead, and line on it, and indents a box's words, and a way
  off on a phone, 52 px, so that they clear the marks (#223).

### Shape

- Corners: 4 px for the smallest things, such as a cell of an opened row's
  run of days; 6 px for a mark, such as New or a top-three rank; 8 px for a
  button or a cell of History; 10 px for a field or a group of buttons; 12 px
  for a box in the flow of a page, such as the notice of an old board, an
  opened row, or one of a board's cards; 16 px for the card that holds
  Baseline's chart; and an oval, 28 px, for the end of How it works' diagram,
  whose start is round.
- A rule or an edge is 1 px in `--line`, and in `--line-strong` where it has
  to be seen.
- A cell that holds nothing says so by its edge, not by a fill: on History, a
  board with no repository has a dashed edge in `--line-strong` and no fill,
  and a day with no board is hatched in `--line` (#91).
- Depth is a surface and a line. Only the readout over Baseline's chart has a
  shadow.
- A button, the theme switch, and a link in the day bar are 32 px tall. A
  field is 38 px. A link in a board's foot, which a finger presses, is at
  least 44 px tall.

### Widths

The stylesheet is written for a phone first, and widens at 768 px and at
1,100 px. The day bar also narrows: below 390 px its parts sit closer,
and below 360 px it leaves out Latest, for which there is then no room (#28).
Below 360 px the columns of Languages' table lie closer too, down to 320 px
(#769).
The star filter opens a grid of two or three columns so that no button is
left alone on a line (#32). The field and grid take the filter's width on a
phone. From 768 px up the field takes 144 px and the grid 308 px (#634). From
768 px up the board's search leaves the filter for the day bar, so that on a
window 1,200 px wide or more the filter keeps one row whatever languages a
board lists (#213). A control whose options come from the data is given its
width by the layout, so that the filter lies alike on every board: below
768 px the language and order menus share one row in equal halves, and from
768 px up the language menu is 150 px wide, and a name longer than that ends
in an ellipsis (#185). A board's cards lie as many to a line as fit at 304 px or
wider, 16 px apart: three in the site's column of 1,320 px, two at a 768 px
window, and one on a phone (#227).

### Movement

Movement answers the reader's own pointer or key, and is short: 120 to 160 ms
on `--ease`, for a colour, a background, or the turn of a row's chevron. The
one longer change is the wash on the row that a press on Baseline's chart
leads to, which fades over 400 ms. One rule at the end of the stylesheet turns
all of it off for a reader who asked for less motion. The scroll that brings
a row the reader opened into view is the browser's smooth scroll, and the
script makes it one step for that reader (#357).

## What a part still has to do

These are promises, in part 2 of [STANDARDS.md](STANDARDS.md), and not this
guide's to loosen. A new part meets them however it looks.

- P3: the page is whole with scripts off, so a part that needs the script is
  marked `js-only`, and what it shows is on the page without it.
- P7: its text meets 4.5:1 against what it is set on, in both themes.
- P11: nothing on the page moves after it is first drawn.
- P13: a drawing comes with its figures in words.
- P14: the keyboard reaches each control, and each shows its ring.
- P15: it reads at 390 px and at 1440 px.
- P16: it honours forced colours and reduced motion.

## When what is here does not serve

1. Take the nearest value in use, if one does the job.
2. If none does, add what the feature needs: a colour as a token, a size or
   a space as a plain value.
3. Say in the pull request what was added, and why what was here did not
   serve.
4. Add it to this guide, and to the design note when it is a new part of a
   page.

The stylesheet is what a page gets. Where this guide and the stylesheet
differ, the stylesheet is right, and this guide is corrected.
