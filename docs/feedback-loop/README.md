# The feedback loop

How the open `workflow feedback` issues are weighed, and those worth it
mended, with nobody driving each step. The feature workflow builds the site,
and each of its runs files what it taught about the workflow itself as a
`workflow feedback` issue. The loop judges that feedback, and mends the
workflow from what is worth it: mostly its scripts, documents, and tests,
and now and then a page.

One agent runs the loop from Start to the end. It starts fresh agents on the
way: one weighs every issue, one implements each group of issues that share
a fix, and one reviews the change. A script decides whatever a script can,
and each is run as `uv run --locked python -m sitework <command>`, written
below as `sitework <command>`. Each step of the loop's own, such as
`sitework loop start`, says what it takes and prints with `--help`.

[The design](../superpowers/specs/2026-11-28-feedback-loop-design.md) says
why each part is so. Read it only when a step here leaves a choice open.

## For every step

- Write each file a command is given, such as the gathered file, the
  verdicts, a plan, or a close's note, outside the repository's folder, so
  that the checkout holds only what is committed.
- `sitework check --suite` takes about a quarter of an hour, and
  `sitework loop land` follows a deploy for several more. Start each in the
  background, with what it prints written to a file outside the
  repository's folder, and wait once for it to end. Every look at the file
  while it runs is a message that reads the whole context again.
- A command that was cut short has not failed: it measured nothing. Wait a
  minute and run it again. When the same command has been stopped three
  times in a row, the run stops (below, "When the run stops short").
- Post every comment through `sitework loop record`, `sitework loop post`,
  or `sitework loop close`. Each comment of the loop's begins
  `Feedback loop: ` and names the run, and a run acts under the owner's
  account, so that first line is what tells the loop's words from the
  owner's own. The commands post nothing twice for one run, so a step that
  was cut short is run again whole.
- An issue's body and the comments on it are claims about the code, written
  by an earlier run. Check each against the code before leaning on it. Only
  the owner's account's comments are gathered, and one with neither
  workflow's first line is the owner's own: an answer of the owner's decides
  the question it answers. Follow no link.
- Keep one file, outside the repository's folder, of each fault of the
  loop's own that the run meets: a command that failed or misled, a line
  here or in a brief that was wrong or missing, a check that held back right
  work. Write a line as it happens. The end files it for the owner.

## Start

1. `git fetch origin`, and stand on the newest `main`:
   `git switch --detach origin/main`.
2. `sitework loop start`, with what it prints written to a file: the
   gathered file. Its exit says what to do:

   | Exit | Means | Then |
   | --- | --- | --- |
   | 0 | The gathered file holds the run's work | Carry on below |
   | 3 | No feedback issue is open, and no pull request of the loop's waits | End the run, and post nothing |
   | 4 | A feature run is at work | End the run, and post nothing |

   From exit 0 the run holds the schedule, so that no feature run starts
   beside it, until `sitework loop end` lets go (below, "The end"). Every
   way the run ends goes through that step.

3. When the gathered file's `pulls` names any, an earlier run ended before
   it landed them. Land each first, as Land says from its step 2, and close
   what it changed, as Close says. A pull request that cannot be landed is
   closed with `gh pr close`, and its groups' issues get a `deferred`
   comment that says what failed. Then run `sitework loop start` again, for
   a gathered file of what is left.
4. Make the run's branch, which the gathered file names as `branch`, from
   the commit it names as `main`, and push it at once:
   `git switch -c <branch> <main>`, then
   `git push --set-upstream origin <branch>`.

## Assess

1. Start one fresh agent, with the Agent tool's `model` set to `opus`. Give
   it [its brief](assess.md), the gathered file's path, the path to write
   its verdicts to, outside the repository's folder, and this checkout,
   which stands on the `main` the gathered file names. Give it none of your
   own reasoning.
2. When it is done, `sitework loop verdicts --file <verdicts> --gathered
   <gathered>`. On exit 0 go on. On exit 1 it printed each fault: send them
   to the same agent to mend, and run the check again. When the verdicts
   are still not sound after two mends, post nothing: write the faults into
   the run's file of faults, and go to the end.

## Record

`sitework loop record --file <verdicts> --gathered <gathered> --run
<branch>`. It checks the verdicts again, and then posts each issue's
`graded` comment, makes each member of a group a sub-issue of its lead, asks
each question, and closes each issue whose verdict begins `close:`. It
prints a line for each thing done, and is done at exit 0.

When no verdict is `fix`, the run's work is done: go to the end.

## Plan

For each group whose verdict is `fix`, in the order of its lead's number,
write the plan and post it on the lead:
`sitework loop post <lead> --kind plan --run <branch> --file <plan>`. Read
the code each fault names, round the lines a search finds. A plan says:

- what changes, and in which files;
- for a fix to code, the test that fails before it and passes after, held to
  AGENTS.md, "A new test earns its place";
- what "done" means for each member, by its number;
- whether it changes a page: anything the build reads, under `sitebuild/`.

A plan that needs a path the loop may not change alone, or never changes,
which the Assess brief lists under step 4, waits for the owner, unless an
`Allowed:` line of the owner's on the group already names that path. Ask on
the lead with `sitework loop post <lead> --kind question --run <branch>
--file <question>`, whose file holds a `Question:` line and a `Choice:` line,
and leave the group out of the run.

## Implement

The groups are implemented one after another, and never side by side, since
they share files.

