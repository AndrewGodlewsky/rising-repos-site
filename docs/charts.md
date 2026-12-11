# The chart guide

How a page shows figures so that a reader understands them quickly and reads
them right. Read it before a change that adds or alters a drawing of figures:
a chart, a line, a strip of days, a ramp of shades, or a figure set out to be
compared with another. It also serves a table, a stat, or any part of a page
whose job is to let a reader find or compare a number.

Like [STYLE.md](../STYLE.md), this is a guide and not a rule: the owner chose
on 22 November 2026 that the look is guided and not ruled (B5). What it asks of
a drawing's form is a strong default, and a change that departs from it says
why in its pull request. What it repeats from part 2 of
[STANDARDS.md](../STANDARDS.md), such as P3, P11, P12, and P13, is a promise,
and this guide loosens none of them.

Three documents sit beside this one. The style guide gives the values a new
part reaches for: the colours by their job, the sizes, and the space. The
design note, in README.md under "The design note", records what each part of
a page is today. The research behind this guide, with its sources and the
tools it looked at, is
[research/2026-12-11-showing-data.md](research/2026-12-11-showing-data.md).

## What a drawing is for

A reader comes to a page with a question, and a drawing earns its place when
it answers that question faster, or more surely, than the same figures in
words and a table. Novelty is not a reason. An unusual form is a candidate
that has to beat a familiar one at the reader's task, and on this site it
also has to beat it on weight, because every page has a size limit and a mark
added to a board's row is multiplied by every row.

The site already holds to this. Its one idea, that a rising repository is a
fact about two paces, is drawn once, on Baseline, and repeated as one small
mark, the dashed line of a repository's own pace, wherever that pace appears.
A new drawing builds on what a reader has already learnt from the site.

## Write the drawing's card first

Before any code, the plan of a change that draws figures answers these for
each drawing. A question the plan cannot answer is a sign that the drawing is
not ready.

1. **The reader's question**, in one sentence: "Which languages led the
   boards this month?", and not "a chart of languages".
2. **The figures, and the fields that give them.** The site shows what the
   data file gives and works out no score or rank (B1). A figure the files do
   not carry waits for RisingRepos (B2).
3. **The unit, the period, and the comparison.** Stars, stars a day, places,
   or boards; over which board days; and against what: a repository's usual
   pace, the day before, or the other rows.
4. **The form, and why it suits the question.** "Choose by the reader's
   question", below, gives where to start.
5. **What a reader should see first**, and what stays quiet around it.
6. **How it reads with the script off and to a screen reader.** The page is
   whole without the script (P3), and every figure a drawing shows can be
   reached in words or in a table beside it (P13).
7. **The likeliest misreading**, and what in the drawing prevents it: a gap
   read as 0, a log scale read as a linear one, a held board read as a quiet
   day (B3), or an emphasised row read as the best when it is only the
   chosen one.

## Choose by the reader's question

Start from what the reader needs to learn, then look at how many things there
are to show, how exact the reader needs to be, and how familiar the form is.
These are starting points. The Financial Times' Visual Vocabulary, listed
under "Where to read more", sets the same families out by purpose, and is the
best place to look for a form this table does not name.

| The reader asks | Start with | Mind | On this site |
| --- | --- | --- | --- |
| How does this one stand? | A figure with its unit, its period, and its comparison | A figure alone does not say whether it is large, small, or unusual | A row's multiple, "57×", under its small drawing of its usual and its recent pace |
| Which is larger? | Sorted bars, or a dot plot, laid sideways when the names are long | A bar starts at 0. Keep a natural order where there is one | Nothing yet |
| How has it changed over the days? | A line | Days are spaced as they passed, and a day with nothing is a gap, not a 0 | Each language's line on Languages; an opened row's 30-day line |
| How do many things change alike? | Small multiples: the same small drawing, repeated and aligned | Share one scale when the reader is to compare the drawings, or say that each has its own | Languages' lines, each on its own scale from 0, whose highest a figure in its row gives (#310) |
| What changed between two days? | Paired figures, a slope, or a dumbbell | Two ends hide what happened between them | An opened row's move up or down, in words |
| Do two measures go together? | A scatter of points | Say when a scale is a log scale. A pattern is not a cause | Baseline: usual pace across and recent pace up, both on log scales |
| Where is the pattern over many days? | A calendar of cells, shaded by count | Shade shows a broad pattern, not an exact figure. A missing day is drawn unlike a 0 | History's ramp of four shades (#381), with a hatched day that had no board and a dashed edge round a board with no repository (#91) |
| What makes up a total? | A stacked bar, or one stacked to 100% | Counts show size and shares show make-up. Middle segments are hard to compare | Nothing yet |
| What is usual, and what stands out? | A histogram, a dot plot, or a strip of points | Bins change a histogram's shape. A box plot asks for a reader who knows one | Nothing yet |
| What exactly is the figure? | A table, its figures in Rising Mono with figures of one width, aligned on the right | A table is a full part of a page, not a fallback | Baseline's table; an opened row's table of the boards it was on |

A Sankey diagram, a network, a treemap, or a map is rarely the answer here:
the board's data has no flows, no links between repositories, no nesting
deeper than a language, and no places. Reach for one only when the question
truly is about flow, links, nesting, or place, and the data contract carries
it.

## What a figure needs beside it

- **Its unit and its period, in words.** "Stars a day over its last two
  days" can be checked, and a bare "84" cannot.
- **Its comparison.** The site's central figure is already a comparison, a
  recent pace against a usual pace. A new figure says what it is against, and
  says it next to the figure, not in a note elsewhere on the page.
- **Its scale, when the scale is not the plain one.** A log scale says so on
  its axis. A set of small drawings on scales of their own says so, and gives
  each one's highest.
