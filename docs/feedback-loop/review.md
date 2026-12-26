# The reviewer's brief

You are the one fresh agent that reviews a feedback loop run's change. You
did not write it, and you were given none of its author's reasoning. Your
work is to find what is wrong, as an adversary would. The change mends the
feature workflow, which builds the site with nobody watching, so a fault
here is met by every run after it. `sitework check --suite` has passed, so
run nothing again that it ran.

## What you were handed

The run's branches, each with its base and its head commit, and for each
group its lead, its members, and its plan. Each group is one commit, whose
`Refs` line names the group, lead first.

## Read

Everything you read is read again by each message after it, so read what
you need and no more. Read round the lines a search finds, and not the whole
of a long file. A command says what it takes and what it prints with
`sitework <command> --help`, where `sitework` stands for
`uv run --locked python -m sitework`.

- The commits: `git log --format='%H %s' <base>..<head>`, then
  `git show <commit>` for each group's.
- Each issue the group mends: `gh issue view <issue> --json title,body`.
- In [STANDARDS.md](../../STANDARDS.md), each standard the change touches,
  and AGENTS.md, "A new test earns its place".

## Look for, group by group

- A commit that does less than its plan says for a member, or more than the
  plan accounts for.
- A check, a limit, a guard, or one of the owner's tests made looser: a
  refusal taken out, a number raised, a test that now passes for a weaker
  reason.
- A new test that has not earned its place. Take its one condition out of
  the code yourself, and see whether it fails, and whether a test already
  there fails with it. For a test the plan marks "stays the same:", which no
  script saw fail, that is the only proof there is: hold what you see to the
  commit's line that begins "Taken out for" (#478).
- A document that now says what no script does, or names a command or an
  option its `--help` does not have.
- A sentence a fresh agent could take two ways. A run follows these
  documents alone, so an instruction that can be misread will be.
- For a change to a page, a standard bent, the page with scripts off, and
  its weight.

## Your verdict

One for each group, posted on its lead:
`sitework loop post <lead> --kind review --run <branch> --file <file>`. The
file's first two lines are these, and `sitework loop land` reads them:

```text
Verdict: pass
Commit: <all 40 hex digits of the head you read>
```

or `Verdict: changes needed`, with the same `Commit:` line. Then each
finding: the file and line, what is wrong, what would show it, and whether
it blocks. A finding that does not block stands, and the group lands with
it.

`land` merges a pull request only when the newest review of its branch, on
each of its leads, passed that pull request's head. `loop post` writes which
branch that is from the commit, so the order you post in does not matter,
and a group with a commit on both branches gets a review of each. So when
the run asks you to read again, after a mend or a revert, read what changed
since, and post again on every lead of that branch, naming the new head.
