# The feedback loop: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A second workflow, started by hand from Orca, that grades every open `workflow feedback` issue, links the ones that share a fix, plans on the issues, implements, lands through a pull request, and closes each issue with a note.

**Architecture:** One new command, `sitework loop`, with a subcommand for each mechanical step, in `sitework/loop.py`, built on what `pickup`, `guard`, `ship`, and `confirm` already do. Judgement lives in four documents under `docs/feedback-loop/`, which the run's agent and its fresh agents follow. A calibration set under `evals/feedback-loop/` holds the owner's verdicts on the 47 issues open on 28 November 2026.

**Tech Stack:** Python as pinned in the repository, `unittest`, `gh` 2.90, GitHub's sub-issues REST API, Orca automations.

**Spec:** `docs/superpowers/specs/2026-11-28-feedback-loop-design.md`. Read it first: every section below argues from it.

## Global Constraints

- No new dependency. Python, its standard library, and what `uv.lock` holds.
- Every git and `gh` call goes through `sitework.shell.run` (and `git`, `gh`, `gh_json`), so that a test can stand in for it (`sitework/shell.py`).
- Comments the loop writes begin `Feedback loop: <kind>`, then a blank line, then `Run: <branch>`. Kinds, exactly: `graded`, `grouped`, `question`, `plan`, `review`, `deferred`, `closed`.
- Verdicts, exactly: `fix`, `defer`, `close: already fixed`, `close: not worth it`, `ask the owner`. Grades `value`, `effort`, `recur`, `risk`, each 1 to 3. Still true: `yes`, `partly`, `no`.
- Labels: `workflow feedback` (exists), `loop feedback` (new), `needs-owner` (exists, reused).
- A loop branch is `loop/<YYYY-MM-DD>`, with `-2`, `-3` after it when that name is taken on GitHub.
- Precedent is the loop's verdicts on issues closed in the last 28 days.
- What the loop may change is the table in the spec, "What the loop may change", as `rules.LOOP_ALONE` and `rules.LOOP_NEVER` hold it (Task 1). Everything guarded that neither names asks the owner.
- Each new test earns its place (AGENTS.md, "A new test earns its place"): it names the behaviour, its expected value comes from the spec, it fails when the one condition it holds is taken away, and no test already there fails with it. Do that check for every test below, and say in the commit body that it was done.
- Docstrings and comments say why, in plain British sentences, and cite the spec as "(the owner, 28 November 2026)" where the owner decided. Match the file you are in.
- Commit subjects are one imperative sentence with no prefix. Commit with the GitHub noreply address. Nothing of the machine is written anywhere: the repository is public.
- Before each commit: `uv run --locked ruff format .`, `uv run --locked ruff check .`, and the test files the task touches, run as `uv run --locked python -c "import sys, unittest; sys.path.insert(0, 'tests'); unittest.main(module=None)" <test module names>`. Before each push: `uv run --locked python -m sitework check --suite`, and only when `gh issue list --label in-progress` lists nothing, since a feature run shares the machine.
- Each test module that fakes `gh` defines its own `Shell` stand-in, in the form `tests/test_sitework_feedback.py` has: answers keyed by the start of a command line, the longest match wins, an unanswered command fails the test.

## Review Focus

1. A comment by another account, written to look like the loop's `review` with `Verdict: pass`, must not let `land` merge. `issue.comments` already drops it; Task 8's `test_a_review_by_another_account_lets_nothing_merge` holds that `land` reads through it.
2. A run that is started twice, or whose `record` is run again after a crash, must post nothing twice. Task 6's `test_record_posts_nothing_twice_for_one_run` and Task 2's `test_a_second_run_on_one_day_gets_a_branch_of_its_own`.
3. `main` moving while `land` judges must merge nothing. Task 8's `test_land_merges_nothing_when_main_moved`.
4. A rename out of a path the loop may never change must be refused under both names. Task 7's `test_a_rename_out_of_a_never_path_is_refused`.
5. A lead must not close while a member of its group is open, as when a member's commit was reverted on the branch. Task 9's `test_close_refuses_a_lead_while_a_member_is_open`.

## The order of the work, and the owner's checkpoint

Tasks 1 to 5 are one pull request: what Assess needs, and the calibration. It is merged once its job passes (the owner, 28 November 2026), with `gh pr merge --merge --match-head-commit <head>`, and its deploy followed with `sitework confirm`'s parts, or by watching the "Build and deploy" run.

Then the **calibration checkpoint**, with the owner in the session (Task 5, steps 6 to 9).

Tasks 6 to 10 are the second pull request, merged the same way. Task 11 is outside the repository.

---

### Task 1: The loop's words and paths in the rules

**Files:**
- Modify: `sitework/rules.py` (beside `FEEDBACK`, `FIRST_LINE`/`KINDS`, `GUARDED`, `first_line`, `kind_of`)
- Modify: `sitework/issue.py:125-140` (`says_it_is_the_workflows`), and add `of_loop_kind` after `of_kind` (`sitework/issue.py:62`)
- Test: `tests/test_sitework_loop.py` (new), and `tests/test_sitework_guard.py:20` (its `GUARDED` example map gains one path)

