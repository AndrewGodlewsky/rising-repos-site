"""What the workflow's scripts agree on: the labels, the stages of a run, the first line of each comment the
workflow writes, and the paths a feature leaves alone. One place owns each, so that two scripts never differ on
one."""

IDEA = "site-idea"
APPROVED = "approved"
IN_PROGRESS = "in-progress"
NEEDS_OWNER = "needs-owner"
BLOCKED_ON_DATA = "blocked-on-data"
"""The labels. The idea agent sets the first and the owner's approval the second. The workflow sets and clears the
other three, and never applies `approved`."""

FEEDBACK = "workflow feedback"
"""The label of an issue that holds what a run taught: how the run could have cost less, or what went wrong in
the workflow itself. `sitework feedback` files such an issue and puts this label on it. It is a label of its own,
and not one of the five above, so that the owner and the agent that mends the workflow can list what the runs
taught apart from the ideas for the site. `pickup` takes up only an issue that carries both `site-idea` and
`approved`, and a feedback issue is given neither, so it is never picked up as a feature."""

LOOP_FEEDBACK = "loop feedback"
"""The label of the one issue a run of the feedback loop files about the loop itself: what it would change in its
own guidelines or scripts, and why. The owner reads these and decides, and the loop never reads them or acts on
them (the owner, 28 November 2026). A label of its own, apart from `workflow feedback`, keeps the loop from
weighing what it said of itself."""

LOOP_FIRST_LINE = "Feedback loop: "
LOOP_KINDS = ("graded", "grouped", "question", "plan", "review", "deferred", "closed")
"""Every comment the feedback loop writes begins `Feedback loop: ` and one of these, then a line `Run: ` that names
the run's branch. It is a first line apart from the feature workflow's, so that neither workflow's scripts read
the other's comments as their own, and so that a later run of the loop finds the verdicts it gave before. A
comment by the owner's account with neither first line is the owner's own
(docs/superpowers/specs/2026-11-28-feedback-loop-design.md, "The comments' first line")."""

VERDICTS = ("fix", "defer", "close: already fixed", "close: not worth it", "ask the owner")
GRADES = ("value", "effort", "recur", "risk")
STILL_TRUE = ("yes", "partly", "no")
"""What the loop's Assess agent gives each open feedback issue: whether its fault is still true on main, a grade
from 1 to 3 for each of the four, and one verdict. The owner chose that an agent weigh the grades and decide with
a reason, and not a fixed rule, since a rule written for today's scripts would age as the site grows (the owner,
28 November 2026). `sitework loop verdicts` holds what the agent wrote to these words."""

LOOP_BRANCH = "loop/{date}"
"""A run of the feedback loop's branch, made from origin/main. A prefix of its own, so that no script of the
feature workflow takes it for a feature's branch."""

PRECEDENT_DAYS = 28
"""How far back a run of the loop reads the verdicts it gave on issues it has since closed, so that its calls stay
the same from one week to the next."""

STAGES = ("shape", "build", "check", "review", "ship", "confirm", "mend")
"""The stages of a run that an issue can stop at, in the order a run meets them (docs/workflow-plan.md, section
14). `stop` takes one of them, and the digest tells a run's stages apart by them. A run meets `mend` only when
`confirm` failed on numbers of the eval that the keeper weighs, and on nothing else: any other failure the change
caused is put back at once, and a fresh run tries the fix (#297). It is a stage of its own so that an issue the
keeper's talk stops after the merge stops at `mend`, and so that the digest shows what a mend cost apart from
what the feature cost."""

FIRST_LINE = "Site workflow: "
KINDS = (
    "picked up",
    "plan",
    "review",
    "stopped",
    "waiting on data",
    "shipped",
    "reverted",
    "graded",
    "sorted",
    "joined",
    "released",
    "note",
    "keeper request",
    "keeper",
)
"""Every comment the workflow writes begins with `Site workflow: ` and one of these. Agents act under the owner's
account, so the author of a comment does not tell the owner's words from an agent's: a comment by that account
without this first line is the owner's own.

The last five came on 25 November 2026, when the owner asked that each idea be graded and that ideas which change
the same part of the code be worked in one run. `graded` gives an idea's complexity and effort and why. `note` is
a finding of a run's look back, added to an open idea. `sorted`, `joined`, and `released` tied ideas into a group,
which the owner dropped on 29 November 2026, since no group had ever been formed (#296). No script posts them now,
and they stay here so that one already on an issue is still read as the workflow's and not as the owner's.

The last two came on 28 November 2026, with the keeper (#261). `keeper request` is a run's case for room under a
number of limits.json, and `keeper` is the keeper's answer to it. A round is one of each."""

KEEPER_KINDS = ("keeper request", "keeper")
"""The kinds of the talk between a run and the keeper. `sitework keeper` alone posts them, since it counts the
rounds and checks each before it posts. The talk happens inside a stage, so a script that asks how far an issue came
reads past it, as it reads past a grade."""

KEEPER_RULING = "keeper ruling"
"""The label of the issue `sitework close` files for the owner when a number the keeper moved goes live, so that
the owner is told after and can revoke it (#261). Like a feedback issue, it is never picked up as a feature."""

