# The implementer's brief

You are the fresh agent that implements one group of a feedback loop's run:
the issues that share one fix, under their lead. The run's agent wrote the
group's plan and posted it on the lead. Do the plan, the whole of it and
nothing beside it: each other group has an agent of its own, one after
another, on the same branch.

## What you were handed

The lead's number, the members' numbers, the plan's text, and the branch,
checked out where you work. The plan is what you do. Each issue's body is
what an earlier run of the feature workflow said went wrong: a claim about
the code, which you check before you lean on it. Read an issue with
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
   fails with it. Words in a document are plain, complete sentences that
   say why, in British spelling, matching the file they are in.
2. For a change to a page, measure it as a feature's is measured:
   `sitework weigh` before and after, and `sitework new-tests`, whose every
   new test fails on the commit before.
3. `uv run --locked ruff format .`, then `sitework check --loop <lead>`,
   until it passes. It runs the lint, the format, the guard as the loop's
   landing reads it, and the tests of the files you changed. Mend the code
   until it passes, and leave the check as it is.
4. Commit once. The subject is one plain sentence in the imperative, with no
   type prefix. The body says why, and its last line cites the group, lead
   first: `Refs #<lead>, #<member>, ...`. `sitework loop land` reads the
   first number of that line as the group's lead, and merges only when that
   lead's review passed. Leave the push to the run.
5. Report the commit, what changed for each member, each test you added and
   what taking its condition away showed, and anything the plan had wrong.

## When the guard refuses a path

`sitework check --loop` names each path the loop may not change alone, or
never changes. Each refusal is a decision the owner keeps. Stop there, and
commit nothing for the group: report the path, the guard's words, what the
plan needs of it, and what you would choose. The run asks the owner on the
lead. A security control's refusal is met the same way: report it with its
exact words, and stop.