**Interfaces:**
- Produces, in `sitework.rules`:
  - `LOOP_FEEDBACK = "loop feedback"`
  - `LOOP_FIRST_LINE = "Feedback loop: "`
  - `LOOP_KINDS = ("graded", "grouped", "question", "plan", "review", "deferred", "closed")`
  - `VERDICTS = ("fix", "defer", "close: already fixed", "close: not worth it", "ask the owner")`
  - `GRADES = ("value", "effort", "recur", "risk")`, `STILL_TRUE = ("yes", "partly", "no")`
  - `LOOP_BRANCH = "loop/{date}"`, `PRECEDENT_DAYS = 28`
  - `LOOP_ALONE: tuple[str, ...] = ("sitework/**", "docs/workflow/**", "docs/workflow-plan.md", "AGENTS.md", "STANDARDS.md", "docs/adr/**", "tests/test_sitework_*.py", "tests/test_context.py")`
  - `LOOP_NEVER: dict[str, tuple[str, ...]] = {"the feedback loop's own guidelines and calibration": ("docs/feedback-loop/**", "evals/feedback-loop/**"), "the feedback loop's own script": ("sitework/loop.py", "tests/test_sitework_loop*.py"), "the lists the guards are built from": ("sitework/rules.py", "sitework/guard.py"), "the data RisingRepos publishes": ("site-data/**",)}`
  - `GUARDED` gains `"the feedback loop's own guidelines": ("docs/feedback-loop/**",)`
  - `loop_first_line(kind: str) -> str` (raises `ValueError` for a kind not in `LOOP_KINDS`), `loop_kind_of(body: str) -> str | None`
- Produces, in `sitework.issue`: `of_loop_kind(comments: list[dict], kind: str) -> list[dict]`. `says_it_is_the_workflows(body)` is true for either first line, so `owners_own` drops the loop's comments too.