POINTS = (1, 2, 3, 5, 8, 13)
"""The values a grade gives an idea's complexity and its effort: Fibonacci points, as estimates are made in
software work. The owner asked for them on 25 November 2026, in the place of Low, Medium, and High, so that a
group's size can be added up. An idea of 13 should be split."""

GRADED = "graded"
"""The kind of the comment that grades an idea. A grade is no work begun on the idea, so a script that asks how
far an issue came reads past it."""

NOTE = "note"
"""The kind of the comment a run's look back adds to an open idea, with a finding close to it, in the place of an
issue of its own (25 November 2026). Like a grade, a note is no work begun on the idea, and a script that asks how
far an issue came reads past it. It carries the workflow's first line so that no run reads it as the owner's."""

COMMENTED = tuple(kind for kind in KINDS if kind not in ("sorted", "joined", "released", NOTE, *KEEPER_KINDS))
"""The kinds `sitework comment` posts. The three of the groups are posted no more, a note is added by
`feedback add` alone, and the keeper's talk by `sitework keeper` alone."""

LEAD = "Lead"
"""The name of the line by which a feedback loop's `grouped` comment names the lead of its group."""

BACKLOG, WORKING = "Backlog", "In progress"
"""The statuses the scripts set on an issue, by the names GitHub gives them. GitHub shows an issue in progress
under its Active tab and one in the backlog under Open (25 November 2026)."""

BRANCH = "agent/{issue}-{slug}"
"""A feature's branch, made from origin/main."""

OWNERS_TESTS = "owner_tests/"
"""The owner's tests. A change may add to them, which is how the agent that builds adds a test for something new
(#288), and may change nothing that is there. `sitework.guard` holds a file of Python there by what it means, since
a line that is added can switch a test off, and any other file by its lines."""

ALLOWED = "Allowed:"
"""A line of the owner's own comment on an issue that begins with this word names the guarded paths the owner
lets that issue's change touch, as patterns with commas between them."""

GUARDED = {
    "a workflow": (".github/**",),
    "a dependency": ("pyproject.toml", "uv.lock", ".python-version", "uv.toml"),
    "the settings of the lint and the format": ("ruff.toml", ".ruff.toml", "*/ruff.toml", "*/.ruff.toml"),
    "how git reads and compares a file": (".gitattributes", "*/.gitattributes"),
    "a size limit": ("tests/test_page_weight.py",),
    "the limits": ("limits.json",),
    "the site eval and its limits": ("evals/**",),
    "a check that holds the guards": (
        "tests/test_workflow.py",
        "tests/test_site_eval.py",
        "tests/test_site_eval_workflow.py",
        "tests/test_stale_check.py",
        "tests/test_tokens.py",
        "tests/test_context.py",
        "tests/test_runbook.py",
        "tests/test_limits.py",
        "tests/test_sitework_*.py",
    ),
    "the type": ("sitebuild/fonts/**",),
    "the data RisingRepos publishes": ("site-data/**",),
    "the standards and the decision records": ("STANDARDS.md", "docs/adr/**"),
    "the workflow's own scripts and documents": (
        "sitework/**",
        "docs/workflow/**",
        "docs/workflow-plan.md",
        "AGENTS.md",
        "CLAUDE.md",
        ".claude/**",
    ),
    "the feedback loop's own guidelines": ("docs/feedback-loop/**",),
}
"""The guarded paths: what judges a feature, which a feature's change leaves alone unless the owner allowed it.
Each reason a path is guarded, with the patterns of the paths it covers. A pattern is matched against the whole
path as `fnmatch` matches, so its `*` crosses a `/`. The owner's tests and the policy are guarded more narrowly
than a pattern can say, and have their own names. So has what a change adds at the top of the repository, which
no pattern can list, and `sitework.guard` names it.

A `ruff.toml` or a `.ruff.toml` holds the lint's and the format's settings in place of `pyproject.toml`, and a
`uv.toml` those that say how the dependencies are resolved. Ruff takes its settings for a file from the nearest
folder that holds some, and git takes a folder's `.gitattributes` for what is under it, so those two are guarded
in every folder and not at the top alone.

limits.json holds every number the keeper moves, and a feature's change to it passes only as the keeper granted it
or as the owner allowed (#261). tests/test_limits.py holds each number to having its tier, its bound, its reason, and
a newest ruling that ends at it."""

LOOP_ALONE = (
    "sitework/**",
    "docs/workflow/**",
    "docs/workflow-plan.md",
    "AGENTS.md",
    "STANDARDS.md",
    "docs/adr/**",
    "tests/test_sitework_*.py",
    "tests/test_context.py",
)
"""The guarded paths the feedback loop may change without asking the owner, which is where the workflow's feedback
lands. The owner let it change the standards and the decision records too (28 November 2026). A guarded path
that no pattern here names asks the owner: a workflow, a dependency, a limit, an owner's test already written,
the type, the settings of the lint and the format, and the tests that hold a workflow or the rule on credentials,
which go with what they hold. `tests/test_context.py` is here because it holds the standards, the decision
records, and AGENTS.md to the files, and a change to those may have to change it. A path that is not guarded at
all, such as a page's code or README.md, needs no pattern here."""

