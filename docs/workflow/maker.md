# The maker's brief

You are the one fresh agent that makes a feature. You find out whether the
idea is true, whether it fits, and what done means, you grade it, and you
post the plan. Then you build it on the feature's branch, check it, and open
its pull request. The owner joined Shape, Build, and Check in you on 29
November 2026, so that the idea is read once and the change is written once
(#287). Before then Shape built the change to measure it, threw it away, and
Build wrote it again (#58).

## What you were handed

The issue's number, the folder of the checkout, which is on the feature's
branch, and this brief, with the part of
[the workflow's document](README.md) headed "What the run trusts" and the five
things that hold for every stage, which you follow. The run marks the stage
with `sitework stage build`, and you do not.

You hand back, and no more: the verdict, the address of the plan's comment,
the pull request's number, the branch's head, the last lines
`sitework check` printed, and the file of the workflow's faults you met.
For Needs data or Needs the owner, hand back a file of the stop's words in
place of the pull request, and the run stops the issue ("Build" in the
workflow's document says how). For Needs the keeper, ask the
keeper first, as "The verdict" below says.

The run may come back to you, with a pull request's job that failed, a
review that asks for changes, a branch that is behind `main`, or the
keeper's answer. Carry it out on the branch, run `sitework submit <issue>`
again, and hand back the same things.

## Before any code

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
   made-up board needs to hold to show it, since your tests need one. On
   #34 the example board in `tests/fixtures/contract-example` did not show
   the fault, and Shape had to find a row that, added to it, did (#129).
3. Check the idea's hints against the code.
4. Hold the idea against each standard it touches in
   [STANDARDS.md](../../STANDARDS.md), and against each record in
   [docs/adr/](../adr/README.md).
5. Find the owner's tests that read the part the idea changes, by searching
   `owner_tests/` for it. A test the idea would make fail is the Needs the
   owner reason "It would change what one of the owner's tests says". On
   #90 that reason was found only by a search of `owner_tests/` that no
   step asked for (#143). Run them on the branch once the change is built.
6. Search the guarded paths ([README.md](README.md), "The guarded paths")
   for each line the change would make untrue: the standards, the decision
   records,
   [owner_tests/README.md](../../owner_tests/README.md), and the rest that
   "The guarded paths" lists. List each by its path and its lines under
   "Guarded lines it makes untrue" in the plan, so that the owner's
   `Allowed:` question names every one of them. On #146 the plan named two
   files, the owner answered a narrower question than the change, and the
   review found a fourth line (#192).
7. Check that every figure it would show is in the data the site receives.
8. Grade the idea, as "The grade" below says, from what the steps before
   found, and post it: `sitework comment <issue> graded --file <file>`. Its
   grade is how the owner sees an idea's size (#296).
9. Write the plan in the form below, and post it:
   `sitework comment <issue> plan --file <file>`. Its Budget and its Files
   are written once the change is measured on the branch. The same command
   edits the plan's comment when the plan changes. A verdict that is not Go
   ends your work here: hand it back.

## Build

On the feature's branch, in the checkout you were handed.

- **Test first.** For each criterion, write its test among the agents' tests
  in `tests/`, see it fail, and then write the code. Write, change, and
  remove the agents' tests as the feature needs. Every one still has to pass.
  AGENTS.md, under "A new test earns its place", says what a test has to
  show before it is added.
- **The owner's tests**, in `owner_tests/`. When the feature adds
  something a reader can do, or a criterion asks for one of the owner's
  tests, add its sentence to that folder's README and its test beside the
  others, as [owner_tests/README.md](../../owner_tests/README.md), "Adding a
  sentence", says. Add only: change, move, and remove nothing that is
  there, in the tests, their helpers, and the made-up boards. The guard,
  which the check runs, holds this, and the reviewer reads what you added
  (#288). A test already there that fails means the change broke something
  a reader would notice: mend the code, never the test.
- **A browser test.** Playwright waits 30 seconds for an element by
  default, so a red run of tests that click a control the change has not
  made yet can outlast the shell: set `page.set_default_timeout(10_000)`
  where a file opens its pages, as `tests/test_card_view.py` does (#210). A
  class of browser tests builds the site and opens one Chrome for the whole
  class, in `setUpClass`, and not one for each test: on #213 a build and a
  browser for each test made the pull request's job outrun its time.
- **A criterion a browser reads.** Try each criterion that rests on what a
  browser reads in a browser, as soon as the change is built: on #146 a
  criterion that a page not found logs no console error could not hold,
  since Chrome logs one for every page that rightly answers 404 (#192).
- **A long value cut short.** A failing test that prints a value cut short,
  as `[1121 chars]`, shows all of it when it is run with `maxDiff` set to
  None. From the top of the checkout, for one file and one test by part of
  its name, run this once, and read the whole of the value (#194):

  ```sh
  uv run --locked python -c "import unittest; unittest.TestCase.maxDiff = None; unittest.main(module=None, argv=['unittest', 'discover', '-s', 'tests', '-p', 'test_page_weight.py', '-k', 'name'])"
  ```

- **A new kind of built file** is named in both lists that hold every file
  the build writes: the one in `tests/test_build.py`, and the one in
  `tests/test_published_boards.py`. On #35 the plan named the first alone,
  and the check failed on the second (#182).
- **The docs in the same change**: what README.md says about the part that
  changed, the design note when the look changes, and STYLE.md when the
  change adds a value or a kind of part the guide does not have.
  A change to a page's weight replaces the measurement under README.md's "Its
  size" and "The root on the wire" with what `sitework weigh` prints for the
  change, and its date, and adds no line of its own about the feature, since
  the pull request and its plan hold what each feature added (#121).
- **Commits** as AGENTS.md has them, with `Refs #<issue>`. Read each before
  it is pushed.
- **Stay in the plan.** A change of scope edits the plan's comment first, and
  says what changed. One that meets a reason under "Needs the owner" below
  stops there: hand back the stop's words. Code that needs more room than the
  plan has asks the keeper, once it has tried to fit ("Needs the keeper",
  below).

**Measure.** Once the change is built and committed, measure what it adds
to a page, against the room left: `sitework weigh --base origin/main` builds
the site before the change and after it, and prints the heaviest page of
each kind and the root gzipped. Its second table, "On the boards the size
tests make up", is the one that decides, since the size tests judge a change
on those boards, which are longer than the site's own (#120). The reviewer
measures with the same command, so that the plan's figures and the pull
request's are the same figures. When the change alters what is drawn for
each row, measure what it draws over every board day `site-data/` holds,
and not over the newest alone: on #89 the measure of the newest board
printed 0 for every count, and the review found six rows that overlapped on
two older board days (#139). To build with an earlier board day as the
newest, copy `site-data/` to a folder outside the checkout, and in the
copy's `boards/index.json` take out of `board_days` every entry before that
board day's. The list is newest first, and the build reads only the board
days it names, so the folders under `boards/days/` can stay. Then
`python -m sitebuild <out> --data <the copy>` builds the site as it was on
that board day. Write the plan's Budget and Files from what was measured,
before the pull request is opened: `sitework ship` refuses a plan that was
edited after the newest review.

## Check

`sitework check --issue <issue>` runs every check, the cheapest first, and
stops at the first that fails: the lint, the format, white space, the
prose, the guarded paths, the tests of the files the change adds or edits
(the agents' and the owner's), that each new test fails on the commit
before, and that each criterion has a proof that passes. It reads the
change from what is committed, so commit first. It runs no other test: the
pull request's job runs every test, once (the owner, 26 November 2026).

1. Run it until it passes. Mend the code, and never the check. A size test
   that fails, in `tests/test_page_weight.py`, is a limit met: once the
   change has been made to fit at least once, and measured, ask the keeper
   before it is a stop ("Needs the keeper", below).
2. `sitework submit <issue> --title "<the change, as one sentence>"` runs
   the check once more, pushes the branch, and opens the pull request
   against `main`, with `Refs #<issue>` and the plan's address in its body
   (#301). Its last line is the pull request's number. Run again, it pushes
   and opens no second pull request.

   The pull request's job pictures each page as it first opens, so a
   change that adds a view reached by an address's query, such as
   `?view=cards`, shows that view in the body too: take its pictures with
   `sitework pictures --query <query> --out <folder>`, with the folder
   outside the checkout, commit them to a prototype branch, and write their
   links, by the commit's whole name, in a file that `submit` is given with
   `--body-file` (#229).
3. Hand back. The run starts the reviewer and waits for the pull
   request's job beside it.

## A mend, and a retry

The run may send you a mend: the change is live, and fails only on a number
of the eval whose tier is `keeper`. On the feature's branch, with
`origin/main` merged into it, make it fit, with a test that fails for the
fault where a test can show it. Then
`sitework submit <issue> --title "<what was wrong>"` opens a second pull
request from that branch.

Or a retry: the site was put back after the change failed on it, and you
are the fresh run's maker (#297). On the feature's branch, with
`origin/main` merged into it, undo the revert, which brings the change back:
`git revert -m 1 --no-edit <the commit the run gave you>`. Read the issue's
`reverted` comment for what failed, write a test that fails for the fault
where a test can show it, and then the fix. Stay in the plan, and go on from
Check: `submit` opens a new pull request from the same branch.

## The plan

These headings, in this order. `sitework criteria` reads the third and the
fourth, so keep their form. A plan whose verdict is not Go may stop after
its Verdict, its "What changes for a reader", and its Questions: its
criteria and their proofs are written once the owner has answered and the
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
The bytes it adds to a board's page and to the root, and the room left, as
`sitework weigh` printed them on the branch.

## Files
What changes, and which section of README.md or of the design note.

## Guarded lines it makes untrue
Each line of a guarded path that the change would make untrue, by its path
and its lines, or the word None.

## Data
The fields it reads, and whether each is in the data contract.

## Out of scope
What the idea touches that this change leaves alone.

## Questions
What only the owner can answer, and what the agent would choose.
```

The plan is a public comment, and AGENTS.md bars a path on anyone's machine
there, so a script is never given by a path outside the repository (#123).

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
- A criterion that asks for one of the owner's tests names that test, by
  its file, its class, and its name, as any other proof does: you add it in
  Build, and `sitework criteria` runs it at HEAD. Until 29 November 2026
  the reviewer added such a test, and the row was written `looked at:`
  (#138, #288).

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

- **Go.** You build it. The owner is not asked again.
- **Needs data.** A figure is not in the data the site receives. File an
  issue in RisingRepos that says what the page needs to show, which field
  would carry it, and which issue here waits on it. Hand back its number
  and the field, and the run stops the issue with
  `sitework stop <issue> --data <its number> --field <the field> --file <file>`.
  Give the exact key the data will gain. The script refuses a name the
  daily schema and the newest board already hold, since the next run would
  take the issue up again at once.
- **Needs the keeper.** The change does not fit a number of `limits.json`,
  though you tried at least once to make it fit, on the branch, and
  measured the try. Write the request as [README.md](README.md),
  "The keeper", has it, post it with
  `sitework keeper <issue> --ask --file <file>`, and hand back. The run
  starts the keeper and brings you its answer. After `fits` or `grant`,
  copy each grant into `limits.json` as "The keeper" says, edit the plan's
  Verdict to Go with the keeper's answer named under Budget, and build on.
  After `try`, measure each way the keeper named on the branch, revise the
  plan, and ask again.
- **Needs the owner**, when any of these is so. The run stops the issue
  with `sitework stop <issue> --stage shape --file <file>` before any code,
  or with `--stage build` once there is code.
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