`tests/test_stale_check.py`, `tests/test_tokens.py`, and `tests/test_runbook.py` stay out of `LOOP_ALONE` on purpose: each holds a workflow or a credential rule, which asks the owner (the spec's note that a test holding such a path goes with it).

- [ ] **Step 1: Write the failing tests** in `tests/test_sitework_loop.py`, class `TheWords`:

```python
def test_a_loop_comment_is_known_by_its_first_line_and_kind(self):
    self.assertEqual(rules.loop_kind_of("Feedback loop: graded\n\nRun: loop/2026-11-28"), "graded")
    self.assertIsNone(rules.loop_kind_of("Feedback loop: praised\n\nRun: loop/2026-11-28"))
    self.assertIsNone(rules.loop_kind_of("Site workflow: plan\n\n..."))


def test_a_loop_comment_is_not_the_owner_s_own(self):
    said = [{"body": "Feedback loop: question\n\nRun: loop/2026-11-28"}, {"body": "Yes, raise it."}]
    self.assertEqual(issue.owners_own(said), [{"body": "Yes, raise it."}])


def test_every_path_the_loop_may_never_change_is_guarded_from_features_too(self):
    # `land` reads never before alone, and a feature's guard reads GUARDED, so each never path is in both.
    never = [p for patterns in rules.LOOP_NEVER.values() for p in patterns]
    guarded = [p for patterns in rules.GUARDED.values() for p in patterns]
    for path in (
        "docs/feedback-loop/README.md",
        "evals/feedback-loop/marks.json",
        "sitework/loop.py",
        "tests/test_sitework_loop.py",
        "sitework/rules.py",
        "sitework/guard.py",
        "site-data/x.json",
    ):
        self.assertTrue(any(fnmatchcase(path, p) for p in never), path)
        self.assertTrue(any(fnmatchcase(path, p) for p in guarded), path)
```

In `tests/test_sitework_guard.py`, add `"docs/feedback-loop/README.md": "the feedback loop's own guidelines"` to its `GUARDED` map.

- [ ] **Step 2: Run them, and see them fail** on the missing names: `... unittest.main(module=None)" test_sitework_loop test_sitework_guard`. Expected: errors naming `loop_kind_of`, and the guard test's set of reasons differing.
- [ ] **Step 3: Add the names to `sitework/rules.py` and `sitework/issue.py`**, each with a docstring that says why, as its neighbours have. `says_it_is_the_workflows` tests the text after the marks against both lines, lowered.
- [ ] **Step 4: Run them, and see them pass.** Run `test_sitework_issue` too: it must still pass unchanged.
- [ ] **Step 5: Commit**: "Give the feedback loop its label, its first line, and the paths it leaves alone".

### Task 2: `sitework loop start` and `sitework loop end`

**Files:**
- Create: `sitework/loop.py`
- Modify: `sitework/__main__.py` (`COMMANDS` gains `"loop": ("sitework.loop", "Run the steps of the feedback loop that a script can decide")`)
- Modify: `sitework/pickup.py:426-430`, the lines of `claim` that write the run down, become `hold() -> None`, which `claim` calls
- Test: `tests/test_sitework_loop.py`, class `TheStart`

**Interfaces:**
- Consumes: `pickup.at_work() -> list[str]`, `pickup.ended() -> None`, `issue.comments(number, owner)`, `issue.owner()`, `feedback.SEEN_AGAIN`.
- Produces, in `sitework.loop`:
  - `seen_again(comments: list[dict]) -> int`: how many comments begin with `feedback.SEEN_AGAIN` up to its `{run}`
  - `run_branch(today: datetime.date) -> str`: `loop/2026-11-28`, or `loop/2026-11-28-2` when `git ls-remote origin refs/heads/loop/2026-11-28` prints a line, and so on
  - `open_loop_pull() -> dict | None`: the one open pull request into main whose head begins `loop/` and is not from a fork, from `issue.pulls("open")`
  - `gather() -> dict`, the gathered object, exactly:
    `{"main": <40 hex of origin/main>, "branch": <run_branch>, "pull": <open_loop_pull or None>, "open": [{"number", "title", "labels", "body", "seen_again", "comments": [{"created_at", "body"}]}], "precedent": [{"number", "title", "closed_at", "graded": <body of the newest graded comment>}], "closed": [{"number", "title"}]}`.
    `open` is every open issue labelled `workflow feedback` and not `loop feedback`, oldest first, with the owner's account's comments only. `precedent` is each such issue closed in the last `rules.PRECEDENT_DAYS` days that holds a `graded` comment. `closed` is every closed one whose title does not begin "The run on #".
  - `pickup.hold() -> None`: writes this checkout into the file of runs at work, under its lock.
- Subcommands:
  - `loop start`: `git fetch origin`; exit 4, printing who is at work, when `pickup.at_work()` names anyone; exit 3 when `open` is empty and `pull` is None; otherwise `pickup.hold()`, print `gather()` as JSON, exit 0.
  - `loop start --check`: the same exits, and it holds nothing and prints one line. It is the precheck a schedule will use.
  - `loop start --dry`: prints `gather()` and does nothing else, whoever is at work. It makes the calibration snapshot.
  - `loop end [--run <branch> --feedback <file>]`: `pickup.ended()`; with `--feedback`, `gh issue create --label "loop feedback" --title "What the feedback loop's run <branch> would change about itself" --body-file -`, and print its address.

- [ ] **Step 1: Write the failing tests**:

```python
def test_a_run_does_not_start_beside_one_at_work(self):        # pickup.at_work -> ["a-checkout, on agent/9-x"]
    self.assertEqual(code, 4); self.assertNotIn("hold", called)   # pickup.hold patched to record a call
def test_a_run_with_nothing_open_and_no_pull_request_ends(self):   # exit 3, nothing held
def test_the_gathered_issues_hold_only_the_owner_s_words(self):     # a comment by "a-stranger" is absent
def test_seen_again_counts_the_runs_that_reported_it_again(self):
    said = [{"body": "Seen again in the run on #185.\n\nFault."}, {"body": "Seen again in the run on #90."},
            {"body": "I think so."}]
    self.assertEqual(loop.seen_again(said), 2)
def test_a_second_run_on_one_day_gets_a_branch_of_its_own(self):   # ls-remote answers for loop/2026-11-28
    self.assertEqual(loop.run_branch(date(2026, 11, 28)), "loop/2026-11-28-2")
def test_a_dry_start_holds_nothing_whoever_is_at_work(self):
def test_end_files_one_loop_feedback_issue_only_when_given_a_file(self):
```

- [ ] **Step 2: Run them, and see each fail** for want of `sitework.loop`.
- [ ] **Step 3: Write `sitework/loop.py`** with a module docstring that says what the loop is and points at `docs/feedback-loop/README.md`, the helpers above, and `main(command, arguments)` with an `argparse` subparser for each subcommand. Read issues with `gh issue list --label "workflow feedback" --state open --limit 1000 --json number,title,labels,body`, and closed ones with `--state closed --json number,title,closedAt`.
- [ ] **Step 4: Run them, and see them pass.** Run `test_sitework_pickup` too: `claim` must behave as before.
- [ ] **Step 5: Commit**: "Start and end a run of the feedback loop, holding the schedule while it works".

### Task 3: `sitework loop verdicts`, the check on what Assess wrote

**Files:**
- Modify: `sitework/loop.py`
- Test: `tests/test_sitework_loop.py`, class `TheVerdicts`

**Interfaces:**
- Consumes: the gathered object (Task 2).
- Produces: `check_verdicts(verdicts: dict, gathered: dict) -> list[str]`, each fault as one line, empty when the file is sound. The verdicts file, exactly:
  `{"main": <40 hex>, "issues": [{"number", "still_true", "evidence", "grades": {"value", "effort", "recur", "risk"} | null, "needs_owner": bool, "verdict", "reason", "lead": int | null, "why_grouped": str | null, "question": str | null, "choice": str | null}]}`
- Subcommand: `loop verdicts --file <verdicts> --gathered <gathered>`: prints each fault, exits 1 when there is one, and 0 with "The verdicts are sound." otherwise.

The rules, each a fault when broken:

1. `main` is the gathered `main`.
2. The numbers are exactly the gathered `open` numbers, each once.
3. `still_true` is one of `STILL_TRUE`, and `evidence` is not empty.
4. `grades` has exactly `GRADES`, each an int from 1 to 3. It may be null only when `still_true` is `no`.
5. `verdict` is one of `VERDICTS`, and `reason` is not empty.
6. `still_true` of `no` has the verdict `close: already fixed`.
7. `needs_owner` true has `ask the owner` or a close. `ask the owner` has `needs_owner` true, and `question` and `choice` not empty. This holds the anti-goal: the loop asks the owner only what it may not decide.
8. `fix` and `defer` have a `lead` that is one of the issues with the same verdict, whose own `lead` is itself. A member, whose `lead` is another issue, has `why_grouped`.
9. Any other verdict has `lead` null.

- [ ] **Step 1: Write the failing tests**, one per rule, each a sound file with one thing changed, asserting the fault's number is in the line. For example:

```python
def test_an_issue_that_needs_the_owner_is_not_fixed_alone(self):
    bad = sound(); bad["issues"][0] |= {"needs_owner": True, "verdict": "fix"}
    self.assertEqual(len(loop.check_verdicts(bad, GATHERED)), 1)
def test_the_owner_is_asked_only_what_needs_the_owner(self):
    bad = sound(); bad["issues"][0] |= {"verdict": "ask the owner", "lead": None, "question": "q", "choice": "c"}
def test_a_member_of_a_group_says_why_it_is_grouped(self):
def test_a_lead_leads_itself(self):
def test_every_open_issue_has_one_verdict(self):          # a missing one and a doubled one are each named
def test_a_sound_file_has_no_fault(self):
    self.assertEqual(loop.check_verdicts(sound(), GATHERED), [])
```

- [ ] **Step 2: Run them, and see them fail.**
- [ ] **Step 3: Write `check_verdicts`**, one plain check after another, in the order above.
- [ ] **Step 4: Run them, and see them pass.**
- [ ] **Step 5: Commit**: "Check the feedback loop's verdicts before anything is posted from them".

### Task 4: The Assess brief

**Files:**
- Create: `docs/feedback-loop/assess.md`
- Create: `tests/test_sitework_loop_documents.py`

**Interfaces:**
- Consumes: the gathered object and the verdicts file's shape (Tasks 2 and 3), and the rules' words (Task 1).

The brief's sections, in this order, written from the spec:

1. **What you are for:** the loop's purpose, word for word from the spec, "What it is for".
2. **What does not change:** the workflow's purpose and its five principles (`docs/workflow-plan.md`, section 1), and how each bears on a verdict. Principle 3 settles a review's left-standing finding: it becomes a check.
3. **What you were handed:** the gathered file, a checkout of `main` at its `main`, and nothing else. Read an issue's body and the owner's account's comments, the loop's earlier comments among them.
4. **For each issue, in order:** still true, with a `file:line` or a commit; the four grades by the table of levels, copied from the spec; seen so far from `seen_again`, never guessed; needs the owner, by the rows of `LOOP_ALONE` and `LOOP_NEVER` in plain words; the verdict and its reason, pointing back at the grades; the group and its lead, by "the same fix, or the same part of the same file".
5. **Before you call a fault not worth it:** search `closed` and `precedent` for the same fault. A fault that came back after `close: not worth it` is evidence the earlier verdict was wrong.
6. **How big a run is:** defer a group, with its reason, when the run's work would outgrow what one review reads well.
7. **What you write:** the verdicts file's exact shape, and `sitework loop verdicts --file ... --gathered ...` run until it passes. You post nothing.
8. **Worked examples:** empty until the calibration fills it (Task 5).

- [ ] **Step 1: Write the failing tests**:

```python
def test_the_assess_brief_names_every_word_the_verdicts_check_reads(self):
    text = (LOOP_DOCS / "assess.md").read_text(encoding="utf-8")
    for word in (*rules.VERDICTS, *rules.GRADES, *rules.STILL_TRUE, "needs_owner", "why_grouped", "lead"):
        self.assertIn(f"`{word}`", text)
def test_every_command_a_loop_document_names_is_one_the_scripts_have(self):
    # As tests/test_sitework_documents.py does, and `sitework loop <sub>` must name a subcommand loop.main has.
```

- [ ] **Step 2: Run them, and see them fail.**
- [ ] **Step 3: Write `docs/feedback-loop/assess.md`**, wrapped at 78 columns as `docs/workflow/sort.md` is.
- [ ] **Step 4: Run them, and see them pass.**
- [ ] **Step 5: Commit**: "Write the brief that tells the feedback loop's Assess agent how to judge".

### Task 5: The calibration set, `sitework loop calibrate`, and the first pull request

**Files:**
- Create: `evals/feedback-loop/README.md`, `evals/feedback-loop/snapshot.json`
- Create, at step 8: `evals/feedback-loop/marks.json`
- Modify: `sitework/loop.py`, `docs/feedback-loop/assess.md` (worked examples, at step 9)
- Test: `tests/test_sitework_loop.py`, class `TheCalibration`

**Interfaces:**
- Consumes: `check_verdicts` (Task 3).
- Produces: `compare(verdicts: dict, marks: dict) -> tuple[int, list[str]]`: how many marks the verdicts agree with, and a line for each that differs or is missing, in the form `#134: the owner's verdict is close: already fixed, and the dry run's is fix`. The marks file, exactly: `{"main": <40 hex>, "marks": [{"number", "verdict", "why"}]}`, one mark for every issue of the snapshot.
- Subcommand: `loop calibrate --file <verdicts>`: reads `evals/feedback-loop/marks.json`, prints `<n> of <m> agree` and each difference, exits 0 when all agree and 1 otherwise.

- [ ] **Step 1: Write the failing tests**:

```python
def test_calibrate_names_each_verdict_that_differs_from_the_owner_s(self):
    agree, differ = loop.compare(VERDICTS, {"main": MAIN, "marks": [mark(134, "close: already fixed"), mark(233, "fix")]})
    self.assertEqual((agree, differ), (1, ["#134: the owner's verdict is close: already fixed, and the dry run's is fix"]))
def test_a_marked_issue_the_dry_run_left_out_is_a_difference(self):
```

- [ ] **Step 2: Run them, and see them fail.** Step 3: write `compare` and the subcommand. Step 4: see them pass.
- [ ] **Step 5: Take the snapshot.** `uv run --locked python -m sitework loop start --dry > evals/feedback-loop/snapshot.json`. Check that `main` is the commit of `origin/main` of the day, that `open` holds every open feedback issue (47, from #64 to #233, on 28 November 2026; a feature run since may have filed more, and they belong in the set), and that `precedent` is empty. Write `evals/feedback-loop/README.md`: what the set is for, why it is a snapshot (the live issues will gather the loop's answers), how a dry run is made (step 6), and that the marks are the owner's, added to and never changed by an agent. Then run the whole suite, commit ("Keep the issues of 28 November 2026 as the feedback loop's calibration set"), push, open the first pull request in the Summary, Evidence, and Merge Danger form, wait for its job, merge it with `gh pr merge --merge --match-head-commit <head>`, and see the "Build and deploy" run and the "Site eval" after it pass.
- [ ] **Step 6: The dry run.** Make a worktree of the snapshot's `main`, detached, in the scratch folder. Start one fresh agent on Opus with `docs/feedback-loop/assess.md`, the snapshot, and that worktree, asking for the verdicts file in the scratch folder. Run `sitework loop verdicts --file <it> --gathered evals/feedback-loop/snapshot.json` until it passes.
- [ ] **Step 7: Show the owner the verdicts.** One page, an Artifact, with a row per issue: number, title, verdict, group, and the reason cut to one line. The owner says which they would decide otherwise, and how.
- [ ] **Step 8: Write `evals/feedback-loop/marks.json`**: the owner's verdict for every issue, the dry run's where the owner agreed. `why` is the owner's reason, in other words, for each disagreement, and "agreed with the dry run of 28 November 2026" otherwise.
- [ ] **Step 9: Fill the worked examples** in `assess.md` from the disagreements. Make the dry run again, run `sitework loop calibrate --file <it>`, and repeat until the owner says the verdicts match closely enough. Commit the marks and the brief, then push, open a pull request, and merge it as in step 5.

### Task 6: `sitework loop record` and `sitework loop post`

**Files:**
- Modify: `sitework/loop.py`
- Test: `tests/test_sitework_loop.py`, class `TheRecord`

**Interfaces:**
- Consumes: `check_verdicts`, the gathered object, `rules.loop_first_line`, `issue.of_loop_kind`, `issue.comments`.
- Produces:
  - `body(kind: str, run: str, text: str) -> str`: `"Feedback loop: <kind>\n\nRun: <run>\n\n<text>\n"`
  - `record(verdicts: dict, gathered: dict, run: str) -> list[str]`, a printed line for each thing done. In number order, for each issue:
    - skip it when it already holds a `graded` comment whose `Run:` is `run`;
    - post `graded`, whose text is the lines `Verdict: <v>`, `Lead: #<n>` (for `fix` and `defer`), `Still true: <yes|partly|no>, <evidence>`, `Value: <n>`, `Effort: <n>`, `Will recur: <n>`, `Risk: <n>`, `Seen so far: <n>`, `Needs the owner: <yes|no>`, a blank line, and the reason;
    - for a member: post `grouped` (`Lead: #<lead>`, then `why_grouped`), and make it a sub-issue of its lead: read its id with `gh api repos/{owner}/{repo}/issues/<n> --jq .id`, then `gh api --method POST repos/{owner}/{repo}/issues/<lead>/sub_issues -F sub_issue_id=<id> -F replace_parent=true`;
    - for `ask the owner`: post `question` (`Question: ...`, `Choice: ...`) and `gh issue edit <n> --add-label needs-owner`;
    - for `close: already fixed` and `close: not worth it`: post `closed` (`Verdict: ...`, then the reason and the evidence), then `gh issue close <n> --reason completed` or `--reason "not planned"`.
  - `post(number: int, kind: str, run: str, text: str) -> str`, for `plan`, `review`, and `deferred`. A `review` whose text lacks `Verdict: pass` or `Verdict: changes needed`, or `Commit: ` with 40 hex digits, is refused before anything is posted.
- Subcommands: `loop record --file <verdicts> --gathered <gathered> --run <branch>`, which runs `check_verdicts` first and posts nothing when it fails. `loop post <issue> --kind plan|review|deferred --run <branch> --file <text>`.

- [ ] **Step 0: Read GitHub's REST reference for sub-issues**, `https://docs.github.com/rest/issues/sub-issues`. Confirm that `sub_issue_id` is the issue's `id`, not its number, and that `replace_parent` exists. Write what it says into `record`'s docstring with the address. If `replace_parent` does not exist, remove an existing parent first with `DELETE .../sub_issue`, and say so there.
- [ ] **Step 0b: Confirm that no feature workflow script reads `needs-owner` on an issue that is not an approved idea.** Read `pickup.answered` and what calls it (`sitework/pickup.py:243-265`). If one does, stop and use a label of the loop's own, which needs a line in docs/workflow/README.md's table.
- [ ] **Step 1: Write the failing tests**:

```python
def test_record_posts_nothing_twice_for_one_run(self):     # the issue already holds graded with Run: loop/2026-11-28
    self.assertEqual([l for l in shell.changes() if "issue comment 233" in l], [])
def test_record_posts_nothing_when_the_verdicts_are_not_sound(self):
def test_a_member_is_made_a_sub_issue_of_its_lead_by_its_id(self):
    self.assertEqual(shell.given("gh api --method POST repos/o/r/issues/189/sub_issues", "-F"),
                     ["sub_issue_id=990233", "replace_parent=true"])
def test_a_question_puts_needs_owner_on_the_issue(self):
def test_an_issue_not_worth_it_is_closed_as_not_planned(self):
def test_a_review_without_a_whole_commit_is_refused(self):  # Commit: 1a2b3c4 -> refused, nothing run
```

- [ ] **Step 2: Run them, and see them fail.** Step 3: write `body`, `record`, `post`, and the two subcommands. Step 4: see them pass.
- [ ] **Step 5: Commit**: "Post the feedback loop's verdicts, link its groups, and close what needs no change".

### Task 7: The loop's guard and its check

**Files:**
- Modify: `sitework/guard.py` (`main` gains `--loop`)
- Modify: `sitework/check.py` (`steps` gains `loop: bool = False`, `main` gains `--loop` in its exclusive group)
- Test: `tests/test_sitework_guard.py`, `tests/test_sitework_check.py`

**Interfaces:**
- Consumes: `rules.LOOP_ALONE`, `rules.LOOP_NEVER`, `guard.changed`, `guard.touched`.
- Produces:
  - `guard.loop_refused(base: str, head: str, repository: Path | None = None) -> dict[str, str]`: each path the loop may not change alone, with why. A path of `changed(base, head)` that matches `LOOP_NEVER` is `"never: <reason>"`. A path of `touched(base, head)` that matches no `LOOP_ALONE` pattern is `"asks the owner: <why it is guarded>"`. A path that matches neither, or matches `LOOP_ALONE` and not `LOOP_NEVER`, is let through.
  - `sitework guard --loop [--base --head --repository]`: prints `<path>: <why>` for each, sorted, and exits 1 when there is one. `--loop` and `--allow` are not given together.
  - `sitework check --loop`: the guard step runs `guard --loop`, the tests are those of the files the change touches (as `--issue` has it), and the proofs are `new-tests` with no issue, and no criteria.

- [ ] **Step 1: Write the failing tests**, in `tests/test_sitework_guard.py`'s temporary-repository style:

```python
def test_the_loop_may_change_the_workflow_s_scripts_and_documents_alone(self):
    self.commit({"sitework/pickup.py": "after\n", "docs/workflow/README.md": "after\n", "STANDARDS.md": "after\n"})
    self.assertEqual(self.guard("--loop"), (0, []))


def test_the_loop_asks_the_owner_before_it_changes_a_workflow_or_a_limit(self):
    self.commit({".github/workflows/deploy.yml": "after\n", "tests/test_page_weight.py": "after\n"})
    self.assertEqual(self.guard("--loop")[0], 1)


def test_the_loop_never_changes_its_own_guidelines_or_the_guard(self):
    self.commit({"sitework/rules.py": "after\n", "docs/feedback-loop/assess.md": "after\n"})


def test_a_rename_out_of_a_never_path_is_refused(self):  # git mv sitework/loop.py sitework/elsewhere.py
    self.assertIn("sitework/loop.py: never", self.guard("--loop")[1][0])
```

In `tests/test_sitework_check.py`: `test_the_loop_s_check_runs_the_loop_s_guard_and_no_criteria`, asserting on `check.steps(None, False, [], touched=[...], loop=True)` that one step's command ends `guard --loop`, and that no step names `criteria`.

- [ ] **Step 2: Run them, and see them fail.** Step 3: write `loop_refused`, and `--loop` in `guard.main`, `check.steps`, and `check.main`. Step 4: see them pass, and see every test of the two files pass as before.
- [ ] **Step 5: Commit**: "Let the guard and the check hold a change to what the feedback loop may change alone".

### Task 8: `sitework loop land`

**Files:**
- Modify: `sitework/ship.py` (`reviewed` gains `of: Callable[[list[dict], str], list[dict]] = issue.of_kind`, and `guarded` gains `loop: bool = False`)
- Modify: `sitework/confirm.py:225-262`: `follow(merge: str) -> dict` is taken out of `confirm`, which calls it
- Modify: `sitework/loop.py`
- Test: `tests/test_sitework_loop.py`, class `TheLanding`, and the existing `tests/test_sitework_ship.py` and `tests/test_sitework_confirm.py`, which must pass unchanged

**Interfaces:**
- Consumes: `ship.checks(rollup, head)`, `ship.reviewed(said, head, of=issue.of_loop_kind)`, `ship.guarded(base, head, [], loop=True)`, `confirm.follow(merge)`.
- Produces:
  - `confirm.follow(merge: str) -> dict`: `{"merge", "deploy", "live", "eval", "failed"}` as `confirm` builds them today.
  - `leads(base: str, head: str) -> list[int]`: the first issue number of each `Refs ` line in the bodies of the commits from `base` to `head`, each once, in order.
  - `diff_id(a: str, b: str) -> str`: `git diff a b` piped to `git patch-id --stable`, its first field.
  - `land(pull: int, revert: str | None = None) -> int`: 0 when merged and followed with nothing failed, 1 when nothing was merged, 2 when merged and the follow failed.
- Subcommand: `loop land <pull> [--revert <merge commit>]`.

`land`'s conditions, each printed `holds:` or `fails:` as `ship` prints them:

1. The pull request is open, into main, not from a fork, and its head branch begins `loop/`.
2. `ship.checks` for its head.
3. Without `--revert`: `leads` names at least one issue, and for each lead `ship.reviewed(issue.comments(lead, owner), head, of=issue.of_loop_kind)` holds.
4. The head contains main's head.
5. Without `--revert`: `ship.guarded(base, head, [], loop=True)`, which is main's copy of `guard --loop`.
6. With `--revert`: `diff_id(base, head) == diff_id(<merge>, <merge>^1)`. The pull request holds the revert of that merge and nothing else.

Then it reads main from GitHub again and merges nothing if main moved, as `ship` does. Then `gh pr merge <pull> --merge --match-head-commit <head> --subject "Merge #<pull>: <title>" --body "Refs #<lead>, ..."`, and prints `confirm.follow(merge)` as JSON. The deploy is always followed, with the owner's tests on the live site and the eval, whatever the pull request changed. That is simpler than the spec's "when it changed anything the build reads", it is never less safe, and it costs time and no tokens.

- [ ] **Step 1: Write the failing tests**:

```python
def test_land_merges_a_reviewed_loop_branch_whose_job_passed(self):    # exit 0, one gh pr merge with --match-head-commit
def test_a_review_by_another_account_lets_nothing_merge(self):          # the pass comment's user is "a-stranger"
    self.assertEqual(code, 1); self.assertNotIn("gh pr merge", " ".join(shell.ran))
def test_a_review_of_an_older_commit_lets_nothing_merge(self):
def test_land_merges_nothing_when_main_moved(self):                     # ls-remote answers a new head the second time
def test_land_refuses_a_branch_that_is_not_the_loop_s(self):            # head agent/9-x
def test_a_revert_lands_only_when_it_is_exactly_the_merge_undone(self):
def test_a_merge_whose_live_check_failed_exits_2(self):                 # confirm.follow patched to report failed ["live"]
def test_leads_are_the_first_issue_of_each_refs_line(self):
    # bodies "Refs #189, #134\n" and "Refs #232\n" and "Refs #189\n" -> [189, 232]
```

- [ ] **Step 2: Run them, and see them fail.** Step 3: write `follow`, the two keyword arguments, and `leads`, `diff_id`, and `land`. Step 4: see them pass, with `test_sitework_ship` and `test_sitework_confirm` unchanged and passing.
- [ ] **Step 5: Commit**: "Land the feedback loop's pull request only once it is reviewed, checked, and guarded".

### Task 9: `sitework loop close`

**Files:**
- Modify: `sitework/loop.py`
- Test: `tests/test_sitework_loop.py`, class `TheClose`

**Interfaces:**
- Produces: `close(number: int, pull: int, run: str, text: str) -> int`: 0 when closed, and 1, with nothing posted, when the pull request has not merged, the issue is closed or lacks `workflow feedback`, or one of its sub-issues is open (`gh api repos/{owner}/{repo}/issues/<n>/sub_issues`, any `"state": "open"`). The comment is `closed`, whose text begins `Changed in #<pull>, which merged on <28 November 2026>.` from the pull request's `mergedAt`, then the agent's text. Then `gh issue close <n> --reason completed`.
- Subcommand: `loop close <issue> --pull <n> --run <branch> --file <text>`.

- [ ] **Step 1: Write the failing tests**:

```python
def test_close_refuses_a_lead_while_a_member_is_open(self):   # sub_issues answers [{"number": 134, "state": "open"}]
    self.assertEqual(code, 1); self.assertEqual(shell.changes(), [])
def test_close_says_which_pull_request_changed_it_and_when(self):
    self.assertTrue(posted.startswith("Feedback loop: closed\n\nRun: loop/2026-11-28\n\nChanged in #270, which merged on 28 November 2026."))
def test_close_refuses_before_the_pull_request_merged(self):
```

- [ ] **Step 2: Run them, and see them fail.** Step 3: write `close`. Step 4: see them pass.
- [ ] **Step 5: Commit**: "Close each issue the feedback loop changed, and each lead after its members".

### Task 10: The loop's README, its other briefs, and the documents it changes

**Files:**
- Create: `docs/feedback-loop/README.md`, `docs/feedback-loop/implement.md`, `docs/feedback-loop/review.md`
- Modify: `docs/workflow/README.md` ("The guarded paths", "The labels"), `AGENTS.md` ("How work is tracked here"), `README.md` (where it lists the repository's parts, a line for `docs/feedback-loop/`)
- Modify: `tests/test_sitework_loop_documents.py`, `tests/test_sitework_documents.py:44-52` (the labels set gains `rules.LOOP_FEEDBACK`)

`docs/feedback-loop/README.md` is what the automation follows. It holds the spec's "How a run goes" as steps to do, each naming its command: Start (`sitework loop start`, and an open `pull` lands first), Assess (one fresh agent on Opus with `assess.md`), Record (`sitework loop record`), Plan (`sitework loop post --kind plan` on each lead), Implement (branch `loop/...` pushed at once, one fresh agent a group, one after another, with `implement.md`, on Opus or, for a group whose plan changes only words, Sonnet; then `sitework check --suite`), Review (one fresh agent on Opus with `review.md`, `sitework loop post --kind review`, one mend and one second look, then `git revert` and `--kind deferred`), Land (one pull request by default, a page fix in its own, `sitework loop land`, and on exit 2 one mend, then `sitework loop land --revert`, and a question on the lead), Close (`sitework loop close`, members first), The end (at most one `loop feedback` issue, `sitework loop end`). Its stops are three: a path that asks the owner, a security control's refusal, and a failed mend after its revert.

`implement.md`: one group and its plan, nothing else; tests by AGENTS.md, "A new test earns its place"; `sitework check --loop` before the one commit; the commit body `Refs #<lead>, #<member>, ...`, lead first; a path `sitework guard --loop` names is not worked round, and goes back to the run as a question.

`review.md`: read as an adversary, group by group; the questions from the spec's "Review"; the comment's two lines `Verdict: pass` or `Verdict: changes needed`, and `Commit: <the 40 hex digits read>`.

- [ ] **Step 1: Write the failing tests** in `tests/test_sitework_loop_documents.py`:

```python
def test_the_loop_s_readme_names_every_step_s_command(self):
    for sub in ("start", "record", "post", "land", "close", "end"):
        self.assertIn(f"sitework loop {sub}", text)


def test_the_review_brief_has_the_two_lines_land_reads(self):
    self.assertIn("Verdict: pass", text)
    self.assertIn("Commit: ", text)


def test_the_implementer_is_told_the_loop_s_check(self):
    self.assertIn("sitework check --loop", text)
```

Change `tests/test_sitework_documents.py`'s labels set, and add the `loop feedback` row to docs/workflow/README.md's table: set by the loop's end, cleared by the owner, by closing. Its `workflow feedback` row now says it is cleared by the owner or the feedback loop, by closing. "The guarded paths" names `docs/feedback-loop/`.

- [ ] **Step 2: Run them, and see them fail.** Step 3: write the three documents and the changes. Step 4: see them, and every test of `test_sitework_documents`, pass.
- [ ] **Step 5: Run the whole suite, read `git log -p origin/main..HEAD`, push, open the second pull request, wait for its job, merge it as in Task 5, and follow its deploy.** Commit: "Write the feedback loop's own workflow, and name it where the feature workflow is written".

### Task 11: The label and the automation

Outside the repository, and done once.

- [ ] **Step 1:** `gh label create "loop feedback" --color 1d4ed8 --description "What a run of the feedback loop would change about itself, for the owner"`.
- [ ] **Step 2:** Create the automation, disabled, with the feature run's settings for everything else: `orca automations create` with the name "Feedback loop", provider `claude`, `--model claude-opus-5-5 --effort high`, a new workspace per run, this repository, and the prompt `Follow docs/feedback-loop/README.md.`. Read `orca automations create --help` first, and confirm there that Run now starts a disabled automation. If it does not, make it enabled with no schedule, or a schedule that never comes, and say which in the automation's description. Check it with `orca automations show`.
- [ ] **Step 3:** Tell the owner the automation's id and that Run now starts the first real run. The owner starts it, or tells the agent to.

---

## Self-review

- **Spec coverage.** Start: Task 2. Assess: Tasks 3 and 4. Record and link: Task 6. Plan and Review comments: Task 6 (`post`). Implement and the loop's check: Tasks 7 and 10. Land, the mend, and the revert: Task 8, with Task 10's README. Close, leads last: Task 9. The loop's own feedback and the end: Task 2. A run that ends early: Task 2's `pull` and Task 10's Start. What the loop may change: Tasks 1 and 7. Calibration: Task 5. The comments' first line: Task 1. Models: Task 10. Outside changes: Tasks 10 and 11.
- **One change from the spec**, said in Task 8: the deploy is followed with the owner's tests and the eval after every merge, not only after one that changed what the build reads.
