# The feedback loop

How the open `workflow feedback` issues are weighed, and those worth it
mended, with nobody driving each step. The feature workflow builds the site,
and each of its runs files what it taught about the workflow itself as a
`workflow feedback` issue. The loop judges that feedback, and mends the
workflow from what is worth it: mostly its scripts, documents, and tests,
and now and then a page.

One agent runs the loop from Start to the end. It starts fresh agents on the
way: one weighs every issue, one implements each group of issues that share
a fix, and one reviews the change. Each is of a type of the loop's own,
defined in `.claude/agents/`, which is given only the tools its work uses:
every turn of an agent reads the instructions of each tool it has, and on
28 November 2026 an agent of the default type began at 48,061 tokens, where
one of these began at 18,300. A script decides whatever a script can,
and each is run as `uv run --locked python -m sitework <command>`, written
below as `sitework <command>`. Each step of the loop's own, such as
`sitework loop start`, says what it takes and prints with `--help`.

[The design](../superpowers/specs/2026-11-28-feedback-loop-design.md) says
why each part is so. Read it only when a step here leaves a choice open.

## For every step

- The run's own checkout stays on `main`, and every step of the loop's own
  is run from it, so that main's scripts judge the run's change, and not the
  branch's copy of them, which the change could have loosened.
  `sitework loop land` refuses to run from a checkout whose scripts differ
  from main's. The groups are implemented in worktrees of their own (Start,
  step 4), and `sitework loop place` alone is run there, since it reads the
  branch it stands on.
- Write each file a command is given, such as the gathered file, the
  verdicts, a plan, or a close's note, outside the repository's folder, so
  that the checkout holds only what is committed.