LOOP_NEVER = {
    "the feedback loop's own guidelines and calibration": ("docs/feedback-loop/**", "evals/feedback-loop/**"),
    "the feedback loop's own script": ("sitework/loop.py", "tests/test_sitework_loop*.py"),
    "the lists the guards are built from": ("sitework/rules.py", "sitework/guard.py"),
    "the data RisingRepos publishes": ("site-data/**",),
    "the keeper's charter": ("docs/workflow/keeper-charter.md",),
}
"""What the feedback loop never changes, though some of it is under a pattern of `LOOP_ALONE`, so it is read
first. Its own guidelines, its calibration, and its script would let it judge itself by rules it had rewritten,
and these rules and the guard are what its refusals are built from. What it would change about itself it files
as one `loop feedback` issue for the owner (28 November 2026). The data is RisingRepos's to write. The keeper's
charter is the owner's alone, though the keeper may grant a change to the rest of its own files (the owner, 28
November 2026, on #261)."""

KEEPER_OWN = (
    "docs/workflow/keeper.md",
    "sitework/keeper.*",
    "sitework/keeper/**",
    "sitework/limits.*",
    "sitework/limits/**",
    "tests/test_sitework_keeper.py",
)
"""The keeper's own brief and scripts, which the feedback loop changes only with the keeper's grant on the
group's lead: a feedback issue in the keeper's domain asks the keeper as a feature run does, and one the keeper
does not grant waits for the owner (the owner, 28 November 2026, on #261). Each is under a pattern of
`LOOP_ALONE`, so `sitework guard --loop` reads this list before that one, and after `LOOP_NEVER`. A number of
limits.json, and `tests/test_limits.py`, which holds each number's entry, still ask the owner.

The scripts are named with what Python would import in their place: a package of the same name, or a compiled
module beside them, either of which replaces `sitework/keeper.py` or `sitework/limits.py` (the review of #265, 29
November 2026). Git reads each as a pathspec the same way, so the lists of what changed match `fnmatch`'s."""

LOOP_SHORTER = "docs/workflow/*.md"
"""The workflow's documents, which a change of the feedback loop's leaves no longer, taken together, than main's
copy of them, unless the owner allowed this pattern with an `Allowed:` line on the lead (#299). The loop mends the
workflow mostly by adding a rule, so once the workflow was made simpler nothing kept it so. The documents are
counted together, since a change that moves a part of one into a brief of its own makes that one shorter and the
set no shorter, as the loop's run in #291 did. Git reads the pattern as a pathspec, whose `*` crosses a `/` as
`fnmatch`'s does."""

OWN_TESTS = ("tests/test_sitework_*.py", "tests/test_stale_check.py")
"""The tests of what no feature changes: the workflow's own scripts, and the stale check. Each of these files
is guarded, and so is what it tests, so `sitework check` leaves them out for a change that touches no guarded
path. On 24 November 2026 that was 527 of the 838 agents' tests, and a third of the time they took. They are run
wherever every test is: by a pull request's job, on main, and for a change the owner let touch a guarded path.
`sitework ship` merges nothing whose job did not pass, which also holds the little of them a feature can
reach: the README that one of them reads, and the helpers that some of them import.

The eval's own tests are not among them, though the eval is guarded. They build real pages and measure
them, so a feature can make one fail, and it is better told so on the machine."""

POLICY_IN = "sitebuild/templates/**"
"""Where the policy that lets a page's script run is written: a `<meta>` of a template. That element's text is
guarded, and the rest of a template is not, since a feature may change a page's markup."""


def first_line(kind: str) -> str:
    """The first line of the workflow's comment of this kind."""
    if kind not in KINDS:
        raise ValueError(f"{kind!r} is not a kind of comment the workflow writes")
    return FIRST_LINE + kind


def kind_of(body: str) -> str | None:
    """Which of the workflow's comments this is, from its first line. None for a comment that is not the
    workflow's, which on an issue here is the owner's own."""
    lines = body.strip().splitlines()
    first = lines[0].strip() if lines else ""
    if first.startswith(FIRST_LINE) and first[len(FIRST_LINE) :] in KINDS:
        return first[len(FIRST_LINE) :]
    return None


def loop_first_line(kind: str) -> str:
    """The first line of the feedback loop's comment of this kind."""
    if kind not in LOOP_KINDS:
        raise ValueError(f"{kind!r} is not a kind of comment the feedback loop writes")
    return LOOP_FIRST_LINE + kind


def loop_kind_of(body: str) -> str | None:
    """Which of the feedback loop's comments this is, from its first line, or None for one that is not the
    loop's."""
    lines = body.strip().splitlines()
    first = lines[0].strip() if lines else ""
    if first.startswith(LOOP_FIRST_LINE) and first[len(LOOP_FIRST_LINE) :] in LOOP_KINDS:
        return first[len(LOOP_FIRST_LINE) :]
    return None
