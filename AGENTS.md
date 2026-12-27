# Working in rising-repos-site

The pages of risingrepos.com: a Python generator (`sitebuild/`) with Jinja2
templates, one stylesheet, and one script, the data it renders (`site-data/`),
and the workflows that test, deploy, and watch the site.
[README.md](README.md) is the full account of each part and why it is so. The
table under "Read before you act" names the section to read for the part you
are changing.

## What a push does

- A push to `main` starts a production deploy. The build job can reuse a
  passing check of the same tree. The deploy job uploads the built pages to
  risingrepos.com only if the commit is still the head of `main`
  (`.github/workflows/deploy.yml`).
- A push to any other branch runs no workflow. A pull request runs the checks
  and the build, keeps a picture of each kind of page it altered, and deploys
  nothing. One that changes the site eval also runs the eval, against the live
  site. No branch gets a preview deployment: look at other work by building it
  locally.
- The repository is public, and a push is public at once. Pushed history is
  never rewritten, so read each commit, with `git log -p origin/main..HEAD`,
  before it is pushed, and each PR body, review, and comment before it is
  posted.

## How work is tracked here

This repository runs its own feature work, and its own issues are the tracker.

- An idea for the site is an issue here labelled `site-idea`, and the owner
  approves one with `approved`.
  [docs/workflow/README.md](docs/workflow/README.md) is how an approved idea
  goes from its issue to the live site, stage by stage, with nobody driving
  each step. Follow it for any issue that carries both labels.
- A feature is delivered on a branch named `agent/<issue>-<slug>`, through a
  PR. Its commits and its PR cite the issue here: `Refs #<n>`.
- A feature leaves alone what judges it: a workflow, a dependency, a limit,
  the standards, the owner's tests, and the feature workflow's own scripts and
  documents. That document lists them under "The guarded paths". A change to
  one of them is not a feature. The owner directs it, and no run of the
  feature workflow carries it.
- What a feature run taught about the workflow is an issue labelled
  `workflow feedback`. The feedback loop, which the owner starts, weighs
  them and mends the workflow on branches named `loop/<date>`:
  [docs/feedback-loop/README.md](docs/feedback-loop/README.md) is a run of
  it, step by step. What a run would change about the loop itself is an
  issue labelled `loop feedback`, which the owner alone acts on.

## RisingRepos, which owns the data

The site is one part of the RisingRepos project. Its repository,
`AndrewGodlewsky/RisingRepos`, is private. This repository holds its own
rules and decisions, and turns to that one only for what it owns, which is
chiefly the data. A path below written `RisingRepos: <path>` is in a checkout
of it.

- `site-data/` is RisingRepos's output. Its publishing job commits each board
  day straight to `main` here, as `Publish board day <date>`. A change to the
  data contract (`site-data/contract/` and `sitebuild/contract.py`) lands in
  both repositories, in an order that keeps each one working (RisingRepos:
  `docs/adr/0004-the-site-stays-in-its-own-repository.md`).
- A feature that needs a figure the site does not receive files an issue
  there, and waits for the data (docs/workflow/maker.md).
- Because RisingRepos is private and this repository is public, what is
  written here, in a file, a commit, a PR, a review, or a comment, names a
  RisingRepos issue by its number and says what it decided in other words. It
  quotes neither the issue nor its owner, and holds no path on anyone's
  machine and no personal e-mail address. Commit with your GitHub noreply
  address. The publishing job commits under its own.
- Name the domain in the words [GLOSSARY.md](GLOSSARY.md) defines (board,
  board day, star band, hold, publish). They are RisingRepos's words, defined
  here in this repository's own wording.

## Build and test