- `sitework check --suite --jobs 1` takes twenty minutes or more, and
  `sitework loop land` follows the deploy, for over an hour when the live
  site fails (#476). Start each in the background with a limit of two hours,
  with what it prints written to a file outside the repository's folder, and
  wait once for it to end. Every look at the file while it runs is a message
  that reads the whole context again.
- A command that was cut short has not failed: it measured nothing. Read
  what the harness said of the stop, for low memory above all. When it says
  not to start the command again unless the owner asks, the run does not
  start it again, and stops (below, "When the run stops short"): no line of
  this document is that asking (#478). Otherwise wait a minute and run it
  again, and stop when the same command was cut short three times in a row.
- Exit 5 from any `sitework` command says that a git, GitHub, or Orca
  command failed, and nothing of what the step asks (#476). Run the step
  again, and stop at the third such end in a row. When its line says that
  the rate limit is spent, wait first until the time it gives (#326). After
  `sitework loop land`, first ask
  `gh pr view <pull> --json state,mergeCommit`: once the state is `MERGED`,
  go on with `sitework loop follow <merge>` and do not land it again.
- Post every comment through `sitework loop record`, `sitework loop post`,
  or `sitework loop close`. Each comment of the loop's begins
  `Feedback loop: ` and names the run, and a run acts under the owner's
  account, so that first line is what tells the loop's words from the
  owner's own. The record, the close, and a plan, deferral, or question are
  posted once in a run, so a step that was cut short is run again whole. A
  plan posted again with other words is edited in place, and then needs a
  new review. A review is posted each time the reviewer reads a new head.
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
   way the run ends goes through that step. The gathered file's `branch` is
   the run's branch for the whole run.

3. When the gathered file's `pulls` names any, an earlier run ended before
   it landed them. Land each first, as Land says from its step 2, and close
   what it changed, as Close says, with that pull request's own branch as
   `--run`. A pull request that cannot be landed is closed with
   `gh pr close`, and its groups' issues get a `deferred` comment that says
   what failed. Then `git switch --detach origin/main`, and run
   `sitework loop start` again for a gathered file of what is left. On exit
   3 nothing is left: go to the end. Its `branch` is not used: the run's
   branch is still the one the first start named, so that no comment of
   this run's names an earlier run's branch.
4. Make the run's branch, in a worktree of its own outside the repository's
   folder, from the commit the gathered file names as `main`, and push it at
   once: `git worktree add -b <branch> <folder> <main>`, then
   `git -C <folder> push --set-upstream origin <branch>`.

## Assess

1. Start one fresh agent of the type `loop-grader`, on `opus`. Give
   it [its brief](assess.md), the gathered file's path, the path to write
   its verdicts to, outside the repository's folder, and this checkout,
   which stands on the `main` the gathered file names. Give it none of your
   own reasoning.
2. When it is done, `sitework loop verdicts --file <verdicts> --gathered
   <gathered>`. On exit 0 go on. It printed how many issues have each
   verdict, and in how many groups: take every such count the run repeats
   from there, and none from the agent's own summary (#269). On exit 1 it
   printed each fault: send them to the same agent to mend, and run the
   check again. When the verdicts are still not sound after two mends, post
   nothing: write the faults into the run's file of faults, and go to the
   end.

## Record

`sitework loop record --file <verdicts> --gathered <gathered> --run
<branch>`. It checks the verdicts again, and then posts each issue's
`graded` comment, makes each group's members the sub-issues of its lead,
asks each question, and closes each issue whose verdict begins `close:`. It
prints a line for each thing done, and is done at exit 0.

When no verdict is `fix`, the run's work is done: go to the end.

## Plan

For each group whose verdict is `fix`, in the order of its lead's number,
write the plan and post it on the lead:
`sitework loop post <lead> --kind plan --run <branch> --file <plan>`. Read
the code each fault names, round the lines a search finds, and the tests
there are of each file the plan changes. A plan says:

- what changes, and in which files. It quotes the words of each passage it
  changes beside the line they are on, since an earlier group's commit moves
  the lines (#269);
- each thing about the code or the tests that "done" rests on, with the
  search or the `file:line` that showed it (#476);
- each test there is that the change would make fail, or that holds the
  condition already;
- for a change that adds a second way through a gate, every check the first
  way makes, and that the new way makes each of them too (#269);
- for a fix to code, the test that fails before it and passes after, held to
  AGENTS.md, "A new test earns its place";
- for each test of what the code does already, such as one a review left
  standing, a row in a table under the heading `## How each is proven`:
  `| 1 | stays the same: ` with the test in backticks after it, as
  `tests/test_x.py::Class::test_name`. `sitework check --loop` refuses a new
  test that passes on the commit before and has no such row (#478);
- what "done" means for each member, by its number;
- whether it changes a page: anything the build reads, under `sitebuild/`;
- for a change to the workflow's documents, the rule it replaces or
  deletes. One that leaves `docs/workflow/*.md`, taken together, longer than
  main's copy asks the owner, as a guarded path does (#299).

A plan that needs a path the loop may not change alone, which the Assess
brief lists under step 4, waits for the owner, unless an `Allowed:` line of
the owner's on the group already names that path. One that needs a path the
loop never changes waits for the owner's own change, whatever the answer.
One that needs the keeper's own brief and scripts goes on, and the keeper is
asked once the group's commit is in (Implement, step 4).
Ask on the lead with `sitework loop post <lead> --kind question --run
<branch> --file <question>`, whose file holds a `Question:` line and a
`Choice:` line, and leave the group out of the run.

## Implement

The groups are implemented one after another, and never side by side, since
they share files.

1. A group whose plan changes a page goes on a branch of its own, so that a
   fault on the live site is reverted alone and not with the week's work:
   the run's branch with `-page` after it, in a worktree of its own, made
   and pushed as in Start's step 4. Every other group goes on the run's
   branch. The files decide it and not the plan: `sitework loop place`,
   which the implementer runs before it commits, refuses a change under
   `sitebuild/` on the run's branch (#478). It also refuses a commit that
   leaves the workflow's documents longer once both branches have landed,
   since a line that both cut makes room once (#476).
2. For each group, start one fresh agent of the type `loop-implementer`,
   with `model` set to `opus`, or to `sonnet` for a group whose plan changes
   only the words of documents. Give
   it [its brief](implement.md), the lead's number, the members' numbers,
   the plan's text, and the branch's worktree, where it works.
3. When it is done, read its commit: `git -C <folder> show --stat HEAD`. It
   is one commit whose body ends with the `Refs` line its brief gives, and
   whose `sitework check --loop` passed. Push it. When it reports a change
   that belongs on the page branch instead, make that branch if there is
   none, as step 1 says, and have the same agent carry the change there and
   go on. When it reports that one of the run's branches and `main` change
   the same lines of a document, merge `origin/main` into that branch,
   settle those lines, push it, and have the agent go on. When it reports a
   new test that needs a row in the plan, add the row, post the plan again,
   and have it check again.
4. When that check named the keeper's own files as waiting for its grant,
   ask the keeper on the lead before the next group starts, as a feature run
   asks it (the owner, 28 November 2026, on #261). The request is one file:
   `## What it changes`, `## Why it is worth it`, and a line `Commit: <the
   commit's whole name>`. Post it with `sitework keeper <lead> --ask --file
   <request>`. Start one fresh agent, with `model` set to `opus`, with
   exactly what `sitework keeper <lead>` prints, and nothing added. Then
   `sitework keeper <lead> --status` says what is next:
   - `answer`, when the keeper posted no answer. Start it again, as above.
   - `carry on`, after a grant. `sitework loop land` lets the keeper's files
     through only while they are as they were in the commit it granted, and
     main's are as they were when its diff began, so a later mend of them,
     or a change of main's to them, asks again, as here.
   - `ask again`, after `try`. The group's agent mends as the answer's
     `## Try` names, in a new commit with the group's `Refs` line, and the
     run asks again, naming the new commit.
   - `stop`, after `refuse` or `owner`, or a fifth round, and the same when
     `sitework keeper <lead> --ask` refuses the request because the keeper's
     talk on the issue is over. Revert the group's commits as step 6 reverts
     them, and in place of its `deferred` comments ask the owner on the
     lead, as Plan says, with the keeper's answer quoted.
5. When it reports a path the guard refused in place of a commit, ask the
   owner on the lead, as Plan says, and go on to the next group.
6. When the last group is in, `sitework check --suite --jobs 1` in each
   worktree, one after the other and never side by side.
   Mend a check that fails through the agent of the group whose change made
   it fail, once, in a new commit with the group's `Refs` line. A mend of
   the keeper's own files asks the keeper again, as step 4 says. A group that
   still fails is reverted: each of its commits, newest first, with
   `git -C <folder> revert --no-edit <commit>`, pushed, and a `deferred`
   comment on its lead and each member, with `sitework loop post <issue>
   --kind deferred`, says what failed.

A branch whose every group was asked of the owner or reverted holds no
change. It gets no pull request: remove it, `git push origin --delete
<branch>`, and its worktree, `git worktree remove <folder>`.

## Review

1. Write each group's plan to a file. The base of each branch is
   `git merge-base origin/main <branch>`, and its head is the commit pushed
   last.
2. Start one fresh agent of the type `loop-reviewer`, on `opus`. Give it
   [its brief](review.md), the run's branches with their base and head, and
   each group's lead, members, and plan file. Give it none of your own
   reasoning.
3. It posts a review on each group's lead. On `Verdict: pass` for every
   group, go on to Land.
4. A group with `Verdict: changes needed` is mended once, by its agent, in a
   new commit with the group's `Refs` line, and pushed. A mend of the
   keeper's own files asks the keeper again, as Implement's step 4 says,
   before the reviewer reads it. Ask the same reviewer to read what changed
   since. A review names the head it read, and `sitework loop land` wants
   the newest review of that branch on each lead to have passed the pull
   request's head, so the reviewer posts again on every lead of that branch,
   naming the new head. A review of the run's other branch on the same lead
   is not read for it (#476).
5. A group that is still `changes needed` is reverted, each of its commits
   as Implement's step 6 has it, and the reviewer posts again on the leads
   that are left, naming the head after the revert.

## Land

One pull request for the run's branch, and one for its page branch when
there is one. The run splits its work further only with a reason, such as
a group far unlike the rest in kind or in risk, and writes that reason into
each pull request's body (the owner, 28 November 2026). The run's branch
lands first, and its page branch second: `sitework loop place` measured the
workflow's documents in that order.

1. Open each pull request against `main`. Its title says what the run
   mended. A count in it is one `sitework loop verdicts` printed, less what
   was left out or reverted since (#269). Its body has a section for each
   group: the lead and members, what changed, and the commit. Then it lists
   the issues deferred, and those asked of the owner, each with a line on
   why.
2. Wait for its job: `sitework job <pull>`, in the foreground. It takes
   about four minutes, and prints how each check ended.
3. From the run's own checkout, on `main`: `sitework loop land <pull>`. It
   prints each condition of the merge as `holds:` or `fails:`, merges only
   when every one holds, and then follows the deploy: the owner's tests on
   the live site, and the site eval.

   | Exit | Means | Then |
   | --- | --- | --- |
   | 0 | Merged, and the live site and the eval passed | Close, below |
   | 1 | Nothing was merged | Make the failing condition hold, and run it again |
   | 2 | Merged, and the follow did not pass | Step 4 |

   On exit 1:
   - When it says this checkout's scripts are not main's, or that `main`
     moved while it judged, `git fetch origin`,
     `git switch --detach origin/main`, and run it again.
   - A branch that is behind `main` has `origin/main` merged into it and
     pushed, and its job is waited for again. Then run `land` again, and ask
     for no new review first: one of the earlier head still holds when the
     branch's own change is the same, as after a publish of data (#476).
     When `land` says a review passed another change, main's new commits
     change what the branch changes: ask the reviewer to read what changed,
     and to post again on every lead.
   - When the guard says a path asks the keeper, no grant of the keeper's
     holds its own files as the branch has them, or main changed them since
     the grant: ask it, as Implement's step 4 says, and run it again.
   - A condition the run cannot make hold is a stop.
4. On exit 2, read what it printed, and tell three cases apart:
   - **It measured nothing.** GitHub had not named the merge commit, the
     deploy is `not uploaded` or `not finished`, or the eval ended
     `cancelled` or `skipped`. Nothing calls for a mend: follow it again
     with `sitework loop follow <merge> --earlier <file>`, the merge commit
     from `gh pr view <pull> --json mergeCommit`, and the file what `land`
     printed. When the merge changed nothing the build reads and the owner's
     tests were tried to their end on this deploy, how they ended stands,
     and they are not tried again (#476). When it still does not settle,
     write it into the run's file of faults, and go on to Close.
   - **It failed on something the change cannot have caused.** A number the
     change does not touch, measured on a slow runner, or a fault in a part
     of a page it left alone. A change to the loop's scripts and documents
     alone touches no page. Measure once more:
     `gh run rerun <the eval's run>` when the eval failed, then
     `sitework loop follow <merge> --earlier <file>`, as above. When it
     still fails the same way, leave the change live, write what was
     measured into the run's file of faults, and go on to Close.
   - **It failed because of the change.** Mend it once (step 5).
5. A mend is a branch from the newest `main`, in a worktree of its own,
   named as the pull request's own branch with `-mend` after it. It holds
   the fix, and a test that fails for the fault where a test can show it,
   committed with the `Refs` line of the group it mends. The reviewer reads
   the mend alone and posts on that group's lead, naming the mend's head.
   Land it from step 1.
6. When the mend's own landing fails because of the change as well, put the
   site back: revert the mend's merge, and then the change's, each on a
   branch of its own from the newest `main`, named as the merged branch with
   `-revert` after it. Each holds the revert and nothing else:
   `git revert -m 1 --no-edit <merge>`. When `main` moves before it lands,
   merge `origin/main` into its branch and add nothing. Land each with
   `sitework loop land <pull> --revert <merge>`, the mend's first. Then ask
   the owner on each lead of the change, as Plan says, with what was seen,
   and close nothing the reverts undid.

## Close

For each pull request that landed and stands, close each issue it changed
with `sitework loop close <issue> --pull <pull> --run <branch> --file
<note>`: the members of a group first, and its lead last. It refuses a lead
while a member of it is open. On a lead whose change to the keeper's own
files the keeper granted, it first files the `keeper ruling` issue that
tells the owner, once. The note says what changed, in which commit,
and anything still open. When it says the issue is closed already, a close
run before this one went through, and it is done. An issue whose group was
reverted, deferred, or asked of the owner stays open, and the next run meets
it again. For a deferred issue, that run starts as this one ends (The end,
step 3).

## The end

1. When the run's file of faults holds anything, write the one `loop
   feedback` issue's words: each change the run would make to the loop
   itself, why, and the figure from the run that shows it. The owner reads
   it and decides. The loop never reads it, and never acts on it.
2. Remove each branch of the run that no open pull request waits on,
   `git push origin --delete <branch>`, and each worktree of the run,
   `git worktree remove <folder>`.
3. `sitework loop end --run <branch> --feedback <file> --verdicts
   <verdicts>`, leaving out `--run` and `--feedback` when the file of faults
   is empty. It lets go of the schedule, and files the issue. When the
   verdicts defer any issue, it then starts the loop's automation once more,
   so that the next run takes up at once what this one left, and that run may
   not defer it again (the owner, 28 November 2026). Give `--verdicts` only
   when Record posted them and the run stopped short for none of the reasons
   below, so that no next run starts over a fault the owner has to see.

## When the run stops short

The run goes on by itself until one of these is true. Nothing else stops it.

| What happened | What the run does |
| --- | --- |
| A group needs a path that asks the owner, or that the loop never changes | Asks on the group's lead (Plan), leaves the group out, and goes on with the rest |
| The keeper refused a change to its own files, gave it to the owner, or five rounds passed | Reverts the group, asks on its lead (Implement, step 4), and goes on with the rest |
| The one mend did not put the live site right | Puts the site back and asks on each lead (Land, step 6), and goes on to Close |
| A security control refused an action, or the harness stopped a command and said to wait for the owner, or stopped the same command three times in a row | Looks for no way round it. Pushes what is committed, writes what was refused or stopped, with its exact words, into the run's file of faults, and goes to the end |
| A condition of the merge does not hold, and the run cannot make it hold | Leaves the pull request open for the next run, writes the condition into the run's file of faults, and goes to the end |

A question asked of the owner, whether by Assess or by the run, carries the
`needs-owner` label on its issue. The owner answers with a comment of their
own, with an `Allowed:` line when the answer opens a path, and the next run
reads it.
