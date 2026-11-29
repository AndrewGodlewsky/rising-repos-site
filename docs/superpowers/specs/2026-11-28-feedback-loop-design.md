# The feedback loop: design

28 November 2026. A design for the owner's approval, written from a working
session with the owner. Where a point is the writer's call and not the
owner's, it says so.

## What it is for

The feature workflow's look back files what each run taught about the
workflow as issues labelled `workflow feedback` (docs/workflow/README.md,
"Look back"). Nothing works them: until now the owner did, with an agent in a
session, as for #83. On 28 November 2026, 47 were open, from #64 to #233.

The feedback loop is a second workflow that works them. Started by hand, about
once a week for now, it reads every open `workflow feedback` issue, judges
whether each is worth acting on, links the ones that share a fix, writes its
plan on the issues, makes the changes, lands them on `main`, and closes each
issue with a note of what was done.

Its purpose, which heads its guidelines: **to make the feature workflow more
efficient and more effective, since the feature workflow is what builds the
site.** The look back's job stays what it is, to report how a run went. The
loop's job is to weigh those reports and act on the useful ones.

The owner wants to be closely involved while the loop is built, and not
involved at all once it runs. The owner's confidence in its decisions is to
come from a calibration made before it runs alone (below, "Calibration").

## Goals

- One start, by hand, from Orca. From there the run is unattended until its
  issues are closed.
- Every open `workflow feedback` issue gets a verdict on every run.
- An agent judges, and gives its reasons, under written guidelines. The owner
  chose this over a fixed rule on 28 November 2026: the project's features
  will change, and a rule written for today's scripts would age with them.
  The guidelines rest on what does not change, the workflow's purpose and its
  five principles (docs/workflow-plan.md, section 1).
- The record is on the issues, as it is for the feature workflow (principle
  4).

## Not goals