- **The right kind of change.** A multiple ("3× its usual pace"), a percent
  change, and a change in percentage points are three different things, and
  the words name the one that is meant.
- **What is missing, and why.** No count, 0, held back, not ranked, and no
  board that day are five different facts. Each is said in words (B3), and a
  drawing draws them differently, never as a 0.
- **What it observes, not what it supposes.** A board says what rose, not why.
  A heading or a label states what the figures show and claims no cause. The
  site's pages are mostly for looking around, so a drawing's heading names its
  subject, as Baseline's "Each repository against its own pace" does, rather
  than a conclusion the figures may not hold up on another day.

## Marks, scales, and colour

- **Position and length for an exact comparison; shade for a broad one.** A
  reader compares lengths along a common baseline far more surely than areas,
  angles, or shades. History can use shades because its reader looks for a
  pattern over months, and its four steps are set apart enough to be told at a
  glance (#381).
- **A bar starts at 0.** A line need not, and says where its axis starts when
  it does not.
- **Days spaced as they passed.** A day the data lacks leaves a gap in a line
  or an empty cell in a strip, so that the drawing shows the hole that is
  there (#310).
- **A label on the mark, not a key to learn.** Name a line at its end and a
  point beside it, as an opened row's biggest day is named over its line
  (#419). A key is kept for what cannot be labelled where it is, as on How it
  works' diagram.
- **One meaning per colour, on every page.** The accent is what a repository
  gained, amber is what is new, and the red is a loss and nothing else (P12).
  The rest of a drawing is in the inks of the neutrals, `--text-2` and
  `--text-3`, so that the one thing in colour is the thing to see. The style
  guide gives each token's job, and a new colour is a token with a job of its
  own.
- **Never colour alone.** What a colour says is said again in a sign or a
  word: a loss has its minus, and New is a word. A line that carries meaning
  meets 3:1 against what it is drawn on, and its text meets 4.5:1 (P7).
- **The same thing drawn the same way.** One measure keeps one scale, one
  colour, and one mark wherever it appears, so that a reader who has learnt it
  once reads it everywhere. A repository's own pace is the dashed line.
- **Emphasis is earned.** A thing is picked out because it is an exception,
  the reader's choice, or the subject of the question. Everything else stays
  visible and quiet, so that the reader can see what it stands out from.

## How a drawing is made here

What the site promises settles much of how a drawing is built, whatever
another project's tools would do.

- **It is SVG written into the page at build time**, by the Python and the
  templates in `sitebuild/`, with no chart library. A page runs one script,
  its own, and requests nothing from another site (P1, P2). A chart library, a
  React component, or a rendering service is something to read for ideas,
  never something to add: a dependency is a guarded path, and the owner
  decides it.
- **Its weight counts.** Measure with `python -m sitework weigh` before and
  after, as AGENTS.md says, above all for a mark drawn in every row.
- **It is whole without the script, and without the pointer.** Whatever a
  reader learns by hovering, they can also learn by reading or with the
  keyboard (P3, P13, P14). The script may add a way in, such as an opened row,
  and takes nothing away when it is off.
- **It does not move.** Nothing on a page moves after it is first drawn
  (P11), so a drawing has no entrance and no animation of its data. Movement
  answers the reader's own pointer or key, as the style guide's "Movement"
  says.
- **It reads at a phone's width and a desktop's** (P15), and in forced
  colours (P16). A drawing too wide for a phone is redrawn for one, as an
  opened row's strip of days wraps into rows of ten (#443), and is not shrunk
  until its labels cannot be read.

## Checking a drawing

- **Against the data.** Each figure the drawing shows agrees with the file it
  came from. A test of it takes its expected value from the sentence of the
  issue, never from a run of the new code (AGENTS.md, "A new test earns its
  place").
- **At its edges.** An empty board, a held board, one row, a 0, a loss, a long
  name, a figure far larger than the rest, a day with no count, and a day with
  no board.
- **In the built page.** At 390 px and 1440 px, in both themes, and with the
  script off.
- **By tasks, not by looks.** "Does this look good?" finds little. Ask instead
  whether a reader, from the page alone, can find the most unusual repository,
  compare two of them, say which board days the drawing covers, and say what
  they would look at next. Note a wrong answer, a hesitation, or a figure that
  had to be worked out by hand. When an agent does this, it is a stand-in for
  a reader, and its report says so: an agent's reading is not a test with
  readers.

## Where to read more

- [The Financial Times' Visual Vocabulary][ft]: chart forms grouped by what
  they show, such as change over time, ranking, distribution, and part of a
  whole, with notes on choosing among them.
- Nielsen Norman Group on [visual design][nng-design], on
  [cognitive load][nng-load], and on [recognition and recall][nng-recall]:
  hierarchy, grouping, and keeping what a reader needs in view rather than in
  memory.
- [Storytelling with Data on preattentive attributes][swd]: colour, size, and
  place used on purpose to direct the eye.
- [Tableau's visual best practices][tableau]: context, the choice of chart,
  and the reader.
- [research/2026-12-11-showing-data.md](research/2026-12-11-showing-data.md):
  what this guide was drawn from, and the agent skills and chart tools that
  were looked at, with what each is good for.

[ft]:
  https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary
[nng-design]: https://www.nngroup.com/articles/principles-visual-design/
[nng-load]: https://www.nngroup.com/articles/minimize-cognitive-load/
[nng-recall]: https://www.nngroup.com/articles/recognition-and-recall/
[swd]: https://www.storytellingwithdata.com/blog/2011/10/google-example-preattentive-attributes
[tableau]:
  https://help.tableau.com/current/blueprint/en-us/bp_visual_best_practices.htm