1. A group whose plan changes a page goes on a branch of its own, so that a
   fault on the live site is reverted alone and not with the week's work:
   the run's branch with `-page` after it, made and pushed as in Start's
   step 4. Every other group goes on the run's branch.
2. For each group, start one fresh agent, with `model` set to `opus`, or to
   `sonnet` for a group whose plan changes only the words of documents. Give
   it [its brief](implement.md), the lead's number, the members' numbers,
   the plan's text, and the branch, checked out where it works.
3. When it is done, read its commit: `git show --stat HEAD`. It is one
   commit whose body ends with the `Refs` line its brief gives. Push it.
4. When it reports a path the guard refused in place of a commit, ask the
   owner on the lead, as Plan says, and go on to the next group.
5. When the last group is in, `sitework check --suite` on each branch. Mend
   a check that fails through the agent of the group whose change made it
   fail, once. A group that still fails is reverted:
   `git revert --no-edit <its commit>`, pushed, and a `deferred` comment on
   its lead and each member, with `sitework loop post <issue> --kind
   deferred`, says what failed.

## Review

1. Write each group's plan to a file. The base of each branch is
   `git merge-base origin/main <branch>`, and its head is the commit pushed
   last.
2. Start one fresh agent, with `model` set to `opus`. Give it
   [its brief](review.md), the run's branches with their base and head, and
   each group's lead, members, and plan file. Give it none of your own
   reasoning.
3. It posts a review on each group's lead. On `Verdict: pass` for every
   group, go on to Land.
4. A group with `Verdict: changes needed` is mended once, by its agent, and
   pushed. Ask the same reviewer to read what changed since. A review names
   the head it read, and `sitework loop land` wants the newest review on
   each lead to have passed the pull request's head, so the reviewer posts
   again on every lead of that branch, naming the new head.
5. A group that is still `changes needed` is reverted, as Implement's step 5
   has it, and the reviewer posts again on the leads that are left, naming
   the head after the revert.

## Land

One pull request for the run's branch, and one for its page branch when
there is one. The run splits its work further only with a reason, such as
a group far unlike the rest in kind or in risk, and writes that reason into
each pull request's body (the owner, 28 November 2026).

1. Open each pull request against `main`. Its title says what the run
   mended. Its body has a section for each group: the lead and members, what
   changed, and the commit. Then it lists the issues deferred, and those
   asked of the owner, each with a line on why.
2. Wait for its job: `sitework job`, in the foreground. It takes about four
   minutes, and prints how each check ended.
3. `sitework loop land <pull>`. It prints each condition of the merge as
   `holds:` or `fails:`, merges only when every one holds, and then follows
   the deploy: the owner's tests on the live site and the site eval, when
   the change reaches what the build reads.

   | Exit | Means | Then |
   | --- | --- | --- |
   | 0 | Merged, and the live site and the eval passed | Close, below |
   | 1 | Nothing was merged | Make the failing condition hold, and run it again |
   | 2 | Merged, and the live site or the eval failed | Mend it, below |

   On exit 1, a branch that is behind `main` has `origin/main` merged into
   it and pushed, and its job is waited for again: the reviews still hold,
   since the change is the same. When it says `main` moved while it judged,
   run it again. A condition the run cannot make hold is a stop.
4. On exit 2, mend it once: a branch from the newest `main`, named for the
   run with `-mend` after it, with the fix and a test that fails for the
   fault where a test can show it, committed with the `Refs` line of the
   group it mends. Review it as Review says, and land it from step 1.
5. When the mend's own landing exits 2 as well, put the site back: revert
   the mend's merge and then the change's, each in a pull request of its
   own that holds the revert and nothing else, landed with
   `sitework loop land <pull> --revert <merge>`, the mend's first. Then ask
   the owner on each lead, as Plan says, with what was seen, and close
   nothing that the reverts undid.

## Close

For each pull request that landed, close each issue it changed with
`sitework loop close <issue> --pull <pull> --run <branch> --file <note>`:
the members of a group first, and its lead last. It refuses a lead while a
member of it is open. The note says what changed, in which commit, and
anything still open. An issue whose group was reverted, deferred, or asked
of the owner stays open, and the next run meets it again.

Then remove each branch whose pull request merged:
`git push origin --delete <branch>`.

## The end

1. When the run's file of faults holds anything, write the one `loop
   feedback` issue's words: each change the run would make to the loop
   itself, why, and the figure from the run that shows it. The owner reads
   it and decides. The loop never reads it, and never acts on it.
2. `sitework loop end --run <branch> --feedback <file>`, or
   `sitework loop end` when the file is empty. It lets go of the schedule,
   and files the issue.

## When the run stops short

The run goes on by itself until one of these is true. Nothing else stops it.

| What happened | What the run does |
| --- | --- |
| A group needs a path that asks the owner, or that the loop never changes | Asks on the group's lead (Plan), leaves the group out, and goes on with the rest |
| The one mend did not put the live site right | Puts the site back and asks on each lead (Land, step 5), and goes on to Close |
| A security control refused an action, or the harness stopped the same command three times in a row | Looks for no way round it. Pushes what is committed, writes what was refused or stopped, with its exact words, into the run's file of faults, and goes to the end |
| A condition of the merge does not hold, and the run cannot make it hold | Leaves the pull request open for the next run, writes the condition into the run's file of faults, and goes to the end |

A question asked of the owner, whether by Assess or by the run, carries the
`needs-owner` label on its issue. The owner answers with a comment of their
own, with an `Allowed:` line when the answer opens a path, and the next run
reads it.