```sh
uv sync --locked                                      # the pinned dependencies, into .venv
uv run --locked python -m sitework check              # check the committed branch, with the tests side by side
uv run --locked python -m sitework check --jobs 1     # the same, one step after another, for a machine short of memory
uv run --locked python -m unittest discover -s tests  # the agents' tests alone. They need Node on the PATH, and Chrome
uv run --locked python -m unittest discover -s tests -p test_page_weight.py  # one file of the agents' tests
uv run --locked python -m unittest discover -s tests -p test_sitework_job.py -k Job  # one class, or one test by part of its name
uv run --locked python -m unittest discover -s owner_tests -t .  # the owner's tests alone, in the machine's Chrome
uv run --locked ruff format .                         # lay the Python out as the format check asks
uv run --locked coverage run -m unittest discover -s tests  # the agents' tests, noting each line and branch they ran
uv run --locked coverage combine                      # gather what each Python a test started noted
uv run --locked coverage report                       # which lines and branches of sitebuild/ and sitework/ no test ran
uv run --locked python -m sitebuild dist              # the pages; it refuses a dist/ that already holds files
python -m http.server 8000 --bind 127.0.0.1 --directory dist  # then open http://127.0.0.1:8000/
```

To run one file or one class of the agents' tests, keep `discover -s tests`
and narrow it with `-p` and `-k`. The tests import `helpers` from their own
folder, which `-s tests` puts on the path, so a test named by its module from
the top of the checkout fails to import (#128).

Below, `sitework` stands for `uv run --locked python -m sitework`. Respect
local limits on browser use and heavy runs throughout.

1. **Before committing**, review the staged diff, run
   `git diff --cached --check` and run the focused tests for the change.
2. **After committing, before pushing**, check the committed branch. The
   guard and the check of new tests read commits, so they miss uncommitted
   edits. Use `sitework check --issue <n>` in a feature's Build and
   `sitework check --loop <lead>` in the feedback loop (#205).
   For other work, run `git diff --check origin/main...HEAD`,
   `sitework prose --head HEAD`, `sitework guard` and `sitework new-tests`.
   Check each guarded path against what the owner authorised. If a new
   test cannot run locally, prove it on GitHub, for example by pushing the
   test first and seeing it fail for the intended reason before pushing
   the fix to the same PR.
3. **On the pull request**, let GitHub run the full suite. The build job's
   `python -m sitework check --suite` runs the lint, the format and both
   kinds of tests. It omits the checks that need the branch's history.

The coverage report is there to be read, and nothing requires a share of
it: no check, no job, and no pull request is held to a number (#49). A line
that no test ran is worth a look. A line that ran was not thereby checked.

Without `--suite`, a change that touches no guarded path is not run against
the tests of the workflow's own scripts and of the stale check: no such
change can alter what they find. The build job runs every test.

## Verify interactive changes before deployment

For every change to how a reader uses a page, including one requested
directly in chat, try each new or changed interaction in a browser on the
built page. Check what the reader sees at phone and desktop widths (390 px
and 1440 px), including when a control opens, expands or closes. For example,
open a dropdown and check where it appears relative to its button (#651).
Markup checks and screenshots of the initial page alone cannot show this.

For any change to the look or behaviour, check the cases it affects
([STANDARDS.md](STANDARDS.md), P14–P16).

- Check both themes, keyboard operation and visible focus.
- Check forced colours and reduced motion where colour or motion matters.
- Try empty, short and long boards, and unusually long repository names
  and descriptions. Check that the reader can still reach each control.

If local browser use is restricted, make sure a browser test exercises the
interaction and checks the visible result in the pull request's GitHub
checks. Wait for it to pass before merging.

## The two kinds of tests

- **The agents' tests**, in `tests/`, hold a page's exact markup and how each
  part is built. Write, change, and remove them as a change needs. Every one
  still has to pass.
- **The owner's tests**, in `owner_tests/`, are plain sentences about what a
  reader can do on the site, driven through a real browser.
  [owner_tests/README.md](owner_tests/README.md) lists them. A change may add
  to that folder and changes nothing that is there. One that fails means a reader
  lost something: mend the code, never the test.

## A new test earns its place

A test is kept for the fault it catches. Before you add one to the agents'
tests, show three things (#48, #51):

- **It names the behaviour.** Its name is the sentence of the issue or the
  plan that it holds, and the value it expects comes from that sentence,
  never from a run of the new code.
- **It can fail.** Remove the condition that prevents the fault. Reversing
  it can miss the case where it is absent. When several conditions each
  prevent the fault, remove the smallest combination that brings it back,
  or try the test on the code before the fix (#392). See it fail for the
  intended reason and pass with the fix. Keep the separate check against
  the earlier commit that `sitework new-tests` makes.
- **No test already there fails with it.** Run the tests the file had
  against the same fault. If one of them fails too, the fault is held
  already: add nothing, or give that test the name that says so.

A test that is only renamed, because the change made its old name untrue, is
not new, and a feature run holds it with a `stays the same:` row of its own
(docs/workflow/maker.md, "The rules of Shape", #222).

No number is set on the tests. A test that restates the code, by expecting
whatever the code gave or by checking that a call was made as it is
written, catches nothing and is not added.

## Before you start a branch

Fetch from GitHub first, every time, and start the branch from the newest
`origin/main`, so that the work begins from what is on GitHub and not from
what this machine last saw. The publishing job pushes a board day to `main`
each day, so a copy that was current yesterday is behind today. Before taking
up a branch that already exists, pull it.

## When a piece of work is done

Commit the work and push its own branch without waiting to be asked. Follow
the checks above and read each commit before pushing. Work reaches `main`
only through a pull request.

## Before every merge

These checks apply to direct requests as well as the feature and feedback
workflows. Keep each workflow's own review and shipping steps.

- Read the whole diff against the base. Check that it covers only the
  intended change and that each guarded change is authorised.
- Fetch again. Check that the PR targets `main`, includes the latest
  `origin/main` and still points to the commit you reviewed.
- Wait for the build and every applicable check to pass on that commit.
  The deploy job is skipped on a PR. When merging with `gh pr merge`, use
  `--match-head-commit` with the reviewed commit's full ID. If either
  branch moves before the merge, check again.

## Confirm a deployment

When asked to deploy, follow the merge commit through the production
workflow. Check that the upload ran and succeeded. If a newer push took
its place, follow the commit that includes the change and actually uploaded.
Verify the affected behaviour on the live site and read the site eval for
that deployment. A PR's eval measures the site already live (C21). Feature
runs follow [Confirm](docs/workflow/README.md#confirm).

## Before reporting completion

- Say what changed and which assumptions you made without guidance.
- Say what you verified, how you checked it and what remains unverified.
- Give the stage reached (local, pushed, merged or confirmed live) and
  link the PR or run when available.

## Read before you act

| Before you | Read |
| --- | --- |
| Plan a change, or review one | [STANDARDS.md](STANDARDS.md): every standard the change touches. Each says whether a test or the reviewer holds it |
| Build against how the site is made, or wonder why it is made so | The record in [docs/adr/](docs/adr/README.md). A change that goes against a record waits for the owner |
| Name a thing in an issue, a comment, or the code: a board, a row, a part of a page | [GLOSSARY.md](GLOSSARY.md) |
| Change how a page looks: its markup, `site.css`, a colour, a size, a face | [STYLE.md](STYLE.md), the style guide, for what a new part reaches for. It guides, and does not bind. Then README.md, "The design note". A change to the look rewrites the note in the same PR, and `tests/test_colour.py` holds every colour pair the note lists |
| Change what a page says or shows, what its script does, or add a page | README.md, "The pages" |
| Show text a repository's owner wrote, or read a value from the address or the browser's storage | [STANDARDS.md](STANDARDS.md), P5, P21, and P22: that text and those values are not trusted. P1 and P2 hold what a page may run and request |
| Change how the data files are read or checked | README.md, "The data" |
| Take an approved idea from its issue to the live site | [docs/workflow/README.md](docs/workflow/README.md), and nothing here replaces it |
| Find that a change cannot fit a limit in limits.json | docs/workflow/README.md, "The keeper", and nothing here replaces it |
| Edit a workflow | The comment at the top of that workflow, then README.md, "The workflow". A workflow is a guarded path, which a feature leaves alone, and [STANDARDS.md](STANDARDS.md), C7 and C8, hold what its jobs may run |
| Add or change a line of a workflow or of the eval's code that names risingrepos.com or the preview, or sets the Pages branch | RUNBOOK.md, "The lines the switch changes". `tests/test_runbook.py` holds that table to the files |
| Change the site eval or its limits | [evals/site/README.md](evals/site/README.md) |
| Change the stale check | README.md, "The stale check" |
| Move a pinned version: a Python package, uv, an action, wrangler, or Lighthouse | README.md, "Changing a pinned version" |
| Touch the type: a face, a character the site's own text newly uses, a font file | The docstring of `sitebuild/fonts/subset.py`, then README.md, "The design note", under "Type" |
| Handle a credential: the Cloudflare token or the Discord webhook | [STANDARDS.md](STANDARDS.md), C6, for the rule. RisingRepos: `docs/agents/secrets.md` for how a value is stored, handed to a command, and checked |

## Where a change most often goes wrong

- **A page has little room left.** `tests/test_page_weight.py` holds a page to
  its limit and the root of a 713-row board to its gzipped budget, both read
  from `limits.json`. The owner raised the page's on 27 November 2026 (#184)
  to make room for the features then waiting, which use much of it, and the
  root's came down on 27 December 2026 (#272). README.md,
  "The pages", under "Its size" and "The root on the wire", gives the last
  measurements. Markup added to a board's row is multiplied by every row, so
  measure before and after: `python -m sitework weigh` prints both, and its
  table of the boards the size tests make up is the one that decides. A
  gzipped size measured on Windows reads about 2% lower than the workflow's.
  A change that still cannot fit, once it has tried, asks the keeper, as
  docs/workflow/README.md, "The keeper", says, and moves no number itself.
- **The page requests nothing from another site.** Its styles, its one script
  and its type are inside it. The browser may fetch the icons and manifest
  from this site (ADR 0013). The page's Content-Security-Policy allows the
  script by the hash of its text. A second script, an inline event handler,
  or a request to another site is refused by the browser. The policy lets
  boards with rows, Search and the README card builder fetch their data from
  the site's own address. A change that breaks this fails
  `tests/test_page_weight.py` or the policy's tests in
  `tests/test_old_board.py`.
- **The type is a renamed cut of IBM Plex.** The licence reserves the name
  "Plex" to the original, so the files here are Rising Sans and Rising Mono.
  Commit a font file only under a `rising-` name, made by
  `sitebuild/fonts/subset.py`.
- **A page is whole with scripts off.** A board lists up to 50 rows inline.
  On longer boards the script loads ranks 51 onwards on interaction. With
  scripts off, a link leads to those ranks at `/days/<board day>/more/`.
  When changing board rendering, check both modes on a long board. Follow
  the link with scripts off and check that the continuation starts at rank
  51 and reaches the last row (P3).
- **How it works is written for one formula.** Every check and number from
  "Was it counted on the board day?" to "Did it gain a fork?", and the order
  of a board, belongs to the formula version that `DESCRIBED_FORMULA` in
  `sitebuild/__init__.py` names, and is written into
  `sitebuild/templates/how-it-works.html` by hand: a board day's data brings
  the ranking and the star bands, and none of the formula's rules. When
  RisingRepos raises the version, the page says first that it does not
  describe the version that ranked the newest board, and nothing else
  happens: no check fails and the build goes on. So whoever meets that
  notice, or hears of a new formula, raises the change. It redraws the page
  from the score's rules in RisingRepos: `src/risingrepos/scoring.py`, and
  the order in RisingRepos: `src/risingrepos/boards.py`, and
  raises `DESCRIBED_FORMULA` in the same change (#214). The other three
  checks are written by hand from RisingRepos's code as well, but are not the
  formula's: "Is it followed?", from its collection (the star floor, and no
  archived repository), and the hold and the exclusion, from RisingRepos:
  `src/risingrepos/boards.py`. RisingRepos changes them with no new version,
  so no notice shows and no check fails. After RisingRepos began to exclude
  some rising repositories, the page went on saying none was left off
  (AndrewGodlewsky/RisingRepos#434). So whoever hears of a change to who is
  followed, the holds, or the exclusions redraws those checks too.

## How this repository is written

- Comments, docstrings, docs, and commit bodies are plain, complete sentences
  that say why, and cite the issue that decided the point. Match the file you
  are in.
- A commit subject is one plain sentence in the imperative, with no type
  prefix: "Count only the requests the page sent in the site eval".
- Prose uses British spelling: colour, practise.
- [STANDARDS.md](STANDARDS.md), part 3, holds these three rules and the rest
  that a change to the code or the words is held to.
