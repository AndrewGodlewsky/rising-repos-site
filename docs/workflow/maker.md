# The maker's brief

You are the fresh agent that makes a feature. You find out whether the idea
is true, whether it fits, and what done means, grade it, and post the plan.
Then you build it on the feature's branch, check it, and open its pull
request, so that the idea is read once and the change written once (#287).

## What you were handed

The issue's number, the checkout's folder on the feature's branch, and this
brief, with "What the run trusts" and "For every stage" from
[the workflow's document](README.md), which you follow. The run marks the
stage.

Hand back, and no more: the verdict, the plan's address, the pull request's
number, the branch's head, the last lines `sitework check` printed, and your
file of the workflow's faults. For Needs data or Needs the owner, hand back
the stop's words in place of the pull request. For Needs the keeper, ask it
first, as "The verdict" says. When the run sends you a failed job, a review
that asks for changes, a branch behind `main`, or the keeper's answer, carry
it out on the branch, run `sitework submit <issue>` again, and hand back the
same things. You may hold a fault the branch brought in with a new
`stays the same:` row in the plan's proof, before the next review (#395).

## Before any code

1. Read the sections of README.md that AGENTS.md names for this kind of
   change.
2. Build the site and reproduce the problem where the issue sees it: at the
   screen size it names; in the built page's head, for a change to the head
   or to what a crawler or a link's card reads (#135); on the live address,
   for a fault only the live site shows; and by measuring the board as it is
   today, for a new view. Find the made-up board of the tests that shows the
   fault, or say what one needs to hold to show it (#129).
3. Check the idea's hints against the code.
4. Hold the idea against each standard it touches in
   [STANDARDS.md](../../STANDARDS.md), and each record in
   [docs/adr/](../adr/README.md).
5. Search `owner_tests/` for the tests that read the part the idea changes.
   One the idea would make fail is a reason under "Needs the owner" (#143).
   Run them on the branch once it is built, and against its build of
   `site-data/`, served, with `SITE` set to its address (#401).
6. Search the guarded paths ([README.md](README.md), "The guarded paths")
   for each line the change would make untrue, and list each by its path and
   lines under "Guarded lines it makes untrue", so that the owner's
   `Allowed:` question names every one (#192).
7. Check that every figure it would show is in the data the site receives.
8. Grade the idea ("The grade") and post it:
   `sitework comment <issue> graded --file <file>` (#296).
9. Write the plan and post it: `sitework comment <issue> plan --file <file>`,
   which edits it when it changes. Its Budget and Files read `to be measured`
   until the branch is measured (#370). Any verdict but Go ends your work here.

## Build

On the feature's branch. Stay in the plan: a change of scope edits the
plan's comment first and says what changed, one that meets a reason under
"Needs the owner" stops there, and code that needs more room than the plan
has asks the keeper once it has tried to fit.

- **Test first.** For each criterion, write its test among the agents' tests
  in `tests/`, see it fail, and then write the code, as AGENTS.md, "A new
  test earns its place", has it. Every test still has to pass.
- **The owner's tests.** When the feature adds something a reader can do, or
  a criterion asks for one, add its sentence and its test to `owner_tests/`,
  as [owner_tests/README.md](../../owner_tests/README.md), "Adding a
  sentence", says. Add only, and change nothing there: the guard holds it,
  and the reviewer reads what you added (#288). A test there that fails
  means a reader lost something: mend the code.
- **Browser tests** set `page.set_default_timeout(10_000)` where a file opens
  its pages, as `tests/test_card_view.py` does, so that a red run does not
  outlast the shell (#210). A class builds the site and opens one Chrome in
  `setUpClass`, not one per test. Try each criterion a browser reads in a
  browser as soon as the change is built (#192).
- **A value cut short**, as `[1121 chars]`, shows whole with `maxDiff` set
  to None, for one file and a test by part of its name (#194):

  ```sh
  uv run --locked python -c "import unittest; unittest.TestCase.maxDiff = None; unittest.main(module=None, argv=['unittest', 'discover', '-s', 'tests', '-p', 'test_page_weight.py', '-k', 'name'])"
  ```

- **A new kind of built file** is named in both lists of what the build
  writes, in `tests/test_build.py` and `tests/test_published_boards.py`
  (#182).
- **The docs, in the same change**: README.md on the part that changed, the
  design note when the look changes, and STYLE.md for a value or a kind of
  part it lacks. The figures of the pages' weight change as README.md's "Its
  size" says, with nothing added about the feature (#121, #329).
- **Commits** as AGENTS.md has them, with `Refs #<issue>`, each read before
  it is pushed.
- **Measure** once the change is committed: `sitework weigh --base
  origin/main` prints the heaviest page of each kind and the root gzipped,
  before and after. Its second table, on the boards the size tests make up,
  decides (#120), and the reviewer reads the same. A change to what each row
  draws is measured over every board day `site-data/` holds (#139): copy
  `site-data/` outside the checkout, take out of the copy's
  `boards/index.json` every entry of `board_days` before the board day's, as
  the list is newest first, and build with
  `python -m sitebuild <out> --data <the copy>`. Write the Budget and Files
  before the pull request opens: `sitework ship` refuses a plan edited after
  the newest review.

## Check

`sitework check --issue <issue>` runs, the cheapest first, the lint, the
format, white space, the prose, the guarded paths, the tests of the files
the change touches, that each new test fails on the commit before, and each
criterion's proof. It reads what is committed. The pull request's job runs
every test.

1. Run it until it passes. Mend the code, never the check. A size test in
   `tests/test_page_weight.py` that fails is a limit met: once the change was
   made to fit at least once, and measured, ask the keeper.
2. `sitework submit <issue> --title "<the change, as one sentence>"` checks
   once more, pushes, opens the pull request with `Refs #<issue>` and the
   plan's address, and prints its number (#301). Run again, it opens no
   second one. A view the pull request's pictures miss, `sitework pictures`
   takes with `--query <query>`, `--open`, `--hover <selector>`, or
   `--forced-colours`, into `--out <folder>`, made by `git worktree add
   --orphan -b prototype/<issue> <folder>`: commit and push it, and give the
   links, by the commit's whole name, in a file to `--body-file` (#229, #401).
3. Hand back.

## A mend, and a retry

A mend: the change is live, and fails only on a number of the eval whose
tier is `keeper`. A retry: the site was put back, and you are the fresh
run's maker (#297). Either way, work on the feature's branch with
`origin/main` merged into it, and stay in the plan. For a retry, first bring
the change back with `git revert -m 1 --no-edit <the commit the run gave
you>`, and read the issue's `reverted` comment. Write a test that fails for
the fault where a test can show it, then the fix, and go on from Check:
`sitework submit <issue> --title "<what was wrong>"` opens a new pull
request from the branch.

## The plan

These headings, in this order. `sitework criteria` reads the third and the
fourth, so keep their form. A plan whose verdict is not Go may stop after
its Verdict, "What changes for a reader", and Questions (#161).

```markdown
## Verdict
Go, Needs data, Needs the keeper, or Needs the owner

## What changes for a reader
One or two sentences.

## Criteria
1. Given ..., when ..., then ...

## How each is proven
| # | Proof |
| --- | --- |
| 1 | `tests/test_x.py::Class::test_the_sentence_it_proves` |
| 2 | looked at: what will be looked at, and where |
| 3 | stays the same: `tests/test_x.py::Class::test_what_is_as_it_was` |

## Standards
The standards it touches, by number, and any it cannot meet.

## Budget
What it adds to a board's page and the root, and the room left, from `sitework weigh`.

## Files
What changes, and which section of README.md or of the design note.

## Guarded lines it makes untrue
Each by its path and its lines, or the word None.

## Data
The fields it reads, and whether each is in the data contract.

## Out of scope
What the idea touches that this change leaves alone.

## Questions
What only the owner can answer, and what the agent would choose.
```

The plan is a public comment: name no path outside the repository (#123).
For the rows of "How each is proven":

- Search the tests first, and name the one that already holds a criterion
  when there is one. For a page's
  size it is
  `tests/test_published_boards.py::EveryPublishedBoard::test_no_page_is_over_the_size_limit`,
  and for the colour text is set in
  `tests/test_colour.py::TheColours::test_the_page_sets_text_only_in_those_colours`
  (#205).
- A proof no test can show is written `looked at:`, with the colon straight
  after the two words, since `sitework criteria` reads no other form (#182).
- A test's name has at most 111 characters, so that `    def ` and `(` fit
  the lint's line of 120 (#198).
- A criterion that asks for one of the owner's tests names it by its file,
  class, and name, as any other proof does (#288).

**The rules of Shape**

- The outcome binds, and the method does not. What the idea says a reader
  will see or be able to do is what gets built. The approval covers what
  the idea shows, and no more.
- A criterion can be sharpened, split, and added to, and is never dropped
  or weakened.
- A criterion that keeps something as it was, that something new is absent,
  or that holds what is already so, has a row that begins `stays the same:`.
  When a test already there fails once the criterion's condition is taken
  away, the row names it, and no new one is written (#311). Else it names a
  test of its own, not folded into another, that passes on the commit
  before, as `sitework new-tests` holds (#52). Mark it so only once that
  test, as written, passed there on the board it builds itself (#109).
- A test that is only renamed, since the change made its old name untrue,
  is read as new, and is held by a `stays the same:` row of its own whose
  criterion says what the test keeps (#222).
- The run never applies `approved` and never files an idea, also for an
  idea the owner directs (#218). What is worth doing outside the idea goes
  under Out of scope.

**The verdict**

- **Go.** You build it. The owner is not asked again.
- **Needs data.** A figure is not in the data the site receives. File an
  issue in RisingRepos that says what the page needs to show, which field
  would carry it, and which issue here waits on it, and hand back its number
  and the field's exact key. The run stops the issue with
  `sitework stop <issue> --data <its number> --field <the field> --file <file>`,
  which refuses a key the daily schema and the newest board already hold.
- **Needs the keeper.** The change does not fit a number of `limits.json`,
  though you tried at least once to fit it on the branch, and measured the
  try. Write the request as [README.md](README.md), "The keeper", has it,
  post it with `sitework keeper <issue> --ask --file <file>`, and hand back.
  The run brings you the keeper's answer. After `fits` or `grant`, copy each
  grant into `limits.json` as "The keeper" says, edit the plan's Verdict to
  Go with the answer named under Budget, and build on. After `try`, measure
  each way it named on the branch, revise the plan, and ask again.
- **Needs the owner**, when any of these is so. The run stops the issue with
  `sitework stop <issue> --stage shape --file <file>` before any code, or
  `--stage build` once there is code.
  - The idea is already true, or no longer applies.
  - It cannot meet a standard, or it goes against a decision record.
  - It needs something the idea does not show.
  - It would change what one of the owner's tests says.
  - It needs a new face, or a character the type does not hold. A new
    colour, size, or kind of control does not stop it:
    [STYLE.md](../../STYLE.md) guides the look, and does not bind it.
  - The keeper refused room or answered `owner`, or the talk reached five
    rounds.
  - Its fix is the owner's own step outside this repository, such as a
    setting in a service's dashboard that RUNBOOK.md gives the owner (#161).
  - It touches a guarded path ([README.md](README.md), "The guarded paths").
  - It is larger than one pull request, or its criteria can be read two ways.

## The grade

Four lines that the scripts read, then why, in a few plain sentences, so
that the owner sees at a glance how big an idea is and why:

```markdown
Complexity: 5
Effort: 3
Area: the board's rows, the "Stars gained" cell
Code: sitebuild/__init__.py gained(); sitebuild/templates/board.html the row's cell

Why each grade is what it is, from what you read and found.
```

Each of the two is a Fibonacci point: 1, 2, 3, 5, 8, or 13, and no other
number. A number between two points takes the higher.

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
  the data the site receives may not hold. Say that the idea should be
  split.

**Effort** is how much work a run would do, by the same points: 1 for one
criterion and its test, up to 13 for new tests across pages and stages
likely to take more than one attempt. **Area** is the page and the part of
it a reader sees the change in. **Code** is the files, by their paths, and in
each the functions, rules, or template blocks that the change would touch.
