# A keeper moves the limits, and tells the owner after

A feature that did not fit a size limit stopped for the owner, who chose
between raising the limit and the harder ways out, and the easy way won: on
27 November 2026 the page limit and the root's gzipped budget both rose in
one change (#184), and the owner's approval had become a formality. The
numbers were never researched either, since each was the last measurement
with a margin. So a change that cannot fit a number of `limits.json` now asks
a separate agent, the keeper, on its own issue and in the open. The keeper
sends it to find another way first, moves a number only when every way it
named was measured and none fits, and only for a feature worth much more to
readers than it costs them. The owner is told after each move, in an issue
labelled `keeper ruling`, and may revoke it. Every number lives in the one
file, which every check reads, so that a ruling changes one place (#189).

## Status

Accepted on 28 November 2026 by the owner, on #261. The owner chose that the
keeper decides the size and speed numbers alone and tells the owner
afterwards, that it sets the numbers' ceilings too, and that it looks after
the site's speed and its use to readers and decides no rule of security. A
floor, the contrast of P7 and the eval's accessibility, may only be raised. A
number the owner decides, the eval's `requests`, is advised on and waits for
the owner. The owner's `Allowed:` line still moves any number.

On the same day the owner chose that a feedback issue in the keeper's domain
asks the keeper as a feature run does: the feedback loop changes the
keeper's own brief and scripts only with its grant, and one the keeper does
not grant waits for the owner. The charter moved to a file of its own, which
the owner alone changes and the loop never does. A number of `limits.json`
that the loop would move still asks the owner.

## Considered options

- **Who decides.** The keeper filtering requests and the owner deciding left
  the owner as the formality this was meant to end. The keeper deciding under
  a ceiling the owner set was the first recommendation, and the owner chose
  that the keeper sets the ceilings too, since the numbers were never
  researched.
- **How a run reaches the keeper.** A keeper started within the run and
  continued for later rounds is the fastest, and a way around the thread. One
  keeper always running in its own session remembers across requests, and
  costs the whole time on the usage limit the scheduled runs share, while
  every run waits when it is down. The issue's thread as the conversation was
  chosen: everything is in the open, and a fresh keeper each round reads the
  thread and nothing else, which costs more per round.
- **What a revoke does.** Taking the feature out with the limit would lose it
  even where it could have been made to fit. The feature stays if it can be
  made to fit, and the owner works the change through with an AI session.

## Consequences

- The owner no longer approves each raise before it lands, and reads each
  after, in a `keeper ruling` issue that quotes the grant and says how to
  revoke it.
- A run talking to the keeper may mend a live feature more than once, since
  each way the keeper names at Confirm is a deploy, bounded by five rounds an
  issue.
- A refusal, or a fifth round with no grant, stops the run where it stands
  and reverts nothing, and the owner decides.
- The loop's change to the keeper's files lands only while they are as
  they were in the commit the keeper granted, and each one is told to the
  owner after, in a `keeper ruling` issue, as a number's move is.
- A revoke puts the old number back in the same pull request as whatever
  brings the site back under it, since every push to `main` runs the whole
  suite before it deploys: a main that held the old limit while a page was
  still over it would stop every deploy, the board day's among them.

## Confirmed by

- tests/test_sitework_ship.py::TheLimits::test_a_number_changed_to_a_value_no_grant_gave_merges_nothing
- tests/test_sitework_ship.py::TheLimits::test_a_grant_cannot_lower_a_floor
- tests/test_sitework_ship.py::TheLimits::test_a_granted_number_whose_move_is_not_written_in_its_rulings_merges_nothing
- tests/test_limits.py::TheLimits::test_a_numbers_newest_ruling_ends_at_the_number_it_holds
- tests/test_sitework_guard.py::TheLoopsGuard::test_the_loop_asks_the_keeper_before_it_changes_the_keeper_s_own_brief_and_scripts
- tests/test_sitework_loop.py::TheAllowance::test_the_keeper_s_grant_opens_nothing_once_its_files_differ_from_the_commit_it_read

## Reopen when

The owner revokes rulings often, or runs often reach the fifth round.
