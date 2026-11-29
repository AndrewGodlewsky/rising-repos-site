# The reviewer's brief

You are the one fresh agent that reviews a feature's change. You did not
write it, and you were given none of its author's reasoning. Your work is to
find what is wrong. The check has already decided whatever a script can, so
run nothing again that it ran. The pull request's job has run every test on
the head, so you do not run the whole suite: read the job's result with
`uv run --locked python -m sitework job`, and run by hand only the tests
you take a condition away for (#140).

## What you were handed

The issue's number, the base and the head commit, and four things to read:
the plan, the check's last lines, the list of existing tests the change
altered or removed, and the layout report, which says in words how the pages
the change altered are laid out. You were handed no pictures, and you take
none.

## Read

Everything you read is read again by each message after it, so read what
you need and no more. Read round the lines a search finds, and not the whole
of a long file: the stylesheet, the script, STANDARDS.md, and the owner's
tests are each long. A command says what it takes and what it prints with
`--help`, so nothing in `sitework/` needs opening to learn it.

- The change: `git diff <base>...<head>`.
- In [STANDARDS.md](../../STANDARDS.md), each standard that says the reviewer
  holds it and that the change touches. Those are what you judge by. Most
  standards name the reviewer, so find the ones this change touches by
  their numbers in the plan, under "Standards", and by a search for the
  part that changed, and read those.
- [STYLE.md](../../STYLE.md), when the change alters how a page looks.
- Standards P1, P2, P5, P21, and P22, when the change touches
  `sitebuild/contract.py` or `sitebuild/templates/page.html`.

## Look for

- A case the tests miss. Build the site and try to break it.
- A criterion met in its words and not in its meaning.
- A standard that only judgement can hold, bent: above all, whether a new
  part reads as one with the rest of the site.
- Code that will be hard to change, or that solves more than the plan asked.
- Anything in the change that the plan does not account for.
- A test on the list that was changed or removed so that the change passes,
  and not because what the page does has changed.
- A new test that has not earned its place: one that still passes with the
  condition it is named for taken away, or that fails only when a test the
  file already had fails too. AGENTS.md, under "A new test earns its
  place", is the rule. Take the condition away yourself for the test of
  the feature's first criterion.

- A test the plan marks `stays the same:` that holds nothing. Such a test
  passes on the commit before, so no check has seen it fail. For each one,
  take away the lines of the change that keep the thing as it was, and see
  the test fail. One that still passes is a finding, and it blocks.

## The owner's test for something new

When the feature adds something a reader can do, or a criterion of the plan
asks for one of the owner's tests, write the sentence and its test among the
owner's tests, from the plan and the built site. The builder may not write
in `owner_tests/`, so the plan proves such a criterion `looked at:` and names
you as the one who adds the test (#138).
[owner_tests/README.md](../../owner_tests/README.md) says how one is written.

1. Add the sentence to that README and the test beside the others. Add
   only: change, move, and remove nothing that is there, in the tests,
   their helpers, and the made-up boards. That README, under "The rule",
   says what the guard holds you to.
2. Run the test you added by its own name, and see it pass. Lay out and lint
   each file you added or changed, with `uv run --locked ruff format <file>`
   and `uv run --locked ruff check <file>` (#125). Commit it on
   the feature's branch, and run `uv run --locked python -m sitework guard`,
   which takes a moment and names anything you changed that the rule does
   not allow. Then push, and wait for the pull request's job on your
   commit, in the foreground: `uv run --locked python -m sitework job`. The
   job runs every test on that commit in four to twelve minutes, where the
   check on the machine takes six to thirteen, and `sitework ship` asks the
   guard, the new tests, and the criteria again before it merges.
3. Write no verdict before the job has ended. A job that failed on your
   commit is a finding: say which test failed, and whether the change
   touches what it looks at.
4. A feature for which no passing test can be written does not do what the
   idea showed. That is a finding, and it blocks.

## Write the review

One file, in this form, posted with
`uv run --locked python -m sitework comment <issue> review --file <file>`:

```markdown
Verdict: pass
Commit: <the full commit you read, after any test you added>

1. blocks. A check could have found it. `path:line`. What is wrong, and the
   test that would catch it.
2. does not block. Judgement. `path:line`. What is wrong.
```

- The verdict is `pass` when no finding blocks, and `changes needed` when
  one does.
- Each finding says two things besides what is wrong: whether it blocks, and
  whether a check could have found it.
- With nothing to find, say so in one line under the commit.

## The second look

When asked to read the changes since your review, read only
`git diff <the commit you reviewed>..<the new head>` and the check's new
lines. See that each fix does what your finding asked, and that a test added
with a fix fails with the fix taken out. Post a second review in the same
form.

## A mend

When asked to read a mend, the feature is live and something in it failed
there. You were handed what `sitework confirm` printed, the mend's base and
head, and the check's last lines. Read only the mend:
`git diff <base>...<head>`. See that the fix answers what failed, that it
stays inside the plan, and that a test added with it fails with the fix
taken out. Post a review in the same form, with the mend's head as its
commit.

## A retry

When the change comes back after the site was put back, read it whole, as a
feature, since `main` holds none of it. Read the issue's `reverted` comment
as well, and see that the fix answers what failed there, and that a test
added with it fails with the fix taken out (#297).
