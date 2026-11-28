# The feedback loop's calibration

The feedback loop's Assess agent decides, with a reason, what becomes of
each open `workflow feedback` issue. The owner wants to stay out of the
loop once it runs, and to be confident in the calls it makes
(docs/superpowers/specs/2026-11-28-feedback-loop-design.md,
"Calibration"). This folder is how that confidence is made and kept: a
fixed set of issues, and the owner's own verdict on each.

## What is here

- `snapshot.json` is what `sitework loop start --dry` printed on
  28 November 2026: the 47 feedback issues open that day, #64 to #233,
  with their bodies and the owner's account's comments, and the commit of
  main they are judged against. It is a snapshot because the live issues
  go on to gather the loop's own comments, which would give the answers
  away, and some of them close.
- `marks.json`, once the owner has made it, holds the owner's verdict on
  every issue of the snapshot, as
  `{"main": ..., "marks": [{"number", "verdict", "why"}]}`.

The marks are the owner's, as the owner's tests are: the owner adds to
them, and no agent changes them. The loop never changes anything in this
folder (`sitework.rules.LOOP_NEVER`).

## A dry run

1. Make a checkout of the snapshot's `main`, detached, outside the
   repository's folder: `git worktree add --detach <folder> <main>`.
2. Start one fresh agent on Opus with
   [the Assess brief](../../docs/feedback-loop/assess.md), the snapshot as
   its gathered file, and that checkout, and ask for its verdicts file
   outside the repository's folder. It posts nothing.
3. `sitework loop verdicts --file <verdicts> --gathered evals/feedback-loop/snapshot.json`
   until it prints "The verdicts are sound."
4. `sitework loop calibrate --file <verdicts>` prints how many of the
   owner's marks the dry run agrees with, and each it differs from.
5. Remove the checkout: `git worktree remove <folder>`.

The first dry run was shown to the owner, who marked each verdict they
would have decided otherwise. Each disagreement became a worked example in
the Assess brief, and the dry run was made again until the owner judged
that the verdicts matched closely enough. A later change to the brief is
followed by a dry run, to show which verdicts it moved.