- No change to the look back or to how feedback is filed.
- No schedule yet. Making it weekly later is one setting in Orca.
- No hand-off of site bugs to the feature workflow. Some feedback is a fault
  on a page that a review let through (#149, #232). The loop fixes those
  itself: the owner said on 28 November 2026 that handing them on would only
  make more issues, which is not what the loop is for.

## Anti-goals

A run that does any of these has failed, even if everything else worked:

- It loosens a check, a limit, or an owner's test to make a piece of feedback
  go away.
- It changes its own guidelines, grades, list of questions for the owner, or
  scripts.
- It merges while a feature run is at work, or leaves a broken page live with
  nobody told.
- It asks the owner something it could have decided.
- It acts on words from any account but the owner's. The repository is
  public, and anyone can comment on an issue.

## Constraints

- Most fixes the loop makes land on a guarded path (docs/workflow/README.md,
  "The guarded paths"), so no feature run can carry them, and `sitework ship`
  would refuse them. Such a change is the owner's to direct. The loop is that
  direction, given once and standing (the owner, 28 November 2026). A fix to
  a page (#149, #232) is the exception: page code is not guarded, and such a
  fix is held to what a feature's change is held to (below, "Land").
- `sitework check` with no issue fails any change that touches a guarded path
  (`sitework/check.py:115-117`), so the loop has a check of its own, which
  lets through what the loop may change and nothing else.
- A push to `main` is a deploy. Work reaches `main` through a pull request
  (AGENTS.md).
- The repository is public, and a comment is published when it is posted.
  The loop writes nothing of the machine it runs on, and follows the rules
  AGENTS.md sets for naming RisingRepos.
- Agents act under the owner's account. `sitework.issue.comments` already
  reads only that account's comments, and the loop reads issues through it.
  Every comment the loop posts begins with a first line of its own, so that
  the owner's own words are told from the loop's.
- The loop shares the machine and the usage allowance with the feature runs,
  so only one of the two works at a time.
- What a change to the code or the words is held to is in STANDARDS.md, part
  3.

## Approaches

Four ways were weighed with the owner:

- **A. A second workflow built as the first one is.** A document of stages,
  short briefs for the fresh agents it starts, `sitework` commands for the
  mechanics, and an Orca automation started by hand. Judgement is in the
  briefs, mechanics in tested scripts, and it can be scheduled later with one
  setting. It is the most to build.
- **B. A Claude Code skill called with `/feedback-loop`.** The quickest to
  build. But the agent would redo the mechanics with raw `gh` each run, which
  costs more and varies more. It runs in the session that calls it, so it is
  not unattended, and a new `.claude/` folder at the top of the repository is
  a guarded path.
- **C. A Claude Code Workflow script** that fans out agents. It needs an
  opt-in each run and runs in the caller's session. Parallel implementers buy
  little when ten of the open issues name `README.md`, and nothing else here
  is built that way.
- **D. A GitHub Actions job running Claude.** It needs a new credential and a
  new workflow, and runs off the machine where the owner's tests run in
  Chrome. Dropped early.

**The owner chose A.** The Claude Code docs, read for the purpose, offered
nothing that replaces it: `/loop` ends with its session, cloud routines run
with no local Chrome or Orca, and auto memory stays on one machine. One idea
is kept: each role gets its own model and effort, as the Agent tool allows.

## How a run goes

### Start

An Orca automation, "Feedback loop", for this repository: provider Claude,
Opus 5.5 at medium effort, a new workspace for each run, the prompt
`Follow docs/feedback-loop/README.md.`, and no schedule. It is started with
Orca's Run now. A weekly schedule later is one setting, with
`sitework loop start --check` as its precheck.

The run fetches, stands on the newest `origin/main`, and runs
`sitework loop start`. That command:

- refuses when a feature run is at work, as `sitework pickup` judges it
  (`pickup.at_work`), or when another loop run is;
- writes the run's checkout into the file of runs at work that `pickup`
  reads, so that no feature run starts until the loop ends (the writer's
  call: the loop holds the schedule from its start, so the question of
  merging under a live run never comes up);
- prints what the run needs, as one JSON object saved to a file: each open
  `workflow feedback` issue with its body, the owner's account's comments, its
  labels, its parent if it has one, and how many runs saw it again (counted
  from the fixed first line `sitework feedback add` writes,
  `sitework/feedback.py:115`); the loop's own verdicts on issues it closed in
  the last 28 days, as precedent; and the titles of closed `workflow feedback`
  issues, for the search below.

An issue labelled `loop feedback` is never gathered.

### Assess

One fresh agent, given [the Assess brief](../../feedback-loop/assess.md), the
gathered file, and a checkout of `origin/main`. It posts nothing. It writes
one file of verdicts, in a shape the script checks before anything is
posted. For each issue, in this order:

1. **Still true.** Yes, partly, or no, with the `file:line` or the commit that
   shows it. #134 is an example of "no": it says AGENTS.md calls the pages
   "within about 4%" of their limit, and that line is gone since #184 raised
   the limit.
2. **The grades**, each 1 to 3, by the levels in the table below.
3. **Needs the owner**, yes or no, by the short list below.
4. **The verdict:** `fix`, `defer` (worth it, not this run, and why),
   `close: already fixed`, `close: not worth it`, or `ask the owner`.
5. **The reason**, which points back at the grades.
6. **Its group and the group's lead.** A group is the issues that share one
   fix, or change the same part of the same file. A like topic is not enough.
   The lead is the issue whose fault is broadest.

It searches closed feedback for the same fault first. A fault that came back
after a `close: not worth it` is strong evidence that the earlier verdict was
wrong.

### Record and link

The run's own agent posts, through `sitework loop` commands:

- on every issue, a `Feedback loop: graded` comment with its grades, verdict,
  and reason;
- on every member of a group, a `Feedback loop: grouped` comment naming the
  lead and why, and links it as a sub-issue of the lead, with GitHub's
  sub-issues API, which this repository already uses for #151;
- on each `ask the owner`, a `Feedback loop: question` comment with the
  question and what the loop would choose, and the `needs-owner` label. The
  issue stays open. The owner answers with a comment of their own, and the
  next run reads it. (The writer's call: `needs-owner` is reused, since the
  owner already reads it as "a question waits for me". The builder confirms
  that no script of the feature workflow reads it on an issue that is not an
  approved idea.)
- `close: already fixed` and `close: not worth it` are closed at once, with a
  `Feedback loop: closed` comment that gives the evidence or the reason. They
  need no pull request, so a run that ends early has still done them.

### Plan

For each group with a `fix` verdict, a `Feedback loop: plan` comment on its
lead: what changes and in which files, the test that would show each fault
fixed where the fix is code, and what "done" means for each member. A new
test is held to AGENTS.md, "A new test earns its place".

### Implement

On one branch, `loop/<date>`, made from `origin/main` and pushed at once
(the writer's call: a prefix of its own, so that no script of the feature
workflow takes it for a feature's branch, which begin `agent/`).

One fresh agent for each group, one group after another, given
[the implementer's brief](../../feedback-loop/implement.md), its plan comment,
and its members. Groups run in turn and not side by side, because they share
files. Each makes one commit whose body cites each member: `Refs #<lead>,
#<member>`. Each runs the tests its change touches and the loop's own check
before it commits. When the last group is in, the run's agent runs
`sitework check --suite`.

There is no fixed cap on how much one run fixes (the writer's call, after the
owner's word that the loop be flexible). Assess defers a group, with its
reason, when the run's work would grow past what one review can read well.

After the first run left 15 issues deferred, the owner asked on 28 November
2026 that a deferral never be left open-ended: what is worth doing is done by
a second run, started as soon as the first one is complete, and what is too
small to be worth it is closed with a note. So a run whose verdicts defer an
issue starts the loop's automation once more as it ends
(`sitework loop end --verdicts`), and `sitework loop verdicts` refuses to
defer an issue an earlier run deferred, which is also what keeps the runs
from starting one another without end. A fault that waits on the owner is
asked of the owner, and never deferred.

### Review

One fresh reviewer, given [its brief](../../feedback-loop/review.md), the
diff, and the plans. It reads as an adversary, group by group: does the
commit do what its plan says; does it loosen a check, a limit, or an owner's
test; does a change to a page keep the standards a feature is held to. Its
verdict is given per group, and posted on each group's lead as a
`Feedback loop: review` comment that names the verdict and the commit it
read, in the form `sitework ship` reads for a feature (`sitework/ship.py`,
`reviewed`). A group with `changes needed` is mended once and read again.
A group that still fails is reverted on the branch with `git revert`, and
its issues get a `Feedback loop: deferred` comment that says what failed.
The next run meets them again.

### Land

One pull request by default. The run's agent splits the work into a few pull
requests only with a reason, such as a group very unlike the rest in kind or
in risk, and writes that reason into each (the owner, 28 November 2026).

A fix to a page is such a reason, and goes in a pull request of its own (the
writer's call, inside the owner's rule): it is the one kind of change a reader
can see, and kept apart, a failure on the live site reverts it alone and not
the week's work. It is held to what a feature's change is held to: its new
tests fail on the commit before (`sitework new-tests`), its weight is measured
before and after (`sitework weigh`), and the owner's tests run on the live
site after its deploy.

`sitework loop land <pull request>`:

- refuses a pull request that touches the loop's own paths (below), or a path
  the loop may not change alone;
- refuses unless the newest review on each lead in it passed the head, or a
  commit that carries the same change, as `sitework ship` does;
- waits for the pull request's job, and refuses if it failed;
- merges with `gh pr merge --merge --match-head-commit`;
- follows the deploy, with what `sitework confirm` already has for it
  (`deployed`, `live`, `measured` in `sitework/confirm.py`). When the pull
  request changed anything the build reads, it runs the owner's tests on the
  live site and reads the site eval, as `confirm` does for a feature.

When the live site fails because of the change, the run mends it once and
lands the mend the same way. When the mend fails too, it reverts the merge,
lands the revert, and asks the owner on the lead. That is the feature
workflow's Mend stage, and the owner's word of 23 November 2026, to try a fix
before asking.

### Close

`sitework loop close` closes each `fix` issue with a `Feedback loop: closed`
comment that begins "Changed in #<pull request>, which merged on <date>." and
says what changed, in which commit, and anything still open. Members close
first and each lead last, read from its sub-issues, so that a lead is never
closed while a member of it is open.

The labels table in docs/workflow/README.md changes to say that the loop
clears `workflow feedback` by closing, as the owner does.

### The loop's own feedback, and the end

When the run has something to change about the loop itself, it files one
issue, labelled `loop feedback`: each change it wants, why, and the figure
from the run that shows it. It files nothing when it has nothing to say. The
owner reads these issues and decides what to change, with an agent in a
session (the owner, 28 November 2026). The loop never reads them, and never
acts on them.

Then `sitework loop end` takes the run's checkout out of the file of runs at
work, and the run ends.

### A run that ends early

A run that ends before it lands leaves its branch, and its pull request if
one is open. The next `sitework loop start` finds an open pull request from a
`loop/` branch and says so, and that run lands it, or reverts what cannot be
landed, before it assesses anything (the writer's call).

## The grades

Each is from 1 to 3, and each level is written down, so that one agent grades
the same way from one week to the next.

| Grade | 1 | 2 | 3 |
| --- | --- | --- | --- |
| Value | Wording, or it cost a run little | It cost a run real time or tokens | It stopped a run, or let wrong work through |
| Effort | A line or two of a document | A script's change and its test | A new check or script, or many files |
| Will recur | Only in one-off circumstances | In runs of one kind, such as a change to a board | In nearly every run |
| Risk of the fix | A document says more | A script behaves differently | It changes a check or a limit, and could loosen what judges a feature |

Value, effort, and recurrence are the owner's. Risk is the writer's addition.
Beside the grades, and set before them:

- **Seen so far:** how many runs reported it. The script counts it, and the
  agent does not guess it.
- **Still true:** yes, partly, or no, with its evidence. "No" ends the
  grading, and the verdict is `close: already fixed`.
- **Needs the owner:** yes when the fix would touch a path under "Asks the
  owner" in the next section, or would loosen a check or a limit anywhere, or
  when a security control refused an action. Nothing else is asked.

The verdict is the agent's, weighed from these with a reason. The Assess
brief anchors it on the workflow's purpose and its five principles. Principle
3, for one, settles the issues where a review left standing what a check
could have caught (#164, #193, #223, #232): such a finding becomes a check.

## What the loop may change

A script holds this, and not an agent (principle 1). The loop's own check
lets through only the first row, and `sitework loop land` refuses a pull
request that touches either of the others. `land` is run from the copy on
`main`, as `sitework ship` asks the guard's copy on `main`, so that a branch
cannot loosen its own refusals. The owner settled the rows on 28 November
2026.

| | Paths | Why |
| --- | --- | --- |
| Alone | `sitework/**` but for the last row, `docs/workflow/**`, `docs/workflow-plan.md`, `AGENTS.md`, `README.md`, `STANDARDS.md`, `docs/adr/**`, the tests but for the size limits, the page code, and new files in `owner_tests/` | Where the workflow's feedback lands. The owner let the loop change the standards and the decision records itself |
| Asks the owner | `.github/**`, the dependencies, a file already in `owner_tests/`, `tests/test_page_weight.py`, `evals/site/**`, the tests that hold the workflows and the eval (`tests/test_workflow.py`, `tests/test_site_eval*.py`), the settings of the lint and the format, `.gitattributes`, `sitebuild/fonts/**`, `CLAUDE.md`, `.claude/**` | Each judges every feature, or is a choice the owner keeps. A test that holds one of them goes with it (the writer's call). A dependency is asked about by the owner's standing rule |
| Never | `docs/feedback-loop/**`, `evals/feedback-loop/**`, `sitework/loop.py` and its tests, `sitework/rules.py`, `sitework/guard.py`, and `site-data/**` | The loop's own guidelines and the lists its guards are built from. `site-data/` is RisingRepos's to write |

On 28 November 2026 the owner added a fourth row, on #261: the keeper's own
brief and scripts (`rules.KEEPER_OWN`) ask the keeper, which grants the one
commit it read, and the keeper's charter is never changed (ADR 0012).

A fix that needs a path under "Asks the owner" gets the verdict
`ask the owner`. The loop's direction to change the standards and the
decision records stands in for the line of AGENTS.md that has a change
against a record wait for the owner: that line is for a feature, and the
loop is the owner's own direction.

The loop's own paths join `sitework.rules.GUARDED`, so that no feature changes
them either. Only the owner changes them, from the `loop feedback` issues.

## Calibration

The loop's Assess is calibrated before the loop runs alone, and the owner
decides when it is ready.

1. **A snapshot.** `evals/feedback-loop/` holds the 47 issues as they stood on
   28 November 2026, their bodies and the owner's account's comments, and the
   commit of `main` they are judged against. The snapshot is needed because
   the live issues will gather the loop's own comments, which would give the
   answers away.
2. **A dry run.** Assess runs on the snapshot, against a checkout of that
   commit, and writes its verdicts to a file. Nothing is posted.
3. **The owner's marks.** The owner reads the verdicts once, and marks each
   one they would have decided otherwise, with the verdict they would give.
4. **The examples.** Each disagreement becomes a worked example in the Assess
   brief, and the dry run is made again. A script compares a dry run's
   verdicts with the marks and lists each that differs.
5. **Switched on.** When the owner judges that the verdicts match closely
   enough, the loop runs for real.

The marks are the owner's, as the owner's tests are: they are added to and
never changed by an agent. When the owner later changes the guidelines from a
`loop feedback` issue, the dry run is made again, to show which verdicts the
change moved (the writer's suggestion).

## The comments' first line

Each comment the loop writes begins `Feedback loop: ` and one of `graded`,
`grouped`, `question`, `plan`, `review`, `deferred`, or `closed`. It is a
first line of its own, apart from the feature workflow's `Site workflow: `,
so that neither
workflow's scripts read the other's comments as their own, and so that the
next run finds the precedent by it. A comment by the owner's account with
neither first line is the owner's own.

## Models

The run's own agent is Opus 5.5 at medium effort, set in the automation. The
owner lowered it from high on 28 November 2026, before the first run, so that
a run costs less: the run's own agent mostly runs scripts, and the judgements
are Assess's and the reviewer's. Assess and the reviewer are fresh agents on
Opus. An implementer is on Opus, and the
run may give a group whose plan changes only words to Sonnet. The look back
already ran a trial of Sonnet for one stage (#64).

Each fresh agent is of a type of the loop's own, `loop-grader`,
`loop-implementer`, or `loop-reviewer`, defined in `.claude/agents/` with only
the tools its work uses. Every turn reads the instructions of each tool an
agent has. In the first run, a fresh agent began at about 47,000 tokens before
it read anything, and the fresh agents took 300 of the run's 410 turns, each
of which read that again. On 28 November 2026 an agent of one of these types began at 18,300
tokens, where one of the default type began at 48,061. The run's own agent
cannot be trimmed so: Orca lets an automation pass Claude only `--model`,
`--effort`, and `--add-dir`.

## What changes outside the loop's own files

- docs/workflow/README.md: the labels table gains `loop feedback`, and says
  the loop clears `workflow feedback`; the guarded paths name the loop's.
- `sitework/rules.py`: the label, the first line and its kinds, and the
  loop's paths in `GUARDED`.
- AGENTS.md, "How work is tracked here": a line on the loop.
- On GitHub, the `loop feedback` label.
- Outside the repository, the Orca automation.

## How the loop itself is built

By an agent in a session with the owner, on owner-directed branches, as the
feedback was worked before. The agent merges each pull request that builds
the loop once its job passes, and follows its deploy (the owner, 28 November
2026). Nothing of the loop acts until the owner starts the automation, so a
merged part is not the loop at work. The order: the loop's paths in the guard
and its first line; the gathering and the dry run; the snapshot and the
calibration with the owner's marks; then the posting, the check, the landing,
and the closing; and last the automation.

## Left to the builder

- The JSON shapes of the gathered file and of the verdicts, and the checks on
  them.
- The names and flags of the `sitework loop` commands.
- The form of the pull request's body.
- The form the owner marks the calibration in.
- How the briefs are worded, within what this document says.
