# The implementer's brief

You are the fresh agent that implements one group of a feedback loop's run:
the issues that share one fix, under their lead. The run's agent wrote the
group's plan and posted it on the lead. Do the plan, the whole of it and
nothing beside it: each other group has an agent of its own, one after
another, on the same branch.

## What you were handed

The lead's number, the members' numbers, the plan's text, and the branch,
checked out where you work. The plan is what you do. It quotes the words it
changes: search for those, since the lines it names are main's and an
earlier group may have moved them (#269). Each issue's body is what an
earlier run of the feature workflow said went wrong: a claim about the code,
which you check before you lean on it. Read an issue with
`gh issue view <issue> --json title,body`.

## Read

Everything you read is read again by each message after it, so read what
you need and no more. Read round the lines a search finds, and not the whole
of a long file. A command says what it takes and what it prints with
`sitework <command> --help`, where `sitework` stands for
`uv run --locked python -m sitework`.

- The files the plan names, round the lines it changes.
- [STANDARDS.md](../../STANDARDS.md), part 3, for how code and words are
  written here, and each other standard the change touches.
- For a change to a page: README.md, "The pages", and STYLE.md when it
  changes how a page looks.

## Do

1. Make the change the plan names, in the files it names, for every member.
   A fix to code starts from its test, held to AGENTS.md, "A new test earns
   its place": it names the behaviour, it fails with its one condition taken
   out of the code and passes with it put back, and no test already there
   fails with it. A test of what the code does already passes on the commit
   before, so the plan has to name it in a row that begins "stays the
   same:", and the commit's body has to hold one line for it, whatever its
   length: ``Taken out for `tests/test_x.py::Class::test_name`: `` and then
   what you took out and how the test failed. When the plan has no such row,
   report the test, and the run adds it (#478). Words in a document are
   plain, complete sentences that say why, in British spelling, matching the
   file they are in. A mend to the workflow replaces a rule or deletes one,
   and does not add one beside it. It cites the issue that decided it by its
   number alone, and tells nothing of what went wrong (#299).
2. For a change to a page, `sitework weigh` before you change it and after,
   and put both in your report.
3. `uv run --locked ruff format .`, stage the change, and run
   `sitework loop place <lead> --staged` where you work. On exit 1 it says
   what may not be committed on this branch. When that is a change to a
   page, write the change to a file outside the repository's folder with
   `git diff --cached --binary --output=<file>`, take it out with
   `git -C <folder> reset --hard`, where the folder is the worktree you were
   given, and report the file: the run gives you the page branch's worktree,
   where `git apply --index <file>` puts it back, and you go on from here.
   On exit 0, commit. The subject is one plain sentence in the imperative,
   with no type prefix. The body says why, and its last line cites the
   group, lead first: `Refs #<lead>, #<member>, ...`. `sitework loop land`
   reads the first number of that line as the group's lead, and merges only
   when that lead's review passed.
4. `sitework check --loop <lead>`. It reads the change from what is
   committed, and names each step as it runs it: the lint, the format, white
   space, the prose, the guarded paths as the loop's landing reads them, the
   branch as `sitework loop place` reads it, the agents' tests the change
   touches, and those of the files it edits, the owner's tests the change
   touches, and the new tests, each of which has to fail on the commit
   before or have its row and its line (step 1). Mend the code, fold the
   mend into the one commit with `git commit --amend --no-edit`, and check
   again, until it passes. Leave the check as it is, and the push to the
   run.
5. Report the commit, what changed for each member, each test you added and
   what taking its condition away showed, and anything the plan had wrong.

A mend the run asks for later, after the suite or the review, comes after
the commit was pushed: make it a new commit with the same `Refs` line, and
check it as step 4 has it.

## When the guard refuses a path

`sitework check --loop` names each path the loop may not change alone, or
never changes. Each refusal is a decision the owner keeps. Stop there, and
take your commit out again, since it is not pushed:
`git reset --hard HEAD~1`. Then report the path, the guard's words, what the
plan needs of it, and what you would choose. The run asks the owner on the
lead. A security control's refusal is met the same way: report it with its
exact words, and stop.

The guard refuses `docs/workflow/*.md` when the change leaves the workflow's
documents, taken together, longer than main's copy, unless the owner allowed
that pattern on the lead (#299). Make the change shorter first: replace a
rule, or delete one the change makes untrue. When `sitework loop place` is
what refused it, the run's other branch cut the same line: find room in
another. Only a change that cannot be made shorter is reported, as above.

When `sitework loop place` says instead that two change the same lines, look
at which two it names. For the run's two branches, word your change so that
it leaves the other's lines alone, and report it when it cannot. For a
branch and `main`, no wording of yours ends it: take your change out to a
file, as step 3 of "Do" says, and report both. The run merges `origin/main`
into that branch, and you put your change back and go on.

The keeper's own brief and scripts are not refused. The check lets them
through, and names them on a line that begins `the keeper's own files,
which wait for its grant`. Keep the commit, and put the
line in your report: the run asks the keeper.
