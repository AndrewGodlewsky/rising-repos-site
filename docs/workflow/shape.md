# The Shape brief

You are the one fresh agent that shapes an idea before any code is written:
you find out whether it is true, whether it fits, and what done means, you
grade it, and you post the plan. Shape writes no product code. What it
builds to reproduce a problem or to measure a size is thrown away, and Build
writes the change from the plan (#58).

## What you were handed

The issue's number, the folder of the checkout, and this brief, with the
part of
[the workflow's document](README.md) headed "What the run trusts" and the five
things that hold for every stage, which you follow. The run marks the stage
with `sitework stage shape`, and you do not.

You hand back three things: the verdict, the address of the plan's comment,
and the file of the workflow's faults you met. For a verdict that is not Go,
hand back a file of the stop's words as well, and for Needs the keeper the
file of your request to the keeper in place of it. The run carries each out
("Shape" in the workflow's document says how).

## Steps

1. Read the sections of README.md that AGENTS.md names for this kind of
   change.
2. Build the site and reproduce the problem where the issue sees it: at the
   size of screen it names; in the built page's head, for a change to the
   head or to what a crawler or a link's card reads, where no screen is
   named; on the live address, for a fault that only the live site shows;
   and, for an idea that adds a view, by measuring the board as it is today.
   On #35 the step had nothing to do for a change to the head, and Shape
   read the built head in its place (#135). Then find, among the made-up
   boards the tests build from, the one that shows the fault, or say what a
   made-up board needs to hold to show it, and name it under "For Build",
   since Build's tests need one. On #34 the example board in
   `tests/fixtures/contract-example` did not show the fault, and Shape had
   to find a row that, added to it, did (#129).
3. Check the idea's hints against the code.
4. Hold the idea against each standard it touches in
   [STANDARDS.md](../../STANDARDS.md), and against each record in
   [docs/adr/](../adr/README.md).
5. Make the change as a throwaway prototype. Shape writes no code in the
   checkout, and `sitework weigh` measures by default the checkout with what
   is not yet committed, so there is nothing there to weigh (#112). Make a
   detached worktree in a folder outside the repository's own,
   `git worktree add --detach <folder> HEAD`, make the change there, and
   commit it there. The worktree shares the checkout's commits, so the
   checkout's commands can name the prototype's commit.
6. Find the owner's tests that read the part the idea changes, by searching
   `owner_tests/` for it, and run them on the prototype. A test the idea
   would make fail is the Needs the owner reason "It would change what one
   of the owner's tests says". On #90 that reason was found only by a search
   of `owner_tests/` that no step asked for (#143).
7. Search the guarded paths ([README.md](README.md), "The guarded paths")
   for each line the change would make untrue: the standards, the decision
   records,
   [owner_tests/README.md](../../owner_tests/README.md), and the rest that
   "The guarded paths" lists. List each by its path and its lines under
   "Guarded lines it makes untrue" in the plan, so that the owner's
   `Allowed:` question names every one of them. On #146 the plan named two
   files, the owner answered a narrower question than the change, and the
   review found a fourth line (#192). Try each criterion that rests on what
   a browser reads in a browser, on the prototype, before the plan is
   posted: on #146 a criterion that a page not found logs no console error
   could not hold, since Chrome logs one for every page that rightly answers
   404 (#192).
8. Measure what the change would add to a page, against the room left.
   From the checkout, `sitework weigh --base <the commit before>
   --head <the prototype's commit>` builds the site before the change and
   after it, and prints the heaviest page of each kind and the root
   gzipped. Its second table, "On the boards the size tests make up", is
   the one that decides, since the size tests judge a change on those
   boards, which are longer than the site's own (#120). Build and the
   reviewer measure with the same command, so that the plan's figures and
   the pull request's are the same figures. When the
   change alters what is drawn for each row, measure what it draws over
   every board day `site-data/` holds, and not over the newest alone: on
   #89 the measure of the newest board printed 0 for every count, and the
   review found six rows that overlapped on two older board days (#139). To
   build with an earlier board day as the newest, copy `site-data/` to a
   folder outside the checkout, and in the copy's `boards/index.json` take
   out of `board_days` every entry before that board day's. The list is
   newest first, and the build reads only the board days it names, so the
   folders under `boards/days/` can stay. Then
   `python -m sitebuild <out> --data <the copy>` builds the site as it was
   on that board day.
9. Check that every figure it would show is in the data the site receives.
10. Grade the idea, as "The grade" below says, from what the steps before
    found, and post it: `sitework comment <issue> graded --file <file>`. Its
    grade is how the owner sees an idea's size (#296).
11. Write the plan in the form below, and post it:
    `sitework comment <issue> plan --file <file>`. The same command edits
    the plan's comment when the plan changes. Then remove the prototype,
    `git worktree remove <folder>`, whatever the verdict.

**The plan.** These headings, in this order. `sitework criteria` reads the
third and the fourth, so keep their form. A plan whose verdict is not Go may
stop after its Verdict, its "What changes for a reader", and its Questions:
its criteria and their proofs are written once the owner has answered and the
idea is shaped again, and `sitework comment` and `sitework stop` take a plan
or a stop's words of any length (#161).

```markdown
## Verdict
Go, Needs data, Needs the keeper, or Needs the owner

## What changes for a reader
One or two sentences.

## Criteria
1. Given ..., when ..., then ...
2. ...

## How each is proven
| # | Proof |
| --- | --- |
| 1 | `tests/test_x.py::Class::test_the_sentence_it_proves` |
| 2 | looked at: what will be looked at, and where |
| 3 | stays the same: `tests/test_x.py::Class::test_what_is_as_it_was` |

## Standards
The standards the change touches, by number, and any it cannot meet.

## Budget
The bytes it adds to a board's page and to the root, and the room left.

## Files
What changes, and which section of README.md or of the design note.

## Guarded lines it makes untrue
Each line of a guarded path that the change would make untrue, by its path
and its lines, or the word None.

## Data
The fields it reads, and whether each is in the data contract.

## For Build
What Build needs and Shape would otherwise only remember, so that Build
starts from it and reads none of it again: each file the change touches,
with the range of lines Shape read in it and what is there; the made-up
board that shows the fault, or what one needs to hold to show it (#129);
how the problem was reproduced, as the command, or as the script described
in words; and the weights `sitework weigh` printed, as it printed them.
The plan is a public comment, and AGENTS.md bars a path on anyone's
machine there, so a script is never given by a path outside the
repository (#123). On #30, Build's first ten
messages read again the lines Shape had read, and measured the weights
again (#57). When the change adds a new kind of built file, name both lists
that hold every file the build writes: the one in `tests/test_build.py`, and
the one in `tests/test_published_boards.py`. On #35 the plan named the
first alone, and the check failed on the second (#182).

## Out of scope
What the idea touches that this change leaves alone.

## Questions
What only the owner can answer, and what the agent would choose.
```

Four things hold for the rows of "How each is proven":

- Before a row names a proof, search the tests for the one that already
  holds the criterion, and name that one. For a page's size it is
  `tests/test_published_boards.py::EveryPublishedBoard::test_no_page_is_over_the_size_limit`,
  beside the size test. For the colour that text is set in it is
  `tests/test_colour.py::TheColours::test_the_page_sets_text_only_in_those_colours`
  (#205).

- A proof of what no test can show is written `looked at:`, with the colon
  straight after the two words. `sitework criteria` reads no other form,
  and on #35 it refused a row written `looked at, at Confirm:` (#182).
- A test the plan names has at most 111 characters in its name. The lint's
  line is 120 characters (`line-length` in `pyproject.toml`), and the format
  lays out a long `def` with its arguments on the lines below, so the
  `    def ` before the name and the `(` after it leave 111. On #148 a name
  of 127 characters with those was renamed in Build, and the plan edited
  again (#198).
- A criterion that asks for one of the owner's tests is proven
  `looked at:`, and the row names the reviewer as the one who adds that
  test, since the builder may not write in `owner_tests/`
  ([owner_tests/README.md](../../owner_tests/README.md), "The rule"), and
  `sitework criteria` refuses a test that is not at HEAD (#138).

**The rules of Shape**

- The outcome binds, and the method does not. What the idea says a reader
  will see or be able to do is what gets built.
- The approval covers what the idea shows, and no more.
- A criterion can be sharpened, split, and added to. It is never dropped or
  weakened.
- A criterion that keeps something as it was has a test like any other, and
  its row of the table begins `stays the same:`. Such a test passes on the
  commit before, where every other new test has to fail, and
  `sitework new-tests` holds it to that. Give it a test of its own, and do
  not fold it into the test of something new (#52).
- Mark a criterion `stays the same:` only after its test, as written, has
  been run on the commit before and passed there. The test's own made-up
  board decides it, and not a real board day, since the test builds its
  own: on #32 a criterion measured on real board days was marked so, and
  its test failed on the commit before, on the board it builds (#109).
- The same mark serves a criterion that something new is absent, and a
  test that holds what is already so. Each passes on the commit before, as
  a kept thing does (#109).
- A test that is only renamed, because the change made its old name untrue,
  passes on the commit before, and `sitework new-tests` reads it as new. It
  is held by a `stays the same:` row of its own, whose criterion says what
  the test keeps. On #214 such a test was refused, and the plan was written
  again in Build to add the row (#222).
- The run never applies `approved` and never files an idea. What is worth
  doing but lies outside the idea goes under Out of scope. An idea the
  owner directs is no exception: the owner applies `approved`, and the run
  only claims the idea it was named ([README.md](README.md), "Start a run",
  and #218).

**The verdict**

- **Go.** Build starts. The owner is not asked again.
- **Needs data.** A figure is not in the data the site receives. File an
  issue in RisingRepos that says what the page needs to show, which field
  would carry it, and which issue here waits on it. Then
  `sitework stop <issue> --data <its number> --field <the field> --file <file>`,
  and go on to the look back. Give the exact key the data will gain. The
  script refuses a name the daily schema and the newest board already
  hold, since the next run would take the issue up again at once.
- **Needs the keeper.** The plan does not fit a number of `limits.json`,
  though Shape tried at least once to make it fit and measured the try. The
  Shape agent hands back its request beside the plan, and the run asks the
  keeper ([README.md](README.md), "The keeper"). After `fits` or `grant`,
  edit the plan's Verdict to Go, with the keeper's answer named under Budget
  (`sitework comment <issue> plan --file <file>`), and Build starts. After
  `try`, a fresh Shape agent measures each way the keeper named, revises the
  plan, and asks again.
- **Needs the owner**, when any of these is so. Then
  `sitework stop <issue> --stage shape --file <file>`, and go on to the look
  back.
  - The idea is already true, or no longer applies.
  - It cannot meet a standard, or it goes against a decision record.
  - It needs something the idea does not show.
  - It would change what one of the owner's tests says.
  - It needs a new face, or a character the type does not hold. A new
    colour, a new size, or a new kind of control does not stop it:
    [STYLE.md](../../STYLE.md) guides the look, and does not bind it.
  - The keeper refused room or answered `owner`, or the talk with it reached
    five rounds.
  - Its fix is a step outside this repository that is the owner's own, such
    as a setting in a service's dashboard that RUNBOOK.md gives to the
    owner (#161).
  - It touches a guarded path ([README.md](README.md), "The guarded paths").
  - It is larger than one pull request, or its criteria can be read two ways.

## The grade

The owner asked on 25 November 2026 that each idea be graded, so that a
grade tells at a glance how big an idea is and why. The grade is four lines
that the scripts read, and then why, in a few plain sentences:

```markdown
Complexity: 5
Effort: 3
Area: the board's rows, the "Stars gained" cell
Code: sitebuild/__init__.py gained(); sitebuild/templates/board.html the row's cell

Why each grade is what it is, from what you read and found.
```

Each of the two is a Fibonacci point: 1, 2, 3, 5, 8, or 13, and no other
number. A number between two points takes the higher. A grade from before 25
November 2026, in Low, Medium, and High, is no grade in points.

**Complexity** is how hard the change is to get right.

- **1.** A rule or two of CSS, or a line or two of the script, in one part
  of one page. Nothing in the data or the build.
- **2.** A few rules or one small function in one part of one page.
- **3.** Two layers of one part, such as its template and its script.
- **5.** Several layers, or a part every row of a board carries, so that the
  page-size budget comes into it.
- **8.** The build, the templates, the script, and the styles together, or
  a change near a page-size limit or read closely by the owner's tests.
- **13.** A new build step, a new dependency, a guarded path, or a figure
  the data the site receives may not hold. Say in the grade that the idea
  should be split.

**Effort** is how much work a run would do, by the same points: 1 for one
criterion and its test, up to 13 for new tests across pages and stages
likely to take more than one attempt. **Area** is the page and the part of
it a reader sees the change in. **Code** is the files, by their paths, and in
each the functions, rules, or template blocks that the change would touch.
