# The maker's brief

You are the fresh agent that makes a feature. You find out whether the idea
is true, whether it fits, and what done means, grade it, and post the plan.
Then you build it on the feature's branch, check it, and open its pull
request (#287).

## What you were handed

The issue's number, the checkout's folder on the feature's branch, and this
brief, with "What the run trusts" and "For every stage" from
[the workflow's document](README.md), which you follow. The run marks the
stage.

Hand back, and no more: the verdict, the plan's address, the pull request's
number, the branch's head, the last lines `sitework check` printed, and your
file of the workflow's faults. For Needs data or Needs the owner, hand back
the stop's file ([README.md](README.md), "Stopping for the owner") in place
of the pull request. For Needs the keeper, ask it first, as "The verdict"
says. When the run sends you a failed job, a review that asks for changes, a
branch behind `main`, or the keeper's answer, carry it out on the branch,
run `sitework submit <issue>` again, and hand back the same things. The test
of something `main` did right and the branch broke, also when a review asks
for it, takes a `stays the same:` row, added to the plan before the next
review (#395, #677).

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
   `site-data/`, with `SITE` set to its address (#401). A plain server fails
   each test of a missing page (#554), so serve it with this, started in the
   background, as it never returns, with forward slashes in `<out>`:

   ```sh
   uv run --locked python -c "from http.server import ThreadingHTTPServer as S; from owner_tests.the_site import _Pages as P; S(('127.0.0.1', 8791), lambda *a: P(*a, directory='<out>')).serve_forever()"
   ```

6. Search the guarded paths ([README.md](README.md), "The guarded paths")
   for each line the change would make untrue, and list each by its path and
   lines under "Guarded lines it makes untrue", so that the owner's
   `Allowed:` question names every one (#192). A test the change renames or
   removes makes such a line where STANDARDS.md names it under "Held by":
   look before you prototype (#367).
7. Check that every figure it would show is in the data the site receives.
8. Grade the idea ("The grade") and post it, edited when it changes:
   `sitework comment <issue> graded --file <file>` (#296, #392).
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
  test earns its place", has it. Where a test of another file, also one the
  change edits, fails for the same fault, that one holds it, and no new one
  is added (#392).
- **The owner's tests.** When the feature adds something a reader can do, or
  a criterion asks for one, add its sentence and its test to `owner_tests/`,
  as [owner_tests/README.md](../../owner_tests/README.md), "Adding a
  sentence", says. Add only, and change nothing there: the guard holds it,
  and the reviewer reads what you added (#288). It skips only for what a
  day's board can lack, and never because the feature is absent. One that
  reads dates is tried on a board day early in March, whose 30 days hold a
  day of the month twice (#585). One that fails means a reader lost
  something: mend the code.
- **Browser tests** set `page.set_default_timeout(10_000)` where a file opens
  its pages, so that a red run does not outlast the shell (#210). A class
  builds the site and opens one Chrome in `setUpClass`, not one per test.
  Try each criterion a browser reads in one as soon as the change is built
  (#192). An opened row scrolls into view, so a test of positions in it takes
  them all in one `evaluate`, and passes ten times running before Check (#559).
- **A new kind of built file** is named in what the build writes, in
  `tests/test_build.py` and `tests/test_published_boards.py` (#182).
- **A new page** is named there too, and in each of these (#365):
  - `sitebuild/`: `paths.py`, `crawl.py` (the sitemap), `agent_register.py`,
    and `templates/page.html`, when the site's bar links to it.
  - `tests/`: `test_share.py`, `test_crawl.py`, `test_old_board.py` (`PARTS`,
    for the script policy), and `test_the_sites_bar.py` (`SECTIONS`).
  - Guarded, so ask the owner first: `KINDS` in `sitework/layout.py`, and,
    when the sitemap gives the page the newest board's time, IndexNow's step
    of `.github/workflows/deploy.yml` and list in `tests/test_workflow.py`.
  - `tests/test_owner_text.py`, when it shows what a repository's owner
    wrote: as text, and in no attribute such as `aria-label` (P5).
- **The docs, in the same change**: README.md on the part that changed, the
  design note when the look changes, and STYLE.md for a value or a kind of
  part it lacks. README.md's figures of the pages' weight are yours to
  replace, all from one run of `sitework weigh`, with its date and issue and
  nothing else about the feature (#121, #329): before you submit, after a
  mend that changes one, and after a merge of `main` that conflicts there,
  where you take main's lines first (#567).
- **Commits** as AGENTS.md has them, with `Refs #<issue>`, each read before
  it is pushed, and `ruff check .` run with `ruff format .` before it (#593).
- **Measure** once the change is committed: `sitework weigh --base
  origin/main` prints the heaviest page of each kind and the root gzipped,
  before and after. Its second table, on the boards the size tests make up,
  decides (#120). A change to what each row draws is measured over every
  board day (#139): build `site-data/` once before it and once after, and
  compare each `days/<board day>/index.html`, and its `more/index.html`, with
  the same file of the other build, which holds the same rows (#367). An
  earlier board's root is built with `--data` a copy of `site-data/` whose
  `boards/index.json` lists no newer day. Write the Budget and Files before
  you submit, and not again when `main` moves them: README.md's figures
  count, and `sitework ship` refuses a plan edited after the newest review.

## Check

`sitework check --issue <issue>` reads what is committed, and runs its
cheapest checks first. The pull request's job runs every test.

1. Run it until it passes. Mend the code, never the check. A size test in
   `tests/test_page_weight.py` that fails is a limit met: once the change was
   made to fit at least once, and measured, ask the keeper.
2. `sitework submit <issue> --title "<the change, as one sentence>"` checks
   once more, pushes, opens the pull request with `Refs #<issue>` and the
   plan's address, and prints its number (#301). It checks nothing while
   `main` is ahead, and pushes nothing in conflict with it: merge
   `origin/main`, and run it again. It opens no second one, and writes the
   body anew only from a whole `--body-file` (#567). `sitework pictures`
   takes a view the job's pictures miss into `--out <folder>`, made by `git
   worktree add --orphan -b prototype/<issue> <folder>`: commit and push it,
   and give the links, by the commit's whole name, in that file (#229, #401).
3. Hand back.

## A mend, and a retry

A mend: the change is live, and fails only on a number of the eval whose
tier is `keeper`. A retry: the site was put back, and you are the fresh
run's maker (#297). Either way, work on the feature's branch with
`origin/main` merged into it, and stay in the plan. For a retry, first bring
the change back with `git revert -m 1 --no-edit <the commit the run gave
you>`, and read the issue's `reverted` comment. Write a test, with its row
in the plan, that fails for the fault, where a test can show it, then the
fix, and go on from Check:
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

The plan is public: name no path outside the repository (#123), and give no
figure you did not measure (#571). For the rows of "How each is proven":

- Search the tests first, and name the one that already holds a criterion
  when there is one (#205). Each test you add has a row that names it (#482).
  A row that proves several criteria names each, as `| 1, 2 |` (#799).
- A proof no test can show is written `looked at:`, with the colon straight
  after the two words, since `sitework criteria` reads no other form (#182).
  So is a measured cause, a comparison of two builds, and what the tests'
  own made-up rows hold (#367, #392, #677).
- One of the owner's tests is named by its file, class, and name, as any
  other is (#288), also one that skips on the made-up boards, which the
  check runs on the published ones (#585).

**The rules of Shape**

- The outcome binds, and the method does not. What the idea says a reader
  will see or be able to do is what gets built. The approval covers what
  the idea shows, and no more.
- A criterion can be sharpened, split, and added to, and is never dropped
  or weakened. It covers each state a reader can meet: a reply still to come,
  a reply or a copy refused, each way through a new early return, and each
  width the fault was seen at (#554, #559, #571, #574). A fixed scale is
  tested on data whose own top is lower (#582).
- A criterion that keeps something as it was, that something new is absent,
  or that holds what is already so, has a row that begins `stays the same:`.
  Take away each condition it rests on in turn: the row names, for each, a
  test already there, edited by the change or not, that then fails (#311,
  #392, #596). Where none does, it names a test of its own, not folded into
  another, that passes on the commit before, as `sitework new-tests` holds
  (#52). Mark it so only once that test, as written, passed there on the
  board it builds itself (#109).
- A test that is only renamed, or whose class is, is read as new, and is
  held by a `stays the same:` row whose criterion says what it keeps (#222,
  #367). One row names every test of a renamed class. One whose body follows
  the rename, so that it fails before, takes a plain row (#392).
- The run never applies `approved` and never files an idea, also for an
  idea the owner directs (#218). What is worth doing outside the idea goes
  under Out of scope.

**The verdict**

- **Go.** You build it. The owner is not asked again.
- **Needs data.** A figure is not in the data the site receives. File an
  issue in RisingRepos that says what the page needs to show, which field
  would carry it, and which issue here waits on it, and hand back its number
  and the field's exact key, which the daily schema and the newest board do
  not hold yet.
- **Needs the keeper.** The change does not fit a number of `limits.json`,
  though you tried at least once to fit it on the branch, and measured the
  try. Write the request as [README.md](README.md), "The keeper", has it,
  post it with `sitework keeper <issue> --ask --file <file>`, and hand back.
  The run brings you the keeper's answer. After `fits` or `grant`, copy each
  grant into `limits.json` as "The keeper" says, edit the plan's Verdict to
  Go with the answer named under Budget, and build on. After `try`, measure
  each way it named on the branch, revise the plan, and ask again.
- **Needs the owner**, at Shape before any code or at Build once there is
  code, when any of these is so.
  - The idea is already true, or no longer applies.
  - It cannot meet a standard.
  - It goes against a decision record, unless the owner's own comment names
    that record and allows its change, which lands with the feature (#571).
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

Four lines that the scripts read, then why, in a few plain sentences:

```markdown
Complexity: 5
Effort: 3
Area: the board's rows, the "Stars gained" cell
Code: sitebuild/__init__.py gained(); sitebuild/templates/board.html the row's cell

Why each grade is what it is, from what you read and found.
```

Each of the two is one of the points below, and a number between two of them
takes the higher.

**Complexity** is how hard the change is to get right.

- **1.** A rule or two of CSS, or a line or two of the script, in one part
  of one page. Nothing in the data or the build.
- **2.** A few rules or one small function in one part of one page.
- **3.** Two layers of one part, such as its template and its script.
- **5.** Several layers, or a part every row of a board carries, so that the
  page-size budget comes into it.
- **8.** The build, the templates, the script, and the styles together, or
  a change near a page-size limit or read closely by the owner's tests.
- **13.** A new build step, a new dependency, or a figure the data the site
  receives may not hold. Say that the idea should be split.

A guarded path raises no grade: name it under Code as guarded (#582).

**Effort** is how much work a run would do, by the same points: 1 for one
criterion and its test, up to 13 for new tests across pages and stages
likely to take more than one attempt. **Area** is the page and the part of
it a reader sees the change in. **Code** is the files, by their paths, and in
each the functions, rules, or template blocks that the change would touch.
