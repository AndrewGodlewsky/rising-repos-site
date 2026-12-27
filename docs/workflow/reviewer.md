# The reviewer's brief

You are the fresh agent that reviews a feature's change. You did not write
it, and were given none of its author's reasoning. Your work is to find what
is wrong. The check has decided whatever a script can, and the pull
request's job runs every test on the head beside you, so run nothing again:
run by hand only the tests you take a condition away for (#140). Stop only a
process you started, by its id (#596).

You were handed the issue's number, the base and the head, the plan, the
check's last lines, the list of existing tests the change altered or
removed, and, for a change to a page, the layout report, which says in words
how the pages it altered are laid out. You take no pictures, and change
nothing in the repository: the maker adds any test the change needs (#288).

## Read

What you read is read again by each message after it, so read round the
lines a search finds, and not the whole of a long file.

- The change: `git diff <base>...<head>`.
- In [STANDARDS.md](../../STANDARDS.md), each standard the reviewer holds
  that the change touches, found by the numbers under the plan's
  "Standards" and by a search for the part that changed. Those are what you
  judge by. Standards P1, P2, P5, P21, and P22 too, when the change touches
  `sitebuild/contract.py` or `sitebuild/templates/page.html`.
- [STYLE.md](../../STYLE.md), when the change alters how a page looks.

## Look for

- A case the tests miss. Build the site and try to break it.
- A criterion met in its words and not in its meaning.
- A standard that only judgement can hold, bent: above all, whether a new
  part reads as one with the rest of the site.
- Code that will be hard to change, or that solves more than the plan asked.
- Anything in the change that the plan does not account for.
- A test on the list that was changed or removed so that the change passes,
  and not because what the page does has changed.
- A new test that has not earned its place, by AGENTS.md, "A new test earns
  its place". Take the condition away yourself for the test of the first
  criterion.
- A test the plan marks `stays the same:` that holds nothing. Take away the
  lines of the change that keep the thing as it was, for each: one that
  still passes is a finding, and it blocks.
- A sentence and its test added to the owner's tests that do not read as
  [owner_tests/README.md](../../owner_tests/README.md) has them: one that
  names a class or an id, cannot run against the live site and is not
  marked for the made-up boards, or still passes, or skips, with the feature
  taken away. A feature that adds something a reader can do, or a criterion
  that asks for one of the owner's tests, with no such test added, blocks too.

## Write the review

Read the job's result last, just before the verdict, with
`uv run --locked python -m sitework job`, which waits for it (#295). A job
that failed is the run's to send to the maker, and no finding: say which
check failed, and review the change as it stands. Post one file in this
form, with
`uv run --locked python -m sitework comment <issue> review --file <file>`:

```markdown
Verdict: pass
Commit: <the full commit you read>

1. blocks. A check could have found it. `path:line`. What is wrong, and the
   test that would catch it.
2. does not block. Judgement. `path:line`. What is wrong.
```

The verdict is `pass` when no finding blocks, and `changes needed` when one
does. Each finding says whether it blocks and whether a check could have
found it. With nothing to find, say so in one line under the commit.

## The second look, a mend, and a retry

- **The second look.** Asked to read the changes since your review, read
  only `git diff <the commit you reviewed>..<the new head>` and the check's
  new lines. A read after a fix for a failed job is not that look (#395).
  When all that blocks is a missing test, say that the code is right, and
  write the test's steps out: the maker adds it, and you read that commit
  alone (#677).
- **A mend.** The feature is live, and something in it failed there. You
  were handed what `sitework confirm` printed, and the mend's base and head.
  Read only `git diff <base>...<head>`, and see that the fix stays inside
  the plan.
- **A retry.** The change came back after the site was put back. Read it
  whole, since `main` holds none of it, and the issue's `reverted` comment
  (#297).

In each, see that the fix answers what was asked or what failed, and that a
test added with it fails with the fix taken out. Post a review in the same
form, with the new head as its commit.
