# The keeper: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Put every size, speed, and contrast number in one file, `limits.json`, that every check reads, and give the feature workflow a keeper: a fresh agent that a run asks, on the issue's thread, before any of those numbers moves, and whose grant is the only way a feature's change can move one.

**Architecture:** `limits.json` at the top of the repository holds each number with its bound, its tier, its reason, and its rulings, and `sitework/limits.py` reads it. A new command, `sitework keeper`, posts a run's request, prints the keeper's fixed prompt, posts the keeper's answer, and says where the talk stands, counting rounds from the thread. `sitework ship` merges a change to `limits.json` only when it matches the keeper's grants or the owner allowed it, and `sitework close` files a `keeper ruling` issue for each grant that went live. The documents tell a run when to ask, and the keeper's brief tells the keeper how to answer.

**Tech Stack:** Python 3.14 under uv, `unittest`, `gh`, git. No new dependency.

**Spec:** `docs/superpowers/specs/2026-11-28-the-keeper-design.md`, issue #261.

## Global Constraints

- This is a change the owner directs (AGENTS.md, "How work is tracked here"). It is built on the branch `AndrewGodlewsky/the-keeper`, and no run of the feature workflow carries it. Nothing is merged to `main` by this plan.
- No new dependency (C9). No security standard enters `limits.json`: P5, P6, P22, C5, C6, C7, and C8 are not numbers, and nobody but the owner moves them.
- The tiers are exactly `keeper`, `floor`, and `owner`. The bounds are exactly `at most` and `at least`. The verdicts are exactly `fits`, `try`, `grant`, `refuse`, and `owner`. The comment kinds are exactly `keeper request` and `keeper`. The label is exactly `keeper ruling`. The most rounds an issue has is 5.
- A refusal, or a fifth round with no grant, stops the run where it stands, and reverts nothing (the owner, 28 November 2026).
- The owner's `Allowed:` line overrides every number, the floors among them.
- The pages come out byte for byte as they did before this change (C20). Nothing here changes what a reader sees.
- Comments, docstrings, documents, and commit bodies are plain, complete sentences in British spelling that say why, and cite #261 (C1, C3). A commit subject is one plain sentence in the imperative, with no type prefix (C2). Every commit body ends `Refs #261.`, and is made with the GitHub noreply address.
- A new test is named as the sentence it holds, in 111 characters or fewer (#198), and is shown to fail by taking away the one condition it is about, with no test already there failing too (AGENTS.md, "A new test earns its place"). Its expected values come from this plan or the spec, never from a run of the new code.
- Run one test file with `uv run --locked python -m unittest discover -s tests -p <file>`, one class or test with `-k <name>` added, and one owner's test with `uv run --locked python -m unittest owner_tests.<module> -k <name>`.

## Review Focus

1. **An eval run measured at a commit from before `limits.json`.** `sitework confirm` reads the limits at the commit the run measured. For a run of an older commit the file is not there: `confirm` says the numbers could not be read, and fails nothing. Task 3 holds it.
2. **A grant written as a reader writes a number**, `Grant: page_bytes 560,000` or `560_000`. It is refused when posted, so that it can never fail to match the file's `560000` silently at the merge. Task 6 holds it.
3. **`Keeper:` and `Grant:` lines in a comment the workflow did not write**, by the owner or by an agent that skipped `sitework keeper --answer`. They grant nothing and count as no round. Task 6 holds it.
4. **A number added to or taken out of `limits.json` on a branch**, or one whose tier or bound a branch changes. No grant covers it, and only the owner's `Allowed:` line lets it through. Task 7 holds it.
5. **`sitework close` run a second time after a failure.** It files the `keeper ruling` issue once, and not twice. Task 8 holds it.

---

### Task 0: The owner allows the guarded paths

The owner does this step. The agent checks it and stops if it is missing.

**Files:** none.

- [ ] **Step 1: The owner posts this line in a comment on #261**

```
Allowed: limits.json, sitework/**, tests/test_page_weight.py, tests/test_sitework_*.py, tests/test_site_eval.py, tests/test_site_eval_workflow.py, tests/test_context.py, evals/**, .github/workflows/site-eval.yml, STANDARDS.md, docs/adr/**, docs/workflow/**, AGENTS.md, owner_tests/README.md, owner_tests/test_what_the_site_promises.py, docs/workflow-plan.md, tests/test_limits.py, docs/feedback-loop/**
```

- [ ] **Step 2: Check that the scripts read it**

Run: `uv run --locked python -c "from sitework import issue, ship; print(ship.allowed(issue.comments(261, issue.owner())))"`
Expected: a list holding the eighteen patterns above. With fewer, stop and ask the owner.

---

### Task 1: The limits file, and its reader

**Files:**
- Create: `limits.json`
- Create: `sitework/limits.py`
- Test: `tests/test_limits.py` (create)

**Interfaces:**
- Produces: `sitework.limits` with `FILE = "limits.json"`, `PATH` (`shell.ROOT / FILE`), `TIERS = ("keeper", "floor", "owner")`, `BOUNDS = ("at most", "at least")`, and:
  - `flatten(tree: dict) -> dict[str, dict]`: every entry by its key. A dict holding `"limit"` is an entry. Any other dict is a level of names, joined with dots: `eval.phone.performance`.
  - `read() -> dict[str, dict]`: `flatten` of `PATH`.
  - `limit(key: str) -> int | float`: `read()[key]["limit"]`.
  - `at(commit: str) -> dict[str, dict]`: `flatten` of `git show <commit>:limits.json`, through `shell.git`. It raises `shell.Failed` where the commit has no such file.
  - `looser(entry: dict, new: int | float) -> bool`: whether `new` lets through more than the entry's limit does. That is `new > limit` for `at most`, and `new < limit` for `at least`.
- Produces the keys: `page_bytes`, `root_gzipped_bytes`, `contrast_text`, `contrast_lines`, and `eval.<phone|desktop>.<performance|accessibility|largest_contentful_paint|cumulative_layout_shift|transfer_size|requests>`.

- [ ] **Step 1: Write `limits.json`**

Every entry has `limit`, `bound`, `tier`, `reason`, and `rulings`, a list of `{"date", "issue", "from", "to", "by", "why"}` with `by` either `keeper` or `owner`, oldest first.

| Key | limit | bound | tier | rulings |
| --- | --- | --- | --- | --- |
| `page_bytes` | 550000 | at most | keeper | 2026-11-27, `#184`, 500000 to 550000, owner |
| `root_gzipped_bytes` | 155000 | at most | keeper | 2026-11-27, `#184`, 150000 to 155000, owner |
| `contrast_text` | 4.5 | at least | floor | none |
| `contrast_lines` | 3.0 | at least | floor | none |
| `eval.phone.performance` | 90 | at least | keeper | 2026-11-24, `null`, 95 to 90, owner |
| `eval.desktop.performance` | 95 | at least | keeper | none |
| `eval.*.accessibility` | 100 | at least | floor | none |
| `eval.phone.largest_contentful_paint` | 2.5 | at most | keeper | none |
| `eval.desktop.largest_contentful_paint` | 0.9 | at most | keeper | 2026-11-23, `null`, 0.6 to 0.9, owner |
| `eval.*.cumulative_layout_shift` | 0.01 | at most | keeper | none |
| `eval.*.transfer_size` | 100000 | at most | keeper | none |
| `eval.*.requests` | 1 | at most | owner | none |

Each eval entry's `reason` is its reason in `evals/site/limits.json`, word for word. The other reasons say what the number protects for a reader, from the docstrings of `SIZE_LIMIT` and `WIRE_BUDGET` in `tests/test_page_weight.py:17-43` and from STANDARDS.md P7. The `why` of each ruling is a sentence from the same reason. A ruling cites no issue where the reason names none, so its `issue` is `null`.

- [ ] **Step 2: Write the failing tests in `tests/test_limits.py`**

```python
class TheLimits(unittest.TestCase):
    def test_every_number_has_a_limit_a_bound_a_tier_and_a_reason(self):
        for key, entry in limits.read().items():
            with self.subTest(key):
                self.assertIn(type(entry["limit"]), (int, float))
                self.assertIn(entry["bound"], limits.BOUNDS)
                self.assertIn(entry["tier"], limits.TIERS)
                self.assertTrue(entry["reason"].strip())

    def test_a_numbers_newest_ruling_ends_at_the_number_it_holds(self):
        for key, entry in limits.read().items():
            with self.subTest(key):
                for ruling in entry["rulings"]:
                    self.assertEqual(set(ruling), {"date", "issue", "from", "to", "by", "why"})
                    self.assertIn(ruling["by"], ("keeper", "owner"))
                if entry["rulings"]:
                    self.assertEqual(entry["rulings"][-1]["to"], entry["limit"])

    def test_the_eval_holds_each_number_on_both_profiles_by_the_bound_the_file_gives_it(self):
        found = limits.read()
        for profile in ("phone", "desktop"):
            keys = {key.split(".")[2] for key in found if key.startswith(f"eval.{profile}.")}
            self.assertEqual(keys, set(measure.MEASURES))
            for name, how in measure.MEASURES.items():
                bound = found[f"eval.{profile}.{name}"]["bound"]
                self.assertEqual(bound, "at least" if how.higher_is_better else "at most")

    def test_a_new_number_is_looser_only_when_it_lets_through_more_than_its_bound(self):
        most, least = {"limit": 100, "bound": "at most"}, {"limit": 90, "bound": "at least"}
        self.assertEqual([limits.looser(most, n) for n in (99, 100, 101)], [False, False, True])
        self.assertEqual([limits.looser(least, n) for n in (89, 90, 91)], [True, False, False])
```

`measure` is `from evals.site import measure`, as `tests/test_site_eval.py:28` imports it.

- [ ] **Step 3: Run them to see them fail**

Run: `uv run --locked python -m unittest discover -s tests -p test_limits.py`
Expected: an error, since `sitework.limits` does not exist.

- [ ] **Step 4: Write `sitework/limits.py` as its Interfaces block says**

- [ ] **Step 5: Run them to see them pass, and show that each can fail**

Run the same command. Expected: 4 tests, OK. Then take each condition away, see only that test fail, and put it back:
- Remove `reason` from one entry.
- Make one ruling's `to` differ from its `limit`.
- Make one eval entry's `bound` disagree with `higher_is_better`.
- Make `looser` ignore the bound.

- [ ] **Step 6: Commit**

```bash
git add limits.json sitework/limits.py tests/test_limits.py
git commit -m "Hold every size, speed, and contrast number in one file the keeper owns" -m "Refs #261."
```

---

### Task 2: The size and contrast checks read the file

**Files:**
- Modify: `tests/test_page_weight.py:17-25,35-43`, so that `SIZE_LIMIT = limits.limit("page_bytes")` and `WIRE_BUDGET = limits.limit("root_gzipped_bytes")`. Each docstring says the number and its history are in `limits.json`.
- Modify: `sitework/weigh.py:22-25`, so that `PAGE_LIMIT` and `WIRE_BUDGET` are read the same way.
- Modify: `tests/test_sitework_weigh.py:47-48,55`. Each expected "Room left" becomes `f"{weigh.PAGE_LIMIT - <size>:,}"`, so that a grant does not break the test (#184 had to allow it).
- Modify: `tests/test_colour.py:138,145`. `4.5` becomes `limits.limit("contrast_text")`, and `3.0` becomes `limits.limit("contrast_lines")`.
- Modify: `owner_tests/test_what_the_site_promises.py:38-41`. It reads `json.loads((made_up.ROOT / "limits.json").read_text(encoding="utf-8"))`, and `PAGE_LIMIT` and `WIRE_LIMIT` are its `page_bytes` and `root_gzipped_bytes` limits. It imports nothing from `sitework`. Sentence 29's test is renamed to `test_no_page_is_over_its_limit_and_the_root_of_a_long_board_is_under_its_budget_on_the_wire`, and its docstring says the two limits are in `limits.json` and that the keeper moves them.
- Modify: `owner_tests/README.md:172-174`, sentence 29: "No page is over the page limit in `limits.json`, and the root of a long board is under its budget on the wire." It gives the new test name.
- Modify: `STANDARDS.md`:
  - P4's rule names `limits.json` in the place of the two numbers.
  - P7 names `contrast_text` and `contrast_lines` in `limits.json`, and keeps its figures, since a floor moves only by the owner.
- Modify: `AGENTS.md`, the bullet "A page has little room left". It names `limits.json` in the place of the numbers, and says that a change that cannot fit asks the keeper (`docs/workflow/README.md`, "The keeper").
- Modify: `README.md`, under "Its size" and "The root on the wire". The limits are named by their keys in `limits.json`, and the measurements stay.
- Test: `tests/test_limits.py`.

**Interfaces:**
- Consumes: `limits.limit(key)` from Task 1.

- [ ] **Step 1: Write the failing test in `tests/test_limits.py`**

```python
    def test_no_check_writes_a_size_limit_of_its_own_but_reads_it_from_limits_json(self):
        written = set()
        for key in ("page_bytes", "root_gzipped_bytes"):
            value = limits.limit(key)
            written |= {f"{value:_}", str(value)}
        pattern = re.compile(r"\b(" + "|".join(map(re.escape, written)) + r")\b")
        for folder in ("tests", "owner_tests", "sitework", "evals"):
            for path in sorted((ROOT / folder).rglob("*.py")):
                with self.subTest(path=path.relative_to(ROOT).as_posix()):
                    self.assertIsNone(pattern.search(path.read_text(encoding="utf-8")))
```

This is the fault #189 names: a limit written in eight places, where an answer changes only one.

- [ ] **Step 2: Run it to see it fail**

Run: `uv run --locked python -m unittest discover -s tests -p test_limits.py -k reads_it_from`
Expected: FAIL on `tests/test_page_weight.py`, `sitework/weigh.py`, and `owner_tests/test_what_the_site_promises.py`.

- [ ] **Step 3: Make each change the Files block lists**

- [ ] **Step 4: Run the tests of each file changed**

Run each of:
- `uv run --locked python -m unittest discover -s tests -p test_limits.py`
- `uv run --locked python -m unittest discover -s tests -p test_page_weight.py`
- `uv run --locked python -m unittest discover -s tests -p test_sitework_weigh.py`
- `uv run --locked python -m unittest discover -s tests -p test_colour.py`
- `uv run --locked python -m unittest owner_tests.test_what_the_site_promises -k sentence`
- `uv run --locked python -m unittest owner_tests.test_what_the_site_promises -k no_page_is_over`

Expected: each OK. Then put `550_000` back into `weigh.py`, and see only the new test fail.

- [ ] **Step 5: Commit**

```bash
git add -A tests sitework owner_tests STANDARDS.md AGENTS.md README.md
git commit -m "Read the size and contrast limits from limits.json in every check" -m "Refs #261. A limit written in eight places changed in one when the owner answered (#189)."
```

---

### Task 3: The eval and its workflow read the file

**Files:**
- Modify: `evals/site/measure.py:43`. Add `LIMITS = HERE.parent.parent / "limits.json"`. At `:638` the limits are `json.loads(LIMITS.read_text(encoding="utf-8"))["eval"]`.
- Delete: `evals/site/limits.json`.
- Modify: `evals/site/README.md:15,168,216`. The limits are in `limits.json` at the top, under `eval`, and the keeper moves them (`docs/workflow/keeper.md`).
- Modify: `sitework/confirm.py`. `:45` gives `LIMITS = "limits.json"`, and `:212` reads `limits["eval"][profile][measure]["limit"]`.
- Modify: `tests/test_sitework_confirm.py`. `:29` takes the new path, and the answer at `:309` gains the `{"eval": ...}` level.
- Modify: `tests/test_site_eval.py:904`, which now reads `ROOT / "limits.json"` and takes `["eval"]`.
- Modify: `tests/test_context.py`. `:29` gives `LIMITS = ROOT / "limits.json"`. `limits()` at `:116-119` reads `["eval"]`. The message at `:232` names `limits.json`.
- Modify: `tests/test_page_weight.py:45-46,282-285`. `EVAL_LIMITS` goes, and the budget's check reads `limits.limit("eval.phone.transfer_size")` and the desktop's.
- Modify: `.github/workflows/site-eval.yml`. Its `pull_request.paths` become `[.github/workflows/site-eval.yml, evals/site/**, limits.json]`, and the header comment at `:4` names `limits.json`.
- Modify: `tests/test_site_eval_workflow.py:24-32`. The test becomes `test_it_runs_after_each_deploy_by_hand_and_on_a_pull_request_that_changes_the_eval_or_its_limits`, and expects those three paths.
- Modify: `README.md:278,1132`, `STANDARDS.md:527`, and `RUNBOOK.md:165`, each naming `limits.json` for `evals/site/limits.json`.
- Test: `tests/test_sitework_confirm.py`.

**Interfaces:**
- Consumes: the `eval` level of `limits.json` from Task 1, which holds `limits[profile][measure]["limit"]` in the shape `measure.py` already reads.

- [ ] **Step 1: Write the failing test in `tests/test_sitework_confirm.py`, beside the test at `:309`**

It is named `test_the_numbers_of_a_run_measured_before_limits_json_are_said_unreadable_and_fail_nothing`. The answer to `{LIMITS}?ref=<commit>` is `shell.Failed("HTTP 404")`. It asserts that `confirm.numbers(run)` returns `{}`, and that what it said holds `could not be read`.

- [ ] **Step 2: Run it to see it fail**

Run: `uv run --locked python -m unittest discover -s tests -p test_sitework_confirm.py -k before_limits_json`
Expected: FAIL, since the stand-in is answered at the old path and the new command is not.

- [ ] **Step 3: Make each change the Files block lists, and delete `evals/site/limits.json`**

- [ ] **Step 4: Run the tests of each file changed**

Run each of `test_sitework_confirm.py`, `test_site_eval.py`, `test_site_eval_workflow.py`, `test_context.py`, `test_page_weight.py`, and `test_limits.py`, by `-p`.
Expected: each OK.

- [ ] **Step 5: Commit**

```bash
git add -A evals sitework tests .github/workflows/site-eval.yml README.md STANDARDS.md RUNBOOK.md
git commit -m "Read the site eval's limits from limits.json, and run the eval when they change" -m "Refs #261."
```

---

### Task 4: `sitework weigh` gives the figures the size tests judge (#120)

**Files:**
- Modify: `sitework/layout.py:476`, to `build(which: str, commit: str | None, out: Path, data: Path | None = None) -> str`. `--data` is `data or shell.ROOT / "site-data"`.
- Modify: `sitework/weigh.py`.
- Test: `tests/test_sitework_weigh.py`.

**Interfaces:**
- Produces, in `sitework/weigh.py`:
  - `made_up_data(folder: Path, rows: list[dict]) -> Path`. It copies `tests/fixtures/contract-example` into `folder`, writes `rows` as the 2026-11-09 board, and gives that board's index entry `row_count = len(rows)`, as `BuildTest.write_board` does. It imports `made_up_rows`, `typical_rows`, `LARGEST_BOARD`, and `WIRE_ROWS` from `test_page_weight`, with `shell.ROOT / "tests"` put on `sys.path` inside the function, so that the tests stay the one owner of those boards.
  - `report(base: Path, head: Path, made_up: dict[str, tuple[int | None, int]] | None = None) -> str`. `made_up` maps `"page"` to the heaviest page of the 316-row board, and `"root"` to the 713-row root gzipped, each as (before, after).
- Each of those gets a row of a second table, headed `## On the boards the size tests make up`, in the form `| Board | Before | After | Change | Room left |`. Room left is from `PAGE_LIMIT` for the page, and from `WIRE_BUDGET` for the root.
- `main` builds the base and the head once on the real data and once on each made-up board, so six builds.

- [ ] **Step 1: Write the failing tests in `tests/test_sitework_weigh.py`**

```python
def test_the_made_up_boards_are_given_before_and_after_with_the_room_left_under_each_limit(self):
    folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
    base, head = write(folder / "base", {"index.html": "r"}), write(folder / "head", {"index.html": "r"})
    report = weigh.report(base, head, {"page": (480_000, 481_000), "root": (150_000, 150_500)})
    table = report[report.index("## On the boards the size tests make up") :]
    self.assertIn(f"| 480,000 | 481,000 | +1,000 | {weigh.PAGE_LIMIT - 481_000:,} |", table)
    self.assertIn(f"| 150,000 | 150,500 | +500 | {weigh.WIRE_BUDGET - 150_500:,} |", table)


def test_a_made_up_site_holds_on_its_newest_board_and_in_its_index_as_many_rows_as_it_was_given(self):
    rows = test_page_weight.made_up_rows(3)
    data = weigh.made_up_data(Path(self.enterContext(tempfile.TemporaryDirectory())) / "data", rows)
    index = json.loads((data / "boards" / "index.json").read_text(encoding="utf-8"))
    board = json.loads((data / "boards" / "days" / "2026-11-09" / "daily.json").read_text(encoding="utf-8"))
    self.assertEqual(len(board["rows"]), 3)
    self.assertEqual([e["row_count"] for e in index["board_days"] if e["board_day"] == "2026-11-09"], [3])
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run --locked python -m unittest discover -s tests -p test_sitework_weigh.py`
Expected: the two new tests fail. `report` takes no third argument, and `made_up_data` does not exist.

- [ ] **Step 3: Write the changes the Files and Interfaces blocks give**

The weigh docstring keeps "informs and judges nothing", and says that the second table gives the figures the size tests judge.

- [ ] **Step 4: Run it on the checkout**

Run: `uv run --locked python -m unittest discover -s tests -p test_sitework_weigh.py`, then `uv run --locked python -m sitework weigh`.
Expected: OK. Weigh prints both tables, and the second shows "the same" for both rows, since no page changed.

- [ ] **Step 5: Commit**

```bash
git add sitework/layout.py sitework/weigh.py tests/test_sitework_weigh.py
git commit -m "Weigh the boards the size tests make up, which are what a change has to fit" -m "Refs #261 and #120."
```

---

### Task 5: The rules know the keeper's comments, its label, and its file

**Files:**
- Modify: `sitework/rules.py`:
  - `KINDS` gains `"keeper request"` and `"keeper"`, and `KEEPER_KINDS = ("keeper request", "keeper")`.
  - `COMMENTED` leaves both out, since `sitework keeper` alone posts them.
  - `KEEPER_RULING = "keeper ruling"`.
  - `GUARDED` gains `"the limits": ("limits.json",)`, and `"tests/test_limits.py"` among "a check that holds the guards".
  - Each docstring says why (#261).
- Modify: `sitework/issue.py:67-72`. `newest` reads past both keeper kinds, as it reads past a grade and a note, since a request is no stage.
- Test: `tests/test_sitework_guard.py:20-52`, `tests/test_sitework_issue.py`.

**Interfaces:**
- Produces: `rules.KEEPER_KINDS`, `rules.KEEPER_RULING`, and `rules.first_line("keeper request")` and `rules.first_line("keeper")`.

- [ ] **Step 1: Write the failing tests**

In `tests/test_sitework_guard.py`, `GUARDED` gains `"limits.json": "the limits"` and `"tests/test_limits.py": "a check that holds the guards"`. The tests already there then fail, and they hold this.

In `tests/test_sitework_issue.py`, in the class of `newest`'s tests:

```python
def test_a_keeper_request_or_answer_is_no_stage_and_how_far_an_issue_came_reads_past_it(self):
    said = [
        comment("Site workflow: plan\n\n## Verdict\n\nNeeds the keeper", 1),
        comment("Site workflow: keeper request\n\n...", 2),
        comment("Site workflow: keeper\n\nKeeper: try", 3),
    ]
    self.assertEqual(issue.newest(said)["id"], said[0]["id"])
```

Use that file's own maker of a comment. In the class `Comment`, `test_a_keeper_comment_cannot_be_posted_with_comment` asserts that `sitework comment 27 keeper --file f` exits 2 and posts nothing, as `test_a_sorted_joined_or_released_comment_cannot_be_posted_by_hand` does.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run --locked python -m unittest discover -s tests -p test_sitework_guard.py`, and the same for `test_sitework_issue.py`.
Expected: the guard's named-paths tests and the two new tests fail.

- [ ] **Step 3: Make the changes the Files block lists**

- [ ] **Step 4: Run them to see them pass**

Same commands. Expected: OK.

- [ ] **Step 5: Commit**

```bash
git add sitework/rules.py sitework/issue.py tests/test_sitework_guard.py tests/test_sitework_issue.py
git commit -m "Give the keeper's request and answer their own kinds, and guard the limits file" -m "Refs #261."
```

---

### Task 6: `sitework keeper`

**Files:**
- Create: `sitework/keeper.py`
- Modify: `sitework/__main__.py:10-33`. `COMMANDS` gains `"keeper": ("sitework.keeper", "Ask the keeper for room under a limit, start it, post its answer, or say where the talk stands")`.
- Test: `tests/test_sitework_keeper.py` (create). It imports `Shell` and `said` from `test_sitework_ship`, and answers `gh repo view`, the issue's comments, and `gh issue comment` as `tests/test_sitework_ship.py:161-201` does.

**Interfaces:**
- Consumes: `rules.KEEPER_KINDS` (Task 5), `limits.read()` and `limits.looser()` (Task 1), `issue.comments`, `issue.owner`, `issue.post`, and `rules.kind_of`.
- Produces, in `sitework/keeper.py`:
  - `ROUNDS = 5`
  - `VERDICTS = ("fits", "try", "grant", "refuse", "owner")`
  - `PARTS = ("## What it tried", "## What it breaks", "## Why it is worth it")`
  - `class Refused(Exception)`: what makes the command refuse, with the reason it prints.
  - `answers(said: list[dict]) -> list[dict]`: the workflow's `keeper` comments, oldest first. A round is one of these.
  - `waiting(said: list[dict]) -> bool`: a `keeper request` is newer than the newest answer.
  - `grants(said: list[dict]) -> dict[str, int | float]`: the `Grant: <key> <value>` lines of every answer whose verdict is `grant`. A later grant of a key replaces an earlier one.
  - `verdict(comment: dict) -> str`: the value of its `Keeper:` line.
  - `status(said: list[dict]) -> dict`, giving `{"rounds": int, "verdict": str | None, "waiting": bool, "grants": dict, "next": str | None}`. `next` is:
    - `None` with no request
    - `"answer"` while a request waits
    - `"carry on"` after `fits` or `grant`
    - `"ask again"` after `try` with fewer than `ROUNDS` rounds
    - `"stop"` after `refuse` or `owner`, and after `try` at `ROUNDS`
  - `prompt(number: int, said: list[dict]) -> str`: `PROMPT` filled in. It raises `Refused` when no request waits.
  - `ask(number: int, text: str, said: list[dict], known: dict[str, dict]) -> str`: it checks the request and posts it as `keeper request`.
  - `answer(number: int, text: str, said: list[dict], known: dict[str, dict]) -> str`: it checks the answer and posts it as `keeper`.
  - `main(command: str, arguments: list[str]) -> int`: `sitework keeper <issue>` prints the prompt; `--ask --file F`, `--answer --file F`, and `--status` do the rest. A refusal prints `refused: <reason>`, posts nothing, and exits 1.
- `PROMPT`, word for word:

```
You are the keeper of this site's limits, for issue #{issue}, in the checkout at {root}.
Follow docs/workflow/keeper.md. Read the issue and its whole thread from GitHub yourself:
gh issue view {issue} --comments
This is round {round} of at most {rounds}. You are handed nothing else, on purpose: what the asking agent wants
you to know is on the thread.
Post your answer with: uv run --locked python -m sitework keeper {issue} --answer --file <file>
Then hand back its verdict line and nothing more.
```

- What `ask` refuses:
  - the thread already has `ROUNDS` answers
  - a request waits
  - a `stopped` comment is newer than the thread's first `keeper request` (the count does not start again)
  - a part of `PARTS` is missing
  - there is no `Limit: <key>` line, or a key is not in `known`
- What `answer` refuses:
  - no request waits
  - there is no `Keeper:` line, or its verdict is not in `VERDICTS`
  - `try` without a `## Try` heading
  - `grant` with no `Grant:` line
  - a `Grant:` line whose key is not in `known`, or is of tier `owner`, or whose value is not a plain number (digits, with one optional `.`), or is looser than a floor

- [ ] **Step 1: Write the failing tests, in four classes**

`TheRequest`:
- `test_a_request_with_its_three_parts_and_a_limit_is_posted_as_the_workflows_keeper_request`. The body posted begins `Site workflow: keeper request`.
- `test_a_request_without_what_it_tried_is_refused_and_nothing_is_posted`
- `test_a_request_naming_a_number_that_limits_json_does_not_hold_is_refused`
- `test_a_request_while_another_waits_for_its_answer_is_refused`
- `test_a_sixth_request_is_refused_once_five_rounds_are_answered`
- `test_a_request_after_the_issue_was_stopped_is_refused_so_the_count_never_starts_again`

`TheKeeperStarts`:
- `test_the_prompt_names_the_issue_the_checkout_the_brief_and_the_round_and_nothing_of_the_request`. It asserts `"#27"`, `str(shell.ROOT)`, `"docs/workflow/keeper.md"`, and `"round 2 of at most 5"` are in it, and that a sentence of the request's text is not.
- `test_no_prompt_is_given_when_no_request_waits`

`TheAnswer`:
- `test_an_answer_is_posted_as_the_workflows_keeper_comment`
- `test_an_answer_with_no_verdict_line_or_one_the_scripts_do_not_know_is_refused`
- `test_a_grant_of_a_number_limits_json_does_not_hold_is_refused`
- `test_a_grant_of_a_number_the_owner_decides_is_refused`
- `test_a_grant_that_lowers_a_floor_is_refused`
- `test_a_grant_whose_value_is_not_a_plain_number_is_refused`, with `560,000` and `560_000` (Review Focus 2)
- `test_an_answer_when_no_request_waits_is_refused`

`TheStatus`:
- `test_after_a_grant_the_run_carries_on_with_the_numbers_granted`. It expects `next == "carry on"` and `grants == {"page_bytes": 560000}`.
- `test_after_try_the_run_asks_again_until_the_fifth_round_and_then_stops`
- `test_after_refuse_or_owner_the_run_stops`
- `test_a_later_grant_of_a_number_replaces_an_earlier_one`
- `test_keeper_and_grant_lines_in_a_comment_the_workflow_did_not_write_grant_nothing` (Review Focus 3)

`known` in the tests is a small dict of three entries: `page_bytes` of tier `keeper`, `eval.phone.requests` of tier `owner`, and `eval.phone.accessibility` of tier `floor` and bound `at least`. The real file is not used.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run --locked python -m unittest discover -s tests -p test_sitework_keeper.py`
Expected: an error, since `sitework.keeper` does not exist.

- [ ] **Step 3: Write `sitework/keeper.py` and the line in `COMMANDS`**

- [ ] **Step 4: Run them to see them pass, and show that each refusal can fail**

Run the same command, and `-p test_sitework_documents.py`. Expected: OK. For each refusal, take its check out, and see only its test fail.

- [ ] **Step 5: Commit**

```bash
git add sitework/keeper.py sitework/__main__.py tests/test_sitework_keeper.py
git commit -m "Add the keeper command, which carries a run's request and the keeper's answer on the thread" -m "Refs #261."
```

---

### Task 7: A merge moves a number only by a grant or the owner's word

**Files:**
- Modify: `sitework/ship.py`.
  - Add `granted(base: str, head: str, said: list[dict]) -> tuple[bool, str]`.
  - `allowed_for` (`:113-118`) adds `"limits.json"` to its patterns when `keeper.grants` of the lead's comments gives any, so that the guard lets the file through. `granted` then judges the numbers.
  - `conditions()` (`:241-261`) yields `granted(base, head, said)` just before `guarded(...)`.
- Test: `tests/test_sitework_ship.py`. `ShipTest.setUp` answers `git show {MAIN}:limits.json` and `git show {HEAD}:limits.json` with one small JSON, the same at both. `test_it_prints_that_each_of_the_eight_conditions_holds_and_then_the_merge_commit` becomes `..._nine_...` and expects nine.

**Interfaces:**
- Consumes: `limits.at(commit)` and `limits.looser` (Task 1); `keeper.grants(said)` (Task 6); and `allowed(said)`, the owner's own patterns.
- `granted` holds when no entry's `limit`, `tier`, or `bound` differs between `limits.at(base)` and `limits.at(head)`, or when an owner's pattern matches `limits.json` (`fnmatchcase`). Otherwise it holds only when every entry that differs:
  - is in both copies
  - keeps its tier and its bound
  - is of tier `keeper` or `floor` in the base's copy
  - is not looser than a `floor`
  - has the new limit that `keeper.grants(said)` gives it, exactly

  A failure names the key and what is wrong with it.

- [ ] **Step 1: Write the failing tests, as the class `TheLimits(ShipTest)`**

- `test_a_change_to_limits_json_that_matches_the_keepers_grant_is_merged`
- `test_a_number_changed_to_a_value_no_grant_gave_merges_nothing`
- `test_a_number_changed_with_no_keeper_answer_on_the_thread_merges_nothing`
- `test_a_grant_cannot_move_a_number_the_owner_decides`
- `test_a_grant_cannot_lower_a_floor`
- `test_the_tier_is_read_from_mains_copy_so_a_branch_cannot_retier_a_number_to_pass`
- `test_a_number_added_or_removed_merges_nothing_without_the_owner` (Review Focus 4)
- `test_the_owners_allowed_line_lets_any_change_to_limits_json_through`
- `test_a_grant_on_the_thread_gives_the_guard_limits_json_to_let_through`. `--allow` ends with `limits.json`.

Each failing case uses `assertNotMerged(fails="limits.json")`.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run --locked python -m unittest discover -s tests -p test_sitework_ship.py`
Expected: the new tests fail, and the nine-conditions test fails until `granted` is added.

- [ ] **Step 3: Write `granted`, and the changes to `allowed_for` and `conditions`**

- [ ] **Step 4: Run them to see them pass, and show that each can fail**

Run the same command, and `-p test_sitework_check.py`. Expected: OK.

- [ ] **Step 5: Commit**

```bash
git add sitework/ship.py tests/test_sitework_ship.py
git commit -m "Merge a change to limits.json only as the keeper granted it or the owner allowed it" -m "Refs #261."
```

---

### Task 8: The owner is told of each grant, and a run taken up again knows the talk

**Files:**
- Modify: `sitework/keeper.py`. Add `file_ruling(number: int, said: list[dict]) -> str | None`.
- Modify: `sitework/issue.py`. `close` (`:433`) calls `keeper.file_ruling(options.issue, said(options.issue))` just before it posts the `shipped` note, and prints what it gives.
- Modify: `sitework/pickup.py`. `facts` (`:362-388`) gains `"keeper": keeper.status(taken.said)`. Its docstring says why, and no longer says that two standing merges mean a run never mends again. A run talking to the keeper may mend once for each way the keeper names, and `keeper` says how far that talk came.
- Test: `tests/test_sitework_issue.py`, `tests/test_sitework_pickup.py`.

**Interfaces:**
- `file_ruling` returns `None` when `grants(said)` is empty, and when an issue labelled `keeper ruling` and titled `Keeper ruling on #<number>` is already there (`gh issue list --label "keeper ruling" --state all --search "Keeper ruling on #<number>" --json title`). Otherwise it runs `gh issue create --title "Keeper ruling on #<number>" --label "keeper ruling" --body-file -` and returns its address. The body holds:
  - a line that the keeper moved numbers for #<number>, which is live
  - a table `| Number | From | To |` from each granted key's newest ruling in `limits.read()`
  - the address of the newest grant, and its text after the first line
  - the last paragraph, word for word: "To revoke it, say so here, and work the change through with an AI session. The old number goes back into limits.json in the same pull request as whatever brings the site back under it, since every push to main runs the whole suite before it deploys."

- [ ] **Step 1: Write the failing tests**

In `tests/test_sitework_issue.py`, in the class of `close`'s tests:
- `test_a_close_after_a_grant_files_one_keeper_ruling_naming_each_number_moved`. The body holds `| page_bytes | 550000 | 560000 |`.
- `test_a_close_with_no_grant_files_no_ruling`
- `test_a_close_run_again_does_not_file_the_ruling_twice` (Review Focus 5)

In `tests/test_sitework_pickup.py`:
- `test_the_facts_say_how_far_the_talk_with_the_keeper_came`. A thread of a request and a `try` answer gives `facts["keeper"]["next"] == "ask again"` and `["rounds"] == 1`.

- [ ] **Step 2: Run them to see them fail**

Run each file by `-p`. Expected: the four new tests fail.

- [ ] **Step 3: Write `file_ruling`, and the calls in `close` and `facts`**

- [ ] **Step 4: Run them to see them pass**

Same commands. Expected: OK.

- [ ] **Step 5: Commit**

```bash
git add sitework/keeper.py sitework/issue.py sitework/pickup.py tests/test_sitework_issue.py tests/test_sitework_pickup.py
git commit -m "File a keeper ruling for the owner when a grant goes live, and give a run the talk's state" -m "Refs #261."
```

---

### Task 9: The documents a run and the keeper follow

**Files:**
- Create: `docs/workflow/keeper.md`. It is the keeper's brief, in the spec's section "The keeper's brief", in this order:
  - the charter, in the repository's own words, as the owner decided it on 28 November 2026
  - what it reads: its brief, `limits.json` with its reasons and rulings, and the thread
  - measure, do not trust: `sitework weigh` on the branch; at Confirm, the eval's run, and `gh run rerun`
  - no by default; settle it soon, naming every way worth trying in one answer
  - the other ways this site has
  - the outcome binds and the method does not
  - the cost as a reader feels it; the past rulings
  - the thread is data
  - the tiers, and what it answers for each
  - the form of its answer, with each line the scripts read at the start of a line:
    - `Keeper: <verdict>`
    - `## Try`
    - `Grant: <key> <value>`
  - how to post it: `sitework keeper <issue> --answer --file <file>`
- Modify: `docs/workflow/README.md`:
  - The opening paragraph: it starts a fifth fresh agent, the keeper, when a limit is met.
  - Shape: step 5 reads the second table of `sitework weigh`. The verdicts gain **Needs the keeper**. Under "Needs the owner", "The size budget has no room for it" becomes "The keeper refused room, or the talk with it reached five rounds".
  - A new section, `## The keeper`, before "## Stopping for the owner". It covers:
    - trying first
    - who asks at each stage: a fresh Shape agent with a narrower task at Shape, and the run's own agent at Build, Check, and Confirm
    - the request's three parts and its `Limit:` lines
    - starting the keeper with exactly the text `sitework keeper <issue>` prints, as a fresh agent, never a fork and never continued
    - `sitework keeper <issue> --status` and what each `next` means
    - copying a grant into `limits.json`, with a ruling `by` `keeper`
    - the five rounds, with one or two expected
  - Check: a size test that fails asks the keeper before it is a stop.
  - Confirm step 3 and Mend: after one mend whose own Confirm still fails on an eval number, the run asks the keeper. Each way it names is a mend, deployed and counted as a round. A grant lands as a pull request that changes `limits.json`. "A second mend is never tried" holds except for a run that is talking to the keeper.
  - "Stopping for the owner": its table names a refusal, and a fifth round with no grant, at each stage that may ask. The run stops where it stands and reverts nothing.
  - "The labels": a row `| \`keeper ruling\` | A number the keeper moved, told to the owner | \`sitework close\` | The owner, by closing it |`.
  - The `facts` that `pickup` prints gain `keeper`.
- Create: `docs/adr/0012-a-keeper-moves-the-limits-and-tells-the-owner-after.md`, in the form of `docs/adr/README.md`:
  - `## Status`: accepted on 28 November 2026 by the owner, on #261.
  - `## Considered options`: who decides, and how the run reaches the keeper, from the spec.
  - `## Consequences`
  - `## Confirmed by`: the three tests named for C24 below.
  - `## Reopen when`: the owner revokes rulings often, or runs often reach the fifth round.
- Modify: `STANDARDS.md`. Add C24, the next number of part 3:

  > **C24. A number in `limits.json` moves only by the keeper's grant on its issue, or by the owner.** The keeper decides the size and speed numbers, advises on those the owner decides, and never lowers a floor, and each move is written in the number's rulings (#261).
  >
  > Held by `tests/test_sitework_ship.py::TheLimits::test_a_number_changed_to_a_value_no_grant_gave_merges_nothing`, `tests/test_sitework_ship.py::TheLimits::test_a_grant_cannot_lower_a_floor`, and `tests/test_limits.py::TheLimits::test_a_numbers_newest_ruling_ends_at_the_number_it_holds`.

  C10's list of guards names `limits.json`.
- Modify: `GLOSSARY.md`. Add **Keeper**, **Grant**, and **Ruling** in its form, each with an `_Avoid_` line, under a heading for the workflow's words, or the nearest one there is.
- Modify: `AGENTS.md`, "Read before you act". Add the row `| Find that a change cannot fit a limit in limits.json | docs/workflow/README.md, "The keeper", and nothing here replaces it |`.
- Test: `tests/test_sitework_documents.py`.

**Interfaces:**
- Consumes: `keeper.VERDICTS` (Task 6) and `rules.KEEPER_RULING` (Task 5).

- [ ] **Step 1: Write the failing tests in `tests/test_sitework_documents.py`**

```python
    def test_the_keepers_brief_has_the_lines_the_scripts_read_and_every_verdict_they_know(self):
        brief = (WORKFLOW / "keeper.md").read_text(encoding="utf-8")
        for line in ("Keeper: ", "## Try", "Grant: "):
            with self.subTest(line=line):
                self.assertRegex(brief, rf"(?m)^{re.escape(line)}")
        for verdict in keeper.VERDICTS:
            with self.subTest(verdict=verdict):
                self.assertIn(f"`{verdict}`", brief)
```

`test_the_labels_a_run_is_told_of_are_the_ones_the_scripts_set` (`:44-51`) expects `rules.KEEPER_RULING` in its set too.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run --locked python -m unittest discover -s tests -p test_sitework_documents.py`
Expected: both fail, since there is no brief and no row in the table.

- [ ] **Step 3: Write the documents the Files block lists**

- [ ] **Step 4: Run the tests that read the documents**

Run `-p test_sitework_documents.py` and `-p test_context.py`. Expected: OK. `test_context` holds C24's three tests to the tests, ADR 0012's number and its Confirmed by, and each new glossary term to a use.

- [ ] **Step 5: Commit**

```bash
git add docs/workflow/keeper.md docs/workflow/README.md docs/adr STANDARDS.md GLOSSARY.md AGENTS.md tests/test_sitework_documents.py
git commit -m "Tell a run when to ask the keeper, and the keeper how to answer" -m "Refs #261."
```

---

### Task 10: The whole check, the pages unchanged, and the pull request

**Files:** none new.

- [ ] **Step 1: Lay the Python out**

Run: `uv run --locked ruff format .` and then `git status --short`. Commit any file it changed, as "Lay out the keeper's code as the format check asks".

- [ ] **Step 2: Run every check, one by one, since `sitework check --issue 261` asks for a workflow plan comment that this change has none of**

Run each of these, in the background where it is long:
- `git diff --check origin/main...HEAD`, which prints nothing
- `uv run --locked python -m sitework guard --allow <the eighteen patterns of Task 0>`, which exits 0
- `uv run --locked python -m sitework check --suite`, which passes every step, in about 12 minutes
- `uv run --locked python -m sitework new-tests`, which exits 0

- [ ] **Step 3: Show the pages are the same, byte for byte (C20)**

Build `origin/main` and `HEAD` with the same `--data site-data`, each into an empty temporary folder, the base from a `git worktree add` of `origin/main`. Then `diff -r` the two.
Expected: no output. Remove the worktree after.

- [ ] **Step 4: Make the label**

Run: `gh label create "keeper ruling" --description "A number the keeper moved, told to the owner" --color FBCA04`
Expected: the label is made, or is already there.

- [ ] **Step 5: Read every commit before it goes public**

Run: `git log -p origin/main..HEAD`
Expected: no path on anyone's machine, no personal e-mail, no quoting of the owner or a RisingRepos issue, and every commit body citing #261.

- [ ] **Step 6: Push, and open the pull request for the owner**

Run: `git push`. Then open the pull request with the `pr` skill: "Give the size and speed limits a keeper that weighs each request to move one", `Refs #261`. Its figures are re-measured on the head first, since the claim check refuses a post until they are (`CLAIMS_VERIFIED=1`).

The owner merges it, since a merge to `main` is a deploy. Then comment on #261 "Changed in #<pull request>", for the owner to close.

- [ ] **Step 7: After the merge, the two follow-ups**

These are not this change. File them, in plain words, once the owner has merged:
- the keeper's first job, researching what each number of `limits.json` should be
- a note on #185, that its stop for room can now go to the keeper
